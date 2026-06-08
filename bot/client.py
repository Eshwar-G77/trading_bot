"""
Binance Futures Testnet REST API Client.

A lightweight, custom HTTP client that handles:
  - HMAC-SHA256 request signing
  - Timestamp synchronisation
  - GET / POST requests to the USDT-M Futures endpoints
"""

import hashlib
import hmac
import time
from urllib.parse import urlencode

import requests

from bot.logging_config import setup_logging

logger = setup_logging()


class BinanceClientError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, status_code: int, code: int, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(
            f"Binance API Error [{status_code}] (code {code}): {message}"
        )


class BinanceClient:
    """
    Custom REST client for the Binance USDT-M Futures API.

    Attributes:
        api_key:    Your Binance API Key.
        api_secret: Your Binance API Secret.
        base_url:   The REST API base URL (testnet or production).
    """

    DEFAULT_BASE_URL = "https://testnet.binancefuture.com"

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str | None = None,
    ):
        if not api_key or not api_secret:
            raise ValueError(
                "API key and secret are required. "
                "Please set BINANCE_API_KEY and BINANCE_API_SECRET in your .env file."
            )

        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = (base_url or self.DEFAULT_BASE_URL).rstrip("/")

        self._session = requests.Session()
        self._session.headers.update({
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/x-www-form-urlencoded",
        })

        # Time offset between local clock and Binance server (ms)
        self._time_offset: int = 0

        logger.debug("BinanceClient initialised – base_url=%s", self.base_url)

    # ------------------------------------------------------------------
    # Signing helpers
    # ------------------------------------------------------------------

    def _generate_signature(self, query_string: str) -> str:
        """
        Create an HMAC-SHA256 signature of the query string.

        Args:
            query_string: The URL-encoded parameter string to sign.

        Returns:
            The hex-encoded signature string.
        """
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _get_timestamp(self) -> int:
        """Return the current timestamp in milliseconds, adjusted by server offset."""
        return int(time.time() * 1000) + self._time_offset

    # ------------------------------------------------------------------
    # Core HTTP methods
    # ------------------------------------------------------------------

    def _request(
        self,
        method: str,
        path: str,
        params: dict | None = None,
        signed: bool = False,
    ) -> dict:
        """
        Send an HTTP request to the Binance API.

        Args:
            method:  HTTP method ('GET' or 'POST').
            path:    API endpoint path (e.g. '/fapi/v1/order').
            params:  Query/body parameters.
            signed:  Whether to sign the request with HMAC-SHA256.

        Returns:
            The parsed JSON response as a dict.

        Raises:
            BinanceClientError: If the API returns an error payload.
            requests.RequestException: On network-level failures.
        """
        url = f"{self.base_url}{path}"
        params = params or {}

        if signed:
            params["timestamp"] = self._get_timestamp()
            params["recvWindow"] = 5000
            query_string = urlencode(params)
            params["signature"] = self._generate_signature(query_string)

        logger.debug(
            "API Request  → %s %s | params=%s",
            method.upper(),
            path,
            {k: v for k, v in params.items() if k != "signature"},
        )

        try:
            if method.upper() == "GET":
                response = self._session.get(url, params=params, timeout=10)
            else:
                response = self._session.post(url, data=params, timeout=10)

            data = response.json() if response.text else {}

            logger.debug(
                "API Response ← %s %s | status=%d | body=%s",
                method.upper(),
                path,
                response.status_code,
                data,
            )

            # Binance error responses contain 'code' and 'msg'
            if response.status_code >= 400 or (
                isinstance(data, dict) and "code" in data and data["code"] < 0
            ):
                raise BinanceClientError(
                    status_code=response.status_code,
                    code=data.get("code", -1),
                    message=data.get("msg", "Unknown error"),
                )

            return data

        except requests.RequestException as exc:
            logger.error("Network error during %s %s: %s", method, path, exc)
            raise

    # ------------------------------------------------------------------
    # Public endpoints (no signature required)
    # ------------------------------------------------------------------

    def ping(self) -> bool:
        """
        Test connectivity to the Binance Futures API.

        Returns:
            True if the API responds successfully.
        """
        self._request("GET", "/fapi/v1/ping")
        logger.info("Ping successful – API is reachable.")
        return True

    def get_server_time(self) -> int:
        """
        Fetch the Binance server time in milliseconds.

        Returns:
            Server timestamp in ms.
        """
        data = self._request("GET", "/fapi/v1/time")
        return data["serverTime"]

    def sync_time(self) -> None:
        """
        Synchronise local clock with Binance server time.

        Calculates and stores the offset so that signed requests
        use the correct timestamp even if the local clock drifts.
        """
        server_time = self.get_server_time()
        local_time = int(time.time() * 1000)
        self._time_offset = server_time - local_time
        logger.info(
            "Time synced – offset=%dms (server=%d, local=%d)",
            self._time_offset,
            server_time,
            local_time,
        )

    def get_ticker_price(self, symbol: str) -> dict:
        """
        Get the latest price for a symbol.

        Args:
            symbol: Trading pair (e.g. 'BTCUSDT').

        Returns:
            Dict with 'symbol' and 'price' keys.
        """
        return self._request(
            "GET", "/fapi/v2/ticker/price", params={"symbol": symbol}
        )

    def get_exchange_info(self, symbol: str | None = None) -> dict:
        """
        Retrieve exchange trading rules and symbol information.

        Args:
            symbol: Optional symbol to filter by.

        Returns:
            The full exchangeInfo response dict.
        """
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/exchangeInfo", params=params)

    # ------------------------------------------------------------------
    # Signed endpoints
    # ------------------------------------------------------------------

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float | None = None,
        stop_price: float | None = None,
        time_in_force: str | None = None,
    ) -> dict:
        """
        Place a new order on Binance Futures.

        Args:
            symbol:        Trading pair (e.g. 'BTCUSDT').
            side:          'BUY' or 'SELL'.
            order_type:    'MARKET', 'LIMIT', or 'STOP'.
            quantity:      Amount to trade.
            price:         Limit price (required for LIMIT and STOP).
            stop_price:    Trigger price (required for STOP).
            time_in_force: Time-in-force policy (default 'GTC' for LIMIT/STOP).

        Returns:
            The order response dict from Binance.

        Raises:
            BinanceClientError: On API errors.
        """
        params: dict = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if price is not None:
            params["price"] = price

        if stop_price is not None:
            params["stopPrice"] = stop_price

        if time_in_force is not None:
            params["timeInForce"] = time_in_force

        logger.info(
            "Placing %s %s order: %s %s @ %s",
            order_type,
            side,
            quantity,
            symbol,
            price if price else "MARKET",
        )

        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def get_account_info(self) -> dict:
        """
        Retrieve current account information (balances, positions).

        Returns:
            The account info response dict.
        """
        return self._request("GET", "/fapi/v2/account", signed=True)
