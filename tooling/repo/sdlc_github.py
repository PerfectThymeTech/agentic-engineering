"""Read-only GitHub evidence for the SDLC report."""

import json
import re
import subprocess
from collections.abc import Callable
from enum import Enum
from urllib.parse import urlencode

MAX_PAGES = 100
PAGE_SIZE = 100


class Unavailable(Exception):
    """A source could not be read reliably. Messages must be safe to display."""


class Query(Enum):
    CLOSING_ISSUES = """query($owner:String!, $name:String!, $pr:Int!, $after:String) {
      repository(owner:$owner, name:$name) {
        pullRequest(number:$pr) {
          headRefOid
          closingIssuesReferences(first:100, after:$after) {
            totalCount nodes { id number repository { nameWithOwner } }
            pageInfo { hasNextPage endCursor }
          }
        }
      }
    }"""


def _request(*args: str, body: bytes = b""):
    try:
        response = subprocess.run(
            ["gh", "api", "--hostname", "github.com", *args],
            input=body, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True, timeout=20,
        )
        return json.loads(response.stdout)
    except subprocess.TimeoutExpired:
        raise Unavailable("GitHub request timed out") from None
    except (OSError, subprocess.SubprocessError):
        raise Unavailable("GitHub request failed") from None
    except (ValueError, RecursionError):
        raise Unavailable("Invalid GitHub response") from None


def _rest(path: str, params: dict):
    if (not re.fullmatch(r"(?:agents/)?repos/[\w.-]+/[\w.-]+(?:/[\w.-]+)*", path, re.ASCII)
            or any(part in (".", "..") for part in path.split("/"))):
        raise Unavailable("Invalid repository endpoint")
    return _request("--method", "GET", path + ("?" + urlencode(params) if params else ""))


def get(path: str, **params) -> dict:
    result = _rest(path, params)
    if not isinstance(result, dict):
        raise Unavailable("Expected a GitHub object")
    return result


def graphql(query: Query, **variables) -> dict:
    if not isinstance(query, Query):
        raise Unavailable("Unknown GitHub query")
    body = json.dumps({"query": query.value, "variables": variables}).encode()
    result = _request("--method", "POST", "graphql", "--input", "-", body=body)
    if not isinstance(result, dict) or result.get("errors") or not isinstance(result.get("data"), dict):
        raise Unavailable("Incomplete GitHub query response")
    return result["data"]


def _rows(items: object) -> list[dict]:
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        raise Unavailable("Invalid GitHub list")
    return items


def _count(value: object, previous: int | None) -> int:
    if type(value) is not int or value < 0 or (previous is not None and value != previous):
        raise Unavailable("Invalid or changing GitHub count")
    return value


def pages(path: str, *, key: str | None = None, **params) -> list[dict]:
    """Read numbered REST pages without following URLs supplied by a response."""
    rows = []
    total = None
    for page in range(1, MAX_PAGES + 1):
        result = _rest(path, {**params, "per_page": PAGE_SIZE, "page": page})
        if key is not None:
            if not isinstance(result, dict):
                raise Unavailable("Missing GitHub page")
            total = _count(result.get("total_count"), total)
            result = result.get(key)
        batch = _rows(result)
        if len(batch) > PAGE_SIZE or (batch and rows[-len(batch):] == batch):
            raise Unavailable("Invalid or repeated GitHub page")
        rows.extend(batch)
        if len(rows) == total or (total is None and len(batch) < PAGE_SIZE):
            return rows
        if len(batch) < PAGE_SIZE or (total is not None and len(rows) > total):
            raise Unavailable("Incomplete GitHub list")
    raise Unavailable("GitHub page limit reached")


def connection(load: Callable[[str | None], dict]) -> list[dict]:
    """Read a GraphQL connection, passing each opaque cursor back as a variable."""
    rows = []
    cursor = None
    seen = set()
    total = None
    for _ in range(MAX_PAGES):
        page = load(cursor)
        if not isinstance(page, dict) or not isinstance(page.get("pageInfo"), dict):
            raise Unavailable("Missing GitHub connection page")
        if total is not None or "totalCount" in page:
            total = _count(page.get("totalCount"), total)
        batch = _rows(page.get("nodes"))
        rows.extend(batch)
        info = page["pageInfo"]
        if info.get("hasNextPage") is False:
            if total is not None and len(rows) != total:
                raise Unavailable("Incomplete GitHub connection")
            return rows
        cursor = info.get("endCursor")
        if total is not None and len(rows) >= total:
            raise Unavailable("Inconsistent GitHub connection count")
        if (info.get("hasNextPage") is not True or not batch or not isinstance(cursor, str)
                or not cursor or cursor in seen):
            raise Unavailable("Invalid GitHub pagination")
        seen.add(cursor)
    raise Unavailable("GitHub page limit reached")
