"""
client.py – Low-level Binance Futures Testnet REST client.

Handles:
  - HMAC-SHA256 request signing
  - Server-time sync to avoid timestamp drift
  - HTTP request execution with retry logic
  - Structured logging of every request/response
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://testnet.binancefuture.com"
RECV_WINDOW = 5000  # ms

logger = logging.getLogger("trading_bot.client")


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-2xx response or an error code."""

    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(f"Binance API error {code}: {msg}")


class BinanceFuturesClient:
    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")

        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")

        self._session = self._build_session()
        logger.info("BinanceFuturesClient initialised (base_url=%s)", self.base_url)

    # ------------------------------------------------------------------ #
    # Internal helpers                                                     #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _build_session() -> requests.Session:
        session = requests.Session()
        retry = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    def _timestamp(self) -> int:
        """Return server-synced timestamp in milliseconds."""
        try:
            resp = self._session.get(f"{self.base_url}/fapi/v1/time", timeout=5)
            resp.raise_for_status()
            return resp.json()["serverTime"]
        except Exception:
            logger.warning("Could not fetch server time; using local time.")
            return int(time.time() * 1000)

    def _sign(self, params: Dict[str, Any]) -> str:
        query = urlencode(params)
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _headers(self) -> Dict[str, str]:
        return {"X-MBX-APIKEY": self.api_key, "Content-Type": "application/json"}

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}{endpoint}"
        params = params or {}

        if signed:
            params["timestamp"] = self._timestamp()
            params["recvWindow"] = RECV_WINDOW
            params["signature"] = self._sign(params)

        logger.debug(
            "REQUEST  %s %s | params=%s",
            method.upper(),
            endpoint,
            {k: v for k, v in params.items() if k != "signature"},
        )

        try:
            if method.upper() == "GET":
                response = self._session.get(
                    url, params=params, headers=self._headers(), timeout=10
                )
            elif method.upper() == "POST":
                response = self._session.post(
                    url, params=params, headers=self._headers(), timeout=10
                )
            elif method.upper() == "DELETE":
                response = self._session.delete(
                    url, params=params, headers=self._headers(), timeout=10
                )
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error reaching %s: %s", url, exc)
            raise
        except requests.exceptions.Timeout:
            logger.error("Request timed out: %s %s", method, url)
            raise

        logger.debug(
            "RESPONSE %s %s | status=%s body=%s",
            method.upper(),
            endpoint,
            response.status_code,
            response.text[:500],
        )

        try:
            data = response.json()
        except ValueError:
            response.raise_for_status()
            raise

        # Binance embeds errors inside 200 responses with a "code" < 0
        if isinstance(data, dict) and "code" in data and int(data["code"]) < 0:
            logger.error("Binance error response: %s", data)
            raise BinanceAPIError(int(data["code"]), data.get("msg", "Unknown error"))

        if not response.ok:
            logger.error("HTTP %s from %s: %s", response.status_code, url, data)
            response.raise_for_status()

        return data

    # ------------------------------------------------------------------ #
    # Public API methods                                                   #
    # ------------------------------------------------------------------ #

    def get_account(self) -> Dict[str, Any]:
        """Return futures account info (balances, positions, etc.)."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def get_exchange_info(self) -> Dict[str, Any]:
        """Return exchange trading rules and symbol information."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: Optional[str] = None,
        stop_price: Optional[str] = None,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        """Place a new order on Binance Futures Testnet."""
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": str(quantity),
        }

        if order_type == "LIMIT":
            params["price"] = str(price)
            params["timeInForce"] = time_in_force

        if order_type == "STOP_MARKET":
            params["stopPrice"] = str(stop_price)

        logger.info(
            "Placing %s %s order | symbol=%s qty=%s price=%s",
            side,
            order_type,
            symbol,
            quantity,
            price or stop_price or "N/A",
        )
        result = self._request("POST", "/fapi/v1/order", params=params, signed=True)
        logger.info("Order placed successfully | orderId=%s status=%s", result.get("orderId"), result.get("status"))
        return result
