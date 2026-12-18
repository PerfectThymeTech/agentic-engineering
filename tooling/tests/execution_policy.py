"""Pure decisions for approved implementation and convergence.

Adapters supply verified snapshots, not raw PR text. Re-evaluate after every
publication and before acting on a handoff; a decision is not a reservation.
"""

import re
from dataclasses import dataclass
from typing import Literal, NamedTuple


MAX_GAP_PASSES = 5
MAX_RESTARTS = 16
MAX_PENDING = 3
CHECKPOINT_SECONDS = 600
EARLY_EVENTS = frozenset({"phase", "evidence", "human", "risk", "handoff", "reserve", "completion", "shared-state"})
BATCH_EVENTS = EARLY_EVENTS | {"local-dependency", "test"}
Publication = Literal["none", "due", "reconcile"]


@dataclass(frozen=True)
class ApprovalScope:
    repository: str
    pr: int
    feature: str
    human: str
    baseline: str
    revision: str


@dataclass(frozen=True)
class Writer:
    branch: str
    session: str
    actor: str


@dataclass(frozen=True)
class Session:
    start_revision: str
    expected_head: str
    duplicate: bool
    manual_takeover: bool
    intended_tip: str | None = None


@dataclass(frozen=True)
class Checkpoint:
    sha: str
    completed: tuple[str, ...]
    open: tuple[str, ...]


@dataclass(frozen=True)
class Recovery:
    action: Literal["resume", "publish", "retry", "confirmed", "yield", "stop"]
    reason: str
    checkpoint: Checkpoint | None = None
    included: bool = False
    unfinished: bool | None = None


@dataclass(frozen=True)
class BasePolicy:
    branch: str
    dependencies: tuple[str, ...] | None  # Repository-relative files or directory prefixes.
    require_fresh: bool
    final: bool
    validated_revision: str
    dependency_change: Literal["local", "shared"] | None = None  # Outstanding affected checks.


@dataclass(frozen=True)
class BaseDecision:
    action: Literal["skip", "integrate", "recheck", "stop"]
    reason: str
    sha: str | None = None
    head: str | None = None
    recheck: bool = False


def compare_base(policy: BasePolicy, sha: str, head: str, *, current: bool, conflict: bool,
                 integrated: bool, upstream: tuple[str, ...], unchecked: tuple[str, ...]) -> BaseDecision:
    """A boundary requests a comparison, never an unconditional merge."""
    paths = policy.dependencies
    if (not isinstance(paths, tuple) or any(not _identifier(path) or "\\" in path
                                           or set(path.removesuffix("/").split("/")) & {"", ".", ".."} for path in paths)
            or not all(type(value) is bool for value in (current, conflict, integrated,
                                                        policy.require_fresh, policy.final))
            or policy.dependency_change not in (None, "local", "shared")):
        return BaseDecision("stop", "base impact unknown", sha, head)

    def affected(changed):
        return any(name == path or (path.endswith("/") and name.startswith(path))
                   for name in changed for path in paths)

    if not current:
        for required, reason in ((conflict, "merge conflict"), (affected(upstream), "affected dependency"),
                                 (policy.require_fresh, "required freshness"), (policy.final, "final policy")):
            if required:
                return BaseDecision("integrate", reason, sha, head, recheck=True)
    if integrated or affected(unchecked) or policy.dependency_change:
        return BaseDecision("recheck", "rerun affected checks", sha, head, recheck=True)
    return BaseDecision("skip", "base already included" if current else "unrelated base drift", sha, head)


class Consumed(NamedTuple):
    restarts: int
    sessions: int


def _identifier(value: str) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _quantity(value: int) -> bool:
    """Use whole units (e.g. seconds or tokens); booleans are not measurements."""
    return type(value) is int and value >= 0


@dataclass(frozen=True)
class Check:
    task: str
    check: str
    expected: str
    observed: str
    result: str
    source: str = ""  # For gaps, the adapter verifies the reference against the approved spec.

    def gap(self) -> tuple[str, str]:
        # A closure retains the original failure descriptor and changes its result.
        return tuple(" ".join(value.casefold().split()) for value in (self.expected, self.observed))


