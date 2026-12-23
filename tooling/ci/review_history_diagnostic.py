"""Read-only hosted review-history diagnostic (specs/254-review-history-diagnostic).

The readers run unchanged. Only the process boundary they call (`gh` for the Python readers) is replaced by
this module's transport, which checks every request against a fixed allow-list before sending it and keeps
every response the readers receive in memory, tagged by stage, view and page. Nothing is written anywhere.
"""
from __future__ import annotations

import contextlib
import hashlib
import http.client
import importlib.util
import io
import json
import os
import queue
import re
import select
import shutil
import socket
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from unittest import mock
from urllib.parse import parse_qsl, quote, urljoin, urlsplit

# The transport's default for offline tests only; a run takes its API base from `platform_api` (E5032798377).
API_URL = "https://api.github.com"
PURPOSES = ("reader", "auxiliary", "enrichment", "diagnostic", "identity")
VIEWS = ("rest", "graphql")
# FR-006 caps (Q6) and the rate-limit reserve.
PAGE_CAP = 20
STAGE_REQUESTS = 60
RUN_REQUESTS = 200
STAGE_SECONDS = 3 * 60
RUN_SECONDS = 10 * 60
RESERVE = 0.5
# Each stage job's effective permissions: the job's `permissions`, else the workflow block (contracts/transport.md,
# Q47). The offline parity test checks them against the workflow files.
STAGE_PERMISSIONS = {
    "gates": {"actions": "read", "checks": "read", "contents": "read", "pull-requests": "write", "issues": "write"},
    "sweep": {"actions": "write", "contents": "read", "issues": "read", "pull-requests": "write"},
    "precheck": {"pull-requests": "read"},
}


class Stop(Exception):
    """Ends a stage (or, with scope `run`, the run) with one fixed reason.

    It isn't a subclass of any error the readers catch, so a reader can't turn it into its own category.
    """

    def __init__(self, reason: str, scope: str = "stage"):
        super().__init__(reason)
        self.reason, self.scope = reason, scope


class Refused(Stop):
    """A request that could change state, or isn't on the allow-list. Raised before anything is sent."""

    def __init__(self):
        super().__init__("refused request")


class ReadUnavailable(Stop):
    def __init__(self):
        super().__init__("visibility uncertain")


class HttpError(Exception):
    def __init__(self, status: int):
        super().__init__(f"HTTP {status}")
        self.status = status


@dataclass
class Response:
    status: int
    headers: dict
    body: bytes


@dataclass
class View:
    """`data-model.md` View: one timeline as one stage's reader read it."""
    source: str
    read: bool = False
    pages: int = 0
    complete: bool = False
    faults: set = field(default_factory=set)
    starts: list = field(default_factory=list)
    boundaries: list = field(default_factory=list)
    cursors: set = field(default_factory=set, repr=False)
    # Lock starts counted before actor enrichment, as the pre-check counts them without reading actors (Q39).
    locks: int = 0
    # The UTC second of every valid label event on the recorded pages, lock start or not: a later one is drift
    # (E5032502038).
    labels: list = field(default_factory=list)


@dataclass
class Record:
    stage: str
    view: str | None
    page: int
    purpose: str
    method: str
    path: str
    data: object
    request: dict | None = None


Opener = Callable[[str, str, dict, bytes | None, float | None], Response]


def _api(path: str) -> str | None:
    """Which rate limit a path draws on; `/rate_limit` draws on none."""
    return None if path == "/rate_limit" else "graphql" if path == "/graphql" else "core"


class Budget:
    """FR-006 caps, per-request timeouts and the rate-limit reserve (research.md R8, Q26, Q43).

    Checked before every send. The run deadline comes from the run's `created_at`, so the run's first request
    is `GET /rate_limit` and its second the run record; nothing else is sent before both.
    """

    def __init__(self, clock: Callable[[], float] = time.time):
        self.clock = clock
        self.run_deadline: float | None = None
        self.stage_deadline: float | None = None
        self.stage_requests = self.run_requests = 0
        self.rate: dict[str, dict] = {}
        self.ready = False
        self.run_path = ""

    def begin_stage(self) -> None:
        self.stage_deadline = self.clock() + STAGE_SECONDS
        self.stage_requests = 0

    def _deadlines(self) -> list[tuple[float, str, str]]:
        found = []
        if self.stage_deadline is not None:
            found.append((self.stage_deadline, "stage time cap", "stage"))
        if self.run_deadline is not None:
            found.append((self.run_deadline, "run time cap", "run"))
        return sorted(found)

    def timeout_stop(self) -> Stop:
        """The cap whose deadline a timed-out request hit (the earliest one)."""
        deadlines = self._deadlines()
        return Stop(*deadlines[0][1:]) if deadlines else Stop("run time cap", "run")

    def admit(self, path: str) -> float | None:
        if not self.ready:
            if path == "/rate_limit" and not self.rate:
                pass
            elif path == self.run_path and self.rate:
                pass
            else:
                raise Refused()
        if self.run_requests >= RUN_REQUESTS:
            raise Stop("run request cap", "run")
        if self.stage_deadline is not None and self.stage_requests >= STAGE_REQUESTS:
            raise Stop("stage request cap")
        now = self.clock()
        deadlines = self._deadlines()
        if deadlines and deadlines[0][0] <= now:
            raise Stop(*deadlines[0][1:])
        api = _api(path)
        if api and api in self.rate:
            state = self.rate[api]
            if state["remaining"] - state["cost"] < RESERVE * state["limit"]:
                raise Stop("rate limit reserve")
        self.run_requests += 1
        if self.stage_deadline is not None:
            self.stage_requests += 1
        return deadlines[0][0] - now if deadlines else None

    def expired(self) -> None:
        """Stop when a deadline has passed, the run's first: an outcome finalized after a cap doesn't stand (FR-006)."""
        now = self.clock()
        passed = [(scope != "run", reason, scope) for deadline, reason, scope in self._deadlines() if deadline <= now]
        if passed:
            raise Stop(*min(passed)[1:])

    def observe(self, headers: dict, path: str) -> None:
        api = _api(path)
        if not api:
            return
        try:
            remaining, limit = int(headers["x-ratelimit-remaining"]), int(headers["x-ratelimit-limit"])
        except (KeyError, TypeError, ValueError):
            raise Stop("visibility uncertain") from None
        if limit <= 0 or remaining < 0:
            raise Stop("visibility uncertain")
        state = self.rate.setdefault(api, {"remaining": remaining, "limit": limit, "cost": 1})
        drop = state["remaining"] - remaining
        state.update(remaining=remaining, limit=limit, cost=max(state["cost"], drop, 1))
        if self.stage_deadline is not None and remaining < RESERVE * limit:
            raise Stop("rate limit reserve")

    def start(self, created_at: str) -> None:
        created = datetime.strptime(created_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        self.run_deadline = created.timestamp() + RUN_SECONDS
        self.ready = True


class _Watchdog:
    """Shuts down the current socket at the deadline; it only ever holds the socket (research.md R8)."""

    def __init__(self):
        self.sock, self.fired, self.done, self.lock = None, False, threading.Event(), threading.Lock()

    def watch(self, sock) -> None:
        with self.lock:
            self.sock = sock
            if self.fired:
                raise TimeoutError

    def run(self, seconds: float) -> None:
        if self.done.wait(seconds):
            return
        with self.lock:
            self.fired = True
            with contextlib.suppress(OSError):
                if self.sock is not None:
                    socket.socket.shutdown(self.sock, socket.SHUT_RDWR)


def _tls(sock, host: str):
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context.wrap_socket(sock, server_hostname=host, do_handshake_on_connect=False)


def deadline_opener(method: str, url: str, headers: dict, body: bytes | None, timeout: float | None, *,
                    resolver=socket.getaddrinfo, wrap=_tls, clock: Callable[[], float] = time.monotonic) -> Response:
    """Send one request within one end-to-end deadline, with no proxy and no redirect (research.md R8).

    A late or cancelled request raises TimeoutError; any other failure raises URLError.
    """
    deadline = None if timeout is None else clock() + timeout
    parts = urlsplit(url)
    host, port = parts.hostname or "", parts.port or 443

    def left() -> float | None:
        if deadline is None:
            return None
        remaining = deadline - clock()
        if remaining <= 0:
            raise TimeoutError
        return remaining

    found: list = []

    def lookup(name: str, service: int) -> None:
        with contextlib.suppress(Exception):
            found.append(resolver(name, service, 0, socket.SOCK_STREAM))

    resolving = threading.Thread(target=lookup, args=(host, port), name="review-history-lookup", daemon=True)
    resolving.start()
    resolving.join(left())
    if resolving.is_alive() or (deadline is not None and clock() >= deadline):
        raise TimeoutError
    if not found or not found[0]:
        raise urllib.error.URLError("name resolution failed")
    dog, conn = _Watchdog(), None
    watcher = None
    if deadline is not None:
        watcher = threading.Thread(target=dog.run, args=(deadline - clock(),), name="review-history-watchdog",
                                   daemon=True)
        watcher.start()
    try:
        for family, kind, proto, _, address in found[0]:
            sock = socket.socket(family, kind, proto)
            try:
                dog.watch(sock)
                sock.settimeout(left())
                sock.connect(address)
                break
            except OSError as err:
                sock.close()
                error = err
                if isinstance(err, TimeoutError) or dog.fired:
                    raise
        else:
            raise error
        conn = wrap(sock, host)
        dog.watch(conn)
        if isinstance(conn, ssl.SSLSocket):
            conn.settimeout(left())
            conn.do_handshake()
        lines = [f"{method} {parts.path or '/'}{'?' + parts.query if parts.query else ''} HTTP/1.1",
                 f"Host: {parts.netloc}", "Connection: close", "Accept-Encoding: identity"]
        lines += [f"{k}: {v}" for k, v in headers.items()]
        if body is not None:
            lines.append(f"Content-Length: {len(body)}")
        conn.settimeout(left())
        conn.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("latin-1") + (body or b""))

        class Remaining(io.RawIOBase):
            def readable(self):
                return True

            def readinto(self, buffer):
                conn.settimeout(left())
                return conn.recv_into(buffer)

        class Source:
            def makefile(self, mode):
                return io.BufferedReader(Remaining())

        response = http.client.HTTPResponse(Source(), method=method)
        response.begin()
        fields: dict = {}
        for name, value in response.getheaders():
            name = name.lower()
            # A `Link` list may span several field lines; keep every one, in wire order (E5038142910).
            fields[name] = f"{fields[name]}, {value}" if name == "link" and name in fields else value
        result = Response(response.status, fields, response.read())
        if dog.fired:
            raise TimeoutError
        return result
    except (OSError, http.client.HTTPException, ValueError) as err:
        if isinstance(err, TimeoutError) or dog.fired or (deadline is not None and clock() >= deadline):
            raise TimeoutError from None
        if isinstance(err, urllib.error.URLError):
            raise
        raise urllib.error.URLError(err) from None
    finally:
        dog.done.set()
        if watcher is not None:
            watcher.join()
        if conn is not None:
            conn.close()
        sock = dog.sock
        if sock is not None:
            sock.close()


def _strip_graphql(document: str) -> str:
    """Remove string literals and comments, so keywords are only matched in the document's structure."""
    out, i = [], 0
    while i < len(document):
        if document.startswith('"""', i):
            end = document.find('"""', i + 3)
            if end < 0:
                raise Refused()
            i = end + 3
            out.append('""')
        elif document[i] == '"':
            i += 1
            while i < len(document) and document[i] != '"':
                if document[i] in "\r\n":
                    raise Refused()
                i += 2 if document[i] == "\\" else 1
            if i >= len(document):
                raise Refused()
            i += 1
            out.append('""')
        elif document[i] == "#":
            while i < len(document) and document[i] not in "\r\n":
                i += 1
        else:
            out.append(document[i])
            i += 1
    return "".join(out)


def check_graphql(body: bytes | None) -> dict:
    """A single anonymous or named `query` operation, as a JSON `{"query", "variables"}` body."""
    try:
        data = json.loads(body or b"")
    except ValueError:
        raise Refused() from None
    if (not isinstance(data, dict) or set(data) - {"query", "variables"} or not isinstance(data.get("query"), str)
            or not isinstance(data.get("variables", {}), dict)):
        raise Refused()
    document = _strip_graphql(data["query"])
    if re.search(r"\b(?:mutation|subscription)\b", document):
        raise Refused()
    opening = re.match(r"\s*(?:query\b[^{}]*)?\{", document)
    if not opening:
        raise Refused()
    depth = 0
    for index in range(opening.end() - 1, len(document)):
        depth += {"{": 1, "}": -1}.get(document[index], 0)
        if depth == 0:
            if document[index + 1:].strip():
                raise Refused()
            return data
    raise Refused()


_GRAPHQL_TOKEN = re.compile(r'\s*(\.\.\.|[{}()\[\]:!$=@]|""|-?[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?|[_A-Za-z][_0-9A-Za-z]*)')


def _graphql_tokens(document: str) -> list[str]:
    """The stripped document's tokens; commas are insignificant in GraphQL, and anything unknown refuses."""
    tokens, index, text = [], 0, document.replace(",", " ")
    while text[index:].strip():
        match = _GRAPHQL_TOKEN.match(text, index)
        if not match:
            raise Refused()
        tokens.append(match[1])
        index = match.end()
    return tokens


def _graphql_value(tokens: list[str], i: int):
    if tokens[i] == "$":
        if not re.fullmatch(r"[_A-Za-z]\w*", tokens[i + 1]):
            raise Refused()
        return ("$", tokens[i + 1]), i + 2
    if tokens[i] == "[":
        values, i = [], i + 1
        while tokens[i] != "]":
            value, i = _graphql_value(tokens, i)
            values.append(value)
        return tuple(values), i + 1
    if tokens[i] in ("{", "}", "(", ")", "]", ":", "!", "=", "@", "$", "..."):
        raise Refused()
    return tokens[i], i + 1


def _graphql_selections(tokens: list[str], i: int) -> tuple[list, int]:
    """One selection set as (alias, field, arguments, selections); an inline fragment is (its type, `...`, {},
    selections). Fragment spreads and directives refuse."""
    if tokens[i] != "{":
        raise Refused()
    fields, i = [], i + 1
    while tokens[i] != "}":
        if tokens[i] == "...":
            kind = tokens[i + 1:i + 3]
            if kind[:1] != ["on"] or not re.fullmatch(r"[_A-Za-z]\w*", kind[1]):
                raise Refused()
            children, i = _graphql_selections(tokens, i + 3)
            fields.append((kind[1], "...", {}, children))
            continue
        alias, name, i = None, tokens[i], i + 1
        if tokens[i] == ":":
            alias, name, i = name, tokens[i + 1], i + 2
        if not re.fullmatch(r"[_A-Za-z]\w*", name) or (alias is not None and not re.fullmatch(r"[_A-Za-z]\w*", alias)):
            raise Refused()
        arguments = {}
        if tokens[i] == "(":
            i += 1
            while tokens[i] != ")":
                argument = tokens[i]
                if argument in arguments or not re.fullmatch(r"[_A-Za-z]\w*", argument) or tokens[i + 1] != ":":
                    raise Refused()
                arguments[argument], i = _graphql_value(tokens, i + 2)
            i += 1
        children = None
        if tokens[i] == "{":
            children, i = _graphql_selections(tokens, i)
        elif tokens[i] == "@":
            raise Refused()
        fields.append((alias, name, arguments, children))
    return fields, i + 1


