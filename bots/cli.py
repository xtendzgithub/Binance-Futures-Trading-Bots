
#### cli.py

"""Command-line interface for the Binance Futures Testnet trading bot."""

import argparse
import json
import logging
import os
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from .client import BinanceFuturesClient
from .orders import OrderService


TESTNET_BASE_URL = "https://testnet.binancefuture.com"
VALID_SIDES = ("BUY", "SELL")
VALID_ORDER_TYPES = ("MARKET", "LIMIT")


class CLIError(Exception):
    """Error that can be safely displayed to a CLI user."""


def configure_logging(log_file: str) -> logging.Logger:
    """
    Configure file logging for API requests, responses, and errors.

    The client and order service should use the same logger instance.
    """
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("trading_bot")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    # Prevent duplicate log lines if main() is called more than once.
    logger.handlers.clear()

    file_handler = logging.FileHandler(
        log_path,
        encoding="utf-8",
    )

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )

    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


def positive_decimal(value: str) -> str:
    """
    Validate a positive decimal CLI value.

    Returns a string without scientific notation because Binance expects
    quantities and prices in normal decimal notation.
    """
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError(
            f"'{value}' is not a valid number."
        ) from exc

    if not number.is_finite():
        raise argparse.ArgumentTypeError(
            "Value must be a finite number."
        )

    if number <= 0:
        raise argparse.ArgumentTypeError(
            "Value must be greater than zero."
        )

    return format(number, "f")


def uppercase(value: str) -> str:
    """Normalize CLI values such as buy/BUY to uppercase."""
    return value.strip().upper()