@dataclass(frozen=True)
class Revision:
    """One confirmed first-parent revision, with only the checks added in that commit."""
    sha: str
    parent: str
    tasks: tuple[str, ...]
    checked: tuple[str, ...]
    checks: tuple[Check, ...] = ()
    subject: str = ""
    substantive: bool = False


def progress(history: tuple[Revision, ...], issue: str, approval: str, start: str, consumed: str) -> str:
    """Compare after the later baseline, retaining identities across the *entire* approval."""
    if not isinstance(issue, str) or not all(isinstance(step, Revision) for step in history):
        return "unknown"
    ids = [step.sha for step in history]
    if (not ids or ids[0] != approval or start not in ids or consumed not in ids
            or not all(isinstance(sha, str) and re.fullmatch("[0-9a-f]{40}", sha) for sha in ids)
            or len(set(ids)) != len(ids) or not re.fullmatch("[1-9][0-9]*", issue)):
        return "unknown"
    baseline = max(ids.index(start), ids.index(consumed))
    previous, done, seen, verified = set(), set(), set(), set()
    gaps, known, closed = set(), {}, set()
    new, resolved, initial = set(), set(), set()
    cycle = False
    for index, step in enumerate(history):
        if (not all(isinstance(values, tuple) for values in (step.tasks, step.checked, step.checks))
                or not all(isinstance(task, str) for task in step.tasks + step.checked)
                or not isinstance(step.subject, str)):
            return "unknown"
        tasks, checked = set(step.tasks), set(step.checked)
        if (not tasks or not previous <= tasks or not checked <= tasks or len(tasks) != len(step.tasks)
                or len(checked) != len(step.checked) or not all(re.fullmatch(r"T\d+", task) for task in tasks)
                or (index and step.parent != ids[index - 1])):
            return "unknown"
        ticks = checked - done
        if index > baseline and (ticks & seen or done - checked):
            cycle = True
        results = set()
        for check in step.checks:
            if (not isinstance(check, Check) or not isinstance(check.task, str) or check.task not in tasks
                    or not isinstance(check.source, str) or check.result not in ("pass", "fail")
                    or not all(_identifier(v) and len(v) <= 4096 and v.isprintable()
                               for v in (check.check, check.expected, check.observed))
                    or check.task in results):
                return "unknown"
            results.add(check.task)
            if check.source:
                if not re.fullmatch(r"(?:FR|SC)-[0-9]+", check.source):
                    return "unknown"
                gap = check.gap()
                if check.result == "fail":
                    if gap in closed and index > baseline:
                        cycle = True
                    if gap not in known:
                        if check.task in previous or check.task in checked:
                            return "unknown"
                        known[gap] = check.task
                        if index > baseline:
                            new.add(gap)
                    gaps.add(gap)
                elif gap not in gaps or known[gap] != check.task:
                    return "unknown"
                else:
                    gaps.remove(gap)
                    if index > baseline:
                        if gap in closed:
                            cycle = True
                        resolved.add(gap)
                    closed.add(gap)
            if (index > baseline and check.result == "pass" and ticks == {check.task}
                    and check.task in previous and check.task not in seen and step.substantive is True
                    and re.fullmatch(r"[a-z]+(?:\([^)]+\))?!?: .+ Refs #" + issue, step.subject)
                    and re.findall(r"\bT\d+\b", step.subject) == [check.task]):
                verified.add(check.task)
        previous, done = tasks, checked
        seen.update(checked)
        if index == baseline:
            initial = gaps.copy()
    if cycle or (new and gaps == initial and not verified):
        return "oscillation"
    if verified & done or new & gaps or (resolved & initial and len(gaps) < len(initial)):
        return "verified"
    return "stall"


