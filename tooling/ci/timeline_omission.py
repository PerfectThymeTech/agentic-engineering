"""Manual, read-only check: is the #185 timeline an ordered omission of its label history?

The only output is one line from a fixed vocabulary (specs/278-timeline-omission-check
contracts/output.md). Nothing read from GitHub is ever printed.
"""

import hashlib
import json
import math
import os
import re
import signal
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from typing import Protocol
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import parse_qs, urlsplit

import notify

REPOSITORY = "PerfectThymeTech/agentic-engineering"
REPOSITORY_ID = 1482206844
PULL_REQUEST = 185
LOCK_LABEL = "sdd:review-triage"
WORKFLOW = ".github/workflows/timeline-omission-check.yml"

MAX_PAGES = 10
PAGE_SIZE = 100
HISTORY_REQUESTS = 40
TOTAL_REQUESTS = 60
HISTORY_SECONDS = 180
JOB_SECONDS = 300
RESERVE = 0.5
REQUEST_SECONDS = 30
APIS = ("rest", "graphql")
CHARGE = {"rest": 1, "graphql": 1}
API = "https://api.github.com"
_TIMELINE_PATH = f"/repos/{REPOSITORY}/issues/{PULL_REQUEST}/timeline"
_TIMELINE_ID_PATH = f"/repositories/{REPOSITORY_ID}/issues/{PULL_REQUEST}/timeline"
GRAPHQL_URL = f"{API}/graphql"
RATE_LIMIT_URL = f"{API}/rate_limit"
MAX_BODY = 10 * 1024 * 1024

TRUSTED_ACTOR_ID = 41898282
TRUSTED_ACTOR_TYPE = "Bot"
ACTION = "labeled"

ORDERED_OMISSION = "ordered-omission"
AGREEMENT = "agreement"
NOT_ORDERED_OMISSION = "not-ordered-omission"
KINDS = (ORDERED_OMISSION, AGREEMENT, NOT_ORDERED_OMISSION)
POSITIONS = ("internal", "end", "both")

STOP_REASONS = (
    "not_default_branch", "not_first_attempt", "wrong_repository",
    "authorization_missing", "authorization_mismatch", "source_unavailable",
    "incomplete_read", "repeated_page", "invalid_event", "untrusted_actor",
    "no_starts", "ambiguous_order", "head_changed", "passes_differ",
    "page_limit", "request_limit", "time_limit", "rate_reserve", "internal_error",
)


def _count(value: object) -> bool:
    return type(value) is int and value >= 1


@dataclass(frozen=True)
class Classified:
    kind: str
    timeline: int
    history: int
    position: str | None = None

    def __post_init__(self):
        if self.kind not in KINDS or not (_count(self.timeline) and _count(self.history)):
            raise ValueError("invalid classification")
        if self.kind == AGREEMENT:
            valid = self.timeline == self.history and self.position is None
        elif self.kind == ORDERED_OMISSION:
            valid = self.timeline < self.history and self.position in POSITIONS
        else:
            valid = self.position is None
        if not valid:
            raise ValueError("invalid classification")


@dataclass(frozen=True)
class Stopped:
    reason: str

    def __post_init__(self):
        if self.reason not in STOP_REASONS:
            raise ValueError("invalid stop reason")


Outcome = Classified | Stopped


class Stop(Exception):
    """Raised anywhere in the run to stop with one fixed reason."""

    def __init__(self, reason: str):
        Stopped(reason)
        super().__init__(reason)
        self.reason = reason


_NODE_ID = re.compile(r"[A-Za-z0-9_=+/-]{1,128}")
_UTC_SECOND = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", re.ASCII)


@dataclass(frozen=True)
class ReviewStart:
    """One addition of the lock label, as compared between the two sources."""

    repository: str
    pull_request: int
    event_id: str
    actor_id: int | None
    actor_type: str | None
    action: str
    label: str
    time: str


def _field(value: object, kind: type) -> object:
    if type(value) is not kind:
        raise Stop("invalid_event")
    return value


def _event_id(value: object) -> str:
    if type(value) is not str or not _NODE_ID.fullmatch(value):
        raise Stop("invalid_event")
    return value


def _utc_second(value: object, *, reason: str = "invalid_event") -> str:
    if type(value) is not str or not _UTC_SECOND.fullmatch(value):
        raise Stop(reason)
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise Stop(reason) from None
    return value


def _label(value: object) -> str:
    return _field(_field(value, dict).get("name"), str)


def _start(repository: str, pull_request: int, event_id: object, actor_id: int | None,
           actor_type: str | None, time: object) -> ReviewStart:
    if repository != REPOSITORY or pull_request != PULL_REQUEST:
        raise Stop("invalid_event")
    return ReviewStart(repository, pull_request, _event_id(event_id), actor_id, actor_type,
                       ACTION, LOCK_LABEL, _utc_second(time))