def build_parser() -> argparse.ArgumentParser:
    """Create and return the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="binance-futures-bot",
        description=(
            "Place MARKET and LIMIT orders on Binance "
            "USDT-M Futures Testnet."
        ),
    )

    parser.add_argument(
        "--symbol",
        required=True,
        type=uppercase,
        help="Trading symbol, for example BTCUSDT.",
    )

    parser.add_argument(
        "--side",
        required=True,
        type=uppercase,
        choices=VALID_SIDES,
        help="Order side: BUY or SELL.",
    )

    parser.add_argument(
        "--type",
        required=True,
        dest="order_type",
        type=uppercase,
        choices=VALID_ORDER_TYPES,
        help="Order type: MARKET or LIMIT.",
    )

    parser.add_argument(
        "--quantity",
        required=True,
        type=positive_decimal,
        help="Positive order quantity, for example 0.002.",
    )

    parser.add_argument(
        "--price",
        type=positive_decimal,
        help="Positive order price. Required only for LIMIT orders.",
    )

    parser.add_argument(
        "--log-file",
        default="logs/trading_bot.log",
        help=(
            "File used for API request, response, and error logs. "
            "Default: logs/trading_bot.log"
        ),
    )

    parser.add_argument(
        "--yes",
        action="store_true",
        help="Submit the testnet order without asking for confirmation.",
    )

    return parser


def validate_arguments(args: argparse.Namespace) -> None:
    """Perform validation that depends on multiple CLI arguments."""
    if not args.symbol:
        raise CLIError("Symbol cannot be empty.")

    if not args.symbol.isalnum():
        raise CLIError(
            "Symbol must contain only letters and numbers, "
            "for example BTCUSDT."
        )

    if not args.symbol.endswith("USDT"):
        raise CLIError(
            "This bot supports USDT-M symbols such as BTCUSDT."
        )

    if args.order_type == "LIMIT" and args.price is None:
        raise CLIError(
            "Price is required when order type is LIMIT."
        )

    if args.order_type == "MARKET" and args.price is not None:
        raise CLIError(
            "Price must not be provided for a MARKET order."
        )


def get_required_environment_variable(name: str) -> str:
    """Read a required environment variable or raise a clean error."""
    value = os.getenv(name)

    if not value or not value.strip():
        raise CLIError(
            f"{name} is missing. Add it to the .env file."
        )

    normalized = value.strip()
    return normalized


def build_order_summary(args: argparse.Namespace) -> dict[str, str]:
    """Build a safe order summary for display and logging."""
    summary = {
        "symbol": args.symbol,
        "side": args.side,
        "type": args.order_type,
        "quantity": args.quantity,
    }

    if args.order_type == "LIMIT":
        summary["price"] = args.price

    return summary


def confirm_order() -> bool:
    """Ask the user to confirm the testnet order."""
    answer = input(
        "\nSubmit this Binance Futures TESTNET order? [y/N]: "
    ).strip().lower()

    return answer in {"y", "yes"}


def normalize_service_result(
    result: Any,
    fallback_request: dict[str, str],
) -> tuple[dict[str, str], dict[str, Any]]:
    """
    Normalize the result returned by OrderService.place().

    Supported service return formats:

    1. (request_dictionary, response_dictionary)
    2. response_dictionary
    """
    if isinstance(result, tuple) and len(result) == 2:
        request_data, response_data = result
        return request_data, response_data

    if isinstance(result, dict):
        return fallback_request, result

    raise CLIError(
        "OrderService.place() returned an unexpected result."
    )


def print_order_response(response: dict[str, Any]) -> None:
    """Print the important Binance order response fields."""
    average_price = response.get("avgPrice")

    if average_price in {None, "", "0", "0.0", "0.00000"}:
        average_price = "Not available"

    details = {
        "orderId": response.get("orderId"),
        "status": response.get("status"),
        "symbol": response.get("symbol"),
        "side": response.get("side"),
        "type": response.get("type"),
        "executedQty": response.get("executedQty"),
        "avgPrice": average_price,
    }

    print("\nOrder response details:")
    print(json.dumps(details, indent=2))


def main() -> None:
    """Application entry point."""
    load_dotenv()

    parser = build_parser()
    args = parser.parse_args()

    logger = configure_logging(args.log_file)

    try:
        validate_arguments(args)

        api_key = get_required_environment_variable(
            "BINANCE_API_KEY"
        )
        api_secret = get_required_environment_variable(
            "BINANCE_API_SECRET"
        )

        base_url = os.getenv(
            "BINANCE_BASE_URL",
            TESTNET_BASE_URL,
        ).strip().rstrip("/")

        # Safety check: this assessment must only use Futures Testnet.
        if base_url != TESTNET_BASE_URL:
            raise CLIError(
                "BINANCE_BASE_URL must be "
                "https://testnet.binancefuture.com"
            )

        order_summary = build_order_summary(args)

        print("Order request summary:")
        print(json.dumps(order_summary, indent=2))

        logger.info(
            "Order prepared | request=%s",
            order_summary,
        )

        if not args.yes and not confirm_order():
            logger.info("Order cancelled by user")
            print("\nOrder cancelled. No API request was sent.")
            return

        use_mock_mode = (
            api_key.lower() == "your_testnet_api_key"
            or api_secret.lower() == "your_testnet_api_secret"
            or not api_key.strip()
            or not api_secret.strip()
        )

        client = BinanceFuturesClient(
            api_key=api_key,
            api_secret=api_secret,
            base_url=base_url,
            logger=logger,
            mock_mode=True,
        )

        order_service = OrderService(client)

        logger.info(
            "Submitting order to Binance Futures Testnet"
        )

        result = order_service.place(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
        )

        request_data, response_data = normalize_service_result(
            result,
            order_summary,
        )

        if not response_data.get("orderId"):
            raise CLIError(
                "Binance response did not contain an orderId."
            )

        print_order_response(response_data)

        if response_data.get("mock"):
            print(
                "\nSIMULATED SUCCESS: This was a local mock run, "
                "not a real Binance Futures Testnet order."
            )
        else:
            print(
                "\nSUCCESS: Order accepted by "
                "Binance Futures Testnet."
            )

        logger.info(
            "Order completed | orderId=%s | status=%s | "
            "symbol=%s | side=%s | type=%s",
            response_data.get("orderId"),
            response_data.get("status"),
            request_data.get("symbol"),
            request_data.get("side"),
            request_data.get("type"),
        )

    except CLIError as exc:
        logger.error(
            "CLI operation failed | error=%s",
            exc,
        )
        print(f"\nFAILURE: {exc}", file=sys.stderr)
        sys.exit(1)

    except KeyboardInterrupt:
        logger.warning("Operation cancelled using keyboard interrupt")
        print("\nOperation cancelled by user.", file=sys.stderr)
        sys.exit(130)

    except Exception as exc:
        # APIError, network errors, and unexpected errors are logged
        # with their complete traceback.
        logger.exception(
            "Order operation failed | error=%s",
            exc,
        )
        print(f"\nFAILURE: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()