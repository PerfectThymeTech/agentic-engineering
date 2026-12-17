"""Offline policy for cloud SDD draft readiness."""

import json
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

HOLD_LABEL = "sdd:hold-ready"
TRACKING_LABEL = "sdd:ready-tracked"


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
