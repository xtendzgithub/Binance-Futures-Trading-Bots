class TradingBotError(Exception):
    """Base exception shown as a clean CLI error."""


class ConfigurationError(TradingBotError):
    """Missing or invalid local configuration."""


class ValidationError(TradingBotError):
    """Invalid user input."""


class NetworkError(TradingBotError):
    """Network or timeout failure."""


class BinanceAPIError(TradingBotError):
    """Error response returned by Binance."""

    def __init__(self, status_code: int, code: int | None, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(
            f"Binance API error (HTTP {status_code}, code {code}): {message}"
        )


class OrderSubmissionError(TradingBotError):
    """Raised when an order could not be submitted successfully."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)

