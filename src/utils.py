"""
Small shared utilities: logging setup and a retry decorator with
exponential backoff, used by scripts that call external APIs (yfinance,
FRED) so a transient network error doesn't crash the whole run.

"""

import logging
import time
from functools import wraps
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
DATA_RAW_DIR = PROJECT_ROOT / "data" / "raw"


def setup_logging(level=logging.INFO):
    if logging.getLogger().handlers:
        return
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def retry(times=3, delay=2.0, backoff=2.0, exceptions=(Exception,)):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            log = logging.getLogger(func.__module__)
            current = delay
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    if attempt == times:
                        log.error(
                            "%s failed after %d attempts: %s", func.__name__, times, exc
                        )
                        raise
                    log.warning(
                        "%s attempt %d/%d failed (%s), retrying in %.1fs",
                        func.__name__,
                        attempt,
                        times,
                        exc,
                        current,
                    )
                    time.sleep(current)
                    current *= backoff

        return wrapper

    return decorator
