import logging

from bots.client import BinanceFuturesClient


def test_mock_mode_returns_successful_payload() -> None:
    client = BinanceFuturesClient(
        api_key="mock-key",
        api_secret="mock-secret",
        logger=logging.getLogger("test"),
        mock_mode=True,
    )

    response = client.place_order(
        symbol="BTCUSDT",
        side="BUY",
        type="MARKET",
        quantity="0.002",
    )

    assert response["status"] == "MOCK"
    assert response["orderId"] == "mock-order-id"
    assert response["symbol"] == "BTCUSDT"
