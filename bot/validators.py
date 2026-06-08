"""
Input validators for the Binance Futures Trading Bot.

Each validator raises a ValueError with a human-readable message
on invalid input, so the calling code can catch and display it cleanly.
"""


# Supported trading pair suffixes (USDT-M Futures)
VALID_QUOTE_ASSETS = ("USDT", "BUSD")

VALID_SIDES = ("BUY", "SELL")
VALID_ORDER_TYPES = ("MARKET", "LIMIT", "STOP")


def validate_symbol(symbol: str) -> str:
    """
    Validate a trading pair symbol.

    Rules:
      - Must not be empty.
      - Must be uppercase alphanumeric.
      - Must end with a recognised quote asset (USDT or BUSD).

    Args:
        symbol: The raw symbol string (e.g. 'BTCUSDT').

    Returns:
        The validated, uppercased symbol.

    Raises:
        ValueError: If the symbol is invalid.
    """
    if not symbol or not symbol.strip():
        raise ValueError("Symbol cannot be empty.")

    symbol = symbol.strip().upper()

    if not symbol.isalnum():
        raise ValueError(
            f"Symbol '{symbol}' contains invalid characters. "
            "Only alphanumeric characters are allowed."
        )

    if not any(symbol.endswith(qa) for qa in VALID_QUOTE_ASSETS):
        raise ValueError(
            f"Symbol '{symbol}' must end with one of: "
            f"{', '.join(VALID_QUOTE_ASSETS)}."
        )

    # Basic length check – a symbol like 'USDT' alone is not valid
    if len(symbol) <= 4:
        raise ValueError(
            f"Symbol '{symbol}' is too short to be a valid trading pair."
        )

    return symbol


def validate_side(side: str) -> str:
    """
    Validate the order side.

    Args:
        side: 'BUY' or 'SELL' (case-insensitive).

    Returns:
        The validated, uppercased side.

    Raises:
        ValueError: If the side is not BUY or SELL.
    """
    if not side or not side.strip():
        raise ValueError("Side cannot be empty.")

    side = side.strip().upper()

    if side not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {', '.join(VALID_SIDES)}."
        )

    return side


def validate_order_type(order_type: str) -> str:
    """
    Validate and normalise the order type.

    Accepts user-friendly aliases:
      - 'STOP-LIMIT' or 'STOP_LIMIT' → 'STOP'

    Args:
        order_type: The order type string.

    Returns:
        The Binance API order type ('MARKET', 'LIMIT', or 'STOP').

    Raises:
        ValueError: If the order type is unrecognised.
    """
    if not order_type or not order_type.strip():
        raise ValueError("Order type cannot be empty.")

    order_type = order_type.strip().upper().replace("-", "_")

    # Map user-friendly name to Binance API enum
    if order_type in ("STOP_LIMIT", "STOPLIMIT"):
        order_type = "STOP"

    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. Must be one of: "
            f"{', '.join(VALID_ORDER_TYPES)} (or STOP-LIMIT)."
        )

    return order_type


def validate_quantity(quantity: float) -> float:
    """
    Validate order quantity.

    Args:
        quantity: The amount to trade.

    Returns:
        The validated quantity as a float.

    Raises:
        ValueError: If quantity is not a positive number.
    """
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(
            f"Quantity '{quantity}' is not a valid number."
        )

    if quantity <= 0:
        raise ValueError(
            f"Quantity must be a positive number, got {quantity}."
        )

    return quantity


def validate_price(price, order_type: str) -> float | None:
    """
    Validate the limit price.

    Required for LIMIT and STOP orders, optional/ignored for MARKET.

    Args:
        price: The limit price value (may be None for MARKET orders).
        order_type: The validated order type.

    Returns:
        The validated price as a float, or None if not required.

    Raises:
        ValueError: If the price is required but missing or invalid.
    """
    if order_type == "MARKET":
        return None  # Price is not used for MARKET orders

    if price is None:
        raise ValueError(
            f"Price is required for {order_type} orders."
        )

    try:
        price = float(price)
    except (TypeError, ValueError):
        raise ValueError(f"Price '{price}' is not a valid number.")

    if price <= 0:
        raise ValueError(f"Price must be a positive number, got {price}.")

    return price


def validate_stop_price(stop_price, order_type: str) -> float | None:
    """
    Validate the stop/trigger price.

    Required only for STOP (Stop-Limit) orders.

    Args:
        stop_price: The trigger price value (may be None).
        order_type: The validated order type.

    Returns:
        The validated stop price as a float, or None if not required.

    Raises:
        ValueError: If the stop price is required but missing or invalid.
    """
    if order_type != "STOP":
        return None

    if stop_price is None:
        raise ValueError(
            "Stop price is required for STOP (Stop-Limit) orders."
        )

    try:
        stop_price = float(stop_price)
    except (TypeError, ValueError):
        raise ValueError(
            f"Stop price '{stop_price}' is not a valid number."
        )

    if stop_price <= 0:
        raise ValueError(
            f"Stop price must be a positive number, got {stop_price}."
        )

    return stop_price


def validate_time_in_force(tif: str | None, order_type: str) -> str | None:
    """
    Validate the time-in-force parameter.

    Required for LIMIT and STOP orders. Defaults to 'GTC'.

    Args:
        tif: Time in force value (e.g. 'GTC', 'IOC', 'FOK').
        order_type: The validated order type.

    Returns:
        The validated time-in-force string, or None for MARKET orders.
    """
    if order_type == "MARKET":
        return None

    valid_tif = ("GTC", "IOC", "FOK")

    if tif is None:
        return "GTC"  # default

    tif = tif.strip().upper()
    if tif not in valid_tif:
        raise ValueError(
            f"Invalid timeInForce '{tif}'. Must be one of: {', '.join(valid_tif)}."
        )

    return tif