@dataclass(frozen=True)
class Batch:
    """Unpublished task commits, oldest first. Only remote confirmation clears them."""
    commits: tuple[str, ...] = ()
    start: int | None = None
    outcome: Literal["pending", "failed", "unknown"] = "pending"

    def append(self, commit: str, now: int | None) -> "Batch":
        if self.outcome != "pending" or len(self.commits) >= MAX_PENDING:
            raise ValueError("publish or reconcile before adding another task")
        if not _identifier(commit) or commit in self.commits:
            raise ValueError("expected a distinct task commit")
        return Batch(self.commits + (commit,), self.start if self.commits else now)

    def publication(self, now: int | None, *, duration: int | None = 0,
                    events: tuple[str, ...] = (), reliable: bool = True) -> Publication:
        """Monotonic seconds. A post-action observation takes zero time; None means unbounded work."""
        if self.outcome != "pending":
            return "reconcile"
        if not self.commits:
            return "none"
        if (reliable is not True or len(self.commits) >= MAX_PENDING or EARLY_EVENTS.intersection(events)
                or not _quantity(self.start) or not _quantity(now) or now < self.start
                or not _quantity(duration) or now + duration >= self.start + CHECKPOINT_SECONDS):
            return "due"
        return "none"


@dataclass(frozen=True)
class Usage:
    """Complete, approval-scoped history, including the current run on local admission."""
    scope: ApprovalScope
    requests: tuple[str, ...]
    runs: tuple[tuple[str, str | None], ...]  # Run ID and matched request, if automatic.
    verified: bool

    def consumed(self) -> Consumed | None:
        if (self.verified is not True or not isinstance(self.runs, tuple) or not self.runs
                or not isinstance(self.requests, tuple) or not all(map(_identifier, self.requests))):
            return None
        requests = set(self.requests)
        runs = {}
        matched = set()
        for entry in self.runs:
            if not isinstance(entry, tuple) or len(entry) != 2:
                return None
            run, request = entry
            if not _identifier(run):
                return None
            if run in runs:
                if runs[run] != request:
                    return None
                continue
            if request is not None:
                if not _identifier(request) or request not in requests or request in matched:
                    return None
                matched.add(request)
            runs[run] = request
        return Consumed(len(requests), len(runs) + len(requests - matched))


@dataclass(frozen=True)
class Reading:
    unit: str
    value: int
    observed_at: int
    session: str | None  # None denotes a reading for a prospective session only.
    trusted: bool
    scope: ApprovalScope


@dataclass(frozen=True)
class Bound:
    """Fallback from the approved plan or verified human approval, not a local balance."""
    scope: ApprovalScope
    unit: str
    per_session: int
    total: int


@dataclass(frozen=True)
class Resource:
    unit: str
    needed: int | None
    live: Reading | None = None
    bound: Bound | None = None
    spent: Reading | None = None
    reserved: bool = False  # The current session was admitted against this bound.
    remaining: Reading | None = None  # Approval balance after usage, before outstanding reservations.


