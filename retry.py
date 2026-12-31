"""Calls a function again when its connection fails."""

import logging
import time
from collections.abc import Callable
from functools import wraps
from typing import Any

import requests

logger = logging.getLogger(__name__)


def retry(times: int = 3, delay: float = 1) -> Callable:
    """Calls the decorated function again when a connection fails or times out."""

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except (requests.ConnectionError, requests.Timeout) as error:
                    logger.warning(f"Attempt {attempt} failed: {error}")
                    if attempt == times:
                        raise
                    time.sleep(delay)

        return wrapper

    return decorator
