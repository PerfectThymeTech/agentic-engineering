"""Report elapsed delivery time and waits for one SDD change."""

import argparse
import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from enum import Enum
from itertools import groupby, pairwise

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


def _passes(fields):
    count = fields.get("converge_passes", "")
    return int(count) if re.fullmatch(r"[0-9]+", count) else None


def publication_rows(change, opened, history, gap):
    spec = start = finish = None
    finished_passes = None
    for previous, rev in pairwise(history):
        if previous.spec is None or rev.spec is None:
            break
        if not previous.spec and rev.spec:
            spec = _push(change, rev, "spec.md")
            break
    specification = interval("Specification", "", [opened], [spec] if spec else [],
                             gap=None if spec else gap or Gap.UNAVAILABLE)
    try:
        for previous, rev in pairwise(history):
            if rev.gates is None or previous.gates is None:
                raise github.Unavailable("Missing ledger history")
            fields = _fields(rev.gates)
            if rev.gates and (fields.get("feature") != change.feature_dir.split("/")[1]
                              or fields.get("issue") != str(change.issue.number)):
                raise github.Ambiguous("Conflicting ledger identity")
            if (not start and fields.get("implement") == "in-progress"
                    and _fields(previous.gates).get("implement") == "pending"):
                start = _push(change, rev, "implement")
            converged = fields.get("implement") == "done" and fields.get("converge") == "converged"
            if converged and rev.tasks is None:
                raise github.Unavailable("Missing task history")
            tasks = re.findall(r"^- \[([ xX])\] T\d+\b", rev.tasks or "", re.M)
            if converged and tasks and " " not in tasks:
                passes = _passes(fields)
                # A later successful pass can publish without an intermediate unconverged state.
                if not finish or (passes is not None and (finished_passes is None or passes > finished_passes)):
                    finish, finished_passes = _push(change, rev, "converge"), passes
            else:
                finish = finished_passes = None
        if history and history[-1].sha != change.head:
            finish = finished_passes = None
            gap = gap or Gap.UNAVAILABLE
    except (github.Unavailable, github.Ambiguous) as error:
        finish = None
        gap = _gap(error)
    return [
        specification,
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
        refs = [e.reference for e in (row.start, *row.supporting, row.end) if e]
        print(f"| {label} | {times[0]} | {times[1]} | {_elapsed(row.result)} | "
              f"{'Yes' if row.overlap else 'No'} | {' → '.join(refs) or '—'} |")


def _order(row):
    first = next((e.instant for e in (row.start, row.end) if e and e.instant), None)
    return first is None, first, row.occurrence, row.stage == "Execution", row.stage


def _gap(error):
    return Gap.AMBIGUOUS if isinstance(error, github.Ambiguous) else Gap.UNAVAILABLE


def _comment(change, record, kind):
    return Event("comment", record["id"], kind, change.pull.id, instant(record.get("created_at")))


def _request_starts(change, request):
    if request.push_id and not request.gap_before:
        return [_push(change, request, "questions.md")]
    return []


def _wait(change, request, references, key, comments, gap):
    stage, number = key
    questions = re.findall(r"^##+ (Q[0-9]+)\b", request.questions, re.M)
    outstanding = set(questions)
    starts = _request_starts(change, request)
    replies = []
    conflicts = []
    if not outstanding or len(outstanding) != len(questions):
        gap = Gap.AMBIGUOUS
    approving = {o.upper() for o in re.findall(r"^\|\s*([A-Z])\s*\|\s*Approve\b", request.questions, re.M | re.I)}
    notice = re.compile(r"<!-- sdd-notify:waiting:sdd:needs-input round=sdd:" + stage.lower() + r"\|[^ >]*\|"
                        + ("clarify" if stage == "Clarify" else "analyze") + rf"\|{number}(?: |-->)")
    for copies in getattr(comments, "disputed", {}).values():
        if any(str(c.get("id")) in references or notice.search(str(c.get("body"))) for c in copies):
            gap = Gap.AMBIGUOUS
    for record in comments or []:
        body = record.get("body")
        user = record.get("user")
        if not isinstance(body, str) or not isinstance(user, dict):
            continue
        if (user.get("type") == "Bot" and user.get("login") == "github-actions[bot]"
                and notice.search(body) and record.get("created_at") == record.get("updated_at")):
            event = _comment(change, record, "notice")
            if event.instant:
                starts.append(event)
        comment_id = str(record["id"])
        if comment_id not in references:
            continue
        event = _comment(change, record, "answer")
        if (user.get("type") != "User" or not user.get("login") or not event.instant
                or record.get("created_at") != record.get("updated_at")):
            gap = Gap.AMBIGUOUS
            continue
        command = re.fullmatch(r"@copilot(?:\+\S+)?\s+(.+)", body.strip(), re.I | re.S)
        if not command:
            continue
        if stage == "Approval":
            ids = set(questions) if command[1].strip().lower() == "approve" else {
                q for q, option in re.findall(r"\b(Q[0-9]+):\s*([A-Z])\b", command[1].upper())
                if option in approving}
        else:
            ids = set(re.findall(r"\b(Q[0-9]+):\s*(?=[^\s,])", command[1].upper()))
        if ids & set(questions):
            decision = references[comment_id]
            if decision and event.instant > decision.instant:
                gap = Gap.AMBIGUOUS
                if decision not in conflicts:
                    conflicts.append(decision)
                conflicts.append(event)
                continue
            if ids - outstanding:
                gap = Gap.AMBIGUOUS
            outstanding -= ids
            replies.append(event)
    starts.sort(key=lambda e: (e.instant is None, e.instant))
    replies.sort(key=lambda e: e.instant)
    if replies and starts and starts[0].instant and replies[0].instant < starts[0].instant:
        gap = Gap.AMBIGUOUS
    if not starts:
        gap = gap or Gap.UNAVAILABLE
    end = [replies.pop()] if replies and not outstanding else []
    return interval(stage, number, starts[:1], end, gap=gap, supporting=tuple(replies + conflicts))


def human_rows(change, history, comments, comment_gap):
    prefix = f"https://github.com/{change.pull.repo}/pull/{change.pull.number}#issuecomment-"
    reference = re.compile(re.escape(prefix) + r"([0-9]+)\b", re.I)

    def record_answers(references, rev):
        decision = _push(change, rev, "questions.md") if rev.push_id and instant(rev.published) else None
        for comment_id in reference.findall(rev.questions):
            if not references.get(comment_id):
                references[comment_id] = decision

    requests = []
    current = None
    rows = []
    history_gap = None
    interrupted = set()
    for previous, rev in pairwise(history):
        # A push that replaced the preceding undated snapshot adds no gap of its own.
        if rev.gap_before and rev.before != previous.sha:
            if current:
                interrupted.add(current[0])
            current = None
        try:
            if rev.questions is None:
                raise github.Unavailable("Missing question history")
            fields = _fields(rev.questions)
            if (fields.get("gate") in ("clarify", "analyze")
                    and fields.get("feature") != change.feature_dir.split("/")[1]):
                raise github.Ambiguous("Mismatched question set")
        except (github.Unavailable, github.Ambiguous) as error:
            history_gap = _gap(error)
            rows.append(interval("Question history", rev.sha, [], [], gap=history_gap))
            break
        gate, number = fields.get("gate"), fields.get("round", "")
        if gate not in ("clarify", "analyze") or not re.fullmatch("[1-9][0-9]*", number):
            current = None
            continue
        approval = gate == "analyze" and re.search(
            r"^#+ (?:Implementation approval|Q\d+: (?:Approval to implement|Implementation approval))\b", rev.questions, re.M | re.I)
        key = ("Approval" if approval else gate.capitalize(), number)
        if fields.get("status") == "open":
            # Recording a partial answer changes the file, not the published questions.
            prompts = re.findall(r"^(?:##+ Q[0-9]+\b|\*\*Question:\*\*|\|\s*[A-Z]\s*\|).*",
                                 rev.questions, re.M)
            if current != (key, prompts):
                current = (key, prompts)
                requests.append((key, rev, {}))
            elif rev.questions != requests[-1][1].questions:
                record_answers(requests[-1][2], rev)
        else:
            if current and current[0] == key and fields.get("status") == "answered":
                record_answers(requests[-1][2], rev)
            current = None
    keys = [key for key, _, _ in requests]
    for key, request, references in requests:
        if keys.count(key) > 1:
            starts = _request_starts(change, request)
            rows.append(interval(key[0], f"{key[1]} at {request.sha}", starts, [], gap=Gap.AMBIGUOUS))
        else:
            gap = comment_gap or (history_gap if current and current[0] == key else None)
            if key in interrupted or (current and current[0] == key and history[-1].sha != change.head):
                gap = gap or Gap.UNAVAILABLE
            rows.append(_wait(change, request, references, key, comments, gap))
    return rows or [interval("Human decisions", "", [], [], gap=Gap.UNAVAILABLE)]


def _triage(change, submission, threads, comments, source_gap):
    review = submission.identifier
    roots = {c["id"] for c in threads or [] if c.get("pull_request_review_id") == review
             and not c.get("in_reply_to_id")}
    rounds = {}
    decisions = {}
    # An edit can add the disposition or review reference after the record was created.
    edited = set()
    for reply in threads or []:
        parent = reply.get("in_reply_to_id")
        if type(parent) is not int or parent not in roots:
            continue
        key = github.triage_round(reply)
        if key:
            event = Event("reply", reply["id"], "created_at", change.pull.id, instant(reply.get("created_at")))
            rounds.setdefault(key, []).append((parent, event))
            if reply.get("created_at") != reply.get("updated_at"):
                edited.add(key)
        elif re.match(r"\s*triage:(?!\s*explain\b)", str(reply.get("body")), re.I):
            decisions.setdefault(parent, []).append(instant(reply.get("created_at")))

    def required(key, start):
        """Roots a round had to answer: no earlier disposition, or a decision reopened them."""
        if start is None:
            return roots
        needed = set()
        for root in roots:
            prior = [e.instant for other, results in rounds.items() if other != key
                     for parent, e in results if parent == root and e.instant and e.instant < start]
            if not prior or any(t is None or max(prior) < t < start for t in decisions.get(root, [])):
                needed.add(root)
        return needed

    url = f"https://github.com/{change.pull.repo}/pull/{change.pull.number}#pullrequestreview-{review}"
    for comment in comments or []:
        key = github.triage_round(comment)
        if (key and "### Review triage: round" in comment["body"]
                and re.search(re.escape(url) + r"\b", comment["body"], re.I)):
            rounds.setdefault(key, []).append((None, _comment(change, comment, "summary")))
            if comment.get("created_at") != comment.get("updated_at"):
                edited.add(key)
    contested = any(
        c.get("pull_request_review_id") == review or c.get("in_reply_to_id") in roots or c.get("id") in roots
        for copies in getattr(threads, "disputed", {}).values() for c in copies) or any(
        github.triage_round(c) and re.search(re.escape(url) + r"\b", str(c.get("body")), re.I)
        for copies in getattr(comments, "disputed", {}).values() for c in copies)
    rows = []
    for key, results in rounds.items():
        parents = {parent for parent, _ in results}
        known = sorted((e for _, e in results if e.instant), key=lambda e: e.instant)
        gap = None
        if len(known) != len(results) or (
                None not in parents and not required(key, known[0].instant if known else None) <= parents):
            gap = Gap.INCOMPLETE
        if contested or key == "unknown" or key in edited or (
                known and submission.instant and known[0].instant < submission.instant):
            gap = Gap.AMBIGUOUS
        end = [known.pop()] if known and not gap else []
        rows.append(interval("Triage", f"{review} / {key}", [submission], end,
                             supporting=tuple(known), gap=gap))
    return rows or [interval("Triage", str(review), [submission], [],
                             gap=Gap.AMBIGUOUS if contested else source_gap)]


def _requested_head(record, when, history, head):
    sha = record.get("commit_id")
    if sha is not None:
        return github._sha(sha)
    following = None
    for rev in reversed(history):
        if not rev.push_id:
            continue
        if _time(rev.published) <= when:
            # A missing update before the next push could have changed the requested head.
            if rev.sha == head or (following and not following.gap_before):
                return rev.sha
            return None
        following = rev
    return None


def _actor(kind, record):
    return github.reviewer(record.get("user" if kind == "submitted" else "requested_reviewer"))


def review_rows(change, history, timeline, reviews, threads, comments, gaps):
    actions = []
    rows = []
    undated = set()
    # Requests whose existence or order is uncertain make any pairing that uses them ambiguous.
    uncertain = set()
    for key, copies in getattr(timeline, "disputed", {}).items():
        for record in copies:
            if record.get("event") not in ("review_requested", "review_request_removed"):
                continue
            when = instant(record.get("created_at"))
            if not when:
                undated.add(github.reviewer(record.get("requested_reviewer")))
                continue
            actions.append((when, "disputed", record))
    for key, copies in getattr(reviews, "disputed", {}).items():
        undated.update(github.reviewer(c.get("user")) for c in copies)
        rows.append(interval("Review", str(key), [], [], gap=Gap.AMBIGUOUS))
    for record in timeline or []:
        kind = record["event"]
        if kind not in ("review_requested", "review_request_removed"):
            continue
        when = instant(record.get("created_at"))
        if not when:
            undated.add(github.reviewer(record.get("requested_reviewer")))
            event = Event("timeline", record["id"], kind, change.pull.id, None)
            rows.append(interval("Review request", str(record["id"]), [event], []))
            continue
        actions.append((when, kind, record))
    for review in reviews or []:
        if review.get("state") == "PENDING":
            continue
        when = instant(review.get("submitted_at"))
        if not when:
            undated.add(github.reviewer(review.get("user")))
            event = Event("review", review["id"], "submitted_at", change.pull.id, None)
            rows.append(interval("Review", str(review["id"]), [], [event]))
            continue
        actions.append((when, "submitted", review))

    # GitHub gives no order within one instant, so a removal tied with another action is unordered.
    removals = {(when, _actor(kind, record)) for when, kind, record in actions if kind == "review_request_removed"}
    tied = {(when, actor) for when, kind, record in actions if kind != "review_request_removed"
            and (when, actor := _actor(kind, record)) in removals and actor}
    pending = {}
    unmatched = []
    for when, kind, record in sorted(actions, key=lambda action: action[:2]):
        key = record["id"]
        if kind == "disputed":
            actor = github.reviewer(record.get("requested_reviewer"))
            request = Event("timeline", key, record["event"], change.pull.id, when)
            uncertain.add(request)
            if actor:
                pending.setdefault(actor, []).append(request)
            else:
                unmatched.append(request)
            continue
        if kind != "submitted":
            actor = github.reviewer(record.get("requested_reviewer"))
            if kind == "review_request_removed":
                if actor:
                    unmatched.extend(pending.pop(actor, []))
                continue
            try:
                revision = _requested_head(record, when, history, change.head)
            except github.Unavailable:
                revision = None
            request = Event("timeline", key, kind, change.pull.id, when, revision)
            if (when, actor) in tied:
                uncertain.add(request)
            if actor:
                pending.setdefault(actor, []).append(request)
            else:
                unmatched.append(request)
            continue
        actor = github.reviewer(record.get("user"))
        try:
            revision = github._sha(record.get("commit_id"))
        except github.Unavailable:
            revision = None
        submission = Event("review", key, "submitted_at", change.pull.id, when, revision)
        candidates = pending.pop(actor, [])
        gap = gaps.get("Review timeline")
        if not revision or any(not e.revision for e in candidates):
            gap = Gap.UNAVAILABLE
        elif not actor or any(e.revision != revision for e in candidates):
            gap = Gap.AMBIGUOUS
        elif actor in undated:
            gap = Gap.AMBIGUOUS if candidates else Gap.INCOMPLETE
        if (when, actor) in tied or uncertain.intersection(candidates):
            gap = Gap.AMBIGUOUS
        competing = tuple(candidates) if len(candidates) > 1 else ()
        rows.append(interval("Review", str(key), candidates, [submission], gap=gap,
                             supporting=competing))
        rows.extend(_triage(change, submission, threads, comments,
                            gaps.get("Review threads") or gaps.get("PR comments")))
    for requests in pending.values():
        unmatched.extend(requests)
    for request in unmatched:
        rows.append(interval("Review request", str(request.identifier), [request], [],
                             gap=Gap.AMBIGUOUS if request in uncertain else gaps.get("Reviews")))
    return rows or [interval("Review and triage", "", [], [], gap=Gap.UNAVAILABLE)]


def _time(value):
    when = instant(value)
    if not when:
        raise github.Unavailable("Missing historical timestamp")
    return when


def _admission(pull, merged):
    admitted = previous = None
    for record in github.queue_events(pull):
        key = record.get("id")
        when = _time(record.get("createdAt"))
        if not isinstance(key, str) or not re.fullmatch("[a-zA-Z0-9_-]+", key):
            raise github.Unavailable("Missing queue event ID")
        if when > merged.instant or (previous and when <= previous):
            raise github.Ambiguous("Uncertain queue ordering")
        if record.get("__typename") == "AddedToMergeQueueEvent" and not admitted:
            admitted = Event("queue", key, "admitted", pull.id, when)
        elif record.get("__typename") == "RemovedFromMergeQueueEvent" and admitted:
            admitted = None
        else:
            raise github.Ambiguous("Unpaired queue transition")
        previous = when
    return admitted


def _policy(pull, head, merged, threads):
    suite, sources, approvals = github.merge_rules(pull)
    evidence = [Event("suite", suite, "merge", pull.id, merged.instant, pull.merge_sha)]
    checks = {}
    required = 0
    for key, evaluations in sources.items():
        history = github.rule_history(pull, key)
        versions = [v for v in history if _time(v.get("updated_at")) <= merged.instant]
        if not versions:
            raise github.Unavailable("Missing policy history")
        version = max(versions, key=lambda v: _time(v["updated_at"]))
        updated = _time(version["updated_at"])
        if updated > head.instant or sum(_time(v["updated_at"]) == updated for v in versions) != 1:
            raise github.Unavailable("Policy changed during the final revision")
        rules = github.rules_at(pull, key, version)
        evidence.append(Event("ruleset", key, f"version-{version['version_id']}", pull.id, updated))
        for rule in rules:
            kind = rule.get("type")
            if kind in ("deletion", "non_fast_forward", "merge_queue", "copilot_code_review"):
                continue
            params = rule.get("parameters")
            if not isinstance(params, dict) or not any(r.get("rule_type") == kind for r in evaluations):
                raise github.Unavailable("Incomplete policy evidence")
            if kind == "required_status_checks":
                if params.get("strict_required_status_checks_policy") is not False:
                    raise github.Unavailable("Missing base freshness history")
                for check in github._rows(params.get("required_status_checks")):
                    context, app = check.get("context"), check.get("integration_id")
                    if not isinstance(context, str) or not context or (app is not None and type(app) is not int):
                        raise github.Unavailable("Invalid required check")
                    if context in checks and checks[context] != app:
                        raise github.Ambiguous("Conflicting check providers")
                    checks[context] = app
            elif kind == "pull_request":
                count = params.get("required_approving_review_count")
                if (type(count) is not int or count < 0 or params.get("require_code_owner_review") is not False
                        or params.get("require_last_push_approval") is not False
                        or params.get("required_review_thread_resolution") not in (True, False)
                        or (params["required_review_thread_resolution"] and threads != [])):
                    raise github.Unavailable("Missing historical review or thread conditions")
                if params["required_review_thread_resolution"] and getattr(threads, "disputed", None):
                    raise github.Ambiguous("Conflicting review thread evidence")
                required = max(required, count)
            else:
                raise github.Unavailable("Unsupported historical rule")
    if not checks and not required:
        raise github.Unavailable("Missing historical readiness conditions")
    return checks, required, approvals, evidence


def _check_changes(pull, required, boundary):
    if not required:
        return []
    runs, statuses = github.checks(pull)
    changes = []
    providers = {}
    for run in runs:
        name = run.get("name")
        if not isinstance(name, str) or name not in required:
            continue
        if run.get("head_sha") != pull.head:
            raise github.Ambiguous("Check on different head")
        app = github._id(github._object(run.get("app")).get("id"))
        if required[name] not in (None, -1, app):
            continue
        start = _time(run.get("started_at"))
        if start > boundary:
            continue
        if providers.setdefault(name, app) != app:
            raise github.Ambiguous("Multiple providers for required context")
        key = run["id"]
        changes.append((Event("check", key, "started_at", pull.id, start, pull.head), name, False))
        if run.get("completed_at"):
            end = _time(run["completed_at"])
            if end < start:
                raise github.Ambiguous("Reversed check timestamps")
            passed = run.get("conclusion") in ("success", "neutral", "skipped")
            changes.append((Event("check", key, "completed_at", pull.id, end, pull.head), name, passed))
    for status in statuses:
        name = status.get("context")
        if not isinstance(name, str) or name not in required:
            continue
        when = _time(status.get("created_at"))
        if when > boundary:
            continue
        if required[name] not in (None, -1) or providers.setdefault(name, "status") != "status":
            raise github.Ambiguous("Uncertain status provider")
        event = Event("status", status["id"], "created_at", pull.id, when, pull.head)
        changes.append((event, name, status.get("state") == "success"))
    return changes


def _review_changes(pull, timeline, reviews, head, boundary):
    changes = []
    dismissals = {}
    for item in timeline:
        kind = item["event"]
        if kind in ("review_requested", "review_request_removed"):
            continue
        when = _time(item.get("created_at"))
        # A later dismissal stays outside the replay but still names the review's original state.
        late = when > boundary
        if late and kind != "review_dismissed":
            continue
        event = Event("timeline", item["id"], kind, pull.id, when)
        if kind == "review_dismissed":
            dismissed = github._object(item.get("dismissed_review"))
            identifier = github._id(dismissed.get("review_id"))
            dismissals[identifier] = (event, str(dismissed.get("state")).upper(), late)
        elif kind == "head_ref_force_pushed":
            if when >= head.instant:
                raise github.Ambiguous("Uncertain final revision")
        else:
            changes.append((event, "draft", kind == "ready_for_review"))
    for review in reviews:
        state = review.get("state")
        if state in ("COMMENTED", "PENDING"):
            continue
        when = _time(review.get("submitted_at"))
        if when > boundary:
            continue
        key = review["id"]
        revision = github._sha(review.get("commit_id"))
        actor = github.reviewer(review.get("user"))
        dismissal = None
        if state == "DISMISSED":
            if key not in dismissals:
                raise github.Unavailable("Missing dismissal history")
            dismissal, state, late = dismissals.pop(key)
            if dismissal.instant <= when:
                raise github.Ambiguous("Uncertain dismissal order")
            if late:
                dismissal = None
        if state not in ("APPROVED", "CHANGES_REQUESTED"):
            raise github.Unavailable("Unknown review state")
        event = Event("review", key, "submitted_at", pull.id, when, revision)
        if revision != pull.head and state == "APPROVED":
            # It cannot approve the final head, but it supersedes the reviewer's earlier change request.
            if actor:
                changes.append((event, actor, None))
            continue
        # A change request on an earlier revision keeps blocking until dismissed or superseded.
        if not actor or (revision == pull.head and when < head.instant):
            raise github.Unavailable("Uncertain review applicability")
        changes.append((event, actor, state == "APPROVED"))
        if dismissal:
            changes.append((dismissal, actor, event))
    if any(not late for _, _, late in dismissals.values()):
        raise github.Unavailable("Missing dismissed review")
    return changes


def _disputed_effective_reviews(reviews, head):
    for copies in getattr(reviews, "disputed", {}).values():
        for review in copies:
            state = review.get("state")
            if state in ("COMMENTED", "PENDING"):
                continue
            if state in ("CHANGES_REQUESTED", "DISMISSED"):
                return True
            try:
                if github._sha(review.get("commit_id")) == head:
                    return True
            except github.Unavailable:
                return True
    return False


def _ready(pull, history, timeline, reviews, threads, merged, admission):
    boundary = (admission or merged).instant
    if (not history or history[-1].sha != pull.head or not history[-1].push_id
            or timeline is None or reviews is None):
        raise github.Unavailable("Missing final revision or review history")
    if any(r.get("event") in github.TIMELINE_EVENTS[2:]
           for copies in timeline.disputed.values() for r in copies) or _disputed_effective_reviews(reviews, pull.head):
        raise github.Ambiguous("Conflicting readiness evidence")
    head = Event("push", history[-1].push_id, "head", pull.id, _time(history[-1].published), pull.head)
    created = Event("PR", pull.number, "created_at", pull.id, _time(pull.created_at))
    floor = max((head, created), key=lambda e: e.instant)
    if floor.instant > boundary:
        raise github.Ambiguous("Admission predates final revision")
    checks, required, approvals, evidence = _policy(pull, head, merged, threads)
    evidence.extend([head, created])
    changes = [(floor, "published", True)]
    changes.extend((event, ("check", name), ok) for event, name, ok in _check_changes(pull, checks, boundary))
    changes.extend(_review_changes(pull, timeline, reviews, head, boundary))
    passing, votes = {}, {}
    candidate = None
    changes.sort(key=lambda change: change[0].instant)
    first_draft = next((ok for _, condition, ok in changes if condition == "draft"), None)
    if first_draft is True:
        passing["draft"] = None
    running = set()
    for when, batch in groupby(changes, key=lambda change: change[0].instant):
        if when > boundary:
            break
        seen = {}
        for event, condition, ok in batch:
            if event.source == "check":
                if event.kind == "started_at":
                    if condition in running:
                        raise github.Ambiguous("Overlapping checks for one required context")
                    running.add(condition)
                else:
                    running.discard(condition)
            prior = seen.get(condition)
            # A zero-duration check starts and completes at one instant.
            if prior and not (event.source == prior.source == "check" and event.identifier == prior.identifier
                              and (prior.kind, event.kind) == ("started_at", "completed_at")):
                raise github.Ambiguous("Unresolved readiness ordering")
            seen[condition] = event
            if condition in ("draft", "published") or isinstance(condition, tuple):
                passing[condition] = event if ok else None
            elif isinstance(ok, Event):
                # A dismissal withdraws only the review it names, not a newer one.
                if votes.get(condition, (None,))[0] == ok:
                    del votes[condition]
            elif ok is None:
                votes.pop(condition, None)
            else:
                votes[condition] = (event, ok)
        ready = (passing.get("published") and passing.get("draft", True)
                 and all(passing.get(("check", name)) for name in checks)
                 and all(ok for _, ok in votes.values())
                 and sum(v.identifier in approvals for v, _ in votes.values()) >= required)
        candidate = (candidate or event) if ready else None
    if not candidate:
        raise github.Unavailable("No sustained readiness evidence")
    evidence.extend(passing.values())
    evidence.extend(v for v, _ in votes.values())
    if admission:
        evidence.append(admission)
    return interval("Ready to merge", "", [candidate], [merged],
                    supporting=tuple(dict.fromkeys(e for e in evidence if e != candidate)))


def readiness_rows(pull, history, timeline, reviews, threads, merged):
    if not merged.instant:
        return [interval("Ready to merge", "", [], [], gap=Gap.INCOMPLETE)]
    rows = []
    try:
        admission = _admission(pull, merged)
        if admission:
            rows.append(interval("Merge queue", "", [admission], [merged]))
        rows.append(_ready(pull, history, timeline, reviews, threads, merged, admission))
    except (github.Unavailable, github.Ambiguous) as error:
        rows.append(interval("Ready to merge", "", [], [merged], gap=_gap(error)))
    return rows


def _job_rows(pull, sha, occurrence, job):
    label = f"{occurrence} / job {job['id']}"

    def endpoint(field):
        return Event("job", job["id"], field, pull.id, instant(job.get(field)), sha, label)

    created = endpoint("created_at")
    started = []
    finished = []
    if (job.get("status") in ("in_progress", "completed")
            and job.get("conclusion") not in ("skipped", "action_required")):
        started = [endpoint("started_at")]
        if job["status"] == "completed":
            finished = [endpoint("completed_at")]
    return [interval("Queue", label, [created], started),
            interval("Execution", label, started, finished)]


def ci_rows(pull, heads):
    rows = []
    for sha in heads:
        try:
            runs = github.workflow_runs(pull, sha)
        except (github.Unavailable, github.Ambiguous) as error:
            rows.append(interval("CI revision", sha, [], [], gap=_gap(error)))
            continue
        for record in runs:
            run = record["id"]
            try:
                attempts = github.linked_attempts(pull, sha, record)
            except (github.Unavailable, github.Ambiguous) as error:
                rows.append(interval("CI run", str(run), [], [], gap=_gap(error)))
                continue
            for attempt in attempts:
                occurrence = f"run {run} / attempt {attempt}"
                try:
                    jobs, disputed = github.attempt_jobs(pull, sha, run, attempt)
                except (github.Unavailable, github.Ambiguous) as error:
                    rows.append(interval("CI", occurrence, [], [], gap=_gap(error)))
                    continue
                if disputed:
                    rows.append(interval("CI", occurrence, [], [], gap=Gap.AMBIGUOUS))
                for job in jobs:
                    rows.extend(_job_rows(pull, sha, occurrence, job))
    return rows


def session_rows(pull):
    rows = []
    tasks = {}
    for archived in (False, True):
        try:
            summaries = github.agent_tasks(pull, archived)
        except github.Unavailable:
            rows.append(interval("Archived tasks" if archived else "Active tasks", "", [], [],
                                 gap=Gap.UNAVAILABLE))
            continue
        for summary in summaries:
            try:
                key = github.linked_task(pull, summary)
                if not key:
                    continue
                if tasks.setdefault(key, summary) != summary:
                    tasks[key] = None
            except (github.Unavailable, github.Ambiguous) as error:
                rows.append(interval("Task attribution", "", [], [], gap=_gap(error)))
    observed = {}
    for key, summary in tasks.items():
        try:
            if summary is None:
                raise github.Ambiguous("Conflicting task records")
            sessions, disputed = github.agent_sessions(pull, key, summary)
        except (github.Unavailable, github.Ambiguous) as error:
            rows.append(interval("Task", key, [], [], gap=_gap(error)))
            continue
        if disputed:
            rows.append(interval("Task", key, [], [], gap=Gap.AMBIGUOUS))
        for session in sessions:
            if observed.setdefault(session.id, session) != session:
                observed[session.id] = None
    for key, session in observed.items():
        if session is None:
            rows.append(interval("Session", key, [], [], gap=Gap.AMBIGUOUS))
            continue
        label = f"{key} / task {session.task_id}"
        start = Event("session", key, "created_at", pull.id, instant(session.created_at), occurrence=label)
        end = Event("session", key, "completed_at", pull.id, instant(session.completed_at), occurrence=label)
        conflict = ()
        if session.nonterminal and end.instant is not None:
            conflict = (Event("session", key, "nonterminal_state", pull.id, None),)
        rows.append(interval("Session", label, [start], [end], supporting=conflict,
                             gap=Gap.AMBIGUOUS if conflict else None))
    return rows or [interval("Sessions", "", [], [], gap=Gap.UNAVAILABLE)]


def _ordered_history(history):
    dated = [(rev.sha, when) for rev in history if rev.push_id and (when := instant(rev.published))]
    disputed = {rev.sha for rev in history if rev.disputed}
    # Reject both sides of every inversion, without choosing which timestamp to trust.
    for sequence, extreme in ((dated, max), (reversed(dated), min)):
        bound = None
        for sha, when in sequence:
            bound = extreme(bound, when) if bound else when
            if when != bound:
                disputed.add(sha)
    if not disputed:
        return history
    result = []
    interrupted = False
    for rev in history:
        if rev.sha in disputed:
            interrupted = True
            continue
        result.append(replace(rev, gap_before=True) if interrupted else rev)
        interrupted = False
    return result


def stages(change, opened, merged):
    history = []
    heads = [change.head]
    coverage = []
    try:
        try:
            base, heads = github.commit_history(change.pull)
        except (github.Unavailable, github.Ambiguous) as error:
            coverage.append(interval("CI history", "", [], [], gap=_gap(error)))
            raise
        revisions = github.revisions(change, base, heads)
        history = _ordered_history(revisions)
        published = [rev for rev in history if rev.push_id]
        # First transitions require an unbroken prefix. A later head still proves its own push.
        stop = next((i for i, rev in enumerate(published) if rev.gap_before), len(published))
        gap = Gap.AMBIGUOUS if len(history) != len(revisions) else None
        rows = publication_rows(change, opened, history[:1] + published[:stop], gap)
        if stop < len(published) or (published or history)[-1].sha != change.head:
            rows.append(interval("Push history", "", [], [], gap=gap or Gap.UNAVAILABLE))
    except (github.Unavailable, github.Ambiguous) as error:
        history = []
        rows = publication_rows(change, opened, [], _gap(error))
    gaps = {}

    def read(label, source):
        try:
            return source(change)
        except (github.Unavailable, github.Ambiguous) as error:
            gaps[label] = _gap(error)
            rows.append(interval(label, "", [], [], gap=gaps[label]))
            return None

    comments = read("PR comments", github.comments)
    rows.extend(human_rows(change, history, comments, gaps.get("PR comments")))
    timeline = read("Review timeline", github.timeline)
    reviews = read("Reviews", github.reviews)
    threads = read("Review threads", github.review_comments)
    rows.extend(review_rows(change, history, timeline, reviews, threads, comments, gaps))
    rows.extend(readiness_rows(change.pull, history, timeline, reviews, threads, merged))
    attempts = coverage + ci_rows(change.pull, heads)
    return rows, attempts or [interval("CI", "", [], [], gap=Gap.UNAVAILABLE)]


def _identity_gap(error, opened, merged=None):
    print(f"Delivery: {_gap(error).value} — cannot verify a stable issue and PR link.\n")
    for event in (opened, merged):
        if event and event.instant:
            print(f"- {event.reference}: {event.instant}")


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
    except (github.Unavailable, github.Ambiguous) as error:
        _identity_gap(error, opened, merged)
        return 0
    rows, attempts = stages(change, opened, merged)
    sessions = session_rows(pull)
    try:
        github.recheck(change)
    except (github.Unavailable, github.Ambiguous) as error:
        _identity_gap(error, opened)
        return 0
    _table([interval("Delivery", "", [opened], [merged] if pull.merged else [])])
    print("\nElapsed time, not effort or savings. Overlapping rows do not add up to delivery.")
    components = mark_overlaps(rows + attempts + sessions)
    offset = 0
    for heading, section in (("Stages", rows), ("CI attempts", attempts), ("Agent sessions", sessions)):
        print(f"\n## {heading}\n")
        _table(sorted(components[offset:offset + len(section)], key=_order))
        offset += len(section)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
