

from .exceptions import OrderSubmissionError
from .validators import validate_order


class OrderService:
    def __init__(self, client):
        self.client = client

    def place(
        self,
        symbol,
        side,
        order_type,
        quantity,
        price=None,
    ):
        order = validate_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
        )

        api_params = {
            **order,
            "newOrderRespType": "RESULT",
        }

        if order["type"] == "LIMIT":
            api_params["timeInForce"] = "GTC"

        try:
            response = self.client.place_order(**api_params)
        except Exception as exc:
            raise OrderSubmissionError(
                f"Unable to submit order: {exc}"
            ) from exc

        return order, response