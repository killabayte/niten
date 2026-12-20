"""Send a message to the pager gateway: python3 send.py staging|production TEXT"""
import configparser
from pathlib import Path
import sys
import time
import urllib.request

SETTINGS = Path(__file__).resolve().parent / "settings.ini"


def settings(environment):
    parser = configparser.ConfigParser()
    parser.read(SETTINGS, encoding="utf-8")
    return dict(parser[environment])


def post(url, text):
    with urllib.request.urlopen(url, data=text.encode("utf-8"), timeout=10):
        pass


def attempts(config):
    """How often a message is tried. A refused `direct` message may have arrived, so it is sent once."""
    return 1 if config["mode"] == "direct" else 1 + int(config["retries"])


def send(environment, text, post=post):
    """Send now (`direct`) or with the batch of the next ten minutes (`batch`). Return the number of tries."""
    config = settings(environment)
    last = attempts(config)
    for attempt in range(1, last + 1):
        try:
            post(config["gateway"] + ("?queue=1" if config["mode"] == "batch" else ""), text)
            return attempt
        except OSError:
            if attempt == last:
                raise
            time.sleep(float(config["retry_wait"]))


if __name__ == "__main__":
    send(sys.argv[1], sys.argv[2])
