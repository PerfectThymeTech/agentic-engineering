"""Pure decisions for approved implementation and convergence.

Adapters supply verified snapshots, not raw PR text. Re-evaluate after every
publication and before acting on a handoff; a decision is not a reservation.
"""

from dataclasses import dataclass
from typing import Literal


MAX_GAP_PASSES = 5
Publication = Literal["none", "due", "reconcile"]


@dataclass(frozen=True)
class ApprovalScope:
    repository: str
    pr: int
    feature: str
    human: str
    baseline: str


@dataclass(frozen=True)
class Writer:
    branch: str
    session: str
    actor: str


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
    publish: Publication = "none"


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

    @property
    def can_work(self) -> bool:
        return self.publish == "none" and self.next == "work"

    @property
    def can_relay(self) -> bool:
        return self.publish == "none" and self.next == "handoff" and self.actor == "relay"


def decide(state: Execution, *, handoff: Handoff | None = None) -> Decision:
    """Choose one primary reason. A stale writer must not even flush a due batch."""
    approval = state.approval
    owner = state.owner
    approved = (approval is not None and state.scope == approval and type(approval.pr) is int
                and approval.pr > 0 and approval.repository and approval.feature
                and approval.human and approval.baseline)
    owns = (owner is not None and state.writer == owner and owner.branch and owner.session and owner.actor)
    superseded = handoff.yield_reason() if handoff is not None else ""
    may_publish = approved and owns and not superseded and state.triage_busy is False and state.hold is False
    publish = state.publish if may_publish else "none"

    def stop(reason: str) -> Decision:
        return Decision(publish, "human", reason, "human")

    if state.hold is not False:
        return stop("human hold")
    if not approved:
        return stop("approval missing or scope changed")
    if state.questions_open is not False:
        return stop("open questions")
    if type(state.gap_passes) is not int or state.gap_passes < 0:
        return stop("convergence count unknown")
    if state.gap_passes >= MAX_GAP_PASSES:
        return stop("convergence limit reached")
    if state.triage_busy is not False:
        return Decision("none", "handoff", "review triage has priority", "triage")
    if not owns:
        return stop("writer not verified")
    if superseded:
        return Decision("none", "handoff", superseded, "current writer")
    if publish == "reconcile":
        return Decision(publish, "work", "publication unconfirmed", "agent")
    if publish not in ("none", "due"):
        return Decision("none", "human", "publication state unknown", "human")
    if state.validated is not True:
        return stop("validation failed")
    if state.dependencies_ready is not True:
        return stop("dependency blocked")
    if state.work_remaining is False and state.converged is True:
        return Decision(publish, "complete", "converged", "reviewers")
    if state.work_remaining is not True or state.converged is not False:
        return stop("no eligible work")
    if handoff is None or publish == "due":
        return Decision(publish, "work", "publish and reassess" if publish == "due" else "work ready", "agent")
    if handoff.enabled is not True or handoff.eligible_branch is not True:
        return stop("automatic continuation unavailable")
    if handoff.progress != "verified":
        return stop({"stall": "no progress", "oscillation": "repeated state"}.get(
            handoff.progress, "progress unverified"))
    return Decision("none", "handoff", "automatic continuation eligible", "relay")
