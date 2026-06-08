"""
orders.py – High-level order placement and result formatting.
"""
from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any, Dict, Optional

from .client import BinanceFuturesClient, BinanceAPIError
from .validators import (
    ValidationError,
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)

logger = logging.getLogger("trading_bot.orders")

LINE = "─" * 60


def _section(title: str) -> str:
    return f"\n{LINE}\n  {title}\n{LINE}"


def _fmt_response(data: Dict[str, Any]) -> str:
    fields = [
        ("Order ID",       data.get("orderId", "N/A")),
        ("Client Order ID",data.get("clientOrderId", "N/A")),
        ("Symbol",         data.get("symbol", "N/A")),
        ("Side",           data.get("side", "N/A")),
        ("Type",           data.get("type", "N/A")),
        ("Status",         data.get("status", "N/A")),
        ("Quantity",       data.get("origQty", "N/A")),
        ("Executed Qty",   data.get("executedQty", "N/A")),
        ("Avg Price",      data.get("avgPrice") or data.get("price") or "N/A"),
        ("Time In Force",  data.get("timeInForce", "N/A")),
    ]
    return "\n".join(f"  {label:<18}: {value}" for label, value in fields)


def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
) -> int:
    """
    Validate inputs, place the order, and print a formatted summary.
    Returns 0 on success, 1 on failure.
    """
    # ── Validation ──────────────────────────────────────────────────────
    try:
        symbol     = validate_symbol(symbol)
        side       = validate_side(side)
        order_type = validate_order_type(order_type)
        qty        = validate_quantity(quantity)
        px         = validate_price(price, order_type)
        stop_px    = validate_stop_price(stop_price, order_type)
    except ValidationError as exc:
        logger.error("Validation failed: %s", exc)
        print(f"\n  ✗  Validation error: {exc}\n")
        return 1

    # ── Request summary ─────────────────────────────────────────────────
    print(_section("ORDER REQUEST"))
    print(f"  Symbol     : {symbol}")
    print(f"  Side       : {side}")
    print(f"  Type       : {order_type}")
    print(f"  Quantity   : {qty}")
    if px:
        print(f"  Price      : {px}")
    if stop_px:
        print(f"  Stop Price : {stop_px}")

    # ── Place order ──────────────────────────────────────────────────────
    try:
        result = client.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=str(qty),
            price=str(px) if px else None,
            stop_price=str(stop_px) if stop_px else None,
        )
    except ValidationError as exc:
        logger.error("Validation error during placement: %s", exc)
        print(f"\n  ✗  {exc}\n")
        return 1
    except BinanceAPIError as exc:
        logger.error("Binance API error: code=%s msg=%s", exc.code, exc.msg)
        print(f"\n  ✗  Binance API error [{exc.code}]: {exc.msg}\n")
        return 1
    except Exception as exc:
        logger.exception("Unexpected error placing order: %s", exc)
        print(f"\n  ✗  Unexpected error: {exc}\n")
        return 1

    # ── Response summary ─────────────────────────────────────────────────
    print(_section("ORDER RESPONSE"))
    print(_fmt_response(result))
    print(f"\n  ✓  Order placed successfully!\n{LINE}\n")
    return 0
