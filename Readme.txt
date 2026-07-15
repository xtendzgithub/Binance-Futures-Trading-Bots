# Follow this steps:- 

## Introduction 


Binance Futures Testnet Trading Bot
A small Python CLI that places MARKET and LIMIT orders on Binance USDT-M Futures Testnet using signed REST requests. It supports BUY and SELL, validates input, keeps API code separate from CLI code, and logs requests, responses, and failures.

Safety: This project intentionally accepts only https://testnet.binancefuture.com. Never commit .env or API secrets.

Requirements
Python 3.10+
Binance Futures Testnet account and testnet API key/secret
Testnet balance for the selected symbol
Setup
Bash

git clone <your-repository-url>
cd binance-futures-bot
python -m venv .venv
Activate the virtual environment:



Bash

pip install -r requirements.txt
cp .env.example .env     # Windows: copy .env.example .env
Edit .env and insert testnet credentials:

env

BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_api_secret
BINANCE_BASE_URL=https://testnet.binancefuture.com
Run
The CLI prints a summary and asks for confirmation. Add --yes to skip the prompt.

MARKET BUY
Bash

python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.002 \
  --log-file logs/market_order.log
LIMIT SELL
Choose a sensible testnet price. A price away from the market may remain NEW, which is still a successfully accepted LIMIT order.

Bash

python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.002 \
  --price 150000 --log-file logs/limit_order.log
Other valid combinations include MARKET SELL and LIMIT BUY.

Example output
text

Order request summary:
{
  "symbol": "BTCUSDT",
  "side": "BUY",
  "type": "MARKET",
  "quantity": "0.002"
}
Submit this TESTNET order? [y/N]: y

Order response:
{
  "orderId": 123456789,
  "status": "FILLED",
  "executedQty": "0.002",
  "avgPrice": "..."
}

SUCCESS: Order accepted by Binance Futures Testnet.
Logs required for submission
Run one MARKET command and one LIMIT command with separate --log-file values as shown above. Review the generated files, then include them in the submitted zip or force-add only those two files to Git if appropriate:

Bash

git add -f logs/market_order.log logs/limit_order.log
Do not invent logs. They should contain genuine testnet API request/response records. The logger excludes the API key, secret, and request signature.

Validation and error handling
Symbol is normalized to uppercase and checked for a basic Binance-style format.
Side must be BUY or SELL.
Type must be MARKET or LIMIT.
Quantity and price must be finite positive decimals.
Price is required for LIMIT and rejected for MARKET.
Binance still validates symbol existence, tick size, step size, minimum quantity/notional, margin, and account settings.
API JSON errors, HTTP errors, timeouts, connection failures, missing configuration, and user cancellation are handled cleanly.
Structure
text

bot/
  client.py           # HMAC signing and REST transport
  orders.py           # Order placement use case
  validators.py       # CLI/domain validation
  exceptions.py       # Typed application exceptions
  logging_config.py   # File logger
cli.py                 # argparse entry point
Assumptions
The account uses Binance's default one-way position mode. Hedge mode may require a positionSide parameter.
GTC is used for LIMIT orders.
newOrderRespType=RESULT is requested. A MARKET order commonly returns final execution details; a resting LIMIT order may return NEW, zero executed quantity, and zero/unavailable average price.
The local clock is synchronized. Binance can reject signed calls if system time differs significantly.
This is an assessment/demo project, not production trading software.
Common errors
-1021: synchronize the computer clock.
-2015: verify that the credentials are from Futures Testnet, not production.
-1111: adjust quantity/price precision to the symbol's step/tick size.
-4164 or minimum-notional errors: increase quantity to meet the testnet symbol rules.
API endpoint used
POST /fapi/v1/order on https://testnet.binancefuture.com, authenticated with X-MBX-APIKEY, timestamp, and HMAC-SHA256 signature.