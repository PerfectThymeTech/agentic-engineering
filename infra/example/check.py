"""Checks the running app from inside its container environment: does it store a value
and return the same one? Exit code 0 means yes.

A new app needs a moment until its address and its private endpoint work. So this
repeats a failed request until the time is up. A wrong value fails at once.
"""

import os
import sys
import time
import urllib.request


def call(method: str, path: str) -> str:
    request = urllib.request.Request(os.environ["APP_URL"] + path, method=method)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode()


def main(seconds: float = 240, pause: float = 5) -> int:
    end = time.monotonic() + seconds
    while True:
        try:
            stored = call("POST", "/value")
            returned = call("GET", "/value")
        except OSError as error:
            if time.monotonic() + pause > end:
                print(f"Failed: no answer from the app within {seconds:.0f} seconds. Last error: {error}")
                return 1
            time.sleep(pause)
            continue
        if stored != returned:
            print("Failed: the app returned another value than the one it stored.")
            return 1
        print("Passed: the app stored a value and returned it.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