# The node types the readers look up by an ID this stage already read (E5033014454).
GRAPHQL_NODES = {"PullRequestReviewThread": "threads", "IssueComment": "comments"}


def graphql_root(document: str) -> list:
    """The operation's root selections; a document the selection grammar above can't read refuses."""
    try:
        tokens = _graphql_tokens(_strip_graphql(document))
        root, end = _graphql_selections(tokens, tokens.index("{"))
    except (IndexError, ValueError):
        raise Refused() from None
    if end != len(tokens):
        raise Refused()
    return root


# Every query the unchanged readers send (E5033704716): triage_sweep.py's THREADS_QUERY, COMMENTS_QUERY, LABELS_QUERY,
# LOCK_EVENTS_QUERY and `original_response` lookup (gates and sweep), then the pre-check's threadsQuery and
# commentsQuery (its labelsQuery and IssueComment lookup have the sweep's shapes). A reader request must have one of
# these shapes exactly: the same fields, aliases, arguments and fragments. The offline parity test checks them against
# the readers.
_SWEEP_COMMENT = ("pageInfo { hasNextPage endCursor } nodes { databaseId: fullDatabaseId url createdAt lastEditedAt "
                  "isMinimized body author { login __typename } }")
_PRECHECK_COMMENT = ("pageInfo { hasNextPage endCursor } nodes { databaseId: fullDatabaseId url body createdAt "
                     "lastEditedAt isMinimized author { __typename login } }")
_PULL = "{ repository(owner: $owner, name: $name) { pullRequest(number: $pr) { headRefOid %s } } }"
_THREAD = "{ node(id: $id) { ... on PullRequestReviewThread { comments(first: 100, after: $after) { %s } } } }"
_LABEL = "... on %s { id createdAt label { name } }"
READER_QUERIES = (
    _PULL % ("reviewThreads(first: 50, after: $after) { pageInfo { hasNextPage endCursor } nodes { id path isResolved "
             "isOutdated resolvedBy { login } comments(first: 100) { %s } } }" % _SWEEP_COMMENT),
    _THREAD % _SWEEP_COMMENT,
    _PULL % ("timelineItems(itemTypes: [LABELED_EVENT], first: 100, after: $after) { pageInfo { hasNextPage "
             "endCursor } nodes { %s } }" % (_LABEL % "LabeledEvent")),
    _PULL % ("timelineItems(itemTypes: [LABELED_EVENT, UNLABELED_EVENT], first: 100, after: $after) { pageInfo { "
             "hasNextPage endCursor } nodes { __typename %s %s } }"
             % (_LABEL % "LabeledEvent", _LABEL % "UnlabeledEvent")),
    "{ node(id: $id) { ... on IssueComment { databaseId: fullDatabaseId createdAt lastEditedAt isMinimized body "
    "author { __typename login } } } }",
    _PULL.replace("headRefOid", "state isDraft isCrossRepository headRefOid")
    % ("reviewThreads(first: 50, after: $after) { pageInfo { hasNextPage endCursor } nodes { id isResolved "
       "comments(first: 100) { %s } } }" % _PRECHECK_COMMENT),
    _THREAD % _PRECHECK_COMMENT,
)
READER_SHAPES = tuple(graphql_root(document) for document in READER_QUERIES)


def _next_link(headers: dict) -> str | None:
    for part in (headers.get("link") or "").split(","):
        match = re.fullmatch(r'\s*<([^>]+)>\s*;\s*rel="next"\s*', part)
        if match:
            return match[1]
    return None


def _resolve(first: str, target: str):
    """`target` resolved against `first` and split, or None when the URL parser rejects it (E5037302323)."""
    try:
        url = urljoin(first, target)
        return url, urlsplit(url)
    except ValueError:
        return None


def _continuation(first: str, page: int, following: str) -> str | None:
    """The `Link: rel="next"` URL if it continues the request `first` started, else None (R7, R8).

    Only `page` may change, and only to `page + 1`: the scheme, host, path and every other query parameter stay
    as requested, so a changed filter or page size can't pass for the same listing. A target the URL parser
    rejects doesn't continue it either.
    """
    resolved = _resolve(first, following)
    if resolved is None:
        return None
    url, parts = resolved
    start = urlsplit(first)
    if parts[:3] != start[:3] or parts.fragment:
        return None
    query = parse_qsl(parts.query, keep_blank_values=True)
    pages = [value for name, value in query if name == "page"]
    if (len(pages) != 1 or not re.fullmatch(r"[1-9][0-9]{0,9}", pages[0]) or int(pages[0]) != page + 1
            or sorted(item for item in query if item[0] != "page")
            != sorted(item for item in parse_qsl(start.query, keep_blank_values=True) if item[0] != "page")):
        return None
    return url


def _later_page(headers: dict, first: str, page: int) -> bool:
    """The `Link` header still advertises a page after `page` of `first` without a usable `rel="next"` (R8).

    Only a listing with no `next` relation in any form, and no `last` page beyond this one, is exhausted: a matching
    prefix of a longer listing can't pass for the whole timeline (E5031496334).
    """
    for part in (headers.get("link") or "").split(","):
        kinds = {kind.lower() for rel in re.findall(r'(?:^|;)\s*rel\s*=\s*"?([^";]*)"?', part) for kind in rel.split()}
        if "next" in kinds:
            return True
        if "last" in kinds:
            target = re.match(r"\s*<([^>]*)>", part)
            resolved = _resolve(first, target[1]) if target else None
            last = _page_number(resolved[0]) if resolved else None
            if last is None or last > page:
                return True
    return False


def _page_number(url: str) -> int | None:
    """The `page` a first request asks for: 1 when it names none, None when it isn't one plain number."""
    pages = [value for name, value in parse_qsl(urlsplit(url).query, keep_blank_values=True) if name == "page"]
    if not pages:
        return 1
    return int(pages[0]) if len(pages) == 1 and re.fullmatch(r"[1-9][0-9]{0,9}", pages[0]) else None


def accepted_fits(header, granted: dict) -> bool:
    """`x-accepted-github-permissions` names only `read` pairs and one set fits the job (R4, Q41, Q46, Q47).

    Sets are `;`-separated, pairs within a set `,`-separated. The header writes `pull_requests` where workflows
    write `pull-requests`; `write` covers `read`; `metadata: read` comes with every `GITHUB_TOKEN`.
    """
    if not isinstance(header, str):
        return False
    sets = []
    for part in header.split(";"):
        names = []
        for pair in part.split(","):
            name, sep, level = (item.strip() for item in pair.partition("="))
            if not sep or level != "read" or not re.fullmatch(r"[a-z_]+", name):
                return False
            names.append(name.replace("_", "-"))
        sets.append(names)
    return any(all(name == "metadata" or granted.get(name) in ("read", "write") for name in names)
               for names in sets)


