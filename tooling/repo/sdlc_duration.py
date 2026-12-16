"""Report elapsed delivery time and waits for one SDD change."""

import argparse
import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from enum import Enum

from tooling.repo import sdlc_github as github


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, "Expected --repo OWNER/REPO --issue N --pr M\n")


def _number(value: str) -> int:
    digits = value.lstrip("0")
    if not re.fullmatch(r"[1-9][0-9]{0,9}", digits) or int(digits) > 2**31 - 1:
        raise ValueError("Expected a positive GitHub number")
    return int(digits)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = _Parser(prog="python3 -m tooling.repo.sdlc_duration", description=__doc__, allow_abbrev=False)
    parser.add_argument("--repo", required=True, action="append", metavar="OWNER/REPO")
    parser.add_argument("--issue", required=True, action="append", type=_number, metavar="N")
    parser.add_argument("--pr", required=True, action="append", type=_number, metavar="M")
    args = parser.parse_args(argv)
    if any(len(values) != 1 for values in vars(args).values()):
        parser.error("Duplicate argument")
    repo = args.repo[0]
    if (not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]*/[a-zA-Z0-9_.][a-zA-Z0-9_.-]*", repo)
            or repo.split("/")[1] in (".", "..")):
        parser.error("Invalid repository")
    return argparse.Namespace(repo=repo, issue=args.issue[0], pr=args.pr[0])


@dataclass(frozen=True, order=True)
class Instant:
    """Keep the fraction separate: datetime silently truncates beyond microseconds."""

    second: datetime
    fraction: Decimal

    def __str__(self) -> str:
        return self.second.strftime("%Y-%m-%d %H:%M:%S") + format(self.fraction, "f")[1:] + "Z"

    def __sub__(self, start: "Instant") -> Decimal:
        delta = self.second - start.second
        with localcontext() as context:
            # At most twelve whole-second digits across datetime's supported years.
            context.prec = 12 - min(self.fraction.as_tuple().exponent, start.fraction.as_tuple().exponent)
            return Decimal(delta.days * 86400 + delta.seconds) + self.fraction - start.fraction