@dataclass(frozen=True)
class Capacity:
    usage: Usage
    now: int
    max_age: int
    reserve_seconds: int
    time: Resource | None
    context: Resource | None
    cost: Resource | None

    def _reading_error(self, reading, unit, session):
        if (not isinstance(reading, Reading) or reading.trusted is not True or reading.scope != self.usage.scope
                or reading.session != session or reading.unit != unit or not _quantity(reading.value)):
            return "unverified"
        if not _quantity(reading.observed_at) or reading.observed_at > self.now:
            return "timestamp invalid"
        return "stale" if self.now - reading.observed_at > self.max_age else ""

    def available(self, resource, writer, consumed, *, restart):
        """One source of remaining amounts for the decision and the read-only status."""
        unit = resource.unit
        session = writer.session if writer else None
        clock = resource is self.time

        def aged(reading, sign):
            # The running session's time keeps elapsing after an observation.
            return reading.value + sign * (self.now - reading.observed_at) if clock else reading.value

        live = resource.live
        if live is not None:
            error = self._reading_error(live, unit, None if restart else session)
            if error:
                return None, "reading " + error
            left = live.value if restart else max(0, aged(live, -1))
            if not left or restart or resource.reserved is False:
                return left, ""

        bound = resource.bound
        if (not isinstance(bound, Bound) or bound.scope != self.usage.scope or bound.unit != unit
                or not _quantity(bound.per_session) or not bound.per_session or not _quantity(bound.total)):
            return None, "reading unavailable; approved bound missing or invalid"
        if session is None:
            return None, "usage unverified"
        for field, reading in (("usage", resource.spent), ("allowance", resource.remaining)):
            error = self._reading_error(reading, unit, session)
            if error:
                return None, field + " " + error
        spent, balance = resource.spent.value, resource.remaining.value
        if spent > bound.per_session or balance + spent > bound.total:
            return None, "allowance inconsistent"
        if (consumed.sessions + int(restart)) * bound.per_session > bound.total:
            return None, "allowance insufficient"
        spent, balance = min(bound.per_session, aged(resource.spent, 1)), aged(resource.remaining, -1)
        # A matched request is already represented by its run. Hold the rest
        # once, and protect this run's unused reservation before a successor.
        outstanding = consumed.sessions - len({run for run, _ in self.usage.runs})
        balance -= outstanding * bound.per_session
        current = bound.per_session - spent
        if restart:
            if balance - current < bound.per_session:
                return None, "allowance insufficient"
            return bound.per_session, ""
        remaining = min(balance, current)
        return max(0, min(remaining, left) if live else remaining), ""

    def blocker(self, scope: ApprovalScope, writer: Writer, *, restart: bool) -> str:
        if not all(map(_quantity, (self.now, self.max_age, self.reserve_seconds))):
            return "invalid capacity timing"
        consumed = self.usage.consumed() if isinstance(self.usage, Usage) else None
        if (consumed is None or self.usage.scope != scope
                or not any(run == writer.session for run, _ in self.usage.runs)):
            return "capacity history unverified"
        if restart and consumed.restarts >= MAX_RESTARTS:
            return "automatic restart limit reached"

        for name, resource in (("time", self.time), ("context", self.context), ("cost", self.cost)):
            if not isinstance(resource, Resource):
                return f"{name} capacity reading unavailable; approved bound missing"
            if not _identifier(resource.unit) or (name == "time" and resource.unit != "seconds"):
                return f"{name} capacity unit unknown"
            if not _quantity(resource.needed):
                return f"{name} capacity requirement unknown"
            needed = resource.needed + (self.reserve_seconds if name == "time" else 0)
            remaining, error = self.available(resource, writer, consumed, restart=restart)
            if error:
                return f"{name} capacity {error}"
            if not remaining:
                return f"{name} capacity exhausted"
            if remaining < needed:
                return f"{name} capacity insufficient"
        return ""


@dataclass(frozen=True)
class Execution:
    approval: ApprovalScope | None
    scope: ApprovalScope | None
    owner: Writer | None
    writer: Writer | None
    hold: bool
    questions_open: bool
    gap_passes: int
    triage_busy: bool
    validated: bool
    dependencies_ready: bool
    work_remaining: bool  # Includes convergence passes and approved follow-ups.
    converged: bool
    capacity: Capacity | None
    publish: Publication = "none"
    session: Session | None = None
    base: BasePolicy | None = None

    def approved(self) -> bool:
        approval = self.approval
        return (approval is not None and self.scope == approval and type(approval.pr) is int
                and approval.pr > 0 and all(map(_identifier, (approval.repository, approval.feature,
                                                            approval.human, approval.baseline, approval.revision))))

    def owns(self) -> bool:
        owner = self.owner
        return (owner is not None and self.writer == owner
                and all(map(_identifier, (owner.branch, owner.session, owner.actor)))
                and (self.session is None or (self.session.duplicate is False
                                              and self.session.manual_takeover is False)))

    def may_publish(self) -> bool:
        return self.approved() and self.owns() and self.triage_busy is False and self.hold is False