class Transport:
    """The only path from a reader to GitHub during a run (contracts/transport.md)."""

    def __init__(self, repo: str, pr: int, *, token: str = "", opener: Opener = deadline_opener,
                 api_url: str = API_URL, budget: Budget | None = None):
        if not re.fullmatch(r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+", repo) or type(pr) is not int or pr <= 0:
            raise ValueError("bad input")
        self.repo, self.pr, self.opener = repo, pr, opener
        self.api_url = api_url.rstrip("/")
        self._token = token
        self.stage = ""
        self.records: list[Record] = []
        # Every head a reader's own head read showed (`--jq .head.sha`, the pre-check's `pulls.get`), by stage: head
        # observations too (E5033269766).
        self.heads: list[tuple[str, str]] = []
        self.faults: list[dict] = []
        self.views: dict[tuple[str, str], View] = {}
        self.sent = 0
        self.budget = budget

    # Stage bookkeeping ------------------------------------------------------------------------------------
    def begin_stage(self, stage: str) -> None:
        self.stage = stage
        if self.budget:
            self.budget.begin_stage()
        for source in VIEWS:
            self.views[stage, source] = View(source)

    def view(self, source: str) -> View:
        return self.views.setdefault((self.stage, source), View(source))

    def _fault(self, purpose: str, view: str | None, kind: str, path: str) -> None:
        self.faults.append({"stage": self.stage, "purpose": purpose, "view": view, "kind": kind, "path": path})
        if view:
            self.view(view).faults.add(kind)

    # Allow-list --------------------------------------------------------------------------------------------
    def route(self, method: str, url: str, body: bytes | None = None) -> str:
        """Return the path relative to the API, or refuse before anything is sent."""
        parts, base = urlsplit(url), urlsplit(self.api_url)
        if ((parts.scheme, parts.hostname, parts.port) != (base.scheme, base.hostname, base.port)
                or parts.username or parts.password or parts.fragment or not parts.path.startswith(base.path)):
            raise Refused()
        path = parts.path[len(base.path):] or "/"
        if method == "GET":
            if body:
                raise Refused()
            if path in ("/rate_limit", "/installation/repositories"):
                return path
            prefix = f"/repos/{self.repo}/"
            if not path.startswith(prefix):
                raise Refused()
            rel, pr = path[len(prefix):], self.pr
            allowed = (rf"issues/{pr}/timeline", r"issues/comments/[1-9][0-9]{0,19}", rf"pulls/{pr}",
                       rf"pulls/{pr}/files", r"collaborators/[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})(?:\[bot\])?/permission",
                       r"actions/runs/[1-9][0-9]{0,19}", r"actions/workflows/[A-Za-z0-9._-]{1,100}/runs")
            if not any(re.fullmatch(pattern, rel) for pattern in allowed):
                raise Refused()
            return path
        if method == "POST" and path == "/graphql" and not parts.query:
            self._bind_graphql(check_graphql(body))
            return path
        raise Refused()

    def _bind_graphql(self, request: dict) -> None:
        """A GraphQL request reads only this repository's PR, or a node this stage already read from it (E5033014454).

        Its document must have one of the readers' reviewed shapes (`READER_SHAPES`, E5033704716). The readers'
        `repository(owner: $owner, name: $name) { pullRequest(number: $pr) { ... } }` must name this repository and PR
        through its variables; a `node(id: $id)` lookup, a review thread's later comment page or a
        grouped decision's IssueComment, takes only an ID this stage's own reads returned; the actor query is the one
        reviewed document for label events this stage's GraphQL view returned. Anything else refuses before sending.
        """
        query, variables = request["query"], request.get("variables", {})
        after = variables.get("after")
        if after is not None and not isinstance(after, str):
            raise Refused()
        seen = self._seen()
        if query == ACTOR_QUERY:
            ids = variables.get("ids")
            if (set(variables) != {"ids"} or not isinstance(ids, list) or not 0 < len(ids) <= ACTOR_BATCH
                    or len(set(map(_id_key, ids))) != len(ids)
                    or not all(isinstance(i, str) and i in seen["labels"] for i in ids)):
                raise Refused()
            return
        root = graphql_root(query)
        if len(root) != 1 or root not in READER_SHAPES:
            raise Refused()
        alias, name, arguments, children = root[0]
        owner, repository = self.repo.split("/")
        if (alias is None and name == "repository" and arguments == {"owner": ("$", "owner"), "name": ("$", "name")}
                and children and len(children) == 1):
            alias, name, arguments, children = children[0]
            if (alias is None and name == "pullRequest" and arguments == {"number": ("$", "pr")} and children
                    and set(variables) <= {"owner", "name", "pr", "after"}
                    and isinstance(variables.get("owner"), str) and variables["owner"] == owner
                    and isinstance(variables.get("name"), str) and variables["name"] == repository
                    and type(variables.get("pr")) is int and variables["pr"] == self.pr):
                return
        elif (alias is None and name == "node" and arguments == {"id": ("$", "id")} and children
              and len(children) == 1 and children[0][1] == "..." and children[0][0] in GRAPHQL_NODES
              and children[0][3] and set(variables) <= {"id", "after"}
              and "id" in variables and _id_key(variables["id"]) in seen[GRAPHQL_NODES[children[0][0]]]):
            return
        raise Refused()

    def _seen(self) -> dict:
        """The IDs this stage's reads returned: review threads, commented events and read comments, label events."""
        seen = {"threads": set(), "comments": set(), "labels": set()}
        comment = re.compile(rf"/repos/{re.escape(self.repo)}/issues/comments/[1-9][0-9]*\Z")
        for record in self.records:
            if record.stage != self.stage:
                continue
            if record.method == "POST" and record.path == "/graphql":
                threads = _safe_pull(record.data).get("reviewThreads")
                nodes = threads.get("nodes") if isinstance(threads, dict) else None
                seen["threads"].update(_id_key(n["id"]) for n in (nodes if isinstance(nodes, list) else [])
                                       if isinstance(n, dict) and "id" in n)
                labels = _label_nodes(record.data) if record.view == "graphql" else None
                seen["labels"].update(n["id"] for n in (labels if isinstance(labels, list) else [])
                                      if isinstance(n, dict) and isinstance(n.get("id"), str))
            elif record.method == "GET":
                data = record.data
                events = ([e for e in data if isinstance(e, dict) and e.get("event") == "commented"]
                          if record.view == "rest" and isinstance(data, list)
                          else [data] if isinstance(data, dict) and comment.search(record.path) else [])
                seen["comments"].update(_id_key(e["node_id"]) for e in events if "node_id" in e)
        return seen

    # Sending -----------------------------------------------------------------------------------------------
    def _headers(self, body: bytes | None) -> dict:
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
                   "User-Agent": "review-history-diagnostic"}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        if body is not None:
            headers["Content-Type"] = "application/json"
        return headers

    def _admit(self, purpose: str, path: str) -> float | None:
        """Raise Stop before sending when a cap is reached; return the request's timeout."""
        return self.budget.admit(path) if self.budget else None

    def _observe(self, response: Response, path: str) -> None:
        if self.budget:
            self.budget.observe(response.headers or {}, path)

    def start_run(self, run_id: int) -> dict:
        """The run's first two requests (Q43): rate-limit headroom, then the run record and its deadline."""
        if not self.budget or self.budget.ready or type(run_id) is not int or run_id <= 0:
            raise ValueError("bad input")
        self.budget.run_path = f"/repos/{self.repo}/actions/runs/{run_id}"
        try:
            limits = self.get_json(f"{self.api_url}/rate_limit", purpose="diagnostic")
            rate = {api: {"remaining": int(limits["resources"][key]["remaining"]),
                          "limit": int(limits["resources"][key]["limit"]), "cost": 1}
                    for api, key in (("core", "core"), ("graphql", "graphql"))}
        except (HttpError, ReadUnavailable, KeyError, TypeError, ValueError):
            raise Stop("visibility uncertain", "run") from None
        if any(r["limit"] <= 0 or r["remaining"] < 0 for r in rate.values()):
            raise Stop("visibility uncertain", "run")
        if any(r["remaining"] - r["cost"] < RESERVE * r["limit"] for r in rate.values()):
            raise Stop("rate limit reserve", "run")
        self.budget.rate = rate
        try:
            run = self.get_json(f"{self.api_url}{self.budget.run_path}", purpose="diagnostic")
            self.budget.start(run["created_at"])
        except ReadUnavailable:
            raise Stop("run values missing", "run") from None
        except Stop as stop:
            # At authorization every stop ends the run (Q24).
            raise Stop(stop.reason, "run") from None
        except (HttpError, KeyError, TypeError, ValueError):
            raise Stop("run values missing", "run") from None
        return run

    def _page_slot(self, view: str | None) -> None:
        """Admit one more page of `view`; the view counts as read once its reader requests it (View.read)."""
        if view in VIEWS:
            if self.view(view).pages >= PAGE_CAP:
                raise Stop("page cap")
            self.view(view).read = True

    def send(self, method: str, url: str, body: bytes | None = None, *, purpose: str) -> Response:
        if purpose not in PURPOSES:
            raise ValueError("unknown purpose")
        path = self.route(method, url, body)
        timeout = self._admit(purpose, path)
        try:
            response = self.opener(method, url, self._headers(body), body, timeout)
        except TimeoutError:
            if self.budget:
                raise self.budget.timeout_stop() from None
            raise
        except urllib.error.URLError as err:
            if self.budget and isinstance(err.reason, TimeoutError):
                raise self.budget.timeout_stop() from None
            raise ReadUnavailable() from None
        self.sent += 1
        self._observe(response, path)
        if 300 <= response.status < 400:
            # No redirect is followed, even on the same host: the reader's request is the one observed (R8).
            raise Refused()
        self._check_accepted(response, purpose, path)
        return response

    def _check_accepted(self, response: Response, purpose: str, path: str) -> None:
        """A REST reader or auxiliary read the stage job couldn't make with the same access is `access differs`."""
        if (purpose in ("reader", "auxiliary") and path != "/graphql" and 200 <= response.status < 300
                and self.stage in STAGE_PERMISSIONS
                and not accepted_fits((response.headers or {}).get("x-accepted-github-permissions"),
                                      STAGE_PERMISSIONS[self.stage])):
            self._fault(purpose, None, "access", path)

    def get_json(self, url: str, *, purpose: str, view: str | None = None):
        self._page_slot(view)
        response = self.send("GET", url, purpose=purpose)
        return self._json(response, purpose, view, urlsplit(url).path)

    def _json(self, response: Response, purpose: str, view: str | None, path: str):
        if response.status in (403, 404):
            self._fault(purpose, view, "access", path)
            raise HttpError(response.status)
        if not 200 <= response.status < 300:
            self._fault(purpose, view, "unavailable", path)
            raise HttpError(response.status)
        try:
            return json.loads(response.body)
        except ValueError:
            self._fault(purpose, view, "invalid", path)
            raise HttpError(response.status) from None

    def _record(self, view: str | None, purpose: str, method: str, path: str, data, request: dict | None = None) -> int:
        page = 0
        if view:
            state = self.view(view)
            state.read = True
            state.pages += 1
            page = state.pages
        self.records.append(Record(self.stage, view, page, purpose, method, path, data, request))
        return page

    def rest_pages(self, endpoint: str, *, purpose: str, view: str | None = None) -> list:
        """Follow `Link: rel="next"` page by page on the same request to explicit exhaustion; the `--paginate --slurp`
        shape."""
        return list(self.iter_rest_pages(endpoint, purpose=purpose, view=view))

    def iter_rest_pages(self, endpoint: str, *, purpose: str, view: str | None = None) -> Iterator[list]:
        first = url = f"{self.api_url}/{endpoint}"
        path, page = urlsplit(url).path, _page_number(url)
        while url:
            if page is None:
                self._fault(purpose, view, "partial", path)
                raise HttpError(200)
            self._page_slot(view)
            response = self.send("GET", url, purpose=purpose)
            data = self._json(response, purpose, view, path)
            following = _next_link(response.headers or {})
            if (not isinstance(data, list) or (not data and following)
                    or (not following and _later_page(response.headers or {}, first, page))):
                self._fault(purpose, view, "partial", path)
                raise HttpError(response.status)
            self._record(view, purpose, "GET", path, data)
            # Only the next page of the same request continues the view; a repeated, foreign or altered link
            # leaves it partial before anything more is sent (R8).
            url = _continuation(first, page, following) if following else None
            if following and url is None:
                rejected = _resolve(first, following)
                self._fault(purpose, view, "partial", rejected[1].path if rejected else path)
                raise HttpError(response.status)
            page += 1
            if view and url is None:
                self.view(view).complete = not self.view(view).faults
            yield data

    def graphql(self, query: str, variables: dict, *, purpose: str, view: str | None = None) -> dict:
        body = json.dumps({"query": query, "variables": variables}).encode()
        self._page_slot(view)
        response = self.send("POST", f"{self.api_url}/graphql", body, purpose=purpose)
        data = self._json(response, purpose, view, "/graphql")
        if not isinstance(data, dict):
            self._fault(purpose, view, "invalid", "/graphql")
            raise HttpError(response.status)
        if data.get("errors") and purpose != "enrichment":
            # An actor enrichment's `errors` is a body fault `parse_actors` rejects as an invalid record (Q24).
            self._fault(purpose, view, "access", "/graphql")
        self._record(view, purpose, "POST", "/graphql", data, {"query": query, "variables": variables})
        if view == "graphql":
            self._label_page(data)
        return data

    def _label_page(self, data: dict) -> None:
        """Pagination evidence for the GraphQL label timeline (Q34, Q40); the reader's own checks still apply."""
        state = self.view("graphql")
        try:
            page = data["data"]["repository"]["pullRequest"]["timelineItems"]
            nodes, info = page["nodes"], page["pageInfo"]
            more, cursor = info["hasNextPage"], info.get("endCursor")
        except (AttributeError, KeyError, TypeError):
            state.faults.add("invalid")
            return
        if not isinstance(nodes, list) or not isinstance(more, bool):
            state.faults.add("partial")
            return
        # Only string cursors are ever kept, so a cursor of another type can't repeat one (and can't fail to hash).
        if (isinstance(cursor, str) and cursor in state.cursors) or (more and (not isinstance(cursor, str) or not cursor)) \
                or (not nodes and (more or state.pages > 1)):
            state.faults.add("partial")
        if isinstance(cursor, str):
            state.cursors.add(cursor)
        if not more:
            state.complete = not state.faults

    # The `gh` boundary the Python readers call -------------------------------------------------------------
    def gh_text(self, args: list[str], **_) -> str:
        """Serve the readers' `gh api` calls; refuse every other `gh` use before anything is sent."""
        argv = list(args)
        if not argv or argv[0] != "api":
            raise Refused()
        paginate = slurp = method = False
        jq = None
        raw, typed, positional = {}, {}, []
        rest, index = argv[1:], 0
        while index < len(rest):
            arg = rest[index]
            if arg == "--paginate":
                paginate = True
            elif arg == "--slurp":
                slurp = True
            elif arg in ("--jq", "-q", "-f", "--raw-field", "-F", "--field", "-X", "--method"):
                if index + 1 >= len(rest):
                    raise Refused()
                value = rest[index + 1]
                index += 1
                if arg in ("--jq", "-q"):
                    jq = value
                elif arg in ("-X", "--method"):
                    if value.upper() != "GET":
                        raise Refused()
                    method = True
                else:
                    name, sep, item = value.partition("=")
                    if not sep or not name:
                        raise Refused()
                    if arg in ("-F", "--field"):
                        if item.startswith("@"):
                            raise Refused()
                        typed[name] = item
                    else:
                        raw[name] = item
            elif arg.startswith("-"):
                raise Refused()
            else:
                positional.append(arg)
            index += 1
        if len(positional) != 1:
            raise Refused()
        endpoint = positional[0]
        try:
            if endpoint == "graphql":
                # GraphQL is sent only as POST; an explicit method would ask for something else (E5033496920).
                if method or paginate or slurp or jq is not None or "query" not in raw:
                    raise Refused()
                query = raw.pop("query")
                variables = dict(raw)
                for name, item in typed.items():
                    variables[name] = {"true": True, "false": False, "null": None}.get(
                        item, int(item) if re.fullmatch(r"-?[0-9]+", item) else item)
                purpose, view = self._classify_graphql(query)
                return json.dumps(self.graphql(query, variables, purpose=purpose, view=view))
            if raw or typed or endpoint.startswith("/") or (slurp and not paginate) or (paginate and not slurp):
                raise Refused()
            purpose, view = self._classify_rest(endpoint)
            if jq is not None:
                if jq != ".head.sha" or endpoint != f"repos/{self.repo}/pulls/{self.pr}" or paginate:
                    raise Refused()
                sha = self.get_json(f"{self.api_url}/{endpoint}", purpose=purpose).get("head", {}).get("sha")
                if not isinstance(sha, str):
                    raise HttpError(200)
                self.heads.append((self.stage, sha))
                return sha + "\n"
            if paginate:
                return json.dumps(self.rest_pages(endpoint, purpose=purpose, view=view))
            data = self.get_json(f"{self.api_url}/{endpoint}", purpose=purpose, view=view)
            self._record(view, purpose, "GET", "/" + urlsplit(endpoint).path, data)
            return json.dumps(data)
        except HttpError as err:
            # `gh` exits non-zero on a failed request; the readers catch exactly that.
            raise subprocess.CalledProcessError(1, ["gh", *argv]) from err

    def _classify_rest(self, endpoint: str) -> tuple[str, str | None]:
        path = urlsplit(endpoint).path
        if path == f"repos/{self.repo}/issues/{self.pr}/timeline":
            return "reader", "rest"
        if re.fullmatch(rf"repos/{re.escape(self.repo)}/(?:collaborators/[^/]+/permission|issues/comments/[0-9]+)",
                        path):
            return "auxiliary", None
        return "reader", None

    @staticmethod
    def _classify_graphql(query: str) -> tuple[str, str | None]:
        if "LABELED_EVENT" in query and "timelineItems" in query:
            return "reader", "graphql"
        if "IssueComment" in query:
            return "auxiliary", None
        return "reader", None



# Canonical records and digests (research.md R5, contracts/reviewed-digests.md) ---------------------------------

LOCK_LABEL = "sdd:review-triage"
ALGORITHM = "sha256-canonical-v1"
SCHEMA = "review-history-digests/1"
RECORD_ID = re.compile(r"[A-Za-z0-9_+/=-]{1,128}")
UTC = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")
HEX40, HEX64 = re.compile(r"[0-9a-f]{40}"), re.compile(r"[0-9a-f]{64}")
# The #247 sanitized fixture (tooling/tests/fixtures/185-replay-v1.json) never proves live identities.
FIXTURE_DIGESTS = frozenset({"d323106e281ca5a28ffdb02110defb2980f32fb6dd68170eb1b92259528c4756"})
FIXTURE_VERSIONS = frozenset({"185-replay-v1"})
ACTOR_QUERY = "query($ids: [ID!]!) { nodes(ids: $ids) { ... on LabeledEvent { id actor { ... on Node { id } } } } }"
ACTOR_BATCH = 100


class InvalidRecord(Exception):
    """A record the derivation can't establish: `invalid record` for its view."""


def _utc(value) -> str:
    """The same UTC second the readers compare (triage_sweep._ordered_time without the ordering check)."""
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(Z|[+-]\d\d:\d\d)", value):
        raise InvalidRecord("time")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S%z").astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (ValueError, OverflowError):
        raise InvalidRecord("time") from None


def _id(value) -> str:
    text = str(value) if type(value) is int and value > 0 else value
    if not isinstance(text, str) or not RECORD_ID.fullmatch(text):
        raise InvalidRecord("id")
    return text


def canonical(records: list[dict]) -> str:
    """`sha256-canonical-v1` step 4: sorted-key compact JSON per record, joined with newlines."""
    lines = [json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True) for record in records]
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def digest_view(starts: list[dict], boundaries: list[dict], cutoff: str) -> dict:
    """Digests and counts of one view up to the cut-off; records after it are drift (steps 1-4)."""
    kept = [dict(start, order=index) for index, start in enumerate(s for s in starts if s["utc"] <= cutoff)]
    inside = [b for b in boundaries if b["utc"] <= cutoff]
    ordered = sorted(({k: v for k, v in b.items() if k != "utc"} for b in inside),
                     key=lambda b: (b["thread_id"], b["reply_id"]))
    return {"start_digest": canonical(kept), "boundary_digest": canonical(ordered),
            "boundary_id_digest": canonical([{k: v for k, v in b.items() if k != "eligible"} for b in ordered]),
            "starts": len(kept), "boundaries": len(ordered),
            "drift": len(kept) < len(starts) or len(inside) < len(boundaries)}


class ReferenceRejected(Stop):
    def __init__(self):
        super().__init__("reference rejected", "run")


def _unique(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError("duplicate field")
        data[key] = value
    return data


def load_reference(directory: Path, reference: str, *, repository: str, pr: int) -> dict:
    """The reviewed digest set, validated exactly against contracts/reviewed-digests.md, or a run stop."""
    if not isinstance(reference, str) or not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,63}", reference) \
            or reference in FIXTURE_VERSIONS:
        raise ReferenceRejected()
    try:
        data = json.loads((Path(directory) / f"{reference}.json").read_text(encoding="utf-8"),
                          object_pairs_hook=_unique)
    except (OSError, ValueError):
        raise ReferenceRejected() from None
    top = {"schema", "algorithm", "repository", "pr", "incident", "incident_head", "reference_version", "report",
           "cutoff", "views"}
    view_keys = {"start_digest", "boundary_digest", "boundary_id_digest", "starts", "boundaries"}
    try:
        views = data["views"]
        valid = (isinstance(data, dict) and set(data) == top and data["schema"] == SCHEMA
                 and data["algorithm"] == ALGORITHM and data["repository"] == repository
                 and type(data["pr"]) is int and data["pr"] == pr
                 and isinstance(data["incident"], str) and data["incident"].strip()
                 and isinstance(data["incident_head"], str) and HEX40.fullmatch(data["incident_head"])
                 and data["reference_version"] == reference
                 and isinstance(data["report"], str) and data["report"].strip()
                 and isinstance(data["cutoff"], str) and UTC.fullmatch(data["cutoff"])
                 and isinstance(views, dict) and set(views) == set(VIEWS))
        if valid:
            datetime.strptime(data["cutoff"], "%Y-%m-%dT%H:%M:%SZ")
            for view in views.values():
                valid = valid and isinstance(view, dict) and set(view) == view_keys and all(
                    isinstance(view[k], str) and HEX64.fullmatch(view[k]) and view[k] not in FIXTURE_DIGESTS
                    for k in ("start_digest", "boundary_digest", "boundary_id_digest")) and all(
                    type(view[k]) is int and view[k] >= 0 for k in ("starts", "boundaries"))
    except (KeyError, TypeError, ValueError):
        valid = False
    if not valid or data["report"] in FIXTURE_DIGESTS:
        raise ReferenceRejected()
    return data


def actor_batches(event_ids: list[str]) -> list[list[str]]:
    """The reviewed actor query's batches: at most 100 IDs per request (research.md R1, Q24)."""
    return [event_ids[i:i + ACTOR_BATCH] for i in range(0, len(event_ids), ACTOR_BATCH)]


def parse_actors(response: dict, requested: list[str]) -> dict[str, str]:
    """Map each requested label event to its actor's node ID; any other shape is an invalid record."""
    try:
        nodes = response["data"]["nodes"]
    except (KeyError, TypeError):
        raise InvalidRecord("actor shape") from None
    if response.get("errors") or not isinstance(nodes, list) or len(nodes) != len(requested):
        raise InvalidRecord("actor shape")
    actors = {}
    for node, wanted in zip(nodes, requested):
        if not isinstance(node, dict) or node.get("id") != wanted or set(node) != {"id", "actor"}:
            raise InvalidRecord("actor node")
        actor = node["actor"]
        if not isinstance(actor, dict) or set(actor) != {"id"}:
            raise InvalidRecord("actor")
        actors[wanted] = _id(actor["id"])
    return actors


