"""A very small app that shows the whole path in Azure: it stores one value in blob
storage, signs in with its identity and needs no password. Replace it with your app.

GET /healthz  answers as soon as the app runs.
POST /value   stores a new random value and returns it.
GET /value    returns the stored value.
"""

import json
import os
import secrets
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def storage_token() -> str:
    """Azure gives each container this address and header for its identity."""
    query = urllib.parse.urlencode({
        "api-version": "2019-08-01",
        "resource": "https://storage.azure.com/",
        "client_id": os.environ["AZURE_CLIENT_ID"],
    })
    request = urllib.request.Request(f"{os.environ['IDENTITY_ENDPOINT']}?{query}",
                                     headers={"X-IDENTITY-HEADER": os.environ["IDENTITY_HEADER"]})
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.load(response)["access_token"]


def blob(method: str, data: bytes | None = None) -> bytes:
    headers = {"Authorization": f"Bearer {storage_token()}", "x-ms-version": "2023-11-03"}
    if method == "PUT":
        headers["x-ms-blob-type"] = "BlockBlob"
    request = urllib.request.Request(f"{os.environ['STORAGE_URL']}/value", data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=10) as response:
        return response.read()


class App(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/healthz":
            self.answer(200, "ok")
        elif self.path == "/value":
            self.use_storage(lambda: blob("GET").decode())
        else:
            self.answer(404, "not found")

    def do_POST(self) -> None:
        def store() -> str:
            value = secrets.token_hex(8)
            blob("PUT", value.encode())
            return value

        if self.path == "/value":
            self.use_storage(store)
        else:
            self.answer(404, "not found")

    def use_storage(self, action) -> None:
        try:
            self.answer(200, action())
        except (OSError, KeyError, ValueError) as error:
            # The details go to the log only: the app can be public.
            reason = f"HTTP {error.code}" if isinstance(error, urllib.error.HTTPError) else type(error).__name__
            print(f"Storage isn't available: {reason}", flush=True)
            self.answer(502, "storage isn't available")

    def answer(self, status: int, text: str) -> None:
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("", 8080), App).serve_forever()
