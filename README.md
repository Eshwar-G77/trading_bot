# Binance Futures Testnet Trading Bot

A structured, robust Python CLI application to place orders on the **Binance Futures Testnet (USDT-M)** using direct REST API calls with HMAC-SHA256 authentication.

---

## ✨ Features

| Feature | Description |
|---|---|
| **Market Orders** | Place instant market orders at current price |
| **Limit Orders** | Place limit orders at a specified price |
| **Stop-Limit Orders** | Place conditional orders with trigger + limit price |
| **Input Validation** | Comprehensive validation before every API call |
| **HMAC-SHA256 Signing** | Secure request signing without third-party SDKs |
| **Interactive Mode** | Guided step-by-step order placement with menus |
| **CLI Flags Mode** | Script-friendly command-line flag interface |
| **Rich Output** | Beautiful tables, panels, and coloured output |
| **Structured Logging** | Dual logging to file (`trading_bot.log`) + console |
| **Time Sync** | Automatic server-time synchronisation |
| **Account Status** | Check connectivity and USDT balance |

---

## 📁 Project Structure

```
trading_bot_binance/
├── cli.py                  # Main entry point (Click CLI)
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── .env                    # Your API credentials (git-ignored)
├── trading_bot.log         # Auto-generated log file
├── README.md
└── bot/
    ├── __init__.py         # Package marker
    ├── client.py           # Binance REST API client (HMAC-SHA256)
    ├── orders.py           # Order orchestrator (validate → call → display)
    ├── validators.py       # Input validation functions
    └── logging_config.py   # Dual logging configuration (file + Rich console)
```

---

## 🚀 Setup & Installation

### 1. Prerequisites
- Python 3.10+
- pip

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure API Credentials

1. Go to [Binance Futures Testnet](https://testnet.binancefuture.com) and create an account.
2. Generate API Key and Secret from the testnet dashboard.
3. Copy the example environment file and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env`:
```env
BINANCE_API_KEY=your_actual_testnet_api_key
BINANCE_API_SECRET=your_actual_testnet_secret
BINANCE_API_BASE_URL=https://testnet.binancefuture.com
```

---

## 📖 Usage

### Interactive Mode (Recommended)

Launch the guided, menu-driven interface:

```bash
python cli.py interactive
```

You will be guided through:
1. Select **Order Type** (MARKET / LIMIT / STOP-LIMIT)
2. Select **Side** (BUY / SELL)
3. Enter **Symbol** (default: BTCUSDT, shows current price)
4. Enter **Quantity**
5. Enter **Price** / **Stop Price** (if applicable)
6. Review **Order Summary** and confirm

### Command-Line Flags

Place orders directly using flags (useful for scripts/automation):

```bash
# Market order
python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit order
python cli.py place-order --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 4000

# Stop-Limit order
python cli.py place-order --symbol BTCUSDT --side SELL --type STOP-LIMIT --quantity 0.001 --price 99000 --stop-price 99500
```

### Check Status

Verify API connectivity and view your testnet account balance:

```bash
python cli.py status
```

### Help

```bash
python cli.py --help
python cli.py place-order --help
```

---

## 🛡️ Input Validation

All inputs are validated **before** any API call is made:

| Input | Validation Rules |
|---|---|
| Symbol | Non-empty, alphanumeric, must end with USDT/BUSD, min length |
| Side | Must be `BUY` or `SELL` |
| Order Type | Must be `MARKET`, `LIMIT`, or `STOP-LIMIT` |
| Quantity | Must be a positive number |
| Price | Required for LIMIT/STOP orders, must be positive |
| Stop Price | Required for STOP orders, must be positive |
| Time in Force | Must be `GTC`, `IOC`, or `FOK` (defaults to GTC) |

---

## 📝 Logging

All API interactions are logged to **two destinations**:

1. **`trading_bot.log`** – Full DEBUG-level logs including request payloads, response bodies, timestamps, and errors.
2. **Console** – Clean, coloured INFO-level output using Rich.

---

## ⚙️ Configuration

| Environment Variable | Default | Description |
|---|---|---|
| `BINANCE_API_KEY` | *(required)* | Testnet API Key |
| `BINANCE_API_SECRET` | *(required)* | Testnet API Secret |
| `BINANCE_API_BASE_URL` | `https://testnet.binancefuture.com` | API base URL |

---

## 🔧 Technical Details

- **No third-party Binance SDK** – Uses raw `requests` library with custom HMAC-SHA256 signing.
- **Time synchronisation** – Automatically adjusts for clock drift between local machine and Binance servers.
- **Error handling** – Catches and formats Binance API errors, network errors, and validation errors separately.
- **Session reuse** – Uses `requests.Session` for connection pooling and persistent headers.