def recovery(state: Execution, batch: Batch, checkpoint: Checkpoint, *, local: str, included: bool,
             unfinished: bool, pending: tuple[str, ...] | None) -> Recovery:
    """A publication decision is valid only for the observed pair of tips, never a grant to work."""
    session = state.session

    def result(action, reason):
        return Recovery(action, reason, checkpoint, included, unfinished)

    if not state.may_publish() or session is None:
        return result("yield", "writer superseded or unverified")
    if unfinished:
        return result("stop", "unfinished work in checkout")
    if checkpoint.sha != session.expected_head:
        if included and checkpoint.sha == session.intended_tip and local == checkpoint.sha:
            return result("confirmed", "remote includes intended tip")
        return result("yield", "remote head changed")
    if local == checkpoint.sha:
        return result("resume", "resume from confirmed checkpoint")
    if (not pending or pending != batch.commits or len(pending) > MAX_PENDING or pending[-1] != local
            or session.intended_tip != local or batch.outcome not in ("pending", "failed", "unknown")):
        return result("stop", "unverified local batch")
    if batch.outcome != "pending":
        return result("retry", "retry the same commits only")
    return result("publish", "clean fast-forward publication")


@dataclass(frozen=True)
class Handoff:
    enabled: bool
    eligible_branch: bool
    active_session: bool
    manual_takeover: bool
    duplicate: bool
    progress: Literal["verified", "stall", "oscillation", "unknown"]

    def yield_reason(self) -> str:
        if self.manual_takeover is not False:
            return "manual takeover"
        if self.active_session is not False:
            return "session running"
        if self.duplicate is not False:
            return "continuation already requested"
        return ""


@dataclass(frozen=True)
class Decision:
    publish: Publication
    next: Literal["work", "handoff", "human", "complete"]
    reason: str
    actor: str
    model_eligible: bool = False

    @property
    def can_work(self) -> bool:
        return self.publish == "none" and self.next == "work"

    @property
    def can_relay(self) -> bool:
        return self.publish == "none" and self.next == "handoff" and self.actor == "relay"


def decide(state: Execution, *, handoff: Handoff | None = None) -> Decision:
    """Choose one primary reason. A stale writer must not even flush a due batch."""
    superseded = handoff.yield_reason() if handoff is not None else ""
    may_publish = state.may_publish() and not superseded
    publish = state.publish if may_publish else "none"

    def stop(reason: str, save: bool = True) -> Decision:
        # Open questions and failed validation permit inspection and reconciliation only.
        kept = publish if save or publish == "reconcile" else "none"
        return Decision(kept, "human", reason, "human")

    if state.hold is not False:
        return stop("human hold")
    if not state.approved():
        return stop("approval missing or scope changed")
    if state.questions_open is not False:
        return stop("open questions", save=False)
    if type(state.gap_passes) is not int or state.gap_passes < 0:
        return stop("convergence count unknown")
    if state.gap_passes >= MAX_GAP_PASSES:
        return stop("convergence limit reached")
    if state.triage_busy is not False:
        return Decision("none", "handoff", "review triage has priority", "triage")
    if not state.owns():
        return stop("writer not verified")
    if superseded:
        return Decision("none", "handoff", superseded, "current writer")
    if publish == "reconcile":
        return Decision(publish, "work", "publication unconfirmed", "agent")
    if publish not in ("none", "due"):
        return Decision("none", "human", "publication state unknown", "human")
    if state.validated is not True:
        return stop("validation failed", save=False)
    if state.dependencies_ready is not True:
        return stop("dependency blocked")
    if state.work_remaining is False and state.converged is True:
        return Decision(publish, "complete", "converged", "reviewers")
    if state.capacity is None:
        return stop("capacity unknown")
    blocker = state.capacity.blocker(state.approval, state.owner, restart=handoff is not None)
    if blocker:
        return stop(blocker)
    if state.work_remaining is not True or state.converged is not False:
        return stop("no eligible work")
    if handoff is None or publish == "due":
        return Decision(publish, "work", "publish and reassess" if publish == "due" else "work ready", "agent")
    if handoff.enabled is not True or handoff.eligible_branch is not True:
        return stop("automatic continuation unavailable")
    if handoff.progress != "verified":
        return stop({"stall": "no progress", "oscillation": "repeated state"}.get(
            handoff.progress, "progress unverified"))
    return Decision("none", "human", "checkpoint restart requires #228 and separate approval",
                    "human", model_eligible=True)
