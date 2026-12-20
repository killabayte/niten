"""Repeat a call that the gateway refuses."""
from tenacity import Retrying, retry_if_exception_type, stop_after_attempt, wait_exponential


def repeat(call, extra_tries):
    """Run the call until it succeeds. Return the number of tries."""
    policy = Retrying(stop=stop_after_attempt(1 + extra_tries), wait=wait_exponential(multiplier=0.1, max=2),
                      retry=retry_if_exception_type(OSError), reraise=True)
    tries = 0
    for attempt in policy:
        with attempt:
            tries += 1
            call()
    return tries
