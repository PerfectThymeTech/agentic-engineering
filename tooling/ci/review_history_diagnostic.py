"""Read-only hosted review-history diagnostic (specs/254-review-history-diagnostic).

The readers run unchanged. Only the process boundary they call (`gh` for the Python readers) is replaced by
this module's transport, which checks every request against a fixed allow-list before sending it and keeps
every response the readers receive in memory, tagged by stage, view and page. Nothing is written anywhere.
"""
from __future__ import annotations

import json
import re
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable
from urllib.parse import urljoin, urlsplit

API_URL = "https://api.github.com"
PURPOSES = ("reader", "auxiliary", "enrichment", "diagnostic", "identity")
VIEWS = ("rest", "graphql")
REDIRECTS = 3
# FR-006 caps (Q6) and the rate-limit reserve.
PAGE_CAP = 20
STAGE_REQUESTS = 60
RUN_REQUESTS = 200
STAGE_SECONDS = 3 * 60
RUN_SECONDS = 10 * 60
RESERVE = 0.5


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


@dataclass
class Record:
    stage: str
    view: str | None
    page: int
    purpose: str
    method: str
    path: str
    data: object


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

    def start(self, created_at: str) -> None:
        created = datetime.strptime(created_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        self.run_deadline = created.timestamp() + RUN_SECONDS
        self.ready = True


def urllib_opener(method: str, url: str, headers: dict, body: bytes | None, timeout: float | None) -> Response:
    """Send one request and never follow a redirect; the transport decides on every hop."""

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=timeout) as response:
            return Response(response.status, {k.lower(): v for k, v in response.headers.items()}, response.read())
    except urllib.error.HTTPError as err:
        return Response(err.code, {k.lower(): v for k, v in err.headers.items()}, err.read())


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


def _next_link(headers: dict) -> str | None:
    for part in (headers.get("link") or "").split(","):
        match = re.fullmatch(r'\s*<([^>]+)>\s*;\s*rel="next"\s*', part)
        if match:
            return match[1]
    return None


class Transport:
    """The only path from a reader to GitHub during a run (contracts/transport.md)."""

    def __init__(self, repo: str, pr: int, *, token: str = "", opener: Opener = urllib_opener,
                 api_url: str = API_URL, budget: Budget | None = None):
        if not re.fullmatch(r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+", repo) or type(pr) is not int or pr <= 0:
            raise ValueError("bad input")
        self.repo, self.pr, self.opener = repo, pr, opener
        self.api_url = api_url.rstrip("/")
        self._token = token
        self.stage = ""
        self.records: list[Record] = []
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
            check_graphql(body)
            return path
        raise Refused()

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
        except (HttpError, KeyError, TypeError, ValueError):
            raise Stop("visibility uncertain", "run") from None
        if any(r["limit"] <= 0 or r["remaining"] < 0 for r in rate.values()):
            raise Stop("visibility uncertain", "run")
        if any(r["remaining"] - r["cost"] < RESERVE * r["limit"] for r in rate.values()):
            raise Stop("rate limit reserve", "run")
        self.budget.rate = rate
        try:
            run = self.get_json(f"{self.api_url}{self.budget.run_path}", purpose="diagnostic")
            self.budget.start(run["created_at"])
        except Stop as stop:
            # At authorization every stop ends the run (Q24).
            raise Stop(stop.reason, "run") from None
        except (HttpError, KeyError, TypeError, ValueError):
            raise Stop("run values missing", "run") from None
        return run

    def _page_slot(self, view: str | None) -> None:
        if view in VIEWS and self.view(view).pages >= PAGE_CAP:
            raise Stop("page cap")

    def send(self, method: str, url: str, body: bytes | None = None, *, purpose: str) -> Response:
        if purpose not in PURPOSES:
            raise ValueError("unknown purpose")
        for _ in range(REDIRECTS + 1):
            path = self.route(method, url, body)
            timeout = self._admit(purpose, path)
            try:
                response = self.opener(method, url, self._headers(body), body, timeout)
            except TimeoutError:
                if self.budget:
                    raise self.budget.timeout_stop() from None
                raise
            self.sent += 1
            self._observe(response, path)
            if response.status not in (301, 302, 303, 307, 308):
                return response
            location = (response.headers or {}).get("location")
            if method != "GET" or not location:
                raise Refused()
            url = urljoin(url, location)
        raise Refused()

    def get_json(self, url: str, *, purpose: str, view: str | None = None):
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

    def _record(self, view: str | None, purpose: str, method: str, path: str, data) -> int:
        page = 0
        if view:
            state = self.view(view)
            state.read = True
            state.pages += 1
            page = state.pages
        self.records.append(Record(self.stage, view, page, purpose, method, path, data))
        return page

    def rest_pages(self, endpoint: str, *, purpose: str, view: str | None = None) -> list:
        """Follow `Link: rel="next"` on the same path to explicit exhaustion; the `--paginate --slurp` shape."""
        url = f"{self.api_url}/{endpoint}"
        first_path = urlsplit(url).path
        seen, pages = set(), []
        while url:
            path = urlsplit(url).path
            if url in seen or path != first_path:
                self._fault(purpose, view, "partial", path)
                raise HttpError(200)
            seen.add(url)
            self._page_slot(view)
            response = self.send("GET", url, purpose=purpose)
            data = self._json(response, purpose, view, path)
            following = _next_link(response.headers or {})
            if not isinstance(data, list) or (not data and following):
                self._fault(purpose, view, "partial", path)
                raise HttpError(response.status)
            self._record(view, purpose, "GET", path, data)
            pages.append(data)
            url = urljoin(url, following) if following else None
        if view:
            self.view(view).complete = not self.view(view).faults
        return pages

    def graphql(self, query: str, variables: dict, *, purpose: str, view: str | None = None) -> dict:
        body = json.dumps({"query": query, "variables": variables}).encode()
        self._page_slot(view)
        response = self.send("POST", f"{self.api_url}/graphql", body, purpose=purpose)
        data = self._json(response, purpose, view, "/graphql")
        if not isinstance(data, dict):
            self._fault(purpose, view, "invalid", "/graphql")
            raise HttpError(response.status)
        if data.get("errors"):
            self._fault(purpose, view, "access", "/graphql")
        self._record(view, purpose, "POST", "/graphql", data)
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
        except (KeyError, TypeError):
            state.faults.add("invalid")
            return
        if not isinstance(nodes, list) or not isinstance(more, bool):
            state.faults.add("partial")
            return
        if (cursor is not None and cursor in state.cursors) or (more and (not isinstance(cursor, str) or not cursor)) \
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
        paginate = slurp = False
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
                if paginate or slurp or jq is not None or "query" not in raw:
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
                return sha + "\n"
            if paginate:
                return json.dumps(self.rest_pages(endpoint, purpose=purpose, view=view))
            data = self.get_json(f"{self.api_url}/{endpoint}", purpose=purpose, view=view)
            self._record(view, purpose, "GET", urlsplit(endpoint).path, data)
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
