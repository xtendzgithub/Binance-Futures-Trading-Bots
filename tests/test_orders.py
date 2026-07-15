import pytest

from bots.exceptions import OrderSubmissionError
from bots.orders import OrderService


class FailingClient:
    def place_order(self, **kwargs):
        raise RuntimeError("boom")


def test_order_service_wraps_submission_failures() -> None:
    service = OrderService(FailingClient())

    with pytest.raises(OrderSubmissionError, match="Unable to submit order"):
        service.place(
            symbol="BTCUSDT",
            side="BUY",
            order_type="MARKET",
            quantity="0.002",
        )
