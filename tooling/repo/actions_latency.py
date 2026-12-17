"""Measure GitHub Actions and SDD handoff latency over one or two UTC windows."""

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlencode


class ReportParser(argparse.ArgumentParser):
    def error(self, message):
        # argparse diagnostics can contain arbitrary argument values.
        self.print_usage(sys.stderr)
        self.exit(2, "error: invalid arguments; see --help for the expected format\n")


class StoreOnce(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.exit(2, "error: specify each option only once\n")
        setattr(namespace, self.dest, values)


def utc_instant(value: str) -> datetime:
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z", value):
        raise ValueError("expected a UTC timestamp ending in Z")
    return datetime.fromisoformat(value[:-1]).replace(tzinfo=timezone.utc)


def local_file(value: str) -> Path:
    path = Path(value)
    if (not path.name or value.startswith("-") or "://" in value or not value.isprintable()
            or ".." in value.replace("\\", "/").split("/")):
        raise ValueError("expected a local file path")
    return path


def valid_repo(value: str) -> bool:
    if not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*/[A-Za-z0-9_.][A-Za-z0-9_.-]{0,99}", value):
        return False
    owner, repo = value.split("/")
    return len(owner) <= 39 and repo not in (".", "..")


def parse_args(argv=None, *, observed_at=None) -> argparse.Namespace:
    parser = ReportParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--repo", action=StoreOnce, required=True, metavar="OWNER/REPO")
    parser.add_argument("--window", action=StoreOnce, required=True, nargs=2, type=utc_instant, metavar=("START", "END"),
                        help="baseline UTC timestamps (YYYY-MM-DDTHH:MM:SSZ), start inclusive, end exclusive")
    parser.add_argument("--compare", action=StoreOnce, nargs=2, type=utc_instant, metavar=("START", "END"),
                        help="optional second UTC window")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--replay", action=StoreOnce, type=local_file, metavar="FILE",
                       help="use offline JSON instead of GitHub")
    modes.add_argument("--evidence", action=StoreOnce, type=local_file, metavar="FILE",
                       help="supplement live reads with local JSON")
    args = parser.parse_args(argv)

    if not valid_repo(args.repo):
        parser.exit(2, "error: expected --repo OWNER/REPO\n")

    args.observed_at = observed_at if observed_at is not None else datetime.now(timezone.utc)
    for window in (args.window, args.compare):
        if window and not window[0] < window[1] <= args.observed_at:
            parser.exit(2, "error: expected start < end <= observation time for each window\n")
    return args


@dataclass
class Pages:
    records: list[dict]
    gap: str | None = None


def positive_int(value) -> bool:
    return type(value) is int and value > 0


def _get_page(endpoint):
    try:
        result = subprocess.run(
            ["gh", "api", "--method", "GET", "--hostname", "github.com", endpoint],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
            env={**os.environ, "GH_PROMPT_DISABLED": "1"})
    except subprocess.TimeoutExpired:
        return None, "timeout"
    except OSError:
        return None, "unavailable"
    if result.returncode:
        error = result.stderr.lower()
        if b"rate limit" in error or b"http 429" in error:
            return None, "rate limited"
        if b"http 403" in error or b"http 401" in error:
            return None, "denied"
        return None, "unavailable"
    try:
        return json.loads(result.stdout), None
    except (ValueError, RecursionError):
        return None, "invalid response"


def read_pages(repo: str, path: str, *, created: str | None = None) -> Pages:
    """Keep verified pages even when a later request fails or pagination shifts."""
    if not valid_repo(repo):
        raise ValueError("invalid repository")
    params = {"per_page": 100}
    key = None
    limit = 100
    if path == "actions/runs" and created:
        key = "workflow_runs"
        params["created"] = created
        limit = 10  # Filtered Actions searches stop at 1,000 results.
    elif re.fullmatch(r"actions/runs/[1-9][0-9]*/attempts/[1-9][0-9]*/jobs", path):
        key = "jobs"
    elif path == "events":
        limit = 3
    elif path == "pulls":
        params.update(state="all", sort="updated", direction="desc")
    elif not re.fullmatch(r"pulls/[1-9][0-9]*/(?:reviews|comments)|issues/[1-9][0-9]*/comments", path):
        raise ValueError("unsupported endpoint")

    records = []
    seen = set()
    total = None
    for number in range(1, limit + 1):
        params["page"] = number
        page, gap = _get_page(f"repos/{repo}/{path}?{urlencode(params)}")
        if gap:
            return Pages(records, gap)
        if key:
            count = page.get("total_count") if isinstance(page, dict) else None
            if type(count) is not int or count < 0:
                return Pages(records, "invalid response")
            if total is not None and count != total:
                return Pages(records, "inconsistent pages")
            total = count
            page = page.get(key)
        if not isinstance(page, list) or len(page) > 100:
            return Pages(records, "invalid response")
        ids = set()
        for row in page:
            identity = row.get("id") if isinstance(row, dict) else None
            if not positive_int(identity) and not (path == "events" and isinstance(identity, str)
                                                   and re.fullmatch(r"[1-9][0-9]*", identity)):
                return Pages(records, "invalid response")
            ids.add(str(identity))
        if len(ids) != len(page) or seen.intersection(ids) or (total is not None and len(seen) + len(ids) > total):
            return Pages(records, "inconsistent pages")
        seen.update(ids)
        records.extend(page)
        if total == len(records):
            return Pages(records, "capped" if key == "workflow_runs" and total == 1000 else None)
        if len(page) < 100:
            return Pages(records, "inconsistent pages" if total is not None else None)
    return Pages(records, "capped")


if __name__ == "__main__":
    parse_args()
