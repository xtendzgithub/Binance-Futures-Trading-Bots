import logging

from bots.client import BinanceFuturesClient


def test_client_place_order_accepts_keyword_arguments() -> None:
    client = BinanceFuturesClient(
        api_key="test-key",
        api_secret="test-secret",
        logger=logging.getLogger("test"),
    )

    captured: dict[str, object] = {}

    def fake_signed_request(method: str, path: str, params: dict[str, object]) -> dict[str, object]:
        captured["method"] = method
        captured["path"] = path
        captured["params"] = params
        return {"status": "NEW"}

    client._signed_request = fake_signed_request  # type: ignore[assignment]

    response = client.place_order(
        symbol="BTCUSDT",
        side="BUY",
        type="MARKET",
        quantity="0.002",
    )

    assert response["status"] == "NEW"
    assert captured["method"] == "POST"
    assert captured["path"] == "/fapi/v1/order"
    assert captured["params"]["symbol"] == "BTCUSDT"
    assert captured["params"]["quantity"] == "0.002"
