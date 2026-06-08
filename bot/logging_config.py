"""
Logging configuration for the Binance Futures Trading Bot.

Sets up dual logging:
  - File handler: Detailed DEBUG-level logs to 'trading_bot.log'
  - Console handler: Clean INFO-level output using RichHandler
"""

import logging
import os

from rich.logging import RichHandler


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """
    Configure and return the application logger.

    Args:
        log_level: The minimum log level for the console handler.
                   File handler always logs at DEBUG level.

    Returns:
        A configured logging.Logger instance named 'trading_bot'.
    """
    logger = logging.getLogger("trading_bot")
    logger.setLevel(logging.DEBUG)

    # Prevent duplicate handlers if setup_logging is called multiple times
    if logger.handlers:
        return logger

    # --- File Handler ---
    # Logs everything (DEBUG and above) to a file for audit/debugging
    log_dir = os.path.dirname(os.path.abspath(__file__))
    log_file = os.path.join(os.path.dirname(log_dir), "trading_bot.log")

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    # --- Console Handler (Rich) ---
    # Clean, colourful output for the terminal
    console_level = getattr(logging, log_level.upper(), logging.INFO)
    console_handler = RichHandler(
        level=console_level,
        rich_tracebacks=True,
        markup=True,
        show_path=False,
        show_time=True,
    )
    console_handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(console_handler)

    return logger