# The derivation (Q28, Q49-Q54) --------------------------------------------------------------------------------

@dataclass
class Derivation:
    views: dict
    access: bool = False
    threads: list = field(default_factory=list)
    reply_times: set = field(default_factory=set)
    boundaries_known: bool = True
    # A pre-check throw both views' records could explain: `fault source unknown` (R5 Unproven fault source).
    source_unknown: bool = False


def _pull(data) -> dict:
    return data["data"]["repository"]["pullRequest"]


def _thread_pages(records: list[Record]) -> tuple[list, dict]:
    """The recorded review threads, and each thread's later comment pages by thread ID."""
    threads, extra = [], {}
    for record in records:
        if record.method != "POST" or record.purpose != "reader" or not isinstance(record.data, dict):
            continue
        data = record.data.get("data") or {}
        if not isinstance(data, dict) or not isinstance(data.get("repository") or {}, dict):
            raise InvalidRecord("envelope")
        pull = (data.get("repository") or {}).get("pullRequest") or {}
        if "reviewThreads" in pull:
            threads.extend(pull["reviewThreads"]["nodes"])
        node = data.get("node")
        if isinstance(node, dict) and "comments" in node:
            extra.setdefault((record.request or {}).get("variables", {}).get("id"), []).extend(node["comments"]["nodes"])
    return threads, extra


def _js_string(value) -> str | None:
    """JavaScript's `String()` of a recorded JSON scalar; None for a value that can't read as an ID."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and value.is_integer() and abs(value) < 1e21:
        return str(int(value))
    return value if isinstance(value, str) else None


def _untyped_thread_site(records: list[Record]) -> bool:
    """Whether the first thread value the pre-check fails on is one it throws on without a category of its own.

    The script's thread loop names a bad thread, order, body or URL; it throws untyped on a comment's time or
    identity, a comment that isn't an object, or a thread with no comments (research.md R5, Q77).
    """
    try:
        threads, extra = _thread_pages(records)
    except (InvalidRecord, KeyError, TypeError, AttributeError):
        return True
    thread_ids, comment_ids = set(), set()
    for thread in threads:
        if not isinstance(thread, dict):
            return thread is None
        tid = thread.get("id")
        if (not isinstance(tid, str) or not re.fullmatch(r"[A-Za-z0-9_+/=-]+", tid) or tid in thread_ids
                or not isinstance(thread.get("isResolved"), bool)):
            return False
        thread_ids.add(tid)
        try:
            comments = list(thread["comments"]["nodes"]) + extra.get(tid, [])
        except (KeyError, TypeError):
            return True
        previous = ""
        for comment in comments:
            if not isinstance(comment, dict):
                return True
            try:
                created = _utc(comment.get("createdAt"))
            except InvalidRecord:
                return True
            cid = _js_string(comment.get("databaseId"))
            if cid is None or not re.fullmatch(r"[1-9][0-9]*", cid) or cid in comment_ids:
                return True
            comment_ids.add(cid)
            if (created < previous or not isinstance(comment.get("body"), str)
                    or not isinstance(comment.get("url"), str) or not comment["url"]):
                return False
            previous = created
        if not comments:
            return True
    return False


def _threads(records: list[Record]) -> list[dict]:
    """Review threads as the Python reader holds them, from the recorded thread and comment pages."""
    threads, extra = _thread_pages(records)
    shaped, thread_ids, comment_ids = [], set(), set()
    for thread in threads:
        thread_id = _id(thread["id"])
        if thread_id in thread_ids or not isinstance(thread["isResolved"], bool):
            raise InvalidRecord("thread")
        thread_ids.add(thread_id)
        comments, previous = [], ""
        for comment in list(thread["comments"]["nodes"]) + extra.get(thread["id"], []):
            if not isinstance(comment, dict):
                raise InvalidRecord("comment")
            comment = dict(comment)
            if isinstance(comment.get("databaseId"), str) and comment["databaseId"].isdigit():
                comment["databaseId"] = int(comment["databaseId"])
            cid = comment.get("databaseId")
            if (type(cid) is not int or cid <= 0 or cid in comment_ids or not isinstance(comment.get("body"), str)
                    or not isinstance(comment.get("url"), str) or not comment["url"]):
                raise InvalidRecord("comment")
            comment_ids.add(cid)
            comment["createdAt"] = _utc(comment.get("createdAt"))
            # The readers' own rule: a thread's comments never go back in time (Q49).
            if comment["createdAt"] < previous:
                raise InvalidRecord("comment order")
            previous = comment["createdAt"]
            comments.append(comment)
        if not comments:
            raise InvalidRecord("missing comments")
        shaped.append(dict(thread, comments=comments))
    return shaped


class _Read(dict):
    """A recorded value that notes its view when the reader dereferences a key it lacks (R5, Q63)."""

    def __init__(self, value: dict, view: str, missing: list, reached: list | None = None):
        super().__init__(value)
        self.view, self.missing, self.reached = view, missing, reached if reached is not None else []

    def __missing__(self, key):
        self.missing.append(self.view)
        raise KeyError(key)

    def __getitem__(self, key):
        self.reached.append(self.view)
        return super().__getitem__(key)

    def get(self, key, default=None):
        # The view of the value the reader read last: a method it then calls on a wrong shape fails there (T019).
        self.reached.append(self.view)
        return super().get(key, default)


class _Undefined(dict):
    """A pre-check node whose missing key reads as JavaScript's `undefined`: it equals nothing, so `groupSource`'s
    `!==` comparisons reject the source instead of throwing (R5, Q63)."""

    def __missing__(self, key):
        return object()


def _id_key(value):
    """A recorded ID as a lookup key: a malformed `node_id` can be a list or an object, which can't be hashed."""
    return ("json", json.dumps(value, sort_keys=True)) if isinstance(value, (list, dict)) else value


def _accepted_comments(records: list[Record]) -> list[tuple[Record, Record]]:
    """Each comment the pre-check accepted, with the node read that followed it.

    `groupSource` reads a comment's node only after its own checks accept that comment, so the read's order names the
    comment; its `node_id` alone doesn't, because a rejected comment can carry an accepted one's (E5025010589).
    """
    accepted, comment = [], None
    for record in records:
        if record.purpose != "auxiliary":
            continue
        if record.method == "GET" and "/issues/comments/" in record.path:
            comment = record
        elif record.path == "/graphql" and comment is not None:
            if isinstance(comment.data, dict) and (record.request or {}).get("variables", {}).get("id") \
                    == comment.data.get("node_id"):
                accepted.append((comment, record))
            comment = None
    return accepted


def _check_auxiliary(records: list[Record], views: dict, reader, stage: str = "", thrown: bool = False,
                     sites: set | None = None) -> bool:
    """Access checks, then the shape faults the stage's own reader reaches (research.md R5, Q54, Q63).

    A value the reader rejects without throwing isn't a fault; returns whether access differs. A thrown run's
    possible throw sites on a source are added to `sites`.
    """
    sites = set() if sites is None else sites
    access = False
    reads = [r for r in records if r.purpose in ("reader", "auxiliary")]
    for record in records:
        if record.purpose != "auxiliary":
            continue
        if record.path == "/graphql":
            data = record.data if isinstance(record.data, dict) else {}
            envelope = data.get("data")
            if data.get("errors"):
                access = True
            elif not isinstance(envelope, dict) or (stage != "precheck" and "node" not in envelope):
                # `const { node }` and `data["node"]` throw on a missing envelope; the script reads no node as `!node`.
                views["graphql"].faults.add("invalid")
            elif "node" in envelope and envelope["node"] is None:
                access = True
            elif isinstance(envelope.get("node"), dict) and "author" in envelope["node"] \
                    and _hidden(envelope["node"]["author"]):
                access = True
        elif record.path.endswith("/permission"):
            data = record.data if isinstance(record.data, dict) else {}
            roles = [data.get("permission"), data.get("role_name")]
            grants = {role in reader.WRITE_ROLES for role in roles
                      if isinstance(role, str) and (role in reader.WRITE_ROLES or role in reader.NON_WRITE_ROLES)}
            if len(grants) != 1:
                access = True
        elif "/issues/comments/" in record.path:
            data = record.data
            if data is None:
                views["rest"].faults.add("invalid")
                continue
            if not isinstance(data, dict):
                continue
            user = data.get("user")
            if not isinstance(user, dict) or user.get("login") in (None, "", "ghost"):
                access = True
                continue
            # The script threw while reading this source when its run failed with this read, or the source's node
            # read, as its last: `.toLowerCase()` on a non-string login, then `stamp()` on `created_at`. It reaches
            # `stamp()` only past `const { node }` and `!node` on an object node: a node read it throws on or rejects
            # there is the record it stopped at, not this source (E5034153418).
            last = reads[-1] if reads else None
            if not thrown or last is None:
                continue
            node_read = any(comment is record and node is last for comment, node in _accepted_comments(records))
            envelope = last.data.get("data") if isinstance(last.data, dict) else None
            if last is record and not isinstance(user["login"], str):
                views["rest"].faults.add("invalid")
                sites.add("rest")
            elif node_read and isinstance(envelope, dict) and isinstance(envelope.get("node"), dict) \
                    and data.get("updated_at") == data.get("created_at"):
                try:
                    _utc(data.get("created_at"))
                except InvalidRecord:
                    views["rest"].faults.add("invalid")
                    sites.add("rest")
    return access


@contextmanager
def _replayed_permissions(reader, records: list[Record]):
    """Serve the reader's own permission rule from the recorded responses; nothing is sent."""
    bodies = {r.path: r.data for r in records if r.purpose == "auxiliary" and r.path.endswith("/permission")}
    unrecorded = []

    def gh_text(args, **_):
        path = "/" + args[-1] if args and args[0] == "api" and len(args) == 2 else ""
        if path not in bodies:
            unrecorded.append(path)
            raise subprocess.CalledProcessError(1, ["gh", *args])
        return json.dumps(bodies[path])
    with mock.patch.object(reader, "gh_text", side_effect=gh_text):
        yield unrecorded


def _safe_pull(data) -> dict:
    try:
        pull = _pull(data)
    except (KeyError, TypeError):
        return {}
    return pull if isinstance(pull, dict) else {}


def _label_nodes(data):
    """A recorded label timeline page's `nodes`, or None when its envelope isn't an object."""
    items = _safe_pull(data).get("timelineItems")
    return items.get("nodes") if isinstance(items, dict) else None


def _starts(view: str, records: list[Record], actors: dict | None, state: View) -> list[dict]:
    starts = []
    if view == "rest":
        items, seen = [], set()
        for record in (r for r in records if r.view == "rest"):
            if not record.data:
                state.faults.add("partial")
            for event in record.data:
                if (not isinstance(event, dict) or not isinstance(event.get("event"), str) or not event["event"]
                        or (event.get("id") is not None and type(event["id"]) not in (int, str))):
                    state.faults.add("invalid")
                    continue
                if event.get("id") is not None:
                    key = (event["event"], event["id"])
                    if key in seen:
                        state.faults.add("duplicate")
                    seen.add(key)
                items.append(event)
        candidates = [(e, e.get("id"), e["actor"].get("id") if isinstance(e.get("actor"), dict) else None,
                       e.get("created_at"))
                      for e in items if e.get("event") == "labeled"]
    else:
        items = []
        for record in (r for r in records if r.view == "graphql"):
            nodes = _label_nodes(record.data)
            if not isinstance(nodes, list):
                state.faults.add("invalid")
                continue
            for node in nodes:
                if not isinstance(node, dict) or not isinstance(node.get("id"), str) or not node["id"]:
                    state.faults.add("invalid")
                else:
                    items.append(node)
        ids = [n["id"] for n in items]
        if len(ids) != len(set(ids)):
            state.faults.add("duplicate")
        candidates = [(n, n.get("id"), (actors or {}).get(n.get("id")), n.get("createdAt")) for n in items]
    previous = ""
    for item, event_id, actor_id, created in candidates:
        label = item.get("label")
        if not isinstance(label, dict) or not isinstance(label.get("name"), str) or not label["name"]:
            state.faults.add("invalid")
            continue
        try:
            stamp = _utc(created)
            if stamp < previous:
                state.faults.add("ambiguous")
            previous = stamp
            state.labels.append(stamp)
            if label["name"] != LOCK_LABEL:
                continue
            event = _id(event_id)
            state.locks += 1
            starts.append({"event_id": event, "actor_id": _id(actor_id), "action": "labeled",
                           "label": label["name"], "utc": stamp, "order": len(starts), "eligible": True})
        except InvalidRecord:
            state.faults.add("invalid")
    seconds = [s["utc"] for s in starts]
    if len({s["event_id"] for s in starts}) != len(starts):
        state.faults.add("duplicate")
    elif len(seconds) != len(set(seconds)) or any(b < a for a, b in zip(seconds, seconds[1:])):
        state.faults.add("ambiguous")
    return starts


def _boundary_pairs(reader, thread: dict, replies: list[dict], decides) -> dict:
    """Keep the instruction and reply that make each of the reader's two boundary rules sensitive."""
    pairs = {}
    decision = reader.awaited_decision(thread, decides, [""])
    if decision and decision["createdAt"] <= replies[-1]["createdAt"]:
        pairs[replies[-1]["databaseId"]] = (decision, replies[-1])
    escalation = next((reply for reply in reversed(replies) if reader.ESCALATION.match(reply["body"])), None)
    if escalation and (reader.pending_escalation(thread, decides, [""])
                       != reader.pending_escalation(thread, decides, [escalation["createdAt"]])):
        decision = reader._newest_decision(thread["comments"], "", decides)
        pairs[escalation["databaseId"]] = (decision, escalation)
    return pairs


def _boundaries(reader, threads: list[dict], decides, starts: list[dict], state: View) -> tuple[list[dict], set]:
    boundaries, eligible_times = [], set()
    for thread in threads:
        if not thread.get("isResolved"):
            continue
        replies = [c for c in thread["comments"][1:] if reader.is_triage_reply(c)]
        if not replies:
            continue
        real = _boundary_pairs(reader, thread, replies, decides)
        # A hypothetical boundary is ineligible; it can't replace the actual instruction for the same reply.
        candidates = _boundary_pairs(reader, thread, replies, lambda login: True) | real
        eligible_times.update(reply["createdAt"] for _, reply in real.values())
        for reply_id, (instruction, reply) in sorted(candidates.items(), key=lambda item: item[1][1]["createdAt"]):
            at = reply["createdAt"]
            prior = [s for s in starts if s["utc"] <= at]
            try:
                if not prior or not instruction:
                    raise InvalidRecord("boundary")
                boundaries.append({"thread_id": _id(thread["id"]), "instruction_id": _id(instruction["databaseId"]),
                                   "reply_id": _id(reply_id), "start_event_id": prior[-1]["event_id"],
                                   "eligible": reply_id in real, "utc": at})
            except InvalidRecord:
                state.faults.add("invalid")
    return boundaries, eligible_times


def _null_element(nodes) -> bool:
    """A connection's `nodes` holding an explicit `null`: a node GitHub didn't show the reader (Q21, Q24)."""
    return isinstance(nodes, list) and any(node is None for node in nodes)


