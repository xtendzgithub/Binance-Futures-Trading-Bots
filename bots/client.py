import hashlib
import hmac
import logging
import time
from typing import Any
from urllib.parse import urlencode

import requests

from .exceptions import BinanceAPIError, NetworkError


class BinanceFuturesClient:
    """Small signed REST client for Binance USDT-M Futures Testnet."""

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = "https://testnet.binancefuture.com",
        timeout: float = 10.0,
        logger: logging.Logger | None = None,
        mock_mode: bool = False,
    ) -> None:
        self.api_secret = api_secret.encode("utf-8")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.logger = logger or logging.getLogger("trading_bot")
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": api_key})
        self.mock_mode = mock_mode

    def _sign(self, params: dict[str, Any]) -> str:
        query = urlencode(params)
        return hmac.new(
            self.api_secret, query.encode("utf-8"), hashlib.sha256
        ).hexdigest()

    def _signed_request(
        self, method: str, path: str, params: dict[str, Any]
    ) -> dict[str, Any]:
        signed_params = {
            **params,
            "timestamp": int(time.time() * 1000),
            "recvWindow": 5000,
        }
        signed_params["signature"] = self._sign(signed_params)
        safe_params = {k: v for k, v in signed_params.items() if k != "signature"}
        url = f"{self.base_url}{path}"
        self.logger.info("API request | %s %s | params=%s", method, path, safe_params)

        try:
            response = self.session.request(
                method, url, params=signed_params, timeout=self.timeout
            )
        except (requests.Timeout, requests.ConnectionError) as exc:
            self.logger.exception("Network failure | %s %s", method, path)
            raise NetworkError(f"Could not reach Binance Testnet: {exc}") from exc
        except requests.RequestException as exc:
            self.logger.exception("HTTP client failure | %s %s", method, path)
            raise NetworkError(f"HTTP request failed: {exc}") from exc

        self.logger.info(
            "API response | HTTP %s | body=%s", response.status_code, response.text
        )
        try:
            payload = response.json()
        except ValueError as exc:
            self.logger.error("Binance returned a non-JSON response")
            raise NetworkError(
                f"Unexpected non-JSON response (HTTP {response.status_code})."
            ) from exc

        if not response.ok:
            raise BinanceAPIError(
                response.status_code,
                payload.get("code"),
                payload.get("msg", "Unknown API error"),
            )
            
        return payload
    def place_order(
        self,
        api_params: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        params = dict(api_params or {})
        params.update(kwargs)

        if self.mock_mode:
            self.logger.info("Mock mode enabled | params=%s", params)
            return {
                "orderId": "mock-order-id",
                "status": "MOCK",
                "symbol": params.get("symbol", ""),
                "side": params.get("side", ""),
                "type": params.get("type", ""),
                "executedQty": params.get("quantity", "0"),
                "avgPrice": "0.00000",
                "mock": True,
            }

        return self._signed_request(
            "POST",
            "/fapi/v1/order",
            params,
        )

