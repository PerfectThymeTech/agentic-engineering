"""Measure GitHub Actions and SDD handoff latency over one or two UTC windows."""

import argparse
from datetime import datetime, timezone
from pathlib import Path
import re
import sys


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

    if not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*/[A-Za-z0-9_.][A-Za-z0-9_.-]{0,99}", args.repo):
        parser.exit(2, "error: expected --repo OWNER/REPO\n")
    owner, repo = args.repo.split("/")
    if len(owner) > 39 or repo in (".", ".."):
        parser.exit(2, "error: invalid repository name\n")

    args.observed_at = observed_at if observed_at is not None else datetime.now(timezone.utc)
    for window in (args.window, args.compare):
        if window and not window[0] < window[1] <= args.observed_at:
            parser.exit(2, "error: expected start < end <= observation time for each window\n")
    return args


if __name__ == "__main__":
    parse_args()