def _thread_page_faults(records: list[Record]) -> set:
    """Review-thread pages that don't hold a whole, advancing page; the reader's own page reads (Q50).

    `access` marks a `null` continuation node or connection element, an access difference on a reader read
    (FR-002, Q21, Q24), not a view fault.
    """
    faults, seen = set(), {}

    def page_nodes(page, cursors):
        try:
            nodes, more, cursor = page["nodes"], page["pageInfo"]["hasNextPage"], page["pageInfo"].get("endCursor")
        except (KeyError, TypeError, AttributeError):
            faults.add("invalid")
            return []
        if _null_element(nodes):
            faults.add("access")
        if (not isinstance(nodes, list) or not isinstance(more, bool) or (not nodes and (cursors or more))
                or (isinstance(cursor, str) and cursor in cursors)
                or (more and (not isinstance(cursor, str) or not cursor))):
            faults.add("partial")
            return []
        if more:
            cursors.add(cursor)
        return nodes

    for record in records:
        if record.purpose != "reader" or record.view or record.path != "/graphql":
            continue
        query = (record.request or {}).get("query", "")
        if "reviewThreads" in query:
            for thread in page_nodes(_safe_pull(record.data).get("reviewThreads"), seen.setdefault(None, set())):
                if isinstance(thread, dict) and isinstance(thread.get("id"), str):
                    page_nodes(thread.get("comments"), seen.setdefault(thread["id"], set()))
        elif "on PullRequestReviewThread" in query:
            data = record.data.get("data")
            node = data.get("node", False) if isinstance(data, dict) else False
            if node is None:
                faults.add("access")
            elif not isinstance(node, dict):
                # The reader indexes the envelope and node: any other shape is its invalid review data (E5024498959).
                faults.add("invalid")
            else:
                page_nodes(node.get("comments"), seen.setdefault(record.request["variables"].get("id"), set()))
    return faults


def derive(transport: Transport, stage: str, reader, *, actors: dict | None = None,
           thrown: bool = False) -> Derivation:
    """One reviewed derivation of #215's and #241's rules over the pages the transport recorded.

    The reader module's own functions decide grouped completions, decisions and boundaries; this only feeds
    them the recorded responses and canonicalizes the result. Nothing is sent.
    """
    records = [r for r in transport.records if r.stage == stage]
    views = {}
    for source in VIEWS:
        seen = transport.views.get((stage, source), View(source))
        views[source] = View(source, read=seen.read, pages=seen.pages, complete=seen.complete,
                             faults=set(seen.faults))
    before = {source: set(views[source].faults) for source in VIEWS}
    sites = set()
    access = _check_auxiliary(records, views, reader, stage, thrown, sites)
    missing, reached = [], []
    nodes = {_id_key(r.request["variables"]["id"]): r.data["data"].get("node") for r in records
             if r.purpose == "auxiliary" and r.path == "/graphql" and r.request
             and isinstance(r.data, dict) and isinstance(r.data.get("data"), dict)
             and (stage == "precheck" or "node" in r.data["data"])}
    read = {_id_key((r.request or {}).get("variables", {}).get("id")) for r in records
            if r.purpose == "auxiliary" and r.path == "/graphql"}
    if stage == "precheck":
        # `groupSource` rejects a node that isn't an object without throwing (R5, Q63).
        nodes = {key: _Undefined(node) if isinstance(node, dict) else None for key, node in nodes.items()}
    else:
        # `original_response` indexes any truthy node, so another shape reaches the reader as it was recorded.
        nodes = {key: _Read(node, "graphql", missing, reached) if isinstance(node, dict) else node
                 for key, node in nodes.items()}
    timeline = [_Read(e, "rest", missing, reached) if isinstance(e, dict) else e for r in records
                if r.view == "rest" for e in r.data]
    if stage == "precheck":
        # The script reads a grouped decision's source with `getComment`, never from the REST timeline, and reads
        # its node only once its own `groupSource` checks accepted the comment: only those are replayed (R5, Q63).
        timeline = [e for e in timeline if not (isinstance(e, dict) and e.get("event") == "commented")]
        timeline += [_Read(dict(r.data, event="commented"), "rest", missing, reached)
                     for r, _ in _accepted_comments(records) if _id_key(r.data.get("node_id")) in nodes]

    def graphql(query, **variables):
        key = _id_key(variables.get("id"))
        if key not in nodes:
            if key in read:
                missing.append("graphql")
            raise subprocess.CalledProcessError(1, ["gh", "api", "graphql"])
        return {"node": nodes[key]}

    # A `null` element in the reader's own label connection is an access difference, not a label fault (E5038400414).
    access = access or any(r.purpose == "reader" and r.view == "graphql" and _null_element(_label_nodes(r.data))
                           for r in records)
    derivation = Derivation(views, access)
    # A throw on the source the script may have stopped at, or on a later thread value it may have read on to: with
    # no transport fault to name either, the records can't tell which (research.md R5, Q76, Q77).
    derivation.source_unknown = (thrown and "rest" in sites and _untyped_thread_site(records)
                                 and not any(f["stage"] == stage and f["purpose"] != "diagnostic"
                                             for f in transport.faults))
    # Boundaries rest on the auxiliary reads; a body fault there leaves them undetermined in both views (Q54).
    derivation.boundaries_known = all(views[source].faults == before[source] for source in VIEWS)
    starts = {source: _starts(source, records, actors, views[source]) for source in VIEWS if views[source].pages}
    for source, found in starts.items():
        views[source].starts = found
    page_faults = _thread_page_faults(records)
    if page_faults:
        derivation.access |= "access" in page_faults
        views["graphql"].faults |= page_faults - {"access"}
        derivation.boundaries_known = False
        return derivation
    try:
        derivation.threads = _threads(records)
    except (InvalidRecord, KeyError, TypeError):
        views["graphql"].faults.add("invalid")
        derivation.boundaries_known = False
        return derivation

    def unknown(err=None):
        if str(err) in ACCESS_CATEGORIES or (isinstance(err, reader.PermissionUnavailable) and not unrecorded):
            derivation.access = True
        elif err is not None and not isinstance(err, reader.PermissionUnavailable):
            views["graphql"].faults.add("invalid")
        derivation.boundaries_known = False

    def shape_fault():
        # A reader method called on a reached value of the wrong shape fails there: the fault belongs to that value's
        # view, as the reader reports `review data unavailable or invalid` (T019). The pre-check's
        # `c.author?.__typename` reads a review comment's other author shape as missing: its access category (R5).
        view = reached[-1] if reached else "rest"
        if stage == "precheck" and view == "graphql":
            derivation.access = True
        else:
            views[view].faults.add("invalid")
        derivation.boundaries_known = False
    replay = [dict(thread, comments=[_Read(c, "graphql", missing, reached) for c in thread["comments"]])
              for thread in derivation.threads]
    with _replayed_permissions(reader, records) as unrecorded, mock.patch.dict(os.environ, {"GITHUB_SERVER_URL": os.environ.get(
            "GITHUB_SERVER_URL", "https://github.com")}):
        decides = reader.decision_checker(transport.repo)
        try:
            threads = reader.with_group_history(transport.repo, transport.pr, replay, timeline, decides,
                                                graphql=graphql)
        except (reader.PermissionUnavailable, reader.HistoryIncomplete) as err:
            unknown(err)
            return derivation
        except AttributeError:
            # `triage_decisions.parse` calls `.get` on a source's `user`, `is_triage_reply` on a reply's `author`.
            shape_fault()
            threads = replay
        except (subprocess.CalledProcessError, KeyError, TypeError, ValueError, StopIteration, OverflowError):
            views[missing[-1] if missing else "rest" if not nodes else "graphql"].faults.add("invalid")
            derivation.boundaries_known = False
            threads = replay
        derivation.threads = threads
        for source in starts:
            try:
                boundaries, times = _boundaries(reader, threads, decides, starts[source], views[source])
            except (reader.PermissionUnavailable, reader.HistoryIncomplete) as err:
                unknown(err)
                boundaries, times = [], set()
            except AttributeError:
                # `is_triage_reply` and `_newest_decision` call `.get` on a review comment's `author`.
                shape_fault()
                boundaries, times = [], set()
            views[source].boundaries = boundaries
            derivation.reply_times |= times
    return derivation



# Gates and sweep stage runners (research.md R1, R2, R5, R6; data-model.md Stage binding) ------------------------

READER_ARGV = {"gates": ["triage_sweep.py", "--count-review-threads"], "sweep": ["triage_sweep.py", "--sweep-one"]}
FILES_LIMIT = 3000
# research.md R5's category table: the views whose fault class a reader category needs the derivation to show.
CATEGORY_VIEWS = {
    "missing round start": VIEWS, "round starts disagree": VIEWS, "review history out of order": VIEWS,
    "missing label identity": VIEWS, "invalid review history time": VIEWS,
    "review data unavailable or invalid": VIEWS,
    "missing timeline page": ("rest",), "repeated timeline event": ("rest",), "invalid timeline event": ("rest",),
    "invalid label history": ("rest",),
    "invalid label event identity": ("graphql",), "repeated review history cursor": ("graphql",),
    "review history cursor did not advance": ("graphql",), "missing review history page": ("graphql",),
    "invalid review history page": ("graphql",), "invalid review thread": ("graphql",),
    "invalid review comment": ("graphql",), "missing review comments": ("graphql",),
}
ACCESS_CATEGORIES = frozenset({"partial review history response", "missing triage reply author",
                               "missing decision author", "permission unavailable"})
HEAD_CATEGORIES = frozenset({"PR head changed", "missing PR head"})
START_CATEGORIES = frozenset({"missing round start", "round starts disagree"})
FAULT_REASON = (("partial", "partial page"), ("unavailable", "partial page"), ("duplicate", "duplicate event"),
                ("ambiguous", "ambiguous order"), ("invalid", "invalid record"))
BINDING = ("scope", "revision", "reader_digest", "identity", "access", "decision")


@dataclass
class Evidence:
    """What the derivation shows, by outcome class: faulted views, an access difference, a head change, and
    the views whose derived starts differ from the reviewed ones."""
    views: dict
    access: bool
    head: bool
    starts: dict = field(default_factory=dict)


@dataclass
class StageResult:
    stage: str
    outcome: str
    reason: str
    binding: dict
    counts: dict = field(default_factory=dict)
    observed: tuple | None = None


def decision_agrees(category: str, evidence: Evidence, table: dict = CATEGORY_VIEWS) -> bool:
    """research.md R5: the reader's fail-closed category and the derivation agree by outcome class (Q40, Q49)."""
    if category in ACCESS_CATEGORIES:
        return evidence.access
    if category in HEAD_CATEGORIES:
        return evidence.head
    if category == "review data unavailable or invalid" and evidence.access:
        return True
    shown = evidence.starts if category in START_CATEGORIES else evidence.views
    return any(shown.get(view) for view in table.get(category, ()))


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _live_pull(transport: Transport) -> dict:
    """The diagnostic's own `pulls/{pr}` read during a stage; unreadable stops only the stage (R4)."""
    try:
        pull = transport.get_json(f"{transport.api_url}/repos/{transport.repo}/pulls/{transport.pr}",
                                  purpose="diagnostic")
        head = pull["head"]["sha"]
    except (HttpError, KeyError, TypeError):
        raise Stop("visibility uncertain") from None
    if not isinstance(head, str) or not HEX40.fullmatch(head):
        raise Stop("visibility uncertain")
    return pull


def _gates_ran_pr_code(transport: Transport, pull: dict) -> bool:
    """Gates loads the PR's scripts when its three-dot diff touches `tooling/ci` (R1, Q30).

    Only a listing that holds exactly the bound PR's `changed_files`, each under a distinct current filename, shows
    the whole diff.
    """
    total = pull.get("changed_files")
    if type(total) is not int or total < 0:
        return True
    try:
        pages = transport.rest_pages(f"repos/{transport.repo}/pulls/{transport.pr}/files?per_page=100",
                                     purpose="diagnostic")
    except (HttpError, ReadUnavailable):
        return True
    files = [entry for page in pages for entry in page]
    if len(files) >= FILES_LIMIT or len(files) != total:
        return True
    # A repeated current filename, on one page or across pages, could fill the total while a file goes unlisted.
    listed = set()
    for entry in files:
        if not isinstance(entry, dict):
            return True
        names = [entry.get("filename")]
        # GitHub leaves the prior name out unless there is one, so a present unreadable one, or a rename without
        # one, could hide a path under `tooling/ci/`.
        if "previous_filename" in entry or entry.get("status") == "renamed":
            names.append(entry.get("previous_filename"))
        if any(not isinstance(name, str) or not name or name.startswith("tooling/ci/") for name in names):
            return True
        if names[0] in listed:
            return True
        listed.add(names[0])
    return False


def _actors(transport: Transport) -> dict:
    """The reviewed `nodes(ids:)` query for the label events the stage's reader returned (R1, Q16, Q24)."""
    ids = []
    for record in transport.records:
        if record.stage != transport.stage or record.view != "graphql":
            continue
        nodes = _label_nodes(record.data)
        ids += [n["id"] for n in (nodes if isinstance(nodes, list) else []) if isinstance(n, dict)
                and isinstance(n.get("id"), str)]
    actors = {}
    for batch in actor_batches(list(dict.fromkeys(ids))):
        try:
            actors.update(parse_actors(transport.graphql(ACTOR_QUERY, {"ids": batch}, purpose="enrichment"), batch))
        except HttpError:
            if not any(f["stage"] == transport.stage and f["purpose"] == "enrichment" and f["kind"] == "access"
                       for f in transport.faults):
                transport.view("graphql").faults.add("invalid")
        except InvalidRecord:
            transport.view("graphql").faults.add("invalid")
    return actors


def _hidden(user) -> bool:
    return not isinstance(user, dict) or not isinstance(user.get("login"), str) or user["login"] in ("", "ghost")


def _access_differs(transport: Transport, stage: str, derivation: Derivation) -> bool:
    """A reader, auxiliary or actor read GitHub didn't fully show (R4, Q21, Q24, Q48, Q54)."""
    if derivation.access or any(f["stage"] == stage and f["kind"] == "access" and f["purpose"] != "diagnostic"
                                for f in transport.faults):
        return True
    for record in transport.records:
        if record.stage == stage and record.view == "rest":
            if any(isinstance(e, dict) and e.get("event") == "labeled" and _hidden(e.get("actor")) for e in record.data):
                return True
    return any(_hidden(comment.get("author")) for thread in derivation.threads for comment in thread["comments"])


def _thread_faults(transport: Transport, stage: str) -> set:
    """Review-thread and auxiliary faults, assigned to their view (Q50, Q54); none counts as a page."""
    faults = {"rest": set(), "graphql": set()}
    for fault in transport.faults:
        if fault["stage"] != stage or fault["view"] or fault["kind"] == "access" or fault["purpose"] == "diagnostic":
            continue
        if fault["path"] == "/graphql":
            faults["graphql"].add(fault["kind"])
        elif "/issues/comments/" in fault["path"]:
            faults["rest"].add(fault["kind"])
    return faults


def _view_reason(view: View, faults: set, compared: dict | None, reviewed: dict) -> str:
    kinds = view.faults | faults
    for kind, reason in FAULT_REASON:
        if kind in kinds:
            return reason
    if view.read and not view.complete:
        return "partial page"
    if compared is not None:
        if (compared["starts"], compared["boundaries"]) != (reviewed["starts"], reviewed["boundaries"]):
            return "count mismatch"
        if any(compared[k] != reviewed[k] for k in ("start_digest", "boundary_digest", "boundary_id_digest")):
            return "digest mismatch"
    return ""


def _starts_differ(view: View, digests: dict) -> bool:
    """R5: the view's derived starts differ from the reviewed ones, whatever its boundaries show."""
    if not view.pages:
        return False
    seen, reviewed = digest_view(view.starts, [], digests["cutoff"]), digests["views"][view.source]
    return (seen["starts"], seen["start_digest"]) != (reviewed["starts"], reviewed["start_digest"])


