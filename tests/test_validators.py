import pytest

from bots.exceptions import ValidationError
from bots.validators import validate_order


def test_validate_order_rejects_empty_symbol() -> None:
    with pytest.raises(ValidationError, match="Symbol"):
        validate_order(
            symbol="",
            side="BUY",
            order_type="MARKET",
            quantity="0.002",
            price=None,
        )


def test_validate_order_rejects_limit_without_price() -> None:
    with pytest.raises(ValidationError, match="Price"):
        validate_order(
            symbol="BTCUSDT",
            side="BUY",
            order_type="LIMIT",
            quantity="0.002",
            price=None,
        )