def instant(value: object) -> Instant | None:
    if not isinstance(value, str):
        return None
    match = re.fullmatch(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(\.\d+)?(Z|[+-]\d\d:[0-5]\d)", value, re.ASCII)
    if not match:
        return None
    try:
        second = datetime.fromisoformat(match[1] + match[3].replace("Z", "+00:00"))
        return Instant(second.astimezone(timezone.utc), Decimal(match[2] or "0"))
    except (ValueError, OverflowError):
        return None


@dataclass(frozen=True)
class Event:
    source: str
    identifier: int | str
    kind: str
    change_id: int
    instant: Instant | None
    revision: str | None = None
    occurrence: str | None = None

    def __post_init__(self):
        if not all(isinstance(label, str) and re.fullmatch(r"[a-zA-Z0-9_.-]+", label)
                   for label in (self.source, self.kind)):
            raise ValueError("Invalid event label")
        if not (type(self.identifier) is int and self.identifier > 0
                or isinstance(self.identifier, str) and re.fullmatch(r"[a-zA-Z0-9_-]+", self.identifier)):
            raise ValueError("Invalid event ID")
        if self.revision is not None and not re.fullmatch(r"[0-9a-f]{40}", self.revision):
            raise ValueError("Invalid event revision")

    @property
    def key(self) -> tuple[str, int | str, str]:
        return self.source, self.identifier, self.kind

    @property
    def reference(self) -> str:
        suffix = f" at {self.revision}" if self.revision else ""
        return f"{self.source} #{self.identifier} {self.kind}{suffix}"


class Gap(Enum):
    INCOMPLETE = "incomplete: missing endpoint or timestamp"
    UNAVAILABLE = "unavailable: source absent or unreadable"
    AMBIGUOUS = "ambiguous: conflicting or uncertain evidence"


@dataclass(frozen=True)
class Interval:
    stage: str
    occurrence: str
    start: Event | None
    end: Event | None
    result: Decimal | Gap
    supporting: tuple[Event, ...] = ()
    overlap: bool = False


def interval(stage: str, occurrence: str, starts: Iterable[Event], ends: Iterable[Event],
             *, gap: Gap | None = None, supporting: tuple[Event, ...] = ()) -> Interval:
    """Pair candidates for one occurrence, retaining only unambiguous endpoints."""
    left, right = set(starts), set(ends)
    start = next(iter(left)) if len(left) == 1 else None
    end = next(iter(right)) if len(right) == 1 else None
    if len(left) > 1 or len(right) > 1:
        gap = Gap.AMBIGUOUS
    elif start and end and (start.change_id != end.change_id or start.key == end.key):
        gap = Gap.AMBIGUOUS
    elif not start or not end or start.instant is None or end.instant is None:
        gap = gap or Gap.INCOMPLETE
    elif end.instant < start.instant:
        gap = Gap.AMBIGUOUS
    result = gap if gap else end.instant - start.instant
    return Interval(stage, occurrence, start, end, result, supporting)


def mark_overlaps(rows: list[Interval]) -> list[Interval]:
    """Sweep positive component intervals in start order, preserving output order."""
    components = [i for i, row in enumerate(rows) if row.stage != "Delivery"
                  and isinstance(row.result, Decimal) and row.result > 0]
    marked = set()
    longest = None
    for i in sorted(components, key=lambda index: rows[index].start.instant):
        if longest is not None and rows[i].start.instant < rows[longest].end.instant:
            marked.update((i, longest))
        if longest is None or rows[i].end.instant > rows[longest].end.instant:
            longest = i
    return [replace(row, overlap=i in marked) for i, row in enumerate(rows)]


def _fields(text: str) -> dict[str, str]:
    match = re.match(r"---\n(.*?)\n---(?:\n|$)", text.replace("\r\n", "\n"), re.S)
    if not match:
        return {}
    pairs = re.findall(r"^(\w+):[ \t]*(.*)$", match[1], re.M)
    if len(dict(pairs)) != len(pairs):
        raise github.Ambiguous("Conflicting artifact fields")
    return dict(pairs)


def _push(change, rev, kind):
    return Event("push", rev.push_id, kind, change.pull.id, instant(rev.published), rev.sha)


def publication_rows(change, opened, history, gap):
    spec = start = finish = None
    if history:
        previous = history[0]
        for rev in history[1:]:
            if not spec and not previous.spec and rev.spec:
                spec = _push(change, rev, "spec.md")
            fields = _fields(rev.gates)
            if rev.gates and (fields.get("feature") != change.feature_dir.split("/")[1]
                              or fields.get("issue") != str(change.issue.number)):
                raise github.Ambiguous("Conflicting ledger identity")
            if (not start and fields.get("implement") == "in-progress"
                    and _fields(previous.gates).get("implement") == "pending"):
                start = _push(change, rev, "implement")
            tasks = re.findall(r"^- \[([ xX])\] T\d+\b", rev.tasks, re.M)
            if (fields.get("implement") == "done" and fields.get("converge") == "converged"
                    and tasks and " " not in tasks):
                finish = finish or _push(change, rev, "converge")
            else:
                finish = None
            previous = rev
        if previous.sha != change.head:
            finish = None
            gap = Gap.UNAVAILABLE
    return [
        interval("Specification", "", [opened], [spec] if spec else [],
                 gap=None if spec else gap or Gap.UNAVAILABLE),
        interval("Implementation", "", [start] if start else [], [finish] if finish else [], gap=gap),
    ]


def _elapsed(result: Decimal | Gap) -> str:
    if isinstance(result, Gap):
        return result.value
    if result and result == int(result):
        for unit, seconds in (("hour", 3600), ("min", 60)):
            count, remainder = divmod(int(result), seconds)
            if not remainder:
                return f"{count} {unit}" + ("s" if unit == "hour" and count != 1 else "")
    return f"{result:f} s"


def _table(rows):
    print("| Stage / occurrence | Start event (UTC) | End event (UTC) | Elapsed or gap | Overlap | Evidence |")
    print("| --- | --- | --- | --- | --- | --- |")
    for row in rows:
        label = f"{row.stage} {row.occurrence}".rstrip()
        times = [e.instant if e and e.instant else "—" for e in (row.start, row.end)]
        refs = [e.reference for e in (row.start, row.end, *row.supporting) if e]
        print(f"| {label} | {times[0]} | {times[1]} | {_elapsed(row.result)} | "
              f"{'Yes' if row.overlap else 'No'} | {' → '.join(refs) or '—'} |")


def _order(row):
    first = next((e.instant for e in (row.start, row.end) if e and e.instant), None)
    return first is None, first, row.stage, row.occurrence


def stages(change, opened):
    try:
        history = github.revisions(change)
        times = [instant(rev.published) for rev in history[1:]]
        if any(t is None for t in times):
            raise github.Unavailable("Missing push timestamp")
        if times != sorted(times):
            raise github.Ambiguous("Push order conflicts with timestamps")
        return publication_rows(change, opened, history, None)
    except (github.Unavailable, github.Ambiguous) as error:
        gap = Gap.AMBIGUOUS if isinstance(error, github.Ambiguous) else Gap.UNAVAILABLE
        return publication_rows(change, opened, [], gap)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        issue = github.read_issue(args.repo, args.issue)
        pull = github.read_pull(args.repo, args.pr)
    except (github.Unavailable, github.Ambiguous):
        print("Cannot verify the requested issue and PR.", file=sys.stderr)
        return 1
    opened = Event("issue", issue.number, "created_at", pull.id, instant(issue.created_at))
    merged = Event("PR", pull.number, "merged_at", pull.id, instant(pull.merged_at))
    print(f"# SDLC: {issue.repo} issue #{issue.number} · PR #{pull.number}\n")
    try:
        change = github.resolve_change(issue, pull)
        rows = stages(change, opened)
        github.recheck(change)
    except (github.Unavailable, github.Ambiguous) as error:
        gap = Gap.AMBIGUOUS if isinstance(error, github.Ambiguous) else Gap.UNAVAILABLE
        print(f"Delivery: {gap.value} — change identity not established.")
        return 0
    _table([interval("Delivery", "", [opened], [merged] if pull.merged else [])])
    print("\nElapsed time, not effort or savings. Overlapping rows do not add up to delivery.")
    print("\n## Stages\n")
    _table(sorted(mark_overlaps(rows), key=_order))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
