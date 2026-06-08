#!/usr/bin/env python3
"""
cli.py – Command-line interface for the Binance Futures Testnet trading bot.

Usage examples
--------------
# Market BUY
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000

# Stop-Market BUY
python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 65000

# Override credentials inline (not recommended; prefer .env)
python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET --symbol ETHUSDT --side BUY --type MARKET --quantity 0.01
"""
from __future__ import annotations

import argparse
import os
import sys

from dotenv import load_dotenv

from bot.logging_config import setup_logging
from bot.client import BinanceFuturesClient
from bot.orders import place_order

load_dotenv()  # reads .env if present


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet – simplified trading bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Credentials (fallback to env vars)
    creds = parser.add_argument_group("credentials (can also be set via .env)")
    creds.add_argument(
        "--api-key",
        default=os.getenv("BINANCE_API_KEY", ""),
        metavar="KEY",
        help="Binance Futures Testnet API key (or set BINANCE_API_KEY env var)",
    )
    creds.add_argument(
        "--api-secret",
        default=os.getenv("BINANCE_API_SECRET", ""),
        metavar="SECRET",
        help="Binance Futures Testnet API secret (or set BINANCE_API_SECRET env var)",
    )

    # Order parameters
    order = parser.add_argument_group("order parameters")
    order.add_argument("--symbol",     required=True, help="Trading pair, e.g. BTCUSDT")
    order.add_argument("--side",       required=True, choices=["BUY", "SELL"],
                       type=str.upper, help="Order side: BUY or SELL")
    order.add_argument("--type",       required=True, dest="order_type",
                       choices=["MARKET", "LIMIT", "STOP_MARKET"],
                       type=str.upper, help="Order type: MARKET, LIMIT, or STOP_MARKET")
    order.add_argument("--quantity",   required=True, help="Order quantity (base asset)")
    order.add_argument("--price",      default=None,
                       help="Limit price (required for LIMIT orders)")
    order.add_argument("--stop-price", default=None, dest="stop_price",
                       help="Stop price (required for STOP_MARKET orders)")

    # Misc
    parser.add_argument("--log-level", default="INFO",
                        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                        type=str.upper, help="Console + file log level (default: INFO)")

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    logger = setup_logging(args.log_level)

    # ── Credentials check ────────────────────────────────────────────────
    if not args.api_key or not args.api_secret:
        parser.error(
            "API key and secret are required. "
            "Set BINANCE_API_KEY / BINANCE_API_SECRET in a .env file, "
            "or pass --api-key and --api-secret."
        )

    logger.info(
        "Bot started | symbol=%s side=%s type=%s qty=%s",
        args.symbol, args.side, args.order_type, args.quantity,
    )

    client = BinanceFuturesClient(api_key=args.api_key, api_secret=args.api_secret)

    exit_code = place_order(
        client=client,
        symbol=args.symbol,
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
    )

    logger.info("Bot finished with exit code %d", exit_code)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
