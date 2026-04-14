"""
============================================================
logger_config.py -- Live Coloured Logging for the AI Agent
============================================================
Sets up Python's built-in logging with:
  - Timestamps so you can see exactly when each step happens
  - Colour-coded module names for quick visual scanning
  - Clean formatting that works in every terminal

Colour legend (Windows Terminal / modern consoles):
  CYAN    → Browser actions  (browser_controller)
  YELLOW  → Agent reasoning  (agent_logic)
  GREEN   → Tool calls       (tools)
  MAGENTA → CAPTCHA solver   (captcha_solver)
  WHITE   → General / main
============================================================
"""

import logging
import sys
import os

# ----------------------------------------------------------
# ANSI colour codes (work on Windows 10+ and all Unix terms)
# ----------------------------------------------------------
_RESET  = "\033[0m"
_BOLD   = "\033[1m"
_DIM    = "\033[2m"

# Foreground colours
_CYAN    = "\033[96m"
_YELLOW  = "\033[93m"
_GREEN   = "\033[92m"
_MAGENTA = "\033[95m"
_RED     = "\033[91m"
_WHITE   = "\033[97m"
_BLUE    = "\033[94m"

# Map logger names → colours
_COLOUR_MAP = {
    "browser":  _CYAN,
    "agent":    _YELLOW,
    "tools":    _GREEN,
    "captcha":  _MAGENTA,
    "main":     _WHITE,
}


class _ColouredFormatter(logging.Formatter):
    """Custom formatter that adds colour based on logger name."""

    # Level → colour / symbol
    _LEVEL_STYLES = {
        logging.DEBUG:    (_DIM,     "⋯"),
        logging.INFO:     (_WHITE,   "•"),
        logging.WARNING:  (_YELLOW,  "⚠"),
        logging.ERROR:    (_RED,     "✖"),
        logging.CRITICAL: (_RED,     "✖"),
    }

    def format(self, record: logging.LogRecord) -> str:
        # Pick colour for the logger name
        name_colour = _COLOUR_MAP.get(record.name, _WHITE)
        lvl_colour, symbol = self._LEVEL_STYLES.get(
            record.levelno, (_WHITE, "•")
        )

        timestamp = self.formatTime(record, "%H:%M:%S")

        # Build the formatted line
        line = (
            f"{_DIM}{timestamp}{_RESET}  "
            f"{lvl_colour}{symbol}{_RESET}  "
            f"{name_colour}{_BOLD}[{record.name.upper():^8s}]{_RESET}  "
            f"{record.getMessage()}"
        )
        return line


def setup_logging(level: int = logging.INFO) -> None:
    """
    Call once at application startup (in main.py) to configure
    coloured live logging for every module.
    """
    # Enable ANSI escape processing on Windows
    if sys.platform == "win32":
        os.system("")  # enables VT100 processing on Win10+

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(_ColouredFormatter())

    # Configure the root logger
    root = logging.getLogger()
    root.setLevel(level)

    # Remove any pre-existing handlers to avoid duplicates
    root.handlers.clear()
    root.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    """
    Return a named logger.  Use short names that match the
    colour map above: 'browser', 'agent', 'tools', 'captcha',
    'main'.
    """
    return logging.getLogger(name)