def _drift(view: View, cutoff: str) -> bool:
    """A record after the cut-off on the pages the reader fetched: a derived start or boundary, or any valid label
    event, lock start or not, outside the digests (E5031496338, E5032502038)."""
    return bool(view.pages) and (digest_view(view.starts, view.boundaries, cutoff)["drift"]
                                 or any(stamp > cutoff for stamp in view.labels))


def classify(transport: Transport, stage: str, reader, derivation: Derivation, digests: dict, *, category: str,
             reader_times: set | None, live_head: str, head_changed: bool, binding: dict,
             input_changed: bool = False, decided: bool | None = None,
             table: dict = CATEGORY_VIEWS) -> tuple[str, str]:
    """research.md R6 from the bound stage onward: access, decision, observation, skip, eligibility, views."""
    extra = _thread_faults(transport, stage)
    compared, reasons = {}, {}
    for source in VIEWS:
        view = derivation.views[source]
        compared[source] = (digest_view(view.starts, view.boundaries, digests["cutoff"])
                            if view.pages and derivation.boundaries_known else None)
        reasons[source] = _view_reason(view, extra[source], compared[source], digests["views"][source])
    if _access_differs(transport, stage, derivation):
        return "equivalence not established", "access differs"
    binding["access"] = "demonstrated"
    # Every head the stage saw: the outer samples, the readers' GraphQL `headRefOid` and their own head reads,
    # so a head that differs only between two equal outer samples still counts (E5033269766).
    head = head_changed or any(r.stage == stage and r.path == "/graphql" and r.purpose == "reader"
                               and _safe_pull(r.data).get("headRefOid") not in (None, live_head)
                               for r in transport.records) \
        or any(seen != live_head for at, seen in transport.heads if at == stage)
    evidence = Evidence({source: bool(reasons[source]) for source in VIEWS}, False, head,
                        {source: bool(reasons[source]) and _starts_differ(derivation.views[source], digests)
                         for source in VIEWS})
    if category:
        agrees = decision_agrees(category, evidence, table)
    else:
        agrees = decided if decided is not None else reader_times == derivation.reply_times
    if not agrees:
        return "equivalence not established", "reader decision differs"
    binding["decision"] = "demonstrated"
    if head:
        return "observation changed", "head changed"
    if input_changed:
        return "observation changed", "input changed"
    # Drift rests on the records already derived, whether or not the full boundary digests could be (E5031496338).
    if any(_drift(derivation.views[s], digests["cutoff"]) for s in VIEWS):
        return "observation changed", "drift"
    if not category and any(not derivation.views[s].read and not reasons[s] for s in VIEWS):
        return "source skipped", "not read"
    if live_head != digests["incident_head"]:
        for source in VIEWS:
            c, r = compared[source], digests["views"][source]
            view = derivation.views[source]
            if (c and view.complete and not (view.faults | extra[source]) and c["start_digest"] == r["start_digest"]
                    and c["boundary_id_digest"] == r["boundary_id_digest"]
                    and (c["starts"], c["boundaries"]) == (r["starts"], r["boundaries"])
                    and c["boundary_digest"] != r["boundary_digest"]):
                return "equivalence not established", "eligibility at later head"
    if derivation.source_unknown:
        return "equivalence not established", "fault source unknown"
    if reasons["rest"]:
        return "rest incomplete", reasons["rest"]
    if reasons["graphql"]:
        return "graphql inconsistent", reasons["graphql"]
    return "agree", "none"


def _counts(derivation: Derivation, digests: dict) -> dict:
    counts = {}
    for source in VIEWS:
        view, reviewed = derivation.views[source], digests["views"][source]
        if view.pages:
            seen = digest_view(view.starts, view.boundaries, digests["cutoff"])
            counts[source] = (seen["starts"], reviewed["starts"], seen["boundaries"], reviewed["boundaries"])
        elif view.read:
            # Requested but no page recorded: the reviewed counts with no observed count (FR-003).
            counts[source] = (None, reviewed["starts"], None, reviewed["boundaries"])
    return counts


def _attempted(transport: Transport, stage: str, digests: dict) -> dict:
    """A stopped stage's requested views: the reviewed counts with no observed count, nothing read again (FR-003)."""
    counts = {}
    for source in VIEWS:
        view = transport.views.get((stage, source))
        if view is not None and view.read:
            reviewed = digests["views"][source]
            counts[source] = (None, reviewed["starts"], None, reviewed["boundaries"])
    return counts


def run_python_stage(transport: Transport, stage: str, reader, digests: dict, *, approved_head: str, revision: str,
                     pinned_digest: str, identify: Callable[[Transport], bool], clock: Callable[[], str] = _utc_now,
                     unchanged: Callable[[], bool] = lambda: True) -> StageResult:
    """Run one Python Level 1 stage (gates or sweep) through the read-only transport; exactly one outcome.

    `unchanged` reports whether the digest file and dispatch inputs still hold what the run bound (R6).
    A stage-scope stop ends only this stage; a run-scope stop propagates to the run.
    """
    if stage not in READER_ARGV:
        raise ValueError("unknown stage")
    binding = dict.fromkeys(BINDING, "unknown")
    transport.begin_stage(stage)
    started = clock()

    def result(outcome, reason, counts=None):
        return StageResult(stage, outcome, reason, binding, counts or {}, (started, clock()))
    try:
        found = _python_stage(transport, stage, reader, digests, binding, result, approved_head=approved_head,
                              revision=revision, pinned_digest=pinned_digest, identify=identify, unchanged=unchanged)
    except Stop as stop:
        if stop.scope == "run":
            raise
        found = result("stopped", stop.reason, _attempted(transport, stage, digests))
    return _finalized(transport, found, lambda reason: result("stopped", reason, _attempted(transport, stage, digests)))


def _finalized(transport: Transport, found: StageResult, stopped: Callable[[str], StageResult]) -> StageResult:
    """The stage's outcome, if no deadline passed before it was final; a passed run deadline ends the run (FR-006)."""
    if transport.budget:
        try:
            transport.budget.expired()
        except Stop as stop:
            if stop.scope == "run":
                raise
            if found.outcome != "stopped":
                return stopped(stop.reason)
    return found


def _python_stage(transport, stage, reader, digests, binding, result, *, approved_head, revision, pinned_digest,
                  identify, unchanged) -> StageResult:
    pull = _live_pull(transport)
    live_head = pull["head"]["sha"]
    if live_head != approved_head:
        return result("equivalence not established", "scope mismatch")
    binding["scope"] = "demonstrated"
    if not isinstance(revision, str) or not HEX40.fullmatch(revision):
        return result("equivalence not established", "reader digest mismatch")
    binding["revision"] = revision
    if not pinned_digest or _file_digest(Path(reader.__file__)) != pinned_digest:
        return result("equivalence not established", "reader digest mismatch")
    if stage == "gates" and _gates_ran_pr_code(transport, pull):
        return result("equivalence not established", "gates ran PR code")
    binding["reader_digest"] = "demonstrated"
    if identify(transport) is not True:
        return result("equivalence not established", "identity unknown")
    binding["identity"] = "demonstrated"
    if stage == "sweep":
        try:
            skip = reader.precheck(pull)
        except Exception:
            raise Stop("visibility uncertain") from None
        if skip:
            # R6: a changed observation outranks the skip; neither check reads history.
            if _live_pull(transport)["head"]["sha"] != live_head:
                return result("observation changed", "head changed")
            try:
                input_changed = unchanged() is not True
            except Exception:
                input_changed = True
            if input_changed:
                return result("observation changed", "input changed")
            return result("source skipped", "not read")
    category, reader_times = "", None
    with mock.patch.object(reader, "gh_text", side_effect=transport.gh_text), \
            mock.patch.object(sys, "argv", [*READER_ARGV[stage], str(transport.pr)]), \
            redirect_stdout(io.StringIO()):
        decides = reader.decision_checker(transport.repo)
        try:
            timeline, threads = reader.verified_review_history(transport.repo, transport.pr, decides,
                                                               head=None if stage == "gates" else live_head)
            reader_times = reader.decisive_boundaries(threads, decides, reader.lock_times(timeline))
        except reader.HistoryIncomplete as err:
            category = str(err)
    actors = _actors(transport)
    head_changed = _live_pull(transport)["head"]["sha"] != live_head
    derivation = derive(transport, stage, reader, actors=actors)
    try:
        input_changed = unchanged() is not True
    except Exception:
        input_changed = True
    outcome, reason = classify(transport, stage, reader, derivation, digests, category=category,
                               reader_times=reader_times, live_head=live_head, head_changed=head_changed,
                               binding=binding, input_changed=input_changed)
    return result(outcome, reason, _counts(derivation, digests))



# Pre-check stage runner (research.md R3, R5; data-model.md Stage binding) ---------------------------------------

PRECHECK_STEP = "Find review threads that need triage"
PRECHECK_LOCK = ".github/workflows/sdd-review-triage.lock.yml"
PRECHECK_SOURCE = ".github/workflows/sdd-review-triage.md"
PRECHECK_HOST = Path(__file__).with_name("review_history_precheck.mjs")
# SHA-256 of the reviewed script bytes; a changed pre-check needs a reviewed change here too.
PRECHECK_DIGEST = "bdc5bbf5c121916c21f8823e0b8bbc1a4957bd12d6c69d65193e9da2b496a677"
# The pre-check reads both label views with one rule, so its `invalid label history` names either view.
PRECHECK_VIEWS = dict(CATEGORY_VIEWS, **{"invalid label history": VIEWS})


class ExtractionFailed(Exception):
    """The step or its `script: |` block isn't found exactly once, or isn't a plain block scalar."""


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def step_script(text: str, name: str = PRECHECK_STEP) -> str:
    """The `script: |` block of the one step named `name`, as YAML's clipped literal block gives it."""
    lines = text.split("\n")
    heads = [i for i, line in enumerate(lines) if re.fullmatch(rf" *- name: {re.escape(name)}", line)]
    if len(heads) != 1:
        raise ExtractionFailed()
    start = heads[0]
    end = start + 1
    while end < len(lines) and (not lines[end].strip() or _indent(lines[end]) > _indent(lines[start])):
        end += 1
    keys = [i for i in range(start + 1, end) if re.fullmatch(r" +script: \|", lines[i])]
    if len(keys) != 1:
        raise ExtractionFailed()
    key, body = keys[0], []
    for line in lines[keys[0] + 1:end]:
        if line.strip() and _indent(line) <= _indent(lines[key]):
            break
        body.append(line)
    content = [line for line in body if line.strip()]
    if not content or "\t" in "".join(content):
        raise ExtractionFailed()
    block = _indent(content[0])
    if any(_indent(line) < block for line in content):
        raise ExtractionFailed()
    return "\n".join(line[block:] for line in body).rstrip("\n") + "\n"


@dataclass
class HostResult:
    """What the Node host reported, kept in memory only (R3)."""
    env: list
    report: dict | None
    reports: int
    needs_triage: str | None
    failed: bool
    error: str
    violations: list


def _serve(transport: Transport, name, args, timeline: Iterator[list]) -> dict:
    """One client call of the pre-check script, sent only through the read-only transport."""
    repo = f"repos/{transport.repo}"
    try:
        if not isinstance(args, dict):
            raise Refused()
        if name == "graphql":
            query, variables = args.get("query"), args.get("variables")
            if not isinstance(query, str) or not isinstance(variables, dict):
                raise Refused()
            purpose, view = transport._classify_graphql(query)
            data = transport.graphql(query, variables, purpose=purpose, view=view)
            if data.get("errors"):
                return {"ok": False, "status": 200}
            return {"ok": True, "value": data.get("data")}
        if name == "timeline":
            return {"ok": True, "value": next(timeline, None)}
        if name == "pull":
            path, purpose = f"{repo}/pulls/{transport.pr}", "reader"
        elif name == "permission" and isinstance(args.get("username"), str):
            path, purpose = f"{repo}/collaborators/{quote(args['username'], safe='')}/permission", "auxiliary"
        elif name == "getComment" and isinstance(args.get("comment_id"), str):
            path, purpose = f"{repo}/issues/comments/{quote(args['comment_id'], safe='')}", "auxiliary"
        else:
            raise Refused()
        data = transport.get_json(f"{transport.api_url}/{path}", purpose=purpose)
        transport._record(None, purpose, "GET", "/" + path, data)
        if name == "pull" and isinstance(data, dict) and isinstance(data.get("head"), dict) \
                and isinstance(data["head"].get("sha"), str):
            transport.heads.append((transport.stage, data["head"]["sha"]))
        return {"ok": True, "value": data}
    except HttpError as err:
        return {"ok": False, "status": err.status}


def _host_deadline(transport: Transport) -> tuple[float, Stop]:
    budget = transport.budget
    deadlines = budget._deadlines() if budget else []
    if deadlines:
        return deadlines[0][0] - budget.clock(), Stop(*deadlines[0][1:])
    return float(STAGE_SECONDS), Stop("stage time cap")


