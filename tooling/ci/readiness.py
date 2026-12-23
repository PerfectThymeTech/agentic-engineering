"""Offline policy for cloud SDD draft readiness."""

import base64
import hashlib
import json
import re
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Literal

from ci_recovery import Ineligible, Stop, _timestamp

HOLD_LABEL = "sdd:hold-ready"
TRACKING_LABEL = "sdd:ready-tracked"
TRACKING_MARKER = "<!-- sdd-readiness:v1 "


def eligible_request(labels) -> bool:
    """A closing issue is an SDD request when it is a feature or a bug, and never an idea assessment."""
    names = set(labels)
    return ("sdd:feature" in names or "bug" in names) and "assess:idea" not in names


@dataclass(frozen=True)
class Policy:
    revision: str
    mode: str

    @property
    def automatic(self) -> bool:
        return self.mode == "auto"


def _policy_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    # Check before converting to a dict so a second mode cannot override the first.
    if len(pairs) != 1 or pairs[0][0] != "mode":
        raise ValueError("Readiness policy requires exactly one mode")
    return dict(pairs)


def read_policy(root: Path, *, checkout_sha: str, default_sha: str) -> Policy:
    """Read only the trusted default-branch checkout. Invalid policy blocks promotion."""
    if (not isinstance(checkout_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", checkout_sha)
            or checkout_sha != default_sha):
        raise ValueError("Readiness policy checkout does not match the current default revision")

    path = root / ".github/sdd-readiness.json"
    try:
        if path.parent.is_symlink() or path.is_symlink() or not path.is_file():
            raise ValueError("Expected a regular readiness policy file")
        document = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_policy_object)
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Cannot read readiness policy JSON") from exc
    if not isinstance(document, dict) or document["mode"] not in ("auto", "manual"):
        raise ValueError("Readiness policy mode must be auto or manual")
    return Policy(checkout_sha, document["mode"])


@dataclass(frozen=True)
class HoldEvent:
    id: int
    kind: str
    created_at: str
    actor_id: int
    human: bool
    maintainer: bool = False


@dataclass(frozen=True)
class Holds:
    """Verified draft round and ordered intervening changes, separate from the ready event."""
    clear: bool
    round_id: str
    changes: tuple[HoldEvent, ...]
    ready_event: HoldEvent | None = None
    label_held: bool = False
    return_held: bool = False
    commits: tuple[str, ...] = ()

    @property
    def history(self) -> str:
        # Bind the complete prefix without copying an unbounded timeline into the bot comment.
        boundary = (self.commits, [asdict(event) for event in self.changes])
        return hashlib.sha256(json.dumps(boundary, sort_keys=True).encode()).hexdigest()

    @property
    def ready_actor_id(self) -> int | None:
        return self.ready_event.actor_id if self.ready_event else None

    @property
    def return_event(self) -> HoldEvent | None:
        return next((e for e in reversed(self.changes) if e.kind == "convert_to_draft"), None)


def hold_history(node_id: str, created_at: str, draft: bool, labeled: bool,
                 events: tuple[HoldEvent, ...]) -> Holds:
    round_id = f"created:{node_id}:{created_at}"
    applied = label_held = return_held = False
    ready = None
    for event in events:
        if event.kind == "labeled":
            if applied:
                raise ValueError("Missing hold removal")
            applied = label_held = True
        elif event.kind == "unlabeled":
            if not applied:
                raise ValueError("Missing hold application")
            applied = False
            label_held = not (event.human and event.maintainer)
        elif event.kind == "convert_to_draft":
            if ready is None and return_held:
                raise ValueError("Missing intervening readiness event")
            round_id = f"returned:{event.id}"
            return_held = True
            ready = None
        elif event.kind == "ready_for_review":
            if ready is not None:
                raise ValueError("Missing intervening conversion")
            ready = event
            if event.human and not draft:
                return_held = False

    # A missing removal or conversion is not evidence that a human released the hold.
    label_held |= labeled
    return_held |= draft and ready is not None
    # Only the expected final ready event may differ across a successful write.
    changes = events[:-1] if ready is not None and events[-1] == ready else events
    return Holds(not (label_held or return_held), round_id, changes, ready, label_held, return_held)


