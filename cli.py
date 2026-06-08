"""
CLI entry point for the Binance Futures Testnet Trading Bot.

Provides two modes of operation:
  1. Command-line flags  -> python cli.py place-order --symbol BTCUSDT ...
  2. Interactive prompts  -> python cli.py interactive

Uses Click for argument parsing, Questionary for interactive menus,
and Rich for beautiful terminal output.
"""

import os
import sys

# Force UTF-8 stdout on Windows to prevent cp1252 encoding errors
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import click
import questionary
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from bot.client import BinanceClient, BinanceClientError
from bot.logging_config import setup_logging
from bot.orders import place_order

# -- Bootstrap ---------------------------------------------------------
load_dotenv()  # Load .env from the working directory

logger = setup_logging()
console = Console(force_terminal=True)

# -- Styled banner ----------------------------------------------------
BANNER = """
[bold cyan]
  ____  _                              
 | __ )(_)_ __   __ _ _ __   ___ ___  
 |  _ \\| | '_ \\ / _` | '_ \\ / __/ _ \\ 
 | |_) | | | | | (_| | | | | (_|  __/ 
 |____/|_|_| |_|\\__,_|_| |_|\\___\\___| 
[/]
[bold white]  >> Futures Testnet Trading Bot <<[/]
[dim]     USDT-M  |  REST API  |  Python[/]
"""