def host_precheck(transport: Transport, script: str, env: dict, *, node: str | None = None) -> HostResult:
    """Run the script in the Node host under the stage or run deadline; its only way out is `_serve`.

    The child gets an empty environment (no token) and no network use: it talks only to this process.
    """
    node = node or shutil.which("node")
    if not node:
        raise Stop("diagnostic error", "run")
    remaining, cap = _host_deadline(transport)
    if remaining <= 0:
        raise cap
    ends = time.monotonic() + remaining
    child = subprocess.Popen([node, str(PRECHECK_HOST)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, env={}, cwd=str(PRECHECK_HOST.parent))
    lines: queue.Queue = queue.Queue()
    timeline = transport.iter_rest_pages(f"repos/{transport.repo}/issues/{transport.pr}/timeline?per_page=100",
                                         purpose="reader", view="rest")

    def pump():
        for line in child.stdout:
            lines.put(line)
        lines.put(None)
    threading.Thread(target=pump, daemon=True).start()

    def write(message):
        # Each write waits under the same deadline as each read: a child that stops reading can't hold a full
        # pipe past the cap (E5037707395).
        data = memoryview(json.dumps(message).encode() + b"\n")
        while data:
            left = ends - time.monotonic()
            if left <= 0 or not select.select([], [fd], [], left)[1]:
                raise cap
            with contextlib.suppress(BlockingIOError):
                data = data[os.write(fd, data):]
    try:
        fd = child.stdin.fileno()
        os.set_blocking(fd, False)
        write({"script": script, "owner": transport.repo.split("/")[0], "repo": transport.repo.split("/")[1],
               "pr": transport.pr, "env": env})
        names = None
        while True:
            try:
                line = lines.get(timeout=max(0.0, ends - time.monotonic()))
            except queue.Empty:
                raise cap from None
            if line is None:
                raise Stop("diagnostic error")
            message = json.loads(line)
            kind = message.get("type")
            if kind == "hello" and names is None:
                names = message.get("env")
            elif kind == "call" and names is not None:
                write(dict(_serve(transport, message.get("name"), message.get("args"), timeline), id=message.get("id")))
            elif kind == "done" and names is not None:
                report = message.get("report")
                return HostResult(list(names), report if isinstance(report, dict) else None,
                                  int(message.get("reports", 0)), message.get("needs_triage"),
                                  message.get("failed") is True, str(message.get("error") or ""),
                                  list(message.get("violations") or []))
            else:
                raise Stop("diagnostic error")
    except (OSError, ValueError, TypeError, AttributeError):
        raise Stop("diagnostic error") from None
    finally:
        child.kill()
        child.wait()
        for pipe in (child.stdin, child.stdout):
            with contextlib.suppress(OSError):
                pipe.close()


def _report_matches(stats, transport: Transport, source: str, view: View) -> bool:
    """The script's per-view `pages`, `events` and `locks` equal the derivation's (Q39)."""
    events = 0
    for record in transport.records:
        if record.stage != "precheck" or record.view != source:
            continue
        if source == "rest":
            events += len(record.data)
        else:
            nodes = _label_nodes(record.data)
            events += len(nodes) if isinstance(nodes, list) else 0
    return (isinstance(stats, dict) and view.read
            and (stats.get("pages"), stats.get("events"), stats.get("locks")) == (view.pages, events, view.locks))


def precheck_decision(hosted: HostResult, transport: Transport, derivation: Derivation) -> tuple[str, bool | None]:
    """The pre-check's category, or whether its report matches the derivation (R5, Q39, Q40, Q51)."""
    report, views = hosted.report, derivation.views
    if hosted.failed:
        reason = report.get("reason") if report and hosted.reports == 1 else None
        return (reason, None) if isinstance(reason, str) and reason else ("", False)
    if hosted.error or hosted.reports > 1:
        return "", False
    if report is None:
        # An early return before any history read: closed, draft or fork (R5).
        return "", not any(views[source].read for source in VIEWS)
    if report.get("coverage") != "complete" or not _report_matches(report.get("labels"), transport, "graphql",
                                                                   views["graphql"]):
        return "", False
    timeline = report.get("timeline")
    if timeline != "not required" and not _report_matches(timeline, transport, "rest", views["rest"]):
        return "", False
    if timeline == "not required" and views["rest"].read:
        return "", False
    if not derivation.boundaries_known:
        return "", any(view.faults for view in views.values())
    # The reader's decisive replies, not the boundaries kept: a start dropped for a missing actor keeps its fault
    # (classify), while the script, which reads no actor, still needed its timeline (E5031496341).
    return "", bool(derivation.reply_times) == (timeline != "not required")


def run_precheck_stage(transport: Transport, reader, digests: dict, *, approved_head: str, revision: str,
                       identify: Callable[[Transport], bool], lock_text: str, source_text: str,
                       pinned_digest: str = PRECHECK_DIGEST,
                       blocked_users: str = "", server_url: str = "https://github.com",
                       clock: Callable[[], str] = _utc_now, unchanged: Callable[[], bool] = lambda: True,
                       node: str | None = None) -> StageResult:
    """Run the pre-check stage: the reviewed inline script, unchanged, in the Node host (R3); one outcome.

    `reader` supplies the derivation's rules (triage_sweep), as for the other stages.
    """
    binding = dict.fromkeys(BINDING, "unknown")
    transport.begin_stage("precheck")
    started = clock()

    def result(outcome, reason, counts=None):
        def stopped(cap):
            return StageResult("precheck", "stopped", cap, binding, _attempted(transport, "precheck", digests),
                               (started, clock()))
        return _finalized(transport, StageResult("precheck", outcome, reason, binding, counts or {},
                                                 (started, clock())), stopped)
    try:
        pull = _live_pull(transport)
        live_head = pull["head"]["sha"]
        if live_head != approved_head:
            return result("equivalence not established", "scope mismatch")
        binding["scope"] = "demonstrated"
        if not isinstance(revision, str) or not HEX40.fullmatch(revision):
            return result("equivalence not established", "reader digest mismatch")
        binding["revision"] = revision
        try:
            script = step_script(lock_text)
            if step_script(source_text) != script:
                raise ExtractionFailed()
        except ExtractionFailed:
            return result("equivalence not established", "script extraction failed")
        if hashlib.sha256(script.encode()).hexdigest() != pinned_digest:
            return result("equivalence not established", "reader digest mismatch")
        binding["reader_digest"] = "demonstrated"
        if identify(transport) is not True:
            return result("equivalence not established", "identity unknown")
        binding["identity"] = "demonstrated"
        env = {"GITHUB_WORKFLOW_SHA": revision, "GITHUB_SERVER_URL": server_url, "BLOCKED_USERS": blocked_users}
        hosted = host_precheck(transport, script, env, node=node)
        if hosted.env or hosted.violations:
            return result("equivalence not established", "unexpected script global")
        actors = _actors(transport)
        head_changed = _live_pull(transport)["head"]["sha"] != live_head
        # `groupSource` throws no `HistoryError` over a comment or its node: a named reason came from another record.
        thrown = hosted.failed and (hosted.report or {}).get("reason") == "review data unavailable or invalid"
        derivation = derive(transport, "precheck", reader, actors=actors, thrown=thrown)
        try:
            input_changed = unchanged() is not True
        except Exception:
            input_changed = True
        category, decided = precheck_decision(hosted, transport, derivation)
        outcome, reason = classify(transport, "precheck", reader, derivation, digests, category=category,
                                   reader_times=None, live_head=live_head, head_changed=head_changed,
                                   binding=binding, input_changed=input_changed, decided=decided,
                                   table=PRECHECK_VIEWS)
        return result(outcome, reason, _counts(derivation, digests))
    except Stop as stop:
        if stop.scope == "run":
            raise
        return result("stopped", stop.reason, _attempted(transport, "precheck", digests))



# Authorization and single use (contracts/dispatch-and-approval.md, research.md R7) -----------------------------

WORKFLOW_PATH = ".github/workflows/review-history-diagnostic.yml"
APPROVAL_HEADER = "review-history-diagnostic approval"
APPROVAL_KEYS = ("repository", "pr", "head", "reference", "workflow", "run-number")
INPUT_FORMATS = {"pr": r"[1-9][0-9]{0,6}", "approval": r"[1-9][0-9]{0,19}", "reference": r"[a-z0-9][a-z0-9.-]{0,63}"}
APPROVAL_FORMATS = {"repository": r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+", "pr": INPUT_FORMATS["pr"], "head": r"[0-9a-f]{40}",
                    "reference": INPUT_FORMATS["reference"], "workflow": r"[A-Za-z0-9._/-]{1,200}",
                    "run-number": r"[1-9][0-9]{0,19}"}
LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")


class AuthorizationRefused(Stop):
    """Ends the run at authorization with one fixed refusal reason, before any history read (Q24)."""

    def __init__(self, reason: str):
        super().__init__(reason, "run")


@dataclass
class Authorization:
    """data-model.md Run authorization: what the run established before its first history read."""
    comment_id: int
    author: str
    named: dict
    created_at: str
    updated_at: str
    run_number: int
    run_attempt: int
    workflow: str
    prior_use: bool
    run: dict = field(repr=False, default_factory=dict)


def _sibling(name: str):
    """A reviewed module next to this one, loaded unchanged (the existing maintainer rule, never a copy)."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(f"{name}.py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        # This also covers the sibling's transitive imports for the ordinary workflow invocation.
        with mock.patch.object(sys, "dont_write_bytecode", True):
            spec.loader.exec_module(module)
    return sys.modules[name]


def validate_inputs(inputs: dict) -> dict:
    """Check 1 (inputs): every dispatch input matches its format, or `bad input` before any API call."""
    values = {}
    for name, pattern in INPUT_FORMATS.items():
        value = inputs.get(name)
        if not isinstance(value, str) or not re.fullmatch(pattern, value):
            raise AuthorizationRefused("bad input")
        values[name] = value
    return values


def check_dispatch(inputs: dict, env: dict) -> dict:
    """Check 1: the inputs match their formats and the job runs on the default branch; no API call."""
    values = validate_inputs(inputs)
    branch = env.get("DEFAULT_BRANCH") or ""
    if not branch or env.get("GITHUB_REF") != f"refs/heads/{branch}":
        raise AuthorizationRefused("not default branch")
    return values


# The supported platforms' server hosts: GitHub.com, or one GHE.com subdomain (E5033269992).
PLATFORM_SERVER = re.compile(r"github\.com|[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.ghe\.com")


def platform_api(env: dict) -> tuple[str, str]:
    """The API base and web origin from the runner's own `GITHUB_API_URL`, `GITHUB_GRAPHQL_URL` and
    `GITHUB_SERVER_URL`, checked before any API call (contracts/transport.md: every endpoint is relative to
    `GITHUB_API_URL`, GraphQL is its `/graphql`).

    Only a supported server (`https://github.com` or `https://<subdomain>.ghe.com`) with the API at
    `https://api.<server host>` and GraphQL at that base's `/graphql` fits. A missing, malformed, inconsistent or
    unsupported value, including any other host whose names merely match and GHES (whose GraphQL endpoint is
    `/api/graphql`), refuses: there is no public-host fallback and no dispatch input selects an origin.
    """
    value = env.get("GITHUB_SERVER_URL")
    host = value[len("https://"):] if isinstance(value, str) and value.startswith("https://") else ""
    if not PLATFORM_SERVER.fullmatch(host):
        raise AuthorizationRefused("bad input")
    server, api = f"https://{host}", f"https://api.{host}"
    if env.get("GITHUB_API_URL") != api or env.get("GITHUB_GRAPHQL_URL") != f"{api}/graphql":
        raise AuthorizationRefused("bad input")
    return api, server


def parse_approval(body) -> dict:
    """The one approval block in a comment body: each key once, in order, nothing else (`approval malformed`)."""
    if not isinstance(body, str):
        raise AuthorizationRefused("approval malformed")
    lines = [line.rstrip("\r").strip() for line in body.split("\n")]
    starts = [index for index, line in enumerate(lines) if line == APPROVAL_HEADER]
    if len(starts) != 1:
        raise AuthorizationRefused("approval malformed")
    block = lines[starts[0] + 1:starts[0] + 1 + len(APPROVAL_KEYS)]
    after = lines[starts[0] + 1 + len(APPROVAL_KEYS):]
    named = {}
    for key, line in zip(APPROVAL_KEYS, block):
        match = re.fullmatch(r"([a-z-]+): (\S+)", line)
        if not match or match[1] != key or not re.fullmatch(APPROVAL_FORMATS[key], match[2]):
            raise AuthorizationRefused("approval malformed")
        named[key] = match[2]
    if len(named) != len(APPROVAL_KEYS) or (after and re.fullmatch(r"[a-z-]+:.*", after[0])):
        raise AuthorizationRefused("approval malformed")
    return named


def _diagnostic_gh(transport: Transport):
    """The permission read of the reused rule, sent as a diagnostic read; a failure is what `gh` would raise."""

    def gh_text(args: list[str], **_) -> str:
        if len(args) != 2 or args[0] != "api" or not isinstance(args[1], str) or args[1].startswith("/"):
            raise Refused()
        try:
            return json.dumps(transport.get_json(f"{transport.api_url}/{args[1]}", purpose="diagnostic"))
        except (HttpError, Stop) as err:
            raise subprocess.CalledProcessError(1, ["gh", *args]) from err

    return gh_text


def _is_maintainer(transport: Transport, login, people: list[str], blocked: str) -> bool:
    """Listed (SDD_MAINTAINERS, else CODEOWNERS), not blocked, and holding write, maintain or admin."""
    if not isinstance(login, str) or not LOGIN.fullmatch(login) or login.lower() not in {p.lower() for p in people}:
        return False
    sweep = _sibling("triage_sweep")
    with mock.patch.object(sweep, "gh_text", side_effect=_diagnostic_gh(transport)), \
            mock.patch.dict(os.environ, {"BLOCKED_USERS": blocked}):
        try:
            return sweep.decision_checker(transport.repo)(login) is True
        except Exception:
            return False


def _time(value) -> datetime:
    return datetime.strptime(_utc(value), "%Y-%m-%dT%H:%M:%SZ")


def _read(transport: Transport, path: str, reason: str):
    try:
        return transport.get_json(f"{transport.api_url}/repos/{transport.repo}/{path}", purpose="diagnostic")
    except (HttpError, Stop):
        raise AuthorizationRefused(reason) from None


def _run_listing(transport: Transport) -> list[dict]:
    """Check 7's listing, followed to exhaustion; anything that doesn't show it complete refuses (R7, Q65)."""
    workflow = WORKFLOW_PATH.rsplit("/", 1)[1]
    url = f"{transport.api_url}/repos/{transport.repo}/actions/workflows/{workflow}/runs?per_page=100"
    start, first, number, runs, ids, total = url, urlsplit(url).path, 1, [], set(), None
    while url:
        if number > PAGE_CAP:
            raise AuthorizationRefused("approval reused")
        try:
            response = transport.send("GET", url, purpose="diagnostic")
            page = transport._json(response, "diagnostic", None, first)
        except (HttpError, Stop):
            raise AuthorizationRefused("approval reused") from None
        following = _next_link(response.headers or {})
        batch = page.get("workflow_runs") if isinstance(page, dict) else None
        count = page.get("total_count") if isinstance(page, dict) else None
        # Reconciling totals aren't exhaustion while the page still advertises a later one (E5032502044).
        if (type(count) is not int or not isinstance(batch, list) or total not in (None, count)
                or not (len(batch) == 100 if following else 1 <= len(batch) <= 100)
                or (not following and _later_page(response.headers or {}, start, number))):
            raise AuthorizationRefused("approval reused")
        total = count
        for other in batch:
            if not isinstance(other, dict) or type(other.get("id")) is not int or other["id"] in ids:
                raise AuthorizationRefused("approval reused")
            ids.add(other["id"])
        runs += batch
        # A repeated, foreign or altered `next` URL (another filter or page size) can't show the listing complete.
        url = _continuation(start, number, following) if following else None
        if following and url is None:
            raise AuthorizationRefused("approval reused")
        number += 1
    if len(ids) != total:
        raise AuthorizationRefused("approval reused")
    return runs


def authorize(transport: Transport, inputs: dict, env: dict, *, codeowners: str = "") -> Authorization:
    """Checks 1-7 of contracts/dispatch-and-approval.md, in order; the first failure refuses the run.

    Every read is a diagnostic read sent before any history read. Single use rests on the approval naming this
    run's workflow and number (Q11); the complete run listing adds a refusal only, and a listing that can't be
    shown complete, or doesn't yet show this run, refuses (R7, Q59).
    """
    values = check_dispatch(inputs, env)
    if values["pr"] != str(transport.pr):
        raise AuthorizationRefused("bad input")
    run_id = env.get("GITHUB_RUN_ID") or ""
    if not re.fullmatch(r"[1-9][0-9]{0,19}", run_id):
        raise AuthorizationRefused("run values missing")
    try:
        run = transport.start_run(int(run_id))
    except Stop as stop:
        raise AuthorizationRefused(stop.reason if stop.reason in ("visibility uncertain", "rate limit reserve")
                                   else "run values missing") from None
    notify = _sibling("notify")
    people = notify.maintainers(env.get("SDD_MAINTAINERS") or "", codeowners or "")
    blocked = env.get("BLOCKED_USERS") or ""
    # Check 2: the actor.
    if not _is_maintainer(transport, env.get("GITHUB_ACTOR"), people, blocked):
        raise AuthorizationRefused("actor not maintainer")
    # Check 3: the approval comment, its author and its block.
    comment = _read(transport, f"issues/comments/{values['approval']}", "approval missing")
    if not isinstance(comment, dict) or comment.get("id") != int(values["approval"]):
        raise AuthorizationRefused("approval missing")
    user = comment.get("user")
    author = user.get("login") if isinstance(user, dict) else None
    if (not isinstance(user, dict) or user.get("type") != "User" or not notify.is_person(author or "")
            or not _is_maintainer(transport, author, people, blocked)):
        raise AuthorizationRefused("approval author not maintainer")
    named = parse_approval(comment.get("body"))
    # Check 4: the named scope.
    if (named["repository"] != transport.repo or named["pr"] != values["pr"]
            or named["reference"] != values["reference"]):
        raise AuthorizationRefused("approval mismatch")
    pull = _read(transport, f"pulls/{transport.pr}", "approval mismatch")
    head = pull.get("head") if isinstance(pull, dict) else None
    if not isinstance(head, dict) or head.get("sha") != named["head"]:
        raise AuthorizationRefused("approval mismatch")
    # Check 5: this run's workflow, number and attempt.
    number, attempt = env.get("GITHUB_RUN_NUMBER") or "", env.get("GITHUB_RUN_ATTEMPT") or ""
    ref = re.fullmatch(rf"{re.escape(transport.repo)}/([^@]+)@(refs/[^@]+)", env.get("GITHUB_WORKFLOW_REF") or "")
    if not ref or not re.fullmatch(r"[1-9][0-9]{0,19}", number) or not re.fullmatch(r"[1-9][0-9]{0,4}", attempt):
        raise AuthorizationRefused("run values missing")
    if attempt != "1":
        raise AuthorizationRefused("rerun")
    workflow = ref[1]
    if workflow != WORKFLOW_PATH or named["workflow"] != workflow or named["run-number"] != number:
        raise AuthorizationRefused("run number mismatch")
    # Check 6: the run record, and the comment's times.
    try:
        recorded = (run["run_number"], run["run_attempt"], run["path"])
        run_created, created, updated = _time(run["created_at"]), _time(comment["created_at"]), \
            _time(comment["updated_at"])
        if type(recorded[0]) is not int or type(recorded[1]) is not int or not isinstance(recorded[2], str):
            raise TypeError()
    except (InvalidRecord, KeyError, TypeError, ValueError):
        raise AuthorizationRefused("run values missing") from None
    if recorded[1] != 1:
        raise AuthorizationRefused("rerun")
    if str(recorded[0]) != number or recorded[2] != workflow:
        raise AuthorizationRefused("run number mismatch")
    if not created < run_created:
        raise AuthorizationRefused("approval predates run check failed")
    if updated != created:
        raise AuthorizationRefused("approval edited")
    # Check 7: the complete listing, an extra refusal only.
    runs = _run_listing(transport)
    if int(run_id) not in {other["id"] for other in runs}:
        raise AuthorizationRefused("approval reused")
    carries = re.compile(rf"\bapproval {values['approval']}\)")
    for other in runs:
        if other["id"] == int(run_id):
            continue
        # Only `display_title` carries the run-name; `name` is the fixed workflow name.
        title = other.get("display_title")
        if not isinstance(title, str) or carries.search(title):
            raise AuthorizationRefused("approval reused")
    return Authorization(int(values["approval"]), author, named, comment["created_at"], comment["updated_at"],
                         recorded[0], recorded[1], workflow, False, run)


# Output (contracts/outcome-log.md): the only lines a run prints -------------------------------------------------

OUTCOMES = ("agree", "rest incomplete", "graphql inconsistent", "source skipped", "observation changed",
            "equivalence not established", "stopped", "unverified")
REASONS = (
    "none", "bad input", "not default branch", "actor not maintainer", "approval missing",
    "approval author not maintainer", "approval malformed", "approval mismatch", "run number mismatch", "rerun",
    "run values missing", "approval predates run check failed", "approval edited", "approval reused",
    "reference rejected", "gates ran PR code", "reader digest mismatch", "script extraction failed",
    "unexpected script global", "identity unknown", "access differs", "reader decision differs", "scope mismatch",
    "refused request", "page cap", "stage request cap", "run request cap", "stage time cap", "run time cap",
    "rate limit reserve", "visibility uncertain", "head changed", "input changed", "drift", "partial page",
    "duplicate event", "ambiguous order", "invalid record", "digest mismatch", "count mismatch", "not read",
    "eligibility at later head", "fault source unknown", "diagnostic error", "needs controlled integration verification (#258)",
)
STAGES = {"gates": 1, "sweep": 1, "precheck": 1, "snapshot": 2, "publication": 2}
LEVEL2_REASON = "needs controlled integration verification (#258)"
RUNS = ("complete", "refused", "stopped")
PREFIX = "review-history-diagnostic"


def outcome_token(outcome: str) -> str:
    """The log token: the spec's outcome name with spaces replaced by hyphens (Q37)."""
    if outcome not in OUTCOMES:
        raise ValueError("unknown outcome")
    return outcome.replace(" ", "-")


def _reason(reason: str) -> str:
    if reason not in REASONS:
        raise ValueError("unknown reason")
    return reason


def _count(value) -> str:
    if value is None:
        return "-"
    if type(value) is not int or value < 0:
        raise ValueError("bad count")
    return str(value)


def stage_line(stage: str, outcome: str, reason: str, *, revision: str | None = None, reference: str | None = None,
               counts: dict | None = None, observed: tuple[str, str] | None = None) -> str:
    """One stage line. `counts` maps `rest`/`graphql` to (starts seen, starts reviewed, boundaries seen,
    boundaries reviewed); any value may be None for `-`."""
    if stage not in STAGES:
        raise ValueError("unknown stage")
    level = STAGES[stage]
    if (level == 2) != (outcome == "unverified") or (level == 2 and reason != LEVEL2_REASON):
        raise ValueError("Level 2 stages are always unverified")
    token, reason = outcome_token(outcome), _reason(reason)
    if revision is None or revision == "unknown":
        short = "unknown"
    elif re.fullmatch(r"[0-9a-f]{7}(?:[0-9a-f]{33})?", revision):
        short = revision[:7]
    else:
        raise ValueError("bad revision")
    if reference is not None and not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,63}", reference):
        raise ValueError("bad reference")
    parts = []
    for source in VIEWS:
        values = (counts or {}).get(source) or (None, None, None, None)
        if len(values) != 4:
            raise ValueError("bad counts")
        a, b, c, d = (_count(v) for v in values)
        parts.append(f"{source}={a}/{b} starts,{c}/{d} boundaries")
    if observed is None:
        window = "-"
    elif all(isinstance(at, str) and UTC.fullmatch(at) for at in observed) and len(observed) == 2:
        window = f"{observed[0]}..{observed[1]}"
    else:
        raise ValueError("bad observation time")
    return (f"{PREFIX} stage={stage} level={level} outcome={token} reason={reason} revision={short} "
            f"reference={reference or '-'} {' '.join(parts)} observed={window} scope=present-agreement-only")