@dataclass(frozen=True)
class LiveState:
    state: Literal["draft", "ready", "closed", "unknown"]
    head: str | None
    blocked: bool
    holds: Holds | None


def permits_ready(policy: Policy, base: str, head: str, live: LiveState) -> bool:
    holds = live.holds
    return (policy.automatic and policy.revision == base and live.state == "draft" and live.head == head
            and not live.blocked and holds is not None and holds.clear is True and bool(holds.round_id)
            and holds.ready_actor_id is None)


@dataclass(frozen=True)
class Outcome:
    result: Literal["confirmed", "denied", "uncertain", "disputed"]
    state: str
    head: str | None
    alert: str = ""


def reconcile(head: str, writer_id: int, before: Holds, live: LiveState, *, denied: bool,
              response_conflict: bool) -> Outcome:
    """A response alone cannot prove who changed the draft, or which revision became ready."""
    holds = live.holds
    conflict = response_conflict or live.head not in (None, head) or live.state == "closed" or live.blocked
    if holds is not None:
        conflict |= holds.clear is not True or replace(holds, ready_event=None) != before
        if holds.ready_actor_id is not None:
            conflict |= live.state != "ready" or holds.ready_actor_id != writer_id
    if conflict:
        return Outcome("disputed", live.state, live.head,
                       "Maintainer: inspect the PR timeline for a racing change. Do not retry or dispatch.")
    if live.state == "ready" and live.head == head and holds is not None and holds.ready_actor_id == writer_id:
        return Outcome("confirmed", live.state, live.head)
    if denied and live.state == "draft":
        return Outcome("denied", live.state, live.head)
    return Outcome("uncertain", live.state, live.head, "Maintainer: verify readiness and the PR timeline.")


def _positive(value: object) -> bool:
    return type(value) is int and value > 0


@dataclass(frozen=True)
class ReadyHandoff:
    repo: str
    repo_id: int
    number: int
    branch: str
    head: str
    base: str
    round_id: str
    event: HoldEvent

    def accepts_gates_attempt(self, event: str, created: str, attempt: int, started: str | None) -> bool:
        if event not in ("pull_request", "pull_request_review", "workflow_dispatch"):
            return False
        ready = _timestamp(self.event.created_at)
        # A dispatch receipt from another round cannot be reused by rerunning it.
        if event == "workflow_dispatch" and _timestamp(created) <= ready:
            return False
        if attempt == 1:
            return _timestamp(created) >= ready
        return started is not None and _timestamp(started) > ready and _timestamp(started) >= _timestamp(created)


@dataclass(frozen=True)
class Execution:
    handoff: ReadyHandoff
    kind: Literal["code", "spec", "gates", "ci"]
    started_at: str
    run_id: int | None = None
    attempt: int | None = None
    jobs: tuple[int, ...] = ()
    review_id: int | None = None

    def matches(self, handoff: ReadyHandoff, now: str) -> bool:
        if (self.handoff != handoff
                or not _timestamp(handoff.event.created_at) <= _timestamp(self.started_at) <= _timestamp(now)):
            return False
        if self.review_id is not None:
            return (self.kind in ("code", "spec") and _positive(self.review_id)
                    and not self.jobs and self.run_id is self.attempt is None)
        return (_positive(self.run_id) and _positive(self.attempt) and all(map(_positive, self.jobs))
                and len(set(self.jobs)) == len(self.jobs) == (3 if self.kind == "ci" else 1))


@dataclass(frozen=True)
class Start:
    kind: str
    state: Literal["started", "suppressed", "missing", "pending"]
    proofs: tuple[Execution, ...] = ()