def rest_start(event: object, repository: str = REPOSITORY,
               pull_request: int = PULL_REQUEST) -> ReviewStart | None:
    """Normalize one REST timeline event; None when it isn't a review start."""
    event = _field(event, dict)
    if _field(event.get("event"), str) != ACTION or _label(event.get("label")) != LOCK_LABEL:
        return None
    actor_id = actor_type = None
    if event.get("actor") is not None:
        actor = _field(event["actor"], dict)
        actor_id, actor_type = _field(actor.get("id"), int), _field(actor.get("type"), str)
    return _start(repository, pull_request, event.get("node_id"), actor_id, actor_type,
                  event.get("created_at"))


def graphql_start(node: object, repository: str = REPOSITORY,
                  pull_request: int = PULL_REQUEST) -> ReviewStart | None:
    """Normalize one GraphQL timeline node; None when it isn't a review start."""
    node = _field(node, dict)
    if _field(node.get("__typename"), str) != "LabeledEvent" or _label(node.get("label")) != LOCK_LABEL:
        return None
    actor_id = actor_type = None
    if node.get("actor") is not None:
        actor = _field(node["actor"], dict)
        actor_type = _field(actor.get("__typename"), str)
        if actor_type == TRUSTED_ACTOR_TYPE:
            actor_id = _field(actor.get("databaseId"), int)
    return _start(repository, pull_request, node.get("id"), actor_id, actor_type,
                  node.get("createdAt"))


def validate(observation: object) -> tuple[ReviewStart, ...]:
    """Check one complete read's ordered starts (data-model.md Observation)."""
    if type(observation) is not tuple or any(type(item) is not ReviewStart for item in observation):
        raise Stop("invalid_event")
    if not observation:
        raise Stop("no_starts")
    if len({item.event_id for item in observation}) != len(observation):
        raise Stop("repeated_page")
    if any((item.actor_id, item.actor_type) != (TRUSTED_ACTOR_ID, TRUSTED_ACTOR_TYPE)
           for item in observation):
        raise Stop("untrusted_actor")
    if any(later.time <= earlier.time for earlier, later in zip(observation, observation[1:])):
        raise Stop("ambiguous_order")
    return observation


def classify(timeline: tuple[ReviewStart, ...], history: tuple[ReviewStart, ...]) -> Classified:
    """Is the timeline an exact, strictly shorter, ordered subsequence of the history?"""
    counts = len(timeline), len(history)
    index = {item.event_id: position for position, item in enumerate(history)}
    matched = []
    for item in timeline:
        position = index.get(item.event_id)
        if position is None or history[position] != item or (matched and position <= matched[-1]):
            return Classified(NOT_ORDERED_OMISSION, *counts)
        matched.append(position)
    if len(timeline) == len(history):
        return Classified(AGREEMENT, *counts)
    missing = set(range(len(history))) - set(matched)
    internal = any(position < matched[-1] for position in missing)
    end = any(position > matched[-1] for position in missing)
    return Classified(ORDERED_OMISSION, *counts, "both" if internal and end else
                      "internal" if internal else "end")


def compare(timeline: object, history: object) -> Classified:
    """Validate both observations, then classify them."""
    return classify(validate(timeline), validate(history))


def same_passes(first: object, second: object) -> None:
    """Stop unless two passes of one source gave identical observations."""
    if type(first) is not tuple or type(second) is not tuple or first != second:
        raise Stop("passes_differ")


_LINK = re.compile(r'<([^<>\s]+)>; rel="([a-z]+)"')


def rest_links(header: object) -> dict[str, str]:
    """Parse a REST `Link` header strictly; anything unexpected is incomplete."""
    if header is None:
        return {}
    if type(header) is not str:
        raise Stop("incomplete_read")
    links: dict[str, str] = {}
    for part in header.split(", "):
        match = _LINK.fullmatch(part)
        if not match or match.group(2) in links:
            raise Stop("incomplete_read")
        links[match.group(2)] = match.group(1)
    return links


def _timeline_page_number(url: str) -> int:
    if not url.startswith(f"{API}/"):
        raise Stop("incomplete_read")
    parts = urlsplit(url)
    # GitHub can emit Link headers using the numeric repository route.
    if parts.path not in (_TIMELINE_PATH, _TIMELINE_ID_PATH) or parts.fragment:
        raise Stop("incomplete_read")
    query = parse_qs(parts.query, keep_blank_values=True)
    pages = query.get("page", [])
    if (query.keys() != {"page", "per_page"} or query["per_page"] != [str(PAGE_SIZE)]
            or len(pages) != 1 or not (pages[0].isascii() and pages[0].isdecimal())):
        raise Stop("incomplete_read")
    try:
        number = int(pages[0])
    except ValueError:
        raise Stop("incomplete_read") from None
    if number < 1:
        raise Stop("incomplete_read")
    return number


