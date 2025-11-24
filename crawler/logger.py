import logging
import inspect
import sys
from config import settings

class ColoredConsoleFormatter(logging.Formatter):
    grey = "\x1b[38;20m"
    yellow = "\x1b[33;20m"
    red = "\x1b[31;20m"
    green = "\x1b[32;20m"
    bold_red = "\x1b[31;1m"
    reset = "\x1b[0m"
    format = "%(levelname)s - %(message)s (%(filename)s:%(lineno)d)"

    FORMATS = {
        logging.DEBUG: grey + format + reset,
        logging.INFO: green + format + reset,
        logging.WARNING: yellow + format + reset,
        logging.ERROR: red + format + reset,
        logging.CRITICAL: bold_red + format + reset
    }

    def format(self, record):
        log_fmt = self.FORMATS.get(record.levelno)
        formatter = logging.Formatter(log_fmt)
        return formatter.format(record)

def setup_logger(
    name: str = None,
    level: int = logging.INFO,
    log_file: str = settings.log_file,
    console: bool = True
):
    """
    Set up and configure a logger with both file and console output.

    Args:
        name (str): Logger name (defaults to script name if None)
        level (int): Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file (str): Path to log file (if None, no file logging)
        console (bool): Whether to output to console

    Returns:
        logging.Logger: Configured logger instance
    """

    # Create logger
    if name is None:
        # Get the calling script's name
        import inspect
        frame = inspect.currentframe().f_back
        name = frame.f_globals.get('__name__', 'main')

    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Clear any existing handlers to avoid duplicates
    logger.handlers.clear()

    # Create file formatter
    file_formatter = logging.Formatter(
        "{asctime} - {levelname} - {message} {filename}:{lineno}",
        style="{",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Console handler
    if console:
        console_handler = logging.StreamHandler()
        logger.addHandler(console_handler)
        console_handler.setFormatter(ColoredConsoleFormatter())

    # File handler
    if log_file:
        file_handler = logging.FileHandler(
            log_file,
            mode="a",
            encoding="utf-8"
        )

        logger.addHandler(file_handler)
        file_handler.setFormatter(file_formatter)

    return logger