def level2_lines(reference: str | None = None) -> list[str]:
    """Level 2 is always unverified and names #258 as owner (FR-001, SC-004)."""
    return [stage_line(stage, "unverified", LEVEL2_REASON, reference=reference)
            for stage, level in STAGES.items() if level == 2]


def run_line(run: str, reason: str, requests: int, elapsed: int) -> str:
    if run not in RUNS or (run == "complete") != (reason == "none"):
        raise ValueError("bad run line")
    return (f"{PREFIX} run={run} reason={_reason(reason)} requests={_count(requests)} elapsed={_count(elapsed)} "
            "unblocks=none")


def error_line(run: str, reason: str) -> str:
    if run not in ("refused", "stopped"):
        raise ValueError("only a refused or stopped run reports an error")
    return f"::error::review history diagnostic {run}: {_reason(reason)}"


# Entry point (contracts/outcome-log.md, data-model.md Run log shape) -------------------------------------------

ROOT = Path(__file__).resolve().parents[2]
REFERENCES = Path(__file__).with_name("review_history_references")
LEVEL1 = ("gates", "sweep", "precheck")
INPUT_ENV = {"pr": "INPUT_PR", "approval": "INPUT_APPROVAL", "reference": "INPUT_REFERENCE"}


def demonstrate_identity(transport: Transport) -> bool:
    """The token is this repository's installation token: `GET /installation/repositories` lists it (R4, Q29).

    A failed or non-matching listing, or a `next` link that doesn't continue it, leaves this stage's identity unknown.
    Caps and refused requests still stop at their original scope.
    """
    first = url = f"{transport.api_url}/installation/repositories?per_page=100"
    seen: set[str] = set()
    try:
        while url and url not in seen and len(seen) < PAGE_CAP:
            seen.add(url)
            response = transport.send("GET", url, purpose="identity")
            data = transport._json(response, "identity", None, urlsplit(url).path)
            repositories = data.get("repositories") if isinstance(data, dict) else None
            if not isinstance(repositories, list):
                return False
            transport._record(None, "identity", "GET", urlsplit(url).path, data)
            if any(isinstance(r, dict) and isinstance(r.get("full_name"), str)
                   and r["full_name"].lower() == transport.repo.lower() for r in repositories):
                return True
            following = _next_link(response.headers or {})
            # Only the next page of this listing, with its parameters unchanged, can continue it (E5035486191).
            url = _continuation(first, len(seen), following) if following else None
            if following and url is None:
                return False
    except (HttpError, urllib.error.URLError):
        return False
    except Stop as stop:
        if stop.scope == "run" or stop.reason != "visibility uncertain":
            raise
        return False
    return False


def _file_digest(path: Path) -> str | None:
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def _pinned_reader(revision: str):
    """Load exactly the pinned Python reader and its repository dependencies, in import order."""
    if not HEX40.fullmatch(revision):
        return None, ""

    def git(*args: str) -> bytes:
        return subprocess.check_output(["git", *args], cwd=ROOT, timeout=5, stderr=subprocess.DEVNULL,
                                       env={"GIT_NO_LAZY_FETCH": "1", "GIT_NO_REPLACE_OBJECTS": "1"})

    try:
        if git("rev-parse", "--verify", "HEAD").strip() != revision.encode("ascii"):
            return None, ""
        sources = {}
        modules = {}
        for name in ("auto_continue", "continuation_wait", "triage_decisions", "triage_sweep"):
            relative = f"tooling/ci/{name}.py"
            path = ROOT / relative
            source = git("cat-file", "blob", f"{revision}:{relative}")
            if path.is_symlink() or path.read_bytes() != source:
                return None, ""
            sources[name] = source
            modules[name] = importlib.util.module_from_spec(importlib.util.spec_from_file_location(name, path))
    except (OSError, subprocess.SubprocessError):
        return None, ""

    # Execute the verified bytes, not cached bytecode or modules from the authorization reads.
    with mock.patch.dict(sys.modules, modules), mock.patch.object(sys, "path", sys.path.copy()):
        for name, module in modules.items():
            exec(compile(sources[name], module.__file__, "exec"), module.__dict__)
    return modules["triage_sweep"], hashlib.sha256(sources["triage_sweep"]).hexdigest()


def _text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def _execute(state: dict, results: dict, env: dict, *, opener: Opener, clock: Callable[[], float],
             references: Path, identify: Callable[[Transport], bool], node: str | None) -> None:
    """Validate, load the reviewed digests, authorize, then run each Level 1 stage under the run caps."""
    inputs = {name: env.get(variable) for name, variable in INPUT_ENV.items()}
    values = check_dispatch(inputs, env)
    repo = env.get("GITHUB_REPOSITORY") or ""
    if not re.fullmatch(r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+", repo):
        raise AuthorizationRefused("bad input")
    api_url, server_url = platform_api(env)
    path = Path(references) / f"{values['reference']}.json"
    bound = _file_digest(path)
    digests = load_reference(references, values["reference"], repository=repo, pr=int(values["pr"]))
    if bound is None or _file_digest(path) != bound:
        raise ReferenceRejected()
    state["reference"], state["digests"] = values["reference"], digests
    transport = Transport(repo, int(values["pr"]), token=env.get("GITHUB_TOKEN") or "", opener=opener,
                          api_url=api_url, budget=Budget(clock))
    state["transport"] = transport
    authorization = authorize(transport, inputs, env, codeowners=_text(ROOT / ".github/CODEOWNERS"))
    revision = env.get("GITHUB_SHA") or ""
    reader, reader_digest = _pinned_reader(revision)
    if not reader_digest:
        revision = ""
    bound_inputs = dict(inputs)

    def unchanged() -> bool:
        return _file_digest(path) == bound and all(
            os.environ.get(variable) == bound_inputs[name] for name, variable in INPUT_ENV.items())

    def utc_clock() -> str:
        return datetime.fromtimestamp(clock(), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    approved_head = authorization.named["head"]
    for stage in LEVEL1:
        state["stage"] = stage
        if stage == "precheck":
            results[stage] = run_precheck_stage(
                transport, reader, digests, approved_head=approved_head, revision=revision, identify=identify,
                lock_text=_text(ROOT / PRECHECK_LOCK), source_text=_text(ROOT / PRECHECK_SOURCE),
                blocked_users=env.get("BLOCKED_USERS") or "",
                server_url=server_url, clock=utc_clock,
                unchanged=unchanged, node=node)
        else:
            results[stage] = run_python_stage(transport, stage, reader, digests, approved_head=approved_head,
                                              revision=revision, pinned_digest=reader_digest, identify=identify,
                                              clock=utc_clock, unchanged=unchanged)
    state["stage"] = ""


def _result_line(result: StageResult, reference: str | None) -> str:
    revision = result.binding.get("revision")
    return stage_line(result.stage, result.outcome, result.reason,
                      revision=revision if isinstance(revision, str) and HEX40.fullmatch(revision) else None,
                      reference=reference, counts=result.counts, observed=result.observed)


def main(*, opener: Opener = deadline_opener, clock: Callable[[], float] = time.time, references: Path = REFERENCES,
         identify: Callable[[Transport], bool] = demonstrate_identity, node: str | None = None) -> int:
    """Print exactly five stage lines and one run line (plus `::error::` when not complete); return the exit code.

    Everything else the run or a reader prints is captured and discarded; nothing is written to any file.
    """
    out, started = sys.stdout, clock()
    state: dict = {"reference": None, "transport": None, "stage": ""}
    results: dict[str, StageResult] = {}
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        try:
            _execute(state, results, dict(os.environ), opener=opener, clock=clock, references=references,
                     identify=identify, node=node)
            run, reason = "complete", "none"
        except ReferenceRejected:
            state["reference"] = None
            run, reason = "refused", "reference rejected"
        except AuthorizationRefused as refusal:
            run, reason = "refused", refusal.reason if refusal.reason in REASONS else "diagnostic error"
        except Stop as stop:
            run, reason = "stopped", stop.reason if stop.reason in REASONS else "diagnostic error"
        except Exception:
            run, reason = "stopped", "diagnostic error"
        lines = []
        for stage in LEVEL1:
            found = results.get(stage)
            if found is None:
                # The stage in progress keeps which views it requested; later stages read nothing (FR-003).
                counts = _attempted(state["transport"], stage, state["digests"]) \
                    if stage == state["stage"] and state["transport"] and state.get("digests") else {}
                found = StageResult(stage, "stopped", reason, {}, counts)
            lines.append(_result_line(found, state["reference"]))
        lines += level2_lines(state["reference"])
        transport = state["transport"]
        elapsed = max(0, int(clock() - started))
        lines.append(run_line(run, reason, transport.sent if transport else 0, elapsed))
        if run != "complete":
            lines.append(error_line(run, reason))
    print("\n".join(lines), file=out)
    return 0 if run == "complete" else 1


if __name__ == "__main__":
    sys.exit(main())