def _get_client() -> BinanceClient:
    """
    Instantiate a BinanceClient from environment variables.

    Returns:
        A configured BinanceClient.

    Exits:
        If credentials are missing.
    """
    api_key = os.getenv("BINANCE_API_KEY", "")
    api_secret = os.getenv("BINANCE_API_SECRET", "")
    base_url = os.getenv("BINANCE_API_BASE_URL", "")

    if not api_key or api_key == "your_testnet_api_key_here":
        console.print(
            Panel(
                "[bold red]Missing API credentials![/]\n\n"
                "1. Copy [cyan].env.example[/] to [cyan].env[/]\n"
                "2. Fill in your Binance Futures Testnet API key and secret.\n"
                "3. Get keys from: [link=https://testnet.binancefuture.com]"
                "https://testnet.binancefuture.com[/link]",
                title="[yellow]![/] Configuration Required",
                border_style="yellow",
            )
        )
        sys.exit(1)

    return BinanceClient(
        api_key=api_key,
        api_secret=api_secret,
        base_url=base_url or None,
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  CLI Group
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


@click.group()
def cli():
    """Binance Futures Testnet Trading Bot – Place orders via CLI or interactive mode."""
    pass


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  Command: place-order (flag-based)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


@cli.command("place-order")
@click.option("--symbol", "-s", required=True, help="Trading pair (e.g. BTCUSDT)")
@click.option(
    "--side",
    "-S",
    required=True,
    type=click.Choice(["BUY", "SELL"], case_sensitive=False),
    help="Order side",
)
@click.option(
    "--type",
    "-t",
    "order_type",
    required=True,
    type=click.Choice(["MARKET", "LIMIT", "STOP-LIMIT"], case_sensitive=False),
    help="Order type",
)
@click.option("--quantity", "-q", required=True, type=float, help="Order quantity")
@click.option("--price", "-p", default=None, type=float, help="Limit price (LIMIT & STOP-LIMIT)")
@click.option("--stop-price", default=None, type=float, help="Trigger price (STOP-LIMIT only)")
@click.option(
    "--tif",
    default=None,
    type=click.Choice(["GTC", "IOC", "FOK"], case_sensitive=False),
    help="Time in force (default: GTC)",
)
def place_order_cmd(symbol, side, order_type, quantity, price, stop_price, tif):
    """Place a new futures order using command-line flags."""
    console.print(BANNER)

    client = _get_client()

    place_order(
        client=client,
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
        time_in_force=tif,
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  Command: interactive (guided prompts)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


@cli.command("interactive")
def interactive_cmd():
    """Launch an interactive, guided order-placement session."""
    console.print(BANNER)

    client = _get_client()

    # Test connectivity first
    try:
        client.ping()
        console.print("[green]OK[/] Connected to Binance Futures Testnet\n")
    except Exception as exc:
        console.print(f"[red]FAIL[/] Could not connect to Binance API: {exc}\n")
        sys.exit(1)

    # ── Interactive loop ─────────────────────────────────────────────
    while True:
        console.rule("[bold cyan]New Order[/]", style="cyan")
        console.print()

        # 1. Order Type
        order_type = questionary.select(
            "Select order type:",
            choices=["MARKET", "LIMIT", "STOP-LIMIT"],
            style=questionary.Style(
                [
                    ("qmark", "fg:cyan bold"),
                    ("question", "bold"),
                    ("pointer", "fg:cyan bold"),
                    ("highlighted", "fg:cyan bold"),
                    ("selected", "fg:green"),
                ]
            ),
        ).ask()
        if order_type is None:
            break

        # 2. Side
        side = questionary.select(
            "Select side:",
            choices=["BUY", "SELL"],
            style=questionary.Style(
                [
                    ("qmark", "fg:cyan bold"),
                    ("question", "bold"),
                    ("pointer", "fg:cyan bold"),
                    ("highlighted", "fg:cyan bold"),
                    ("selected", "fg:green"),
                ]
            ),
        ).ask()
        if side is None:
            break

        # 3. Symbol
        symbol = questionary.text(
            "Enter trading pair symbol:",
            default="BTCUSDT",
            validate=lambda text: True if text.strip() else "Symbol cannot be empty",
        ).ask()
        if symbol is None:
            break
        symbol = symbol.strip().upper()

        # Fetch and show current price for context
        try:
            ticker = client.get_ticker_price(symbol)
            current_price = ticker.get("price", "N/A")
            console.print(
                f"  [dim]Current price of[/] [bold]{symbol}[/]: "
                f"[bold green]{current_price}[/] USDT\n"
            )
        except Exception:
            console.print(f"  [dim yellow]Warning: Could not fetch price for {symbol}[/]\n")

        # 4. Quantity
        quantity_str = questionary.text(
            "Enter quantity:",
            validate=lambda text: (
                True
                if text.strip() and float(text.strip()) > 0
                else "Must be a positive number"
            ),
        ).ask()
        if quantity_str is None:
            break
        quantity = float(quantity_str.strip())

        # 5. Price (for LIMIT and STOP-LIMIT)
        price = None
        if order_type in ("LIMIT", "STOP-LIMIT"):
            price_str = questionary.text(
                "Enter limit price:",
                validate=lambda text: (
                    True
                    if text.strip() and float(text.strip()) > 0
                    else "Must be a positive number"
                ),
            ).ask()
            if price_str is None:
                break
            price = float(price_str.strip())

        # 6. Stop Price (for STOP-LIMIT)
        stop_price = None
        if order_type == "STOP-LIMIT":
            stop_str = questionary.text(
                "Enter stop (trigger) price:",
                validate=lambda text: (
                    True
                    if text.strip() and float(text.strip()) > 0
                    else "Must be a positive number"
                ),
            ).ask()
            if stop_str is None:
                break
            stop_price = float(stop_str.strip())

        # ── Confirmation Summary ─────────────────────────────────────
        summary = Table(
            title="Order Summary",
            show_header=False,
            border_style="bright_blue",
            padding=(0, 2),
        )
        summary.add_column("Field", style="bold")
        summary.add_column("Value", style="cyan")
        summary.add_row("Order Type", order_type)
        summary.add_row("Side", side)
        summary.add_row("Symbol", symbol)
        summary.add_row("Quantity", str(quantity))
        if price is not None:
            summary.add_row("Price", str(price))
        if stop_price is not None:
            summary.add_row("Stop Price", str(stop_price))

        console.print()
        console.print(summary)
        console.print()

        confirm = questionary.confirm("Place this order?", default=True).ask()
        if confirm is None:
            break

        if confirm:
            place_order(
                client=client,
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price,
            )
        else:
            console.print("[yellow]Order cancelled.[/]\n")

        # Ask to continue
        again = questionary.confirm("Place another order?", default=True).ask()
        if not again:
            break

    console.print("\n[bold cyan]Goodbye![/]\n")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  Command: status (check connectivity & account)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


@cli.command("status")
def status_cmd():
    """Check API connectivity and display account overview."""
    console.print(BANNER)

    client = _get_client()

    # Ping
    try:
        client.ping()
        console.print("[green]OK[/] API connectivity: [bold green]OK[/]")
    except Exception as exc:
        console.print(f"[red]✗[/] API connectivity: [bold red]FAILED[/] - {exc}")
        sys.exit(1)

    # Server time
    try:
        client.sync_time()
        console.print(f"[green]OK[/] Time sync: [bold green]OK[/] (offset: {client._time_offset}ms)")
    except Exception as exc:
        console.print(f"[red]FAIL[/] Time sync: [bold red]FAILED[/] – {exc}")

    # Account info
    try:
        account = client.get_account_info()
        console.print("[green]OK[/] Account access: [bold green]OK[/]\n")

        # Show USDT balance
        balances = account.get("assets", [])
        usdt_balance = next(
            (b for b in balances if b.get("asset") == "USDT"), None
        )
        if usdt_balance:
            balance_table = Table(
                title="USDT Balance",
                border_style="bright_blue",
                padding=(0, 2),
            )
            balance_table.add_column("Field", style="bold")
            balance_table.add_column("Value", style="green")
            balance_table.add_row("Wallet Balance", usdt_balance.get("walletBalance", "N/A"))
            balance_table.add_row("Available Balance", usdt_balance.get("availableBalance", "N/A"))
            balance_table.add_row("Unrealised PnL", usdt_balance.get("unrealizedProfit", "N/A"))
            console.print(balance_table)
    except BinanceClientError as exc:
        console.print(f"[red]FAIL[/] Account access: [bold red]FAILED[/] - {exc.message}")
    except Exception as exc:
        console.print(f"[red]FAIL[/] Account access: [bold red]FAILED[/] - {exc}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  Entrypoint
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    cli()
