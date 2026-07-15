import re
from decimal import Decimal, InvalidOperation

from .exceptions import ValidationError

SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,20}$")
VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT"}


def validate_symbol(value: str) -> str:
    if value is None:
        raise ValidationError("Symbol is required.")

    symbol = value.strip().upper()
    if not symbol:
        raise ValidationError("Symbol is required.")

    if not SYMBOL_PATTERN.fullmatch(symbol):
        raise ValidationError(
            "Symbol must contain 5-20 uppercase letters/digits, e.g. BTCUSDT."
        )
    return symbol


def validate_choice(value: str, allowed: set[str], field: str) -> str:
    if value is None:
        raise ValidationError(f"{field} is required.")

    normalized = value.strip().upper()
    if not normalized:
        raise ValidationError(f"{field} is required.")

    if normalized not in allowed:
        raise ValidationError(
            f"{field} must be one of: {', '.join(sorted(allowed))}."
        )
    return normalized


def positive_decimal(value: str | Decimal, field: str) -> Decimal:
    if value is None:
        raise ValidationError(f"{field} is required.")

    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValidationError(f"{field} must be a valid number.") from exc
    if not number.is_finite() or number <= 0:
        raise ValidationError(f"{field} must be greater than zero.")
    return number


def decimal_string(number: Decimal) -> str:
    """Avoid scientific notation in API parameters."""
    return format(number, "f")


def validate_order(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None,
) -> dict[str, str]:
    clean_symbol = validate_symbol(symbol)
    clean_side = validate_choice(side, VALID_SIDES, "Side")
    clean_type = validate_choice(order_type, VALID_ORDER_TYPES, "Order type")
    clean_quantity = positive_decimal(quantity, "Quantity")

    if clean_type == "LIMIT" and price is None:
        raise ValidationError("Price is required for a LIMIT order.")
    if clean_type == "MARKET" and price is not None:
        raise ValidationError("Do not provide price for a MARKET order.")

    result = {
        "symbol": clean_symbol,
        "side": clean_side,
        "type": clean_type,
        "quantity": decimal_string(clean_quantity),
    }
    if price is not None:
        result["price"] = decimal_string(positive_decimal(price, "Price"))
    return result