def rest_last_page(header: object) -> int:
    """The page count the first REST page reports: 1 without links."""
    links = rest_links(header)
    if not links:
        return 1
    last = _timeline_page_number(links.get("last", ""))
    if last > MAX_PAGES:
        raise Stop("page_limit")
    return last


def _rest_next_page(header: object, number: int, last: int) -> str | None:
    links = rest_links(header)
    if "last" in links and _timeline_page_number(links["last"]) != last:
        raise Stop("incomplete_read")
    following = links.get("next")
    if following is None:
        if number != last:
            raise Stop("incomplete_read")
        return None
    if number == MAX_PAGES:
        raise Stop("page_limit")
    next_number = _timeline_page_number(following)
    if next_number <= number:
        raise Stop("repeated_page")
    if next_number != number + 1 or next_number > last:
        raise Stop("incomplete_read")
    return following


def _seen(seen: set[str], item: object, key: str) -> None:
    value = item.get(key) if type(item) is dict else None
    if type(value) is str:
        if value in seen:
            raise Stop("repeated_page")
        seen.add(value)


def _digest(digests: set[str], items: list) -> None:
    """Stop on a nonempty page whose content equals an earlier page of the same read (FR-008)."""
    if not items:
        return
    try:
        text = json.dumps(items, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise Stop("source_unavailable") from None
    digest = hashlib.sha256(text.encode("ascii")).hexdigest()
    if digest in digests:
        raise Stop("repeated_page")
    digests.add(digest)


def check_rest_pages(pages: object) -> list:
    """Return the events of a proven-complete REST timeline read (research R2).

    `pages` holds one `(link_header, body)` pair per page, in reading order.
    """
    if type(pages) is not list or not pages:
        raise Stop("incomplete_read")
    if any(type(page) is not tuple or len(page) != 2 for page in pages):
        raise Stop("source_unavailable")
    last = rest_last_page(pages[0][0])
    if len(pages) > MAX_PAGES:
        raise Stop("page_limit")
    events: list = []
    ids: set[str] = set()
    digests: set[str] = set()
    for number, (header, body) in enumerate(pages, 1):
        if type(body) is not list:
            raise Stop("source_unavailable")
        following = _rest_next_page(header, number, last)
        if (following is not None) != (number < len(pages)) or (following is not None and not body):
            raise Stop("incomplete_read")
        _digest(digests, body)
        for event in body:
            _seen(ids, event, "node_id")
        events.extend(body)
    return events


def _connection(page: object) -> tuple[int, bool, str | None, list]:
    if type(page) is not dict:
        raise Stop("source_unavailable")
    total, info, nodes = page.get("totalCount"), page.get("pageInfo"), page.get("nodes")
    if type(total) is not int or total < 0 or type(info) is not dict or type(nodes) is not list:
        raise Stop("source_unavailable")
    more, cursor = info.get("hasNextPage"), info.get("endCursor")
    if type(more) is not bool or (cursor is not None and type(cursor) is not str):
        raise Stop("source_unavailable")
    return total, more, cursor, nodes


def check_graphql_pages(pages: object) -> list:
    """Return the nodes of a proven-complete GraphQL connection read (research R2).

    `pages` holds the `timelineItems` connection of each page, in reading order.
    """
    if type(pages) is not list or not pages:
        raise Stop("incomplete_read")
    connections = [_connection(page) for page in pages]
    total = connections[0][0]
    if len(pages) > MAX_PAGES or total > MAX_PAGES * PAGE_SIZE:
        raise Stop("page_limit")
    nodes: list = []
    cursors: set[str] = set()
    ids: set[str] = set()
    digests: set[str] = set()
    for number, (count, more, cursor, items) in enumerate(connections, 1):
        if count != total:
            raise Stop("incomplete_read")
        if number < len(pages):
            if not more or not cursor or not items:
                raise Stop("incomplete_read")
        elif more:
            raise Stop("page_limit" if len(pages) == MAX_PAGES else "incomplete_read")
        if cursor is not None:
            if cursor in cursors:
                raise Stop("repeated_page")
            cursors.add(cursor)
        _digest(digests, items)
        for node in items:
            _seen(ids, node, "id")
        nodes.extend(items)
    if len(nodes) != total:
        raise Stop("incomplete_read")
    return nodes


def _usable(remaining: object, limit: object) -> bool:
    return type(remaining) is int and type(limit) is int and 0 <= remaining <= limit and limit >= 1


def _margin(remaining: int, limit: int) -> int:
    return remaining - math.ceil(limit * RESERVE)


class Budget:
    """Enforce the FR-009 limits. A refusal is final."""

    def __init__(self, clock: Callable[[], float]):
        self.clock = clock
        self.started = clock()
        self.history_started: float | None = None
        self.history = self.total = self.pages = 0
        self.reserve: dict[str, tuple[int, int]] = {}
        self.refused: str | None = None
        self.baselined = False

    def _refuse(self, reason: str) -> None:
        self.refused = reason
        raise Stop(reason)

    def begin_read(self) -> None:
        """Start counting the pages of one read of one source."""
        self.pages = 0

    def time_left(self, now: float | None = None) -> float:
        """Return time until the earliest active deadline, or stop if it has passed."""
        now = self.clock() if now is None else now
        left = JOB_SECONDS - (now - self.started)
        if self.history_started is not None:
            left = min(left, HISTORY_SECONDS - (now - self.history_started))
        if left <= 0:
            self._refuse("time_limit")
        return left

    def baseline(self) -> float:
        """Admit the one uncharged `GET /rate_limit`; it counts toward the total only."""
        if self.baselined or self.reserve:
            raise ValueError("baseline already read")
        if self.refused:
            raise Stop(self.refused)
        if self.total >= TOTAL_REQUESTS:
            self._refuse("request_limit")
        left = self.time_left()
        self.baselined = True
        self.total += 1
        return min(left, REQUEST_SECONDS)

    def request(self, api: str, history: bool = True, page: bool = False) -> float:
        """Admit one request or refuse it; returns the request's timeout in seconds."""
        if api not in APIS:
            raise ValueError("unknown api")
        if self.refused:
            raise Stop(self.refused)
        if page and self.pages >= MAX_PAGES:
            self._refuse("page_limit")
        if (history and self.history >= HISTORY_REQUESTS) or self.total >= TOTAL_REQUESTS:
            self._refuse("request_limit")
        now = self.clock()
        left = self.time_left(now)
        reported = self.reserve.get(api)
        if reported is None or reported[0] - CHARGE[api] < math.ceil(reported[1] * RESERVE):
            self._refuse("rate_reserve")
        if history and self.history_started is None:
            self.history_started = now
            left = min(left, HISTORY_SECONDS)
        self.history += history
        self.total += 1
        self.pages += page
        return min(left, REQUEST_SECONDS)

    def require(self, remaining: object, limit: object) -> None:
        """Stop when a response's required allowance is missing or unusable."""
        if not _usable(remaining, limit):
            self._refuse("source_unavailable")

    def record(self, api: str, remaining: object, limit: object) -> None:
        """Keep and check one required allowance."""
        self.require(remaining, limit)
        self.observe([(api, remaining, limit)])

    def observe(self, reports: list[tuple[str, object, object]]) -> None:
        """Check every usable allowance one response reports; the most cautious per API is kept."""
        cautious: dict[str, tuple[int, int]] = {}
        for api, remaining, limit in reports:
            if api not in APIS:
                raise ValueError("unknown api")
            if not _usable(remaining, limit):
                continue
            kept = cautious.get(api)
            if kept is None or _margin(remaining, limit) < _margin(*kept):
                cautious[api] = (remaining, limit)
        self.reserve.update(cautious)
        if any(remaining < limit * RESERVE for remaining, limit in cautious.values()):
            self._refuse("rate_reserve")

    def overcharged(self, api: str, cost: object) -> None:
        """Stop when any response, failed or not, reports an integer cost above the declared charge."""
        if api not in APIS:
            raise ValueError("unknown api")
        if type(cost) is int and cost > CHARGE[api]:
            self._refuse("rate_reserve")

    def charged(self, api: str, cost: object) -> None:
        """Stop when a response reports a cost above the request's declared charge."""
        if api not in APIS:
            raise ValueError("unknown api")
        if type(cost) is not int or not 0 <= cost <= CHARGE[api]:
            self._refuse("rate_reserve")


@dataclass(frozen=True)
class Response:
    status: int
    headers: Mapping[str, str]
    body: bytes


class Transport(Protocol):
    def send(self, method: str, url: str, body: bytes | None, timeout: float) -> Response: ...


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect, so the token goes only to the API host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _read_only(method: str, url: str, body: bytes | None) -> bool:
    if not url.startswith(f"{API}/"):
        return False
    if method == "GET":
        return body is None
    if method != "POST" or url != GRAPHQL_URL:
        return False
    try:
        query = json.loads(body)["query"]
    except (TypeError, ValueError, KeyError):
        return False
    return type(query) is str and query.lstrip().startswith("query") and "mutation" not in query


def _request_timeout(_signum, _frame):
    raise TimeoutError


class UrllibTransport:
    """REST GETs and GraphQL queries over urllib with the job token (research R1)."""

    def __init__(self, token: str, opener=None):
        self._token = token
        self._opener = opener or urllib.request.build_opener(_NoRedirect)

    def send(self, method: str, url: str, body: bytes | None, timeout: float) -> Response:
        if not _read_only(method, url, body):
            raise Stop("source_unavailable")
        headers = {"Authorization": "Bearer " + self._token, "Accept": "application/vnd.github+json",
                   "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "timeline-omission-check"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        # This Linux CLI owns SIGALRM on its main thread; a socket timeout only bounds inactivity.
        previous = signal.signal(signal.SIGALRM, _request_timeout)
        try:
            signal.setitimer(signal.ITIMER_REAL, timeout)
            with self._opener.open(request, timeout=timeout) as response:
                data = response.read(MAX_BODY + 1)
                status = response.status
                received = {key.lower(): value for key, value in response.headers.items()}
        except urllib.error.HTTPError as error:
            received = {key.lower(): value for key, value in (error.headers or {}).items()}
            data = b""
            if error.fp is not None:
                try:
                    data = error.read(MAX_BODY + 1)
                finally:
                    error.close()
            return Response(error.code, received, data)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous)
        return Response(status, received, data)


HISTORY_QUERY = """query($owner: String!, $name: String!, $number: Int!, $cursor: String) {
  rateLimit { cost remaining limit }
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      headRefOid
      timelineItems(itemTypes: [LABELED_EVENT], first: 100, after: $cursor) {
        totalCount
        pageInfo { hasNextPage endCursor }
        nodes {
          __typename
          ... on LabeledEvent {
            id
            createdAt
            label { name }
            actor { __typename ... on Bot { databaseId } }
          }
        }
      }
    }
  }
}"""

EDITS_QUERY = """query($id: ID!) {
  rateLimit { cost remaining limit }
  node(id: $id) { __typename ... on IssueComment { lastEditedAt includesCreatedEdit } }
}"""

_SHA = re.compile(r"[0-9a-f]{40}")


def _header_int(value: object) -> int | None:
    return int(value) if type(value) is str and value.isascii() and value.isdecimal() else None


_UNREADABLE = object()


def _body(body: bytes) -> object:
    if len(body) > MAX_BODY:
        return _UNREADABLE
    try:
        return json.loads(body)
    except Exception:
        return _UNREADABLE


def _part(value: object, *keys: str) -> object:
    for key in keys:
        value = value.get(key) if type(value) is dict else None
    return value


class Reader:
    """Sends every request through the budget; any transport or JSON failure stops the run."""

    def __init__(self, transport: Transport, budget: Budget):
        self.transport, self.budget = transport, budget

    def _send(self, api: str, method: str, url: str, body: bytes | None, history: bool,
              page: bool, baseline: bool = False) -> tuple[Response, object]:
        timeout = self.budget.baseline() if baseline else self.budget.request(api, history, page)
        try:
            response = self.transport.send(method, url, body, timeout)
            if type(response) is not Response:
                raise Stop("source_unavailable")
            data = _body(response.body)
            # Every usable allowance is checked before a failed response becomes a source failure.
            headers = (_header_int(response.headers.get("x-ratelimit-remaining")),
                       _header_int(response.headers.get("x-ratelimit-limit")))
            reports = [(api, *headers)]
            rate = _part(data, "data", "rateLimit") if api == "graphql" else None
            if api == "graphql":
                reports.append(("graphql", _part(rate, "remaining"), _part(rate, "limit")))
            if baseline:
                for name, resource in (("rest", "core"), ("graphql", "graphql")):
                    found = _part(data, "resources", resource)
                    reports.append((name, _part(found, "remaining"), _part(found, "limit")))
            self.budget.observe(reports)
            # A usable GraphQL cost above the charge stops before any failure or missing allowance.
            if api == "graphql":
                self.budget.overcharged("graphql", _part(rate, "cost"))
            if response.status != 200 or data is _UNREADABLE:
                raise Stop("source_unavailable")
            if api == "rest" and not baseline:
                self.budget.require(*headers)
            return response, data
        except Stop:
            raise
        except Exception:
            raise Stop("source_unavailable") from None
        finally:
            self.budget.time_left()

    def baselines(self) -> None:
        """Set both reserve baselines from one `GET /rate_limit` (uncharged by GitHub)."""
        _, data = self._send("rest", "GET", RATE_LIMIT_URL, None, False, False, baseline=True)
        for resource in ("core", "graphql"):
            self.budget.require(_get(data, "resources", resource, "remaining"),
                                _get(data, "resources", resource, "limit"))

    def rest(self, url: str, history: bool = True, page: bool = False) -> tuple[str | None, object]:
        response, data = self._send("rest", "GET", url, None, history, page)
        return response.headers.get("link"), data

    def graphql(self, query: str, variables: dict, history: bool = True,
                page: bool = False) -> dict:
        body = json.dumps({"query": query, "variables": variables}).encode()
        _, data = self._send("graphql", "POST", GRAPHQL_URL, body, history, page)
        if type(data) is not dict or "errors" in data or type(data.get("data")) is not dict:
            raise Stop("source_unavailable")
        rate = _part(data, "data", "rateLimit")
        self.budget.require(_part(rate, "remaining"), _part(rate, "limit"))
        self.budget.charged("graphql", _part(rate, "cost"))
        return data["data"]


def _get(value: object, *keys: str) -> object:
    for key in keys:
        if type(value) is not dict:
            raise Stop("source_unavailable")
        value = value.get(key)
    return value


def read_head(reader: Reader, history: bool = True) -> str:
    """#185's live head SHA."""
    _, pull = reader.rest(f"{API}/repos/{REPOSITORY}/pulls/{PULL_REQUEST}", history=history)
    sha = _get(pull, "head", "sha")
    if type(sha) is not str or not _SHA.fullmatch(sha):
        raise Stop("source_unavailable")
    return sha


def _read_starts(items: list, normalize: Callable[[object], ReviewStart | None],
                 id_key: str) -> tuple[tuple[ReviewStart, ...], set[str]]:
    starts = []
    skipped = set()
    for item in items:
        start = normalize(item)
        if start is not None:
            starts.append(start)
        elif isinstance(event_id := item.get(id_key), str):
            skipped.add(event_id)
    return tuple(starts), skipped


def read_timeline(reader: Reader) -> tuple[tuple[ReviewStart, ...], set[str]]:
    """One complete REST timeline: ordered review starts and other event IDs."""
    reader.budget.begin_read()
    url: str | None = f"{API}{_TIMELINE_PATH}?per_page={PAGE_SIZE}"
    last = None
    pages: list[tuple[object, object]] = []
    digests: set[str] = set()
    while url is not None:
        link, body = reader.rest(url, page=True)
        if type(body) is not list:
            raise Stop("source_unavailable")
        _digest(digests, body)
        pages.append((link, body))
        if last is None:
            last = rest_last_page(link)
        url = _rest_next_page(link, len(pages), last)
    return _read_starts(check_rest_pages(pages), rest_start, "node_id")


def read_history(reader: Reader, head: str) -> tuple[tuple[ReviewStart, ...], set[str]]:
    """One complete GraphQL label history at `head`: ordered starts and other event IDs."""
    reader.budget.begin_read()
    owner, name = REPOSITORY.split("/")
    cursor: str | None = None
    cursors: set[str] = set()
    digests: set[str] = set()
    pages: list[object] = []
    while True:
        data = reader.graphql(HISTORY_QUERY, {"owner": owner, "name": name,
                                              "number": PULL_REQUEST, "cursor": cursor}, page=True)
        pull = _get(data, "repository", "pullRequest")
        live = _get(pull, "headRefOid")
        if type(live) is not str or not _SHA.fullmatch(live):
            raise Stop("source_unavailable")
        if live != head:
            raise Stop("head_changed")
        connection = _get(pull, "timelineItems")
        pages.append(connection)
        _, more, cursor, nodes = _connection(connection)
        _digest(digests, nodes)
        if not more:
            break
        if not cursor:
            raise Stop("incomplete_read")
        if cursor in cursors:
            raise Stop("repeated_page")
        cursors.add(cursor)
    return _read_starts(check_graphql_pages(pages), graphql_start, "id")


WRITE_ROLES = frozenset({"admin", "maintain", "write"})
AUTHORIZATION_KEYS = ("repository", "pull_request", "head", "workflow", "revision",
                      "run_number", "hold_amendment")
_AUTHORIZATION_ID = re.compile(r"[0-9]{1,20}")
_RUN_NUMBER = re.compile(r"[1-9][0-9]{0,19}")
_FENCE = "```timeline-omission-authorization"
_BLOCK = re.compile(r"^```timeline-omission-authorization\n(.*?)\n```$", re.M | re.S)
_FIELD = re.compile(r"([a-z_]+): (\S+)")
_HOLD = re.compile(re.escape(f"https://github.com/{REPOSITORY}/pull/{PULL_REQUEST}#issuecomment-")
                   + r"([0-9]{1,20})")
_LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")
_ISSUE_URL = f"{API}/repos/{REPOSITORY}/issues/{PULL_REQUEST}"


def listed_maintainers(env: Mapping[str, str], root: str) -> list[str]:
    """SDD_MAINTAINERS, else the people in CODEOWNERS (research R6)."""
    try:
        with open(os.path.join(root, ".github", "CODEOWNERS"), encoding="utf-8") as handle:
            codeowners = handle.read()
    except OSError:
        codeowners = ""
    return notify.maintainers(env.get("SDD_MAINTAINERS", ""), codeowners)


def _mismatch(condition: bool) -> None:
    if not condition:
        raise Stop("authorization_mismatch")


def _read_or(reason: str, read: Callable[[], object]) -> object:
    """A failed read stops with `reason`; budget refusals keep their own reason."""
    try:
        return read()
    except Stop as stop:
        if stop.reason == "source_unavailable":
            raise Stop(reason) from None
        raise


def _comment(reader: Reader, comment_id: str, reason: str) -> dict:
    _, data = _read_or(reason, lambda: reader.rest(
        f"{API}/repos/{REPOSITORY}/issues/comments/{comment_id}", history=False))
    if type(data) is not dict:
        raise Stop(reason)
    if (type(data.get("id")) is not int or data["id"] != int(comment_id)
            or data.get("issue_url") != _ISSUE_URL):
        raise Stop("authorization_mismatch")
    return data


def _created(comment: dict) -> str:
    return _utc_second(comment.get("created_at"), reason="authorization_mismatch")


def _fields(body: object) -> dict[str, str]:
    """The seven keys of the only authorization block (contract check 4)."""
    _mismatch(type(body) is str)
    text = body.replace("\r\n", "\n")
    _mismatch(sum(line == _FENCE for line in text.split("\n")) == 1)
    blocks = _BLOCK.findall(text)
    _mismatch(len(blocks) == 1)
    fields: dict[str, str] = {}
    for line in blocks[0].split("\n"):
        match = _FIELD.fullmatch(line)
        _mismatch(match is not None and match[1] in AUTHORIZATION_KEYS and match[1] not in fields)
        fields[match[1]] = match[2]
    _mismatch(len(fields) == len(AUTHORIZATION_KEYS))
    return fields


def authorize(reader: Reader, env: Mapping[str, str], maintainers: list[str]) -> str:
    """Contract checks 1-8 (contracts/authorization.md); returns the authorized head.

    Every request here counts toward the total only, never toward the history limit.
    """
    comment_id = env.get("AUTHORIZATION", "")
    if not _AUTHORIZATION_ID.fullmatch(comment_id):
        raise Stop("authorization_missing")
    comment = _comment(reader, comment_id, "authorization_missing")

    created = _created(comment)
    run_id = env.get("GITHUB_RUN_ID", "")
    _mismatch(bool(_AUTHORIZATION_ID.fullmatch(run_id)))
    _, run_data = _read_or("authorization_mismatch", lambda: reader.rest(
        f"{API}/repos/{REPOSITORY}/actions/runs/{run_id}", history=False))
    _mismatch(type(run_data) is dict and type(run_data.get("id")) is int
              and run_data["id"] == int(run_id))
    started = _utc_second(run_data.get("run_started_at"), reason="authorization_mismatch")
    _mismatch(created < started)
    node_id = comment.get("node_id")
    _mismatch(type(node_id) is str and bool(_NODE_ID.fullmatch(node_id)))
    data = _read_or("authorization_mismatch", lambda: reader.graphql(
        EDITS_QUERY, {"id": node_id}, history=False))
    node = data.get("node")
    _mismatch(type(node) is dict and node.get("__typename") == "IssueComment"
              and "lastEditedAt" in node and node["lastEditedAt"] is None
              and node.get("includesCreatedEdit") is False)

    fields = _fields(comment.get("body"))
    revision, run_number = env.get("GITHUB_SHA", ""), env.get("GITHUB_RUN_NUMBER", "")
    _mismatch(fields["repository"] == REPOSITORY and fields["pull_request"] == str(PULL_REQUEST)
              and fields["workflow"] == WORKFLOW and bool(_SHA.fullmatch(fields["head"]))
              and bool(_SHA.fullmatch(revision)) and fields["revision"] == revision
              and bool(_RUN_NUMBER.fullmatch(run_number)) and fields["run_number"] == run_number
              and env.get("GITHUB_WORKFLOW_REF")
              == f"{REPOSITORY}/{WORKFLOW}@{env.get('GITHUB_REF', '')}")

    hold = _HOLD.fullmatch(fields["hold_amendment"])
    _mismatch(hold is not None)
    _mismatch(_created(_comment(reader, hold[1], "authorization_mismatch")) < created)

    user = comment.get("user")
    _mismatch(type(user) is dict and user.get("type") == "User"
              and type(user.get("id")) is int and type(user.get("login")) is str
              and bool(_LOGIN.fullmatch(user["login"])))
    login = user["login"]
    _mismatch(login.casefold() in {name.casefold() for name in maintainers})
    _, access = _read_or("authorization_mismatch", lambda: reader.rest(
        f"{API}/repos/{REPOSITORY}/collaborators/{login}/permission", history=False))
    granted = _get(access, "user")
    _mismatch(type(granted) is dict and type(granted.get("id")) is int
              and granted["id"] == user["id"] and type(granted.get("login")) is str
              and granted["login"].casefold() == login.casefold()
              and _get(access, "permission") in WRITE_ROLES)

    if read_head(reader, history=False) != fields["head"]:
        raise Stop("authorization_mismatch")
    return fields["head"]


def render(outcome: Outcome) -> str:
    """Return the single output line for an outcome."""
    if type(outcome) is Stopped:
        return f"stopped={outcome.reason}"
    if type(outcome) is Classified:
        line = f"classification={outcome.kind} timeline={outcome.timeline} history={outcome.history}"
        return line + (f" omission={outcome.position}" if outcome.position else "")
    raise ValueError("invalid outcome")


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _default_branch(env: Mapping[str, str]) -> bool:
    try:
        with open(env.get("GITHUB_EVENT_PATH", ""), encoding="utf-8") as handle:
            event = json.load(handle)
        branch = event["repository"]["default_branch"]
    except (OSError, ValueError, TypeError, KeyError):
        return False
    return type(branch) is str and branch != "" and env.get("GITHUB_REF") == f"refs/heads/{branch}"


def _sample(reader: Reader, head: str) -> None:
    """One REST sample of #185's head; it must equal the authorized head (FR-007)."""
    if read_head(reader) != head:
        raise Stop("head_changed")


def _pass(reader: Reader, head: str) -> tuple[tuple[ReviewStart, ...], tuple[ReviewStart, ...], set[str]]:
    """One pass; a head sample follows each read (head1 to head4)."""
    timeline, timeline_skipped = read_timeline(reader)
    _sample(reader, head)
    validate(timeline)
    history, history_skipped = read_history(reader, head)
    _sample(reader, head)
    validate(history)
    # A skipped event is evidence only if the other source calls that same ID a start.
    conflicts = ({start.event_id for start in timeline} & history_skipped
                 | {start.event_id for start in history} & timeline_skipped)
    return timeline, history, conflicts


def run(env: Mapping[str, str] | None = None, transport: Transport | None = None,
        clock: Callable[[], float] | None = None) -> Outcome:
    """The hosted run: authorization, then two complete passes at one unchanged head."""
    env = os.environ if env is None else env
    if not _default_branch(env):
        raise Stop("not_default_branch")
    if env.get("GITHUB_RUN_ATTEMPT") != "1":
        raise Stop("not_first_attempt")
    if env.get("GITHUB_REPOSITORY") != REPOSITORY:
        raise Stop("wrong_repository")
    budget = Budget(time.monotonic if clock is None else clock)
    reader = Reader(UrllibTransport(env.get("GH_TOKEN", "")) if transport is None else transport,
                    budget)
    reader.baselines()
    head = authorize(reader, env, listed_maintainers(env, ROOT))
    _sample(reader, head)  # head0
    first = _pass(reader, head)
    second = _pass(reader, head)
    same_passes(first, second)
    timeline, history, conflicts = first
    outcome = (Classified(NOT_ORDERED_OMISSION, len(timeline), len(history))
               if conflicts else classify(timeline, history))
    budget.time_left()
    return outcome


def _write_summary(line: str, env: Mapping[str, str]) -> None:
    summary = env.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")


def main(runner: Callable[[], Outcome] | None = None,
         env: Mapping[str, str] | None = None) -> int:
    """Print exactly one line; exit 0 when classified and 1 when stopped."""
    env = os.environ if env is None else env
    try:
        try:
            outcome = (runner or run)()
        except Stop as stop:
            outcome = Stopped(stop.reason)
        line, status = render(outcome), 0 if type(outcome) is Classified else 1
    except BaseException:  # noqa: BLE001 - nothing but the fixed line may leave the process
        line, status = "stopped=internal_error", 1
    try:
        _write_summary(line, env)
    except OSError:
        line, status = "stopped=internal_error", 1
    print(line)
    return status


if __name__ == "__main__":
    sys.exit(main())
