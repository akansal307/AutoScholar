from collections.abc import Callable
from functools import wraps
from time import sleep
from typing import ParamSpec, TypeVar


P = ParamSpec("P")
R = TypeVar("R")


def retry(
    attempts: int = 3,
    delay_seconds: float = 0.0,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Retry a function after exceptions, then re-raise the final failure."""
    if attempts < 1:
        raise ValueError("attempts must be at least 1")
    if delay_seconds < 0:
        raise ValueError("delay_seconds cannot be negative")

    def decorate(function: Callable[P, R]) -> Callable[P, R]:
        @wraps(function)
        def wrapped(*args: P.args, **kwargs: P.kwargs) -> R:
            attempt = 0
            while True:
                try:
                    return function(*args, **kwargs)
                except Exception:
                    attempt += 1
                    if attempt >= attempts:
                        raise
                    if delay_seconds:
                        sleep(delay_seconds)

        return wrapped

    return decorate