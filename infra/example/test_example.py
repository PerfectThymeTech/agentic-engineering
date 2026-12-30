"""Runs the example app and its check against a local stand-in for Azure's sign-in and
blob storage. Run it with: python3 -m unittest discover -s infra/example"""

import json
import os
import threading
import unittest
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import app
import check


class Azure(BaseHTTPRequestHandler):
    """The sign-in for identities and one blob container."""

    blobs: dict[str, bytes] = {}
    status = 200
    lose_writes = False

    def do_GET(self) -> None:
        url = urlsplit(self.path)
        if url.path == "/identity":
            query = parse_qs(url.query)
            known = (self.headers["X-IDENTITY-HEADER"] == "header" and query["client_id"] == ["client"]
                     and query["resource"] == ["https://storage.azure.com/"])
            self.answer(200 if known else 401, json.dumps({"access_token": "token"}).encode())
        else:
            self.answer(self.allowed(), self.blobs.get(url.path, b""))

    def do_PUT(self) -> None:
        data = self.rfile.read(int(self.headers["Content-Length"]))
        status = self.allowed()
        if status == 200 and self.headers["x-ms-blob-type"] == "BlockBlob" and not self.lose_writes:
            self.blobs[self.path] = data
        self.answer(201 if status == 200 else status, b"")

    def allowed(self) -> int:
        return self.status if self.headers["Authorization"] == "Bearer token" else 401

    def answer(self, status: int, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args) -> None:
        pass


class ExampleTest(unittest.TestCase):
    def setUp(self) -> None:
        self.azure = type("AzureForThisTest", (Azure,), {"blobs": {}})
        azure, server = self.serve(self.azure), self.serve(type("QuietApp", (app.App,), {"log_message": Azure.log_message}))
        settings = {"IDENTITY_ENDPOINT": f"{azure}/identity", "IDENTITY_HEADER": "header", "AZURE_CLIENT_ID": "client",
                    "STORAGE_URL": f"{azure}/data", "APP_URL": server}
        environment = patch.dict(os.environ, settings)
        environment.start()
        self.addCleanup(environment.stop)

    def serve(self, handler) -> str:
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}"

    def run_check(self) -> tuple[int, str]:
        with redirect_stdout(StringIO()) as output:
            return check.main(seconds=0, pause=0.01), output.getvalue()

    def test_the_value_goes_through_storage_and_back(self):
        code, output = self.run_check()
        self.assertEqual(code, 0, output)
        self.assertEqual(self.azure.blobs["/data/value"].decode(), check.call("GET", "/value"))

    def test_the_check_fails_if_the_app_returns_another_value(self):
        self.azure.blobs["/data/value"] = b"old"
        self.azure.lose_writes = True
        code, output = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("another value", output)

    def test_without_permission_the_app_lives_but_the_check_fails(self):
        self.azure.status = 403
        self.assertEqual(check.call("GET", "/healthz"), "ok")
        code, output = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("HTTP 403", output, "the log names the reason")
        self.assertIn("502", output)


if __name__ == "__main__":
    unittest.main()