def start_rows(handoff: ReadyHandoff, now: str, evidence: list[Execution], suppressed: set[str]) -> tuple[Start, ...]:
    elapsed = (_timestamp(now) - _timestamp(handoff.event.created_at)).total_seconds()
    if elapsed < 0:
        raise Ineligible("Readiness clock precedes the handoff")
    current = {proof.kind: proof for proof in evidence if proof.matches(handoff, now)}
    rows = []
    for kind, required in (("code", ("code",)), ("spec", ("spec",)), ("validation", ("ci", "gates"))):
        if all(key in current for key in required):
            rows.append(Start(kind, "started", tuple(current[key] for key in required)))
        elif any(key not in current and key in suppressed for key in required):
            rows.append(Start(kind, "suppressed"))
        else:
            rows.append(Start(kind, "missing" if elapsed >= 300 else "pending"))
    return tuple(rows)


@dataclass(frozen=True)
class Reservation:
    round_id: str
    head: str
    operation: Literal["ready", "dispatch"]
    run_id: int
    run_attempt: int
    ordinal: int = 1
    ready_event: int | None = None
    result: str = "reserved"
    observed_head: str | None = None
    workflow_run_id: int | None = None
    writer: int | None = None
    history: str | None = None

    @property
    def key(self) -> tuple:
        return self.round_id, self.head, self.operation, self.ready_event

    def has_ready_evidence(self) -> bool:
        return (self.operation == "ready" and _positive(self.writer)
                and isinstance(self.history, str) and bool(re.fullmatch(r"[a-f0-9]{64}", self.history)))


