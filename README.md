# 📈 Binance Futures Testnet Trading Bot

A clean, production-structured Python CLI for placing orders on the Binance Futures Testnet (USDT-M).

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Public package exports
│   ├── client.py            # Binance Futures REST client (signing, retries, logging)
│   ├── orders.py            # Order placement logic + formatted output
│   ├── validators.py        # Input validation (symbols, sides, quantities, prices)
│   └── logging_config.py   # Rotating file + console logger setup
├── cli.py                   # argparse CLI entry point
├── logs/
│   └── trading_bot.log      # Auto-created on first run
├── .env.example             # Credentials template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Navigate to **API Key** → generate a new key pair
4. Copy both the **API Key** and **Secret Key**

### 2. Clone / Extract

```bash
# If using git
git clone <your-repo-url>
cd trading_bot

# If using the zip
unzip trading_bot.zip
cd trading_bot
```

### 3. Create a virtual environment (recommended)

```bash
python3 -m venv .venv
source .venv/bin/activate        # Linux/macOS
.venv\Scripts\activate           # Windows
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure credentials

```bash
cp .env.example .env
```

Edit `.env` and fill in your credentials:

```
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

---

## Running the Bot

### MARKET order (BUY)

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### MARKET order (SELL)

```bash
python cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

### LIMIT order (SELL)

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 110000
```

### LIMIT order (BUY)

```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.002 --price 90000
```

### STOP_MARKET order (bonus order type)

```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 65000
```

### Pass credentials inline (skips .env)

```bash
python cli.py \
  --api-key YOUR_KEY \
  --api-secret YOUR_SECRET \
  --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Verbose debug logging

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --log-level DEBUG
```

---

## Example Output

```
────────────────────────────────────────────────────────────
  ORDER REQUEST
────────────────────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001

────────────────────────────────────────────────────────────
  ORDER RESPONSE
────────────────────────────────────────────────────────────
  Order ID          : 4254912345
  Client Order ID   : x-Cjb0eFbm9234af12
  Symbol            : BTCUSDT
  Side              : BUY
  Type              : MARKET
  Status            : FILLED
  Quantity          : 0.001
  Executed Qty      : 0.001
  Avg Price         : 105423.10
  Time In Force     : GTC

  ✓  Order placed successfully!
────────────────────────────────────────────────────────────
```

---

## Logging

Logs are written to `logs/trading_bot.log` (rotating, max 5 MB × 3 backups).

- **INFO level** (default): order summaries, success/failure
- **DEBUG level** (`--log-level DEBUG`): full request params and raw API responses
- Errors (validation failures, API errors, network issues) are always logged at ERROR level

```
2025-06-07T11:02:01 | INFO     | trading_bot | Bot started | symbol=BTCUSDT side=BUY type=MARKET qty=0.001
2025-06-07T11:02:02 | INFO     | trading_bot.client | Order placed successfully | orderId=4254912345 status=FILLED
2025-06-07T11:02:02 | INFO     | trading_bot | Bot finished with exit code 0
```

---

## CLI Arguments Reference

| Argument        | Required | Description                                       |
|-----------------|----------|---------------------------------------------------|
| `--symbol`      | Yes      | Trading pair, e.g. `BTCUSDT`, `ETHUSDT`           |
| `--side`        | Yes      | `BUY` or `SELL`                                   |
| `--type`        | Yes      | `MARKET`, `LIMIT`, or `STOP_MARKET`               |
| `--quantity`    | Yes      | Order quantity in base asset                      |
| `--price`       | Cond.    | Required for `LIMIT` orders                       |
| `--stop-price`  | Cond.    | Required for `STOP_MARKET` orders                 |
| `--api-key`     | No*      | API key (overrides `BINANCE_API_KEY` env var)     |
| `--api-secret`  | No*      | API secret (overrides `BINANCE_API_SECRET` env var)|
| `--log-level`   | No       | `DEBUG` / `INFO` / `WARNING` / `ERROR` (default: INFO) |

*Required if not set via `.env`

---

## Assumptions

1. **Testnet only** – base URL is hardcoded to `https://testnet.binancefuture.com`. For production, pass a different `base_url` to `BinanceFuturesClient`.
2. **Futures (USDT-M)** – uses `/fapi/v1/order` (not spot).
3. **Hedge mode off** – orders do not include `positionSide`; assumes one-way mode (testnet default).
4. **Quantity precision** – the bot passes the quantity as-is. If Binance rejects due to step-size rules, round your quantity to the symbol's `quantityPrecision` (visible in `/fapi/v1/exchangeInfo`).
5. **Time drift** – the client fetches server time before each signed request to avoid `±1000ms` timestamp errors.

---

## Dependencies

| Package         | Purpose                          |
|-----------------|----------------------------------|
| `requests`      | HTTP client                      |
| `urllib3`       | Retry / connection pooling       |
| `python-dotenv` | Load `.env` credentials          |

Python 3.8+ required.
