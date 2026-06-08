"""
Order orchestrator for the Binance Futures Trading Bot.

Coordinates validation, API calls, and response formatting
for placing orders on Binance Futures Testnet.
"""

import sys

# Force UTF-8 stdout on Windows to prevent cp1252 encoding errors
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from bot.client import BinanceClient, BinanceClientError
from bot.logging_config import setup_logging
from bot.validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
    validate_time_in_force,
)

logger = setup_logging()
console = Console(force_terminal=True)


def _build_result_table(order: dict) -> Table:
    """
    Build a Rich Table from an order response dict.

    Args:
        order: The raw order response from the Binance API.

    Returns:
        A formatted Rich Table.
    """
    table = Table(
        title="Order Details",
        show_header=True,
        header_style="bold cyan",
        border_style="bright_blue",
        padding=(0, 2),
    )
    table.add_column("Field", style="bold white", min_width=18)
    table.add_column("Value", style="green")

    # Key fields to display in order
    display_fields = [
        ("Order ID", "orderId"),
        ("Symbol", "symbol"),
        ("Side", "side"),
        ("Type", "type"),
        ("Status", "status"),
        ("Quantity", "origQty"),
        ("Executed Qty", "executedQty"),
        ("Price", "price"),
        ("Avg Price", "avgPrice"),
        ("Stop Price", "stopPrice"),
        ("Time In Force", "timeInForce"),
        ("Working Type", "workingType"),
        ("Update Time", "updateTime"),
    ]

    for label, key in display_fields:
        value = order.get(key)
        if value is not None and str(value) != "0" and str(value) != "0.00000000":
            # Highlight status based on value
            display_value = str(value)
            if key == "status":
                colour_map = {
                    "NEW": "[yellow]",
                    "FILLED": "[bold green]",
                    "PARTIALLY_FILLED": "[cyan]",
                    "CANCELED": "[red]",
                    "EXPIRED": "[dim red]",
                }
                prefix = colour_map.get(display_value, "")
                suffix = "[/]" if prefix else ""
                display_value = f"{prefix}{display_value}{suffix}"
            table.add_row(label, display_value)

    return table


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None = None,
    stop_price: float | None = None,
    time_in_force: str | None = None,
) -> dict | None:
    """
    Validate inputs, place an order, and display the result.

    This is the main entry point used by the CLI to place orders.
    It runs all validators, calls the BinanceClient, and prints
    a formatted output.

    Args:
        client:        An initialised BinanceClient instance.
        symbol:        Trading pair (e.g. 'BTCUSDT').
        side:          'BUY' or 'SELL'.
        order_type:    'MARKET', 'LIMIT', 'STOP', or 'STOP-LIMIT'.
        quantity:      Amount to trade.
        price:         Limit price (required for LIMIT/STOP).
        stop_price:    Trigger price (required for STOP).
        time_in_force: Time-in-force policy (default 'GTC').

    Returns:
        The order response dict on success, or None on failure.
    """
    # ── Step 1: Validate all inputs ──────────────────────────────────
    try:
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        order_type = validate_order_type(order_type)
        quantity = validate_quantity(quantity)
        price = validate_price(price, order_type)
        stop_price = validate_stop_price(stop_price, order_type)
        time_in_force = validate_time_in_force(time_in_force, order_type)
    except ValueError as exc:
        console.print(
            Panel(
                f"[bold red]Validation Error[/]\n\n{exc}",
                border_style="red",
                title="[red]X[/] Invalid Input",
            )
        )
        logger.warning("Validation failed: %s", exc)
        return None

    # ── Step 2: Sync time & place order ──────────────────────────────
    try:
        # Sync server time to avoid timestamp errors
        client.sync_time()

        order = client.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            time_in_force=time_in_force,
        )

    except BinanceClientError as exc:
        console.print(
            Panel(
                f"[bold red]API Error[/]\n\n"
                f"[dim]Status:[/] {exc.status_code}\n"
                f"[dim]Code:[/]   {exc.code}\n"
                f"[dim]Message:[/] {exc.message}",
                border_style="red",
                title="[red]X[/] Order Failed",
            )
        )
        logger.error("Order failed: %s", exc)
        return None

    except Exception as exc:
        console.print(
            Panel(
                f"[bold red]Unexpected Error[/]\n\n{exc}",
                border_style="red",
                title="[red]![/] Error",
            )
        )
        logger.exception("Unexpected error placing order: %s", exc)
        return None

    # ── Step 3: Display success ──────────────────────────────────────
    console.print()
    console.print(
        Panel(
            "[bold green]Order placed successfully![/]",
            border_style="green",
            title="[green]OK[/] Success",
        )
    )
    console.print(_build_result_table(order))
    console.print()

    logger.info(
        "Order placed successfully – orderId=%s status=%s",
        order.get("orderId"),
        order.get("status"),
    )

    return order