@dataclass(frozen=True)
class Watch:
    history: str
    attempt: int
    run_id: int | None = None

    @staticmethod
    def key(repo_id: int, number: int, head: str, round_id: str, agent_id: int) -> str:
        identity = (repo_id, number, head, round_id, agent_id)
        return hashlib.sha256(json.dumps(identity, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class Tracking:
    """One bot comment per PR. An existing reservation is never permission to send."""
    repo_id: int
    number: int
    label_event: int
    comment_id: int
    edits: int
    attempts: tuple[Reservation, ...] = ()
    notices: dict[str, str] = field(default_factory=dict)
    watches: dict[str, Watch] = field(default_factory=dict)

    def require_undisputed(self, head: str) -> None:
        if any(a.operation == "ready" and (a.result in ("reserved", "uncertain")
               or a.result == "disputed" and head in (a.head, a.observed_head)) for a in self.attempts):
            raise Ineligible("Unresolved or disputed readiness attempt; inspect the PR timeline", Stop.MANUAL)

    def confirm_uncertain(self, head: str, holds: Holds) -> "Tracking":
        attempt = self.attempts[-1]
        if (attempt.operation != "ready" or attempt.result != "uncertain"
                or attempt.head != head or attempt.observed_head not in (None, head)
                or attempt.round_id != holds.round_id or not holds.clear
                or not holds.ready_event or not holds.ready_event.human
                or attempt.writer != holds.ready_actor_id or attempt.history != holds.history):
            raise Ineligible("Cannot verify the original ready transition", Stop.MANUAL)
        confirmed = replace(attempt, result="confirmed", observed_head=head)
        state = replace(self, attempts=(*self.attempts[:-1], confirmed))
        state.require_undisputed(head)
        return state

    def reserve(self, attempt: Reservation) -> "Tracking":
        self.require_undisputed(attempt.head)
        if attempt.operation == "ready" and not attempt.has_ready_evidence():
            raise Ineligible("Missing original writer or timeline boundary", Stop.MANUAL)
        if attempt.result != "reserved" or attempt.ordinal != 1 or any(a.key == attempt.key for a in self.attempts):
            raise Ineligible("Readiness operation already consumed; reconcile manually", Stop.MANUAL)
        return replace(self, attempts=(*self.attempts, attempt))

    def finish(self, attempt: Reservation, result: str, observed_head: str | None = None, *,
               workflow_run_id: int | None = None) -> "Tracking":
        if not self.attempts or self.attempts[-1] != attempt or attempt.result != "reserved" or result == "reserved":
            raise Ineligible("Readiness reservation changed", Stop.MANUAL)
        finished = replace(attempt, result=result, observed_head=observed_head, workflow_run_id=workflow_run_id)
        return replace(self, attempts=(*self.attempts[:-1], finished))

    def render(self) -> str:
        for key in [*self.notices, *(a.round_id for a in self.attempts)]:
            if not re.fullmatch(r"(?:created:[\w=-]+:[\dT:.+Z-]+|returned:[1-9]\d*)", key):
                raise Ineligible("Invalid readiness round")
        seen = set()
        receipts = set()
        for key, watch in self.watches.items():
            if (not all(isinstance(s, str) and re.fullmatch(r"[a-f0-9]{64}", s) for s in (key, watch.history))
                    or not _positive(watch.attempt)):
                raise Ineligible("Invalid readiness watch", Stop.MANUAL)
            if watch.run_id is not None:
                if not _positive(watch.run_id) or watch.run_id in receipts:
                    raise Ineligible("Invalid readiness watch receipt", Stop.MANUAL)
                receipts.add(watch.run_id)
        for a in self.attempts:
            if (a.writer is not None or a.history is not None) and not a.has_ready_evidence():
                raise Ineligible("Invalid readiness reservation evidence")
            if a.operation == "dispatch" and a.result == "confirmed":
                if not _positive(a.workflow_run_id) or a.workflow_run_id in receipts:
                    raise Ineligible("Missing or conflicting CI dispatch receipt", Stop.MANUAL)
                receipts.add(a.workflow_run_id)
            elif a.workflow_run_id is not None:
                raise Ineligible("Unexpected CI dispatch receipt", Stop.MANUAL)
            if (not re.fullmatch(r"[a-f0-9]{40}", a.head)
                    or a.observed_head is not None and not re.fullmatch(r"[a-f0-9]{40}", a.observed_head)
                    or not all(map(_positive, (a.run_id, a.run_attempt, a.ordinal)))
                    or not (a.operation == "ready" and a.ready_event is None
                            or a.operation == "dispatch" and _positive(a.ready_event))
                    or a.result not in ("reserved", "confirmed", "denied", "uncertain", "disputed")
                    or a.ordinal != 1 or a.key in seen):
                raise Ineligible("Invalid readiness attempt history")
            seen.add(a.key)
        # Keep earlier rounds in the record, not as competing instructions to the reader.
        text = next(reversed(self.notices.values()), "Tracking draft readiness.")
        record = asdict(self)
        if not self.watches:
            del record["watches"]  # Preserve canonical v1 records.
        else:
            for watch in record["watches"].values():
                if watch["run_id"] is None:
                    del watch["run_id"]
        for attempt in record["attempts"]:
            if attempt["writer"] is None:  # Preserve canonical v1 records without ready evidence.
                del attempt["writer"], attempt["history"]
        data = json.dumps(record, separators=(",", ":")).encode()
        body = f"{text}\n\n{TRACKING_MARKER}{base64.b64encode(data).decode()} -->"
        if body.count(TRACKING_MARKER) != 1 or len(body.encode()) > 65536:
            raise Ineligible("Cannot safely update readiness comment", Stop.MANUAL)
        return body

    @classmethod
    def read(cls, body: str, repo_id: int, number: int, label_event: int, comment_id: int, edits: int) -> "Tracking":
        try:
            encoded = body.split(TRACKING_MARKER)[1].removesuffix(" -->")
            data = json.loads(base64.b64decode(encoded, validate=True))
            attempts = tuple(Reservation(**item) for item in data.pop("attempts"))
            watches = {key: Watch(**item) for key, item in data.pop("watches", {}).items()}
            state = cls(**data, attempts=attempts, watches=watches)
            identity = (state.repo_id, state.number, state.label_event, state.comment_id, state.edits)
            if (not all(map(_positive, identity)) or identity != (repo_id, number, label_event, comment_id, edits)
                    or state.render() != body):
                raise ValueError
            return state
        except (IndexError, KeyError, ValueError, TypeError, AttributeError, RecursionError):
            raise Ineligible("Damaged readiness record; reconcile manually", Stop.MANUAL) from None
