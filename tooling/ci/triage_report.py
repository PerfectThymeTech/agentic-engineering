#!/usr/bin/env python3
"""Offline review acknowledgment report (#180, Delivery 1).

Reads one recorded snapshot of a pull request's review history as UTF-8
JSON on stdin and prints one JSON report on stdout. It never calls GitHub,
a model or a subprocess, and writes nothing else: no reply, resolution,
index refresh, label, ledger change, push, claim or code rotation. Live
triage, the sweep and SDD gates never import it.

Every conclusion holds only for the recorded observations. A source that
was not read completely is a gap, never an empty result. Invalid input
exits 2 with a fixed diagnostic and never echoes the input.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from datetime import datetime
from types import MappingProxyType
from typing import IO, Mapping

import triage_decisions  # tooling/ci, next to this script; pure parsing only
from triage_sweep import (DECISION, ESCALATION, NON_WRITE_ROLES, WRITE_ROLES, HistoryIncomplete, _kind, _login,
                          is_triage_reply)

SOURCES = ("threads", "timeline", "permissions", "indexes", "reviews", "commits", "runs", "jobs",
           "publications", "findings")
COMPLETE = "complete"
GAPS = frozenset({"timeout", "missing_page", "rate_limit", "read_failure", "untrusted"})
UNRECORDED = "unrecorded"

NOT_JSON = "invalid snapshot: not UTF-8 JSON"
DUPLICATE = "invalid snapshot: duplicate key"
ENVELOPE = "invalid snapshot: unexpected envelope"
DIAGNOSTICS = (NOT_JSON, DUPLICATE, ENVELOPE)

_HEAD = re.compile(r"[0-9a-f]{40}")
_REPOSITORY = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+")
_NODE = re.compile(r"PRRT_[A-Za-z0-9_-]{1,200}")  # A review thread's GraphQL node ID.
_UTC_SECOND = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


# Adapted from triage_sweep (which runs live clients) so recorded history uses the same rules.
_FOOTER = re.compile(r"<!--\s*gh-aw-agentic-workflow:([^>]*?)-->")
_TRIAGE_FOOTER = re.compile(r"workflow_id:\s*sdd-review-triage[\s,]")
_TRIAGE_AUTHORS = frozenset({"github-actions", "github-actions[bot]"})
_ESCALATION = re.compile(r"\s*🙋\s*\*\*Escalated")
_DECISION = re.compile(r"^[ \t]*triage:(?![ \t]*(?:apply|resolve|reject)[ \t]+(?:E[0-9]+\b|all\b|\*)"
                       r"(?:[^\r\n]*@|[ \t]*(?:[-,;.*]|E[0-9]+\b|\r?$)))[ \t]*(\w*)([^\r\n]*)", re.I | re.M)
_PERMISSION_ROLES = WRITE_ROLES | NON_WRITE_ROLES
_INDEX_FIELDS = frozenset({"grouped_completed", "completed_action", "completed_reply", "grouped_handoff", "handoff"})


# The pre-#283 decision helpers, kept only for this offline report of recorded history. The live rule is
# triage_sweep.finding_state.
def awaited_decision(thread: dict, decides: Callable[[str], bool], locks: list[str]) -> dict | None:
    """The person's `triage:` reply in a thread that triage still has to carry out, or None. One rule for
    the triage workflow's pre-check and thread snapshot, this sweep, and SDD gates:
    - the newest reply by someone who `decides` (write access, not blocked) wins;
    - it counts after the start of the round that wrote the thread's last triage reply (a round reads the
      threads after taking the lock), or at any time when triage hasn't replied yet (#112);
    - an answered `triage: explain` question doesn't count;
    - in a resolved thread it counts too, except `triage: reject`, which the resolution already carried
      out (#109). Triage replies there without resolving it again."""
    comments = thread.get("comments") or []
    # Only replies count as triage output: a reviewer's own comment may quote the footer.
    last = max((i for i, c in enumerate(comments) if i > 0 and is_triage_reply(c)), default=-1)
    since = ""
    if last != -1:
        replied = comments[last].get("createdAt") or ""
        since = max((lock for lock in locks if lock <= replied), default=replied)
    newest = _newest_decision(comments, since, decides)
    if not newest:
        return None
    if last != -1 and (receipt := blocked_fix(thread, comments[last], decides)) and receipt.source == newest.get("url"):
        return None
    if verified_recheck(comments, newest):
        return None
    if _is_explain(newest) and _answered(comments, newest):
        return None
    if thread.get("isResolved") and _kind(newest) == "reject":
        return None
    return newest


def _newest_decision(comments: list[dict], since: str, decides: Callable[[str], bool]) -> dict | None:
    # Pages are chronological. Reverse order also prefers the later comment on ties.
    for comment in reversed(comments):
        if (comment.get("createdAt") or "") <= since or not DECISION.search(comment.get("body") or ""):
            continue
        author = comment.get("author") or {}
        if not author.get("__typename") or not _login(author):
            raise HistoryIncomplete("missing decision author")
        if author["__typename"] == "User" and decides(_login(author)):
            return comment
    return None


def _is_explain(comment: dict) -> bool:
    return _kind(comment) == "explain"


def _answered(comments: list[dict], question: dict) -> bool:
    """A `triage: explain` question whose answer, a later triage reply, links it."""
    link = re.compile(rf"discussion_r{question.get('databaseId')}\b")
    return any((c.get("createdAt") or "") > (question.get("createdAt") or "") and is_triage_reply(c)
               and link.search(c.get("body") or "") for c in comments)


def blocked_fix(thread: dict, escalation: dict, decides: Callable[[str], bool]) -> triage_decisions.Handoff | None:
    """Only the linked decision is spent, even when it arrived after the round took its lock."""
    receipt = triage_decisions.handoff(escalation)
    comments = thread["comments"]
    if not receipt or receipt.entry != f"E{comments[0].get('databaseId')}":
        return None
    if thread.get("grouped_handoff") and thread["grouped_handoff"] == escalation.get("databaseId"):
        return receipt
    for c in comments:
        if (c.get("url") == receipt.source and c["createdAt"] < escalation["createdAt"]
                and (c.get("author") or {}).get("__typename") == "User" and decides(_login(c["author"]))
                and DECISION.search(c.get("body") or "") and _kind(c) in ("apply", "instructions")):
            return receipt
    return None


def pending_escalation(thread: dict, decides: Callable[[str], bool], locks: list[str]) -> dict | None:
    """The escalation reply a thread waits on a person for, or None. One rule for SDD gates' count and for
    reopening: the newest `triage:` reply by a person who `decides` (write access, not blocked) since the
    round that wrote the thread's latest escalation started is missing, or is a `triage: explain` question
    (a newer question waits on a person again, even after an earlier decision was carried out). Like the
    triage pre-check, a reply posted after that round took its lock counts even if it predates the
    escalation: the round may not have read it. A decision hands the thread to triage."""
    comments = thread.get("comments") or []
    # Only replies count: a reviewer's own comment may quote an escalation.
    escalations = [c for i, c in enumerate(comments)
                   if i > 0 and is_triage_reply(c) and ESCALATION.match(c.get("body") or "")]
    if not escalations:
        return None
    escalation = escalations[-1]
    escalated_at = escalation.get("createdAt") or ""
    since = max((lock for lock in locks if lock <= escalated_at), default=escalated_at)
    newest = _newest_decision(comments, since, decides)
    if (thread.get("grouped_completed", "") > escalated_at
            and (not newest or newest["createdAt"] < thread["grouped_completed"])):
        return None
    receipt = blocked_fix(thread, escalation, decides)
    if receipt and newest and _kind(newest) not in ("reject", "explain"):
        if newest.get("url") == receipt.source:
            return escalation
        # Manual resolution and an unsupported "Applied" reply cannot retire a blocked fix.
        if not awaited_decision(thread, decides, locks) and not verified_recheck(comments, newest):
            return escalation
    return escalation if newest is None or _is_explain(newest) else None


def verified_recheck(comments: list[dict], decision: dict) -> dict | None:
    if not decision.get("url") or _kind(decision) not in ("apply", "instructions"):
        return None
    root = comments[0].get("databaseId")
    line = triage_decisions.recheck_line(root, decision["url"])
    replies = [c for c in comments[1:] if is_triage_reply(c)]
    prior = next((c for c in reversed(replies) if ESCALATION.match(c.get("body") or "")), None)
    receipt = triage_decisions.handoff(prior) if prior else None
    if not receipt or receipt.entry != f"E{root}":
        return None
    reply = replies[-1]
    body = reply.get("body") or ""
    if (prior["createdAt"] < decision["createdAt"] < reply["createdAt"]
            and not reply.get("lastEditedAt") and not reply.get("isMinimized")
            and line in body.splitlines() and triage_decisions.completed(body, "apply")):
        return reply
    return None


RECONFIRM = "reconfirmation_required"
INCOMPLETE = "incomplete"
PROVEN, DISMISSED, OUTSTANDING, AWAITING = "proven_fix", "reasoned_dismissal", "outstanding", "awaiting_integration"
# The fixed vocabulary (contracts/publication.md#report): state and reason decide next actor and missing step.
STEPS = {
    (PROVEN, "matching_proof"): ("none", "none"),
    (DISMISSED, "explicit_reason"): ("none", "none"),
    (OUTSTANDING, "missing_reason"): ("maintainer", "supply_reason"),
    **{(OUTSTANDING, reason): ("triage", "review") for reason in ("missing_proof", "edit", "judgment")},
    **{("reconfirmation_required", reason): ("maintainer", "reconfirm")
       for reason in ("unclear_claim", "stale", "unauthorized", "invalid_selection")},
    ("incomplete", "history_gap"): ("triage", "obtain_history"),
    (AWAITING, "unsupported_identity"): ("integration", "check_185"),
}
_PROOF_SOURCES = ("threads", "commits", "runs", "jobs")
UNCLEAR, STALE, UNAUTHORIZED, INVALID, GAP = "unclear_claim", "stale", "unauthorized", "invalid_selection", "history_gap"


class InvalidSnapshot(ValueError):
    """Raised with one of DIAGNOSTICS only; the message never includes input."""


@dataclass(frozen=True)
class PullRequest:
    repository: str
    number: int
    branch: str


@dataclass(frozen=True)
class Snapshot:
    pr: PullRequest
    head: str
    coverage: Mapping[str, str]
    history: Mapping[str, tuple[dict, ...]]

    def covered(self, source: str) -> bool:
        return self.coverage[source] == COMPLETE

    @property
    def gaps(self) -> tuple[tuple[str, str], ...]:
        return tuple((source, state) for source, state in self.coverage.items() if state != COMPLETE)

    @property
    def complete(self) -> bool:
        return not self.gaps


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise InvalidSnapshot(DUPLICATE)
    return result


def _constant(_: str) -> object:
    raise InvalidSnapshot(NOT_JSON)


def parse(data: bytes) -> Snapshot:
    """Decode and validate one snapshot without echoing any of it."""
    try:
        document = json.loads(data.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_constant)
    except InvalidSnapshot:
        raise
    except RecursionError:
        raise InvalidSnapshot(ENVELOPE) from None
    except (UnicodeDecodeError, ValueError):
        raise InvalidSnapshot(NOT_JSON) from None
    return load(document)


def _pr(value: object) -> PullRequest:
    if not isinstance(value, dict) or set(value) != {"repository", "number", "branch"}:
        raise InvalidSnapshot(ENVELOPE)
    repository, number, branch = value["repository"], value["number"], value["branch"]
    if (not isinstance(repository, str) or not _REPOSITORY.fullmatch(repository)
            or type(number) is not int or number < 1
            or not isinstance(branch, str) or not branch.strip() or branch != branch.strip()):
        raise InvalidSnapshot(ENVELOPE)
    return PullRequest(repository, number, branch)


def _validate_comment_metadata(comment: dict, minimized: str, edited_at: str) -> bool:
    """Reject mistyped visibility or edit metadata; report whether both fields were recorded."""
    edited = comment.get(edited_at)
    if not isinstance(comment.get(minimized, False), bool) or (edited is not None and not _time(edited)):
        raise InvalidSnapshot(ENVELOPE)
    return minimized in comment and edited_at in comment


def _validate_thread_metadata(thread: dict) -> bool:
    if "comments" not in thread:
        return False  # An unrecorded comment collection is a gap, never an empty thread.
    comments = thread["comments"]
    if not isinstance(comments, list) or not all(isinstance(comment, dict) for comment in comments):
        raise InvalidSnapshot(ENVELOPE)
    return all([_validate_comment_metadata(comment, "isMinimized", "lastEditedAt") for comment in comments])


def _validate_index_metadata(record: dict) -> bool:
    """Every issued entry and its thread state is required structure; nothing malformed is skipped."""
    if "entries" not in record:
        return False
    entries = record["entries"]
    if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
        raise InvalidSnapshot(ENVELOPE)
    if any("state" in entry and not isinstance(entry["state"], dict) for entry in entries):
        raise InvalidSnapshot(ENVELOPE)
    return all(["state" in entry and _validate_thread_metadata(entry["state"]) for entry in entries])


def _possible_index_author(user: object) -> bool:
    """Only the Actions bot posts indexes; a recorded bot whose login can't be read could be it."""
    if not isinstance(user, dict) or user.get("type") != "Bot":
        return False  # Not recorded as a bot: grouped selection reads it as a possible response instead.
    login = _text(user.get("login"))
    return not login.strip() or login == "github-actions[bot]"


def _validate_evidence_metadata(source: str, record: dict) -> bool:
    """True unless a comment lacks its visibility or edit metadata, or a comment that could be an index can't
    be read: that history is then untrusted."""
    if source == "threads":
        return _validate_thread_metadata(record)
    if source == "timeline" and record.get("event") == "commented":
        recorded = _validate_comment_metadata(record, "minimized", "last_edited_at")
        return recorded and (isinstance(record.get("body"), str) or not _possible_index_author(record.get("user")))
    if source == "indexes":
        return _validate_index_metadata(record)
    return True


def load(document: object) -> Snapshot:
    """Validate a decoded snapshot. The input is copied, never mutated."""
    if not isinstance(document, dict) or set(document) != {"pr", "head", "coverage", "history"}:
        raise InvalidSnapshot(ENVELOPE)
    head, coverage, history = document["head"], document["coverage"], document["history"]
    if not isinstance(head, str) or not _HEAD.fullmatch(head):
        raise InvalidSnapshot(ENVELOPE)
    if (not isinstance(coverage, dict) or not isinstance(history, dict)
            or not set(coverage) <= set(SOURCES) or not set(history) <= set(SOURCES)):
        raise InvalidSnapshot(ENVELOPE)
    states: dict[str, str] = {}
    collections: dict[str, tuple[dict, ...]] = {}
    for source in SOURCES:
        state = coverage.get(source, UNRECORDED)
        if not isinstance(state, str) or (state != UNRECORDED and state != COMPLETE and state not in GAPS):
            raise InvalidSnapshot(ENVELOPE)
        items = history.get(source)
        if items is None:
            # An absent collection is acceptable only when coverage admits it wasn't read.
            if state == COMPLETE:
                raise InvalidSnapshot(ENVELOPE)
            items = []
        if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
            raise InvalidSnapshot(ENVELOPE)
        recorded = all([_validate_evidence_metadata(source, item) for item in items])
        # Never default absent visibility or edit metadata to visible and unedited.
        states[source] = "untrusted" if state == COMPLETE and not recorded else state
        try:
            collections[source] = tuple(copy.deepcopy(items))
        except RecursionError:
            raise InvalidSnapshot(ENVELOPE) from None
    return Snapshot(_pr(document["pr"]), head, MappingProxyType(states), MappingProxyType(collections))


@dataclass(frozen=True)
class Instruction:
    """An original human decision. `source` is its comment ID; it is never printed except in a public link."""
    source: int
    actor: str
    action: str
    reason: str
    revision: str
    targets: tuple[str, ...]
    created: str
    grouped: bool
    thread: str | None = None  # The node that supplied an inline instruction, or a grouped target's issued node.


@dataclass(frozen=True)
class Selection:
    """The instruction that applies to one entry, or why none can be trusted (state and reason)."""
    entry: str | None
    instruction: Instruction | None = None
    state: str = ""
    reason: str = ""
    grouped_source: int | None = None
    stale_inline_source: tuple[int, str | None] | None = None
    display_revision: str | None = None  # A known response revision shown without binding its instruction.
    issued_node: str | None = None  # The node a bound index was issued for, when no instruction carries it.


def _text(value: object) -> str:
    return value if isinstance(value, str) else ""


def _number(value: object) -> int | None:
    return value if type(value) is int and value > 0 else None


def _time(value: object) -> str:
    if not isinstance(value, str) or not _UTC_SECOND.fullmatch(value):
        return ""
    try:
        datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError:
        return ""
    return value


def trusted_reply(comment: dict) -> bool | None:
    """A matching final footer and Actions bot, or None if such a footer has an unreadable author."""
    footers = _FOOTER.findall(_text(comment.get("body")))
    if not footers or not _TRIAGE_FOOTER.search(footers[-1] + " "):
        return False
    return _triage_author(comment)


def _triage_author(comment: dict) -> bool | None:
    """The Actions bot, or None if the author can't be read."""
    author = comment.get("author") if isinstance(comment.get("author"), dict) else {}
    kind, login = _text(author.get("__typename")), _text(author.get("login"))
    if not kind.strip() or not login.strip():
        return None
    return kind == "Bot" and login in _TRIAGE_AUTHORS


def decides(snapshot: Snapshot, login: str) -> bool | None:
    """Recorded write access and block status must agree across matching rows."""
    if not snapshot.covered("permissions"):
        return None
    login = login.lower()
    access: tuple[str, bool] | None = None
    for record in snapshot.history["permissions"]:
        if _text(record.get("login")).lower() != login:
            continue
        permission, blocked = record.get("permission"), record.get("blocked")
        if (not isinstance(permission, str) or permission not in _PERMISSION_ROLES
                or not isinstance(blocked, bool)):
            return None
        if access is not None and access != (permission, blocked):
            return None
        access = permission, blocked
    if access is None:
        return None
    permission, blocked = access
    return permission in WRITE_ROLES and not blocked


def revision_at(snapshot: Snapshot, moment: str) -> str | None:
    """The PR head when a comment was written, from recorded head history; never the latest head."""
    if not snapshot.covered("commits") or not _time(moment):
        return None
    latest, heads = "", set()
    for commit in snapshot.history["commits"]:
        sha, pushed = commit.get("sha"), _time(commit.get("pushed_at"))
        if not isinstance(sha, str) or not _HEAD.fullmatch(sha) or not pushed or pushed == moment:
            return None
        if latest < pushed < moment:
            latest, heads = pushed, {sha}
        elif pushed == latest:
            heads.add(sha)
    return next(iter(heads)) if len(heads) == 1 else None


def _escalations(comments: list, *, replies: bool = False) -> Iterator[tuple[dict, str]]:
    """Escalations (or, with `replies`, every triage reply), newest first. Keep unreadable or changed ones
    as unknown boundaries, including a comment by a possible triage author whose text can't be read."""
    for comment in reversed(comments[1:]):
        if not isinstance(comment, dict):
            continue
        if not isinstance(comment.get("body"), str):
            if _triage_author(comment) is not False:
                yield comment, ""
            continue
        if replies or _ESCALATION.match(comment["body"]):
            trusted = trusted_reply(comment)
            if trusted is not False:
                unchanged = not comment.get("lastEditedAt") and not comment.get("isMinimized")
                yield comment, _time(comment.get("createdAt")) if trusted and unchanged else ""


def _unknown(snapshot: Snapshot, entry: str | None) -> Selection:
    """An actor whose authority can't be confirmed blocks older decisions instead of reviving them."""
    return Selection(entry, state=INCOMPLETE if not snapshot.covered("permissions") else RECONFIRM,
                     reason=GAP if not snapshot.covered("permissions") else UNAUTHORIZED)


def _revision(snapshot: Snapshot, entry: str | None, instruction: Instruction) -> Selection:
    if not instruction.revision:
        return Selection(entry, instruction, INCOMPLETE, GAP)
    if instruction.revision != snapshot.head:
        return Selection(entry, instruction, RECONFIRM, STALE)
    return Selection(entry, instruction)


def inline(snapshot: Snapshot, thread: dict, *, current: bool = True) -> Selection | None:
    """Select the newest eligible inline decision, including one before the first triage reply.

    After a triage reply, use the lock time of the round that wrote the last one (or that reply's time if
    no lock was recorded), as the sweep does. A historical lookup (`current=False`) keeps the escalation
    boundary for its truncated thread. Unlike grouped selection, inline selection needs no escalation;
    proof is checked separately.
    """
    comments = thread.get("comments") if isinstance(thread.get("comments"), list) else []
    root = _number(comments[0].get("databaseId")) if comments and isinstance(comments[0], dict) else None
    if not root:
        return Selection(None, state=INCOMPLETE, reason=GAP)
    entry = f"E{root}"
    boundaries = [created for _, created in _escalations(comments, replies=current)]
    replied_at = boundaries[0] if boundaries else ""
    unknown_boundary = "" in boundaries
    locks = [_time(event.get("created_at")) for event in snapshot.history["timeline"]
             if event.get("event") == "labeled" and isinstance(event.get("label"), dict)
             and event["label"].get("name") == "sdd:review-triage"] if replied_at else []
    missing_lock = bool(replied_at and (not snapshot.covered("timeline") or "" in locks))
    since = max((lock for lock in locks if "" < lock <= replied_at), default=replied_at)
    for comment in reversed(comments[1:]):
        if not isinstance(comment, dict):
            return Selection(entry, state=INCOMPLETE, reason=GAP)
        created, body = _time(comment.get("createdAt")), comment.get("body")
        readable = isinstance(body, str)
        match = _DECISION.search(body) if readable else None
        if (readable and not match) or (not unknown_boundary and not missing_lock and created
                                       and (created < since or (created == since and readable))):
            continue
        author = comment.get("author") if isinstance(comment.get("author"), dict) else {}
        if not author.get("__typename") or not isinstance(author.get("login"), str) or not author["login"]:
            return Selection(entry, state=INCOMPLETE, reason=GAP)
        if author["__typename"] != "User":
            continue
        allowed = decides(snapshot, author["login"])
        if allowed is False:
            continue  # Only a confirmed denial lets an older decision count.
        if not match or unknown_boundary or missing_lock:
            return Selection(entry, state=INCOMPLETE, reason=GAP)
        node = _text(thread.get("id"))
        if not node or not _thread(snapshot, entry, node):
            return Selection(entry, state=RECONFIRM, reason=INVALID)
        if allowed is None:
            return _unknown(snapshot, entry)
        source = _number(comment.get("databaseId"))
        if not source or not created or not snapshot.covered("threads"):
            return Selection(entry, state=INCOMPLETE, reason=GAP)
        if sum(isinstance(reply, dict) and _number(reply.get("databaseId")) == source
               for recorded in snapshot.history["threads"] if isinstance(recorded.get("comments"), list)
               for reply in recorded["comments"]) != 1:
            return Selection(entry, state=RECONFIRM, reason=INVALID)
        if comment.get("isMinimized"):
            return Selection(entry, state=RECONFIRM, reason=STALE)
        if comment.get("lastEditedAt"):
            metadata = (source, revision_at(snapshot, created))
            return Selection(entry, state=RECONFIRM, reason=STALE, stale_inline_source=metadata)
        word = match.group(1).lower()
        if word == "explain":
            return None  # A question, not a decision.
        action = word if word in ("apply", "reject") else "instructions"
        reason = match.group(2).strip().removeprefix("--").strip() if action == "reject" else ""
        found = Instruction(source, author["login"], action, reason, revision_at(snapshot, created) or "",
                            (entry,), created, False, node)
        return _revision(snapshot, entry, found)
    return None


def _raw_thread(thread: dict) -> dict:
    return {key: value for key, value in thread.items() if key not in _INDEX_FIELDS}


def _group_thread(snapshot: Snapshot, thread: dict, key: str, allows: Callable[[str], bool]) -> dict:
    """Rebuild the sweep's grouped completion and handoff fields from recorded source and reply."""
    pr = f"https://github.com/{snapshot.pr.repository}/pull/{snapshot.pr.number}"
    projected = _raw_thread(thread)
    escalation = None
    for reply in thread["comments"][1:]:
        if not trusted_reply(reply):
            continue
        body = reply["body"]
        if _ESCALATION.match(body):
            escalation = reply
            receipt = triage_decisions.handoff(reply)
            if not receipt or receipt.entry != key or not receipt.source.startswith(f"{pr}#issuecomment-"):
                continue
            references = [receipt.source.rsplit("-", 1)[1]]
        elif escalation and not reply.get("lastEditedAt") and not reply.get("isMinimized"):
            references = [cid for anchor, cid in _attribution(snapshot, key).findall(body) if anchor == "issuecomment-"]
            receipt = None
        else:
            continue
        if not references:
            continue
        events = [event for event in snapshot.history["timeline"] if event.get("event") == "commented"
                  and str(_number(event.get("id"))) in references]
        if len(references) != 1 or len(events) != 1:
            raise HistoryIncomplete("ambiguous grouped history")
        if not isinstance(events[0].get("body"), str) or not _time(events[0].get("created_at")):
            raise HistoryIncomplete("incomplete grouped history")
        source = triage_decisions.parse(events[0])
        if (not source or events[0].get("last_edited_at") or key not in source.ids
                or not source.created < reply["createdAt"] or not allows(source.login)
                or triage_decisions.audit_line(pr, key, source) not in body.splitlines()):
            continue
        if receipt and source.action in ("apply", "resolve"):
            projected["grouped_handoff"] = reply["databaseId"]
        elif not receipt and escalation["createdAt"] < source.created and triage_decisions.completed(body, source.action):
            projected.update(grouped_completed=source.created, completed_action=source.action,
                             completed_reply=reply["databaseId"])
    return projected


def context(snapshot: Snapshot) -> dict[str, dict] | None:
    """Project decision_view membership without opening a client or creating an index."""
    if not snapshot.covered("threads"):
        return None
    locks = [_time(e.get("created_at")) for e in snapshot.history["timeline"] if e.get("event") == "labeled"
             and isinstance(e.get("label"), dict) and e["label"].get("name") == "sdd:review-triage"]
    if "" in locks:
        return None

    def allows(login: str) -> bool:
        allowed = decides(snapshot, login) if isinstance(login, str) and login else None
        if allowed is None:
            raise HistoryIncomplete("unknown decision authority")
        return allowed

    entries, roots, nodes = {}, set(), set()
    for thread in snapshot.history["threads"]:
        comments = thread.get("comments")
        if (not isinstance(comments, list) or not comments or not _NODE.fullmatch(_text(thread.get("id")))
                or type(thread.get("isResolved")) is not bool
                or any(not isinstance(c, dict) or not _number(c.get("databaseId")) or not _time(c.get("createdAt"))
                       or not isinstance(c.get("body"), str) for c in comments)):
            return None
        key = f"E{comments[0]['databaseId']}"
        if key in roots or thread["id"] in nodes:
            return None
        roots.add(key)
        nodes.add(thread["id"])
        escalation, escalated_at = next(_escalations(comments), (None, ""))
        if not escalation:
            continue
        if not escalated_at:
            return None
        try:
            thread = _group_thread(snapshot, thread, key, allows)
            pending = awaited_decision(thread, allows, locks)
            waiting = pending_escalation(thread, allows, locks)
            receipt = blocked_fix(thread, escalation, allows)
            if waiting and receipt and not pending:
                thread, decision = dict(thread, handoff=list(receipt)), "handoff"
            elif pending or waiting:
                decision = _kind(pending) if pending else ""
            elif not thread["isResolved"] and thread.get("grouped_completed", "") > escalation["createdAt"]:
                decision = "resolution pending"
            elif not thread["isResolved"] and receipt:
                source = next((c for c in reversed(comments) if c["createdAt"] > escalation["createdAt"]
                               and _DECISION.search(c["body"]) and isinstance(c.get("author"), dict)
                               and c["author"].get("__typename") == "User" and allows(c["author"].get("login", ""))), None)
                if not source or not (reply := verified_recheck(comments, source)):
                    continue
                thread = dict(thread, completed_action="apply", completed_reply=reply["databaseId"])
                decision = "resolution pending"
            else:
                continue
        except HistoryIncomplete:
            return None
        entries[key] = {"key": key, "thread": thread["id"], "escalation": escalation["databaseId"],
                        "decision": decision, "state": thread}
    return entries


class _IssuedView(triage_decisions.View):
    def __init__(self, pr: PullRequest, head: str, issued: str, header: re.Match[str], entries: dict):
        # Reuse the canonical renderer without the live constructor's environment or nonce lookup.
        self.repo, self.number, self.head, self.issued = pr.repository, pr.number, head, issued
        self.url = f"https://github.com/{pr.repository}/pull/{pr.number}"
        self.nonce, self.claim, self.notice = header[1], int(header[2]) if header[2] else None, bool(header[4])
        self.entries, self.response, self.complete = entries, None, True
        self.selectable = {key for key, (_, _, decision) in entries.items() if not decision}
        data = [pr.repository, pr.number, head, pr.branch, entries]
        self.digest = hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _timeline_comments(snapshot: Snapshot, source: int) -> list[dict]:
    return [event for event in snapshot.history["timeline"]
            if event.get("event") == "commented" and _number(event.get("id")) == source]


def _public(snapshot: Snapshot, source: int) -> bool:
    """A grouped response is linked only when its one timeline record says it was not minimized."""
    events = _timeline_comments(snapshot, source)
    return len(events) == 1 and events[0].get("minimized") is False


def _claim_conflict(snapshot: Snapshot, attempts: list[dict], claim: int, updated: str) -> bool:
    """A bound claim conflicts with any authorized response that isn't the claim and is no older than the
    claimed response (Q17); an attempt between issuance and the claim never superseded it."""
    responses = _timeline_comments(snapshot, claim)
    claimed = _time(responses[0].get("created_at")) if len(responses) == 1 else ""
    if not claimed:
        return True  # Without the claimed response's time, no attempt can be ordered against it.
    for event in attempts:
        created = _time(event.get("created_at"))
        user = event.get("user") if isinstance(event.get("user"), dict) else {}
        login = user.get("login")
        if (created and created >= claimed and user.get("type") == "User" and isinstance(login, str)
                and decides(snapshot, login) and (_number(event.get("id")) != claim or created > updated)):
            return True
    return False


def _bound_index(snapshot: Snapshot, index: dict, record: dict) -> bool:
    body, head, issued = _text(index.get("body")), _text(record.get("head")), _time(record.get("issued"))
    claim, entries, code = record.get("claim"), record.get("entries"), _text(record.get("code"))
    # Both identities must be positive integers; a JSON boolean never stands in for a comment ID.
    if (_number(index.get("id")) != _number(record.get("comment")) or not _number(record.get("comment"))
            or index.get("minimized") or body != record.get("rendered") or not issued
            or not _HEAD.fullmatch(head) or not isinstance(entries, list) or not entries
            or (claim is not None and not _number(claim))):
        return False
    header = triage_decisions.HEADER.match(body)
    created, updated = _time(index.get("created_at")), _time(index.get("updated_at"))
    if (not header or header[2] != (str(claim) if claim else None) or not created or not updated
            or not created <= issued <= updated or issued != (header[3] if claim else updated)):
        return False
    states = {}
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(state := entry.get("state"), dict):
            return False
        key, decision, comments = _text(entry.get("key")), entry.get("decision"), state.get("comments")
        if (not re.fullmatch(r"E[1-9][0-9]*", key) or key in states or not isinstance(decision, str)
                or not _text(state.get("id")) or entry.get("thread") != state["id"]
                or type(state.get("isResolved")) is not bool or not isinstance(comments, list) or not comments
                or any(not isinstance(c, dict) or not _number(c.get("databaseId"))
                       or not _time(c.get("createdAt")) or not isinstance(c.get("body"), str) for c in comments)
                or key != f"E{comments[0]['databaseId']}"):
            return False
        escalation, escalated_at = next(_escalations(comments), (None, ""))
        if not escalation or not escalated_at or escalation["databaseId"] != _number(entry.get("escalation")):
            return False
        if decision == "handoff":
            handoff = triage_decisions.handoff(escalation)
            if not handoff or handoff.entry != key or state.get("handoff") != list(handoff):
                return False
            state = dict(state, handoff=handoff)
        if decision == "resolution pending" and (state.get("completed_action") not in ("apply", "resolve", "reject")
                                                 or not _number(state.get("completed_reply"))):
            return False
        states[key] = (state, escalation, decision)
    view = _IssuedView(snapshot.pr, head, issued, header, states)
    if view.code != code or not view.selectable:
        return False
    try:
        if len(view.render().encode()) > triage_decisions.LIMIT:
            return False
    except UnicodeEncodeError:
        return False
    if claim is not None:
        candidates = _timeline_comments(snapshot, claim)
        if (len(candidates) != 1 or not isinstance(candidates[0].get("body"), str)
                or not isinstance(candidates[0].get("user"), dict)):
            return False
        response = triage_decisions.parse(candidates[0])
        if (not response or response.code != code or not view.selectable.issuperset(response.ids)
                or not issued < _time(response.created) <= updated):
            return False
        view.response = response
    return view.render() == body


def _named(body: str) -> tuple[str, ...]:
    """Every entry a grouped attempt names, so an invalid group reports each target it reached for."""
    found = re.match(r"triage:[ \t]*\w+((?:[ \t]+E[1-9][0-9]*)+)", body)
    return tuple(dict.fromkeys(found[1].split())) if found else ()


def grouped(snapshot: Snapshot) -> list[Selection]:
    """Validate the whole grouped selection before any member counts (FR-002, Q4, Q14)."""
    attempts, unread = [], []
    for event in snapshot.history["timeline"]:
        if event.get("event") != "commented":
            continue
        user = event.get("user") if isinstance(event.get("user"), dict) else {}
        if user.get("type") == "Bot":
            continue
        body = event.get("body")
        if not isinstance(body, str):
            login = user.get("login")
            if user.get("type") != "User" or not isinstance(login, str) or decides(snapshot, login) is not False:
                unread.append(event)
        elif body.startswith("triage:"):
            attempts.append(event)
    grouped_bodies = [event["body"] for event in attempts if not _DECISION.match(event["body"])]
    if not grouped_bodies:
        return [Selection(None, state=INCOMPLETE, reason=GAP)] if unread else []
    named = tuple(dict.fromkeys(e for body in grouped_bodies for e in _named(body)))

    def everyone(state: str, reason: str, response: dict | None = None, shown: bool = False) -> list[Selection]:
        if response is None and len(attempts) == 1 and not unread:
            response = attempts[0]
        # Display only: a changed or wrong-code response's recorded revision, on the targets it names, binds nothing.
        revision = revision_at(snapshot, response["created_at"]) if shown and response else None
        displayed = _named(response["body"]) if revision else ()
        source = None
        source_entries: tuple[str, ...] = ()
        if (state == RECONFIRM and response and response.get("minimized") is False
                and not _DECISION.match(response["body"])):
            user = response.get("user")
            candidate = _number(response.get("id"))
            if (isinstance(user, dict) and user.get("type") == "User" and candidate
                    and len(_timeline_comments(snapshot, candidate)) == 1):
                source = candidate
                source_entries = _named(response["body"])
        return [Selection(entry, state=state, reason=reason,
                          grouped_source=source if entry in source_entries or entry is None else None,
                          display_revision=revision if entry in displayed else None)
                for entry in named or (None,)]

    # An unreadable possible index leaves the timeline uncovered (see load); it is never parsed as one.
    readable = [event for event in snapshot.history["timeline"] if isinstance(event.get("body"), str)]
    indexes = triage_decisions.index_comments(readable)
    records = snapshot.history["indexes"]
    record = records[0] if len(records) == 1 else {}
    index = indexes[0] if len(indexes) == 1 else {}
    if len(indexes) != 1 or len(records) != 1 or not _bound_index(snapshot, index, record):
        return everyone(RECONFIRM, UNCLEAR)
    claim, issued = record["claim"], record["issued"]
    if not snapshot.covered("timeline") or not snapshot.covered("indexes"):
        # A conflicting bound claim still needs reconfirmation; the gap is reported as its own row.
        if claim is not None and _claim_conflict(snapshot, attempts, claim, index["updated_at"]):
            return everyone(RECONFIRM, UNCLEAR)
        return everyone(INCOMPLETE, GAP)
    if any(not _time(event.get("created_at")) for event in unread):
        return everyone(INCOMPLETE, GAP)
    for event in attempts:
        if _time(event.get("created_at")):
            continue
        user = event.get("user") if isinstance(event.get("user"), dict) else {}
        login = user.get("login")
        if user.get("type") != "User" or not isinstance(login, str) or not login or decides(snapshot, login) is not False:
            return everyone(INCOMPLETE, GAP)
    latest: dict | None = None
    eligible = [e for e in attempts if _time(e.get("created_at")) > issued]
    eligible.extend(e for e in unread if e["created_at"] >= issued)
    for event in sorted(eligible, key=lambda e: e["created_at"], reverse=True):
        if latest and event["created_at"] < latest["created_at"]:
            break
        if not isinstance(event.get("body"), str):
            return everyone(INCOMPLETE, GAP)
        login = (event.get("user") or {}).get("login")
        if not isinstance(login, str) or not login or (event.get("user") or {}).get("type") != "User":
            return everyone(INCOMPLETE, GAP)
        allowed = decides(snapshot, login)
        if allowed is None:
            return everyone(RECONFIRM, UNAUTHORIZED) if snapshot.covered("permissions") else everyone(INCOMPLETE, GAP)
        if allowed:
            if latest:
                return everyone(RECONFIRM, INVALID)  # A tie between people is never resolved by order.
            latest = event
    if not latest:
        return everyone(RECONFIRM, UNAUTHORIZED)
    source = _number(latest.get("id"))
    if source is None or len(_timeline_comments(snapshot, source)) != 1:
        return everyone(RECONFIRM, INVALID, latest)
    if claim is not None and (claim != source or latest["created_at"] > index["updated_at"]):
        return everyone(RECONFIRM, UNCLEAR)
    if (latest.get("updated_at") != latest.get("created_at") or latest.get("minimized")
            or latest.get("last_edited_at")):
        return everyone(RECONFIRM, STALE, latest, shown=True)
    winner = triage_decisions.parse(latest)
    if not winner:
        return everyone(RECONFIRM, INVALID, latest)
    if winner.code != record["code"]:
        # Display only: the uniquely identified response's recorded revision, on the targets it names.
        return everyone(RECONFIRM, INVALID, latest, shown=True)
    reused = [e for e in attempts if e is not latest and (parsed := triage_decisions.parse(e))
              and parsed.code == winner.code and decides(snapshot, parsed.login) is not False]
    selectable = {e.get("key") for e in record["entries"] if isinstance(e, dict) and e.get("decision") == ""}
    if reused or not selectable.issuperset(winner.ids):
        return everyone(RECONFIRM, INVALID, latest if not reused else None)
    found = Instruction(source, winner.login, winner.action, winner.reason,
                        revision_at(snapshot, winner.created) or "", winner.ids, winner.created, True)
    if found.revision and found.revision != record["head"]:
        # Written at another head than its index was issued for, the response never bound to that index:
        # it carries no instruction, so its effects stay blocking history and never earn credit.
        public = _public(snapshot, source)
        nodes = {e["key"]: e["thread"] for e in record["entries"]}
        return [Selection(entry, state=RECONFIRM, reason=STALE,
                          grouped_source=source if public and entry in winner.ids else None,
                          display_revision=found.revision if entry in winner.ids else None,
                          issued_node=nodes.get(entry)) for entry in named]
    issued_entries = {e["key"]: e for e in record["entries"]}

    def issued(entry: str) -> Instruction:
        # Each target keeps the node its index was issued for, so proof and effects never match by root alone.
        return replace(found, thread=issued_entries[entry]["thread"])

    observed_threads = {_text(t.get("id")): _raw_thread(t) for t in snapshot.history["threads"]}
    changed = record["head"] != snapshot.head or any(
        e["thread"] in observed_threads and _raw_thread(e["state"]) != observed_threads[e["thread"]]
        for e in issued_entries.values())
    current = {} if changed else context(snapshot)
    if current is None:
        return everyone(INCOMPLETE, GAP)
    if changed or issued_entries != current:
        # Keep the original decision attached so its earlier effects stay readable as history, never as credit.
        return [Selection(entry, issued(entry) if entry in winner.ids else None, RECONFIRM, STALE,
                          issued_node=issued_entries[entry]["thread"] if entry in issued_entries else None)
                for entry in named]
    return [_revision(snapshot, entry, issued(entry)) for entry in winner.ids]


def select(snapshot: Snapshot) -> list[Selection]:
    """Inline decisions per thread, then the grouped selection, in recorded order. Nothing is consumed."""
    return [chosen for thread in snapshot.history["threads"] if (chosen := inline(snapshot, thread))] + grouped(snapshot)


@dataclass(frozen=True)
class Proof:
    thread: str
    verdict: int
    commit: str
    checks: tuple[int, int]


@dataclass(frozen=True)
class Classification:
    entry: str | None
    state: str
    reason: str
    revision: str | None
    via: str
    links: Mapping[str, str]

    @property
    def actor(self) -> str:
        return STEPS[(self.state, self.reason)][0]

    @property
    def step(self) -> str:
        return STEPS[(self.state, self.reason)][1]


def _thread(snapshot: Snapshot, entry: str, expected_node: str | None = None) -> dict | None:
    match = None
    for thread in snapshot.history["threads"]:
        comments = thread.get("comments") if isinstance(thread.get("comments"), list) else []
        if comments and isinstance(comments[0], dict) and f"E{_number(comments[0].get('databaseId'))}" == entry:
            if match is not None:
                return None
            match = thread
    node = _text(match.get("id")) if match else ""
    # Only a node in the review-thread ID format is a thread identity; anything else proves nothing.
    if (not _NODE.fullmatch(node) or (expected_node is not None and node != expected_node)
            or sum(thread.get("id") == node for thread in snapshot.history["threads"]) != 1):
        return None
    return match


def _contains_commit(snapshot: Snapshot, revision: str, fix: str) -> bool:
    parents: dict[str, set[frozenset[str]]] = {}
    for record in snapshot.history["commits"]:
        sha, edges = _text(record.get("sha")), record.get("parents")
        if (_HEAD.fullmatch(sha) and isinstance(edges, list)
                and all(_HEAD.fullmatch(_text(parent)) for parent in edges)):
            parents.setdefault(sha, set()).add(frozenset(edges))
    pending, visited = [revision], set()
    while pending:
        sha = pending.pop()
        if sha == fix:
            return True
        if sha in visited:
            continue
        visited.add(sha)
        edges = parents.get(sha)
        if edges and len(edges) == 1:
            pending.extend(next(iter(edges)))
    return False


def _proof_reference(snapshot: Snapshot, body: str, revision: str) -> tuple[str, tuple[int, int]] | None:
    if not triage_decisions.completed(body, "resolve", revision):
        return None
    # Only the canonical lines, whole and unique: extra text around a SHA or checks URL, or a second
    # (even indented or lowercase) proof line beside a valid one, makes the proof ambiguous.
    def proof_lines(label: str) -> list[str]:
        return [line for line in body.splitlines() if line.lstrip().lower().startswith(label)]
    applied, lines = proof_lines("applied in"), proof_lines("evidence:")
    commit = re.fullmatch(r"Applied in `([0-9a-f]{40})`\.", applied[0]) if len(applied) == 1 else None
    server = re.escape(f"https://github.com/{snapshot.pr.repository}/actions/runs/")
    evidence = re.fullmatch(rf"Evidence: passed at `{revision[:12]}`: "
                            rf"\[checks\]\({server}([1-9][0-9]*)/attempts/([1-9][0-9]*)\)", lines[0]) \
        if len(lines) == 1 else None
    if not commit or not evidence:
        return None
    run, attempt = evidence.groups()
    return commit[1], (int(run), int(attempt))


def _disputed(snapshot: Snapshot, comment: dict) -> bool:
    """Repeated observations of one thread comment must agree and stay in one thread; a disputed copy,
    even an identical one recorded in another thread, proves nothing for any of them."""
    holders = [[c for c in recorded["comments"]
                if isinstance(c, dict) and _number(c.get("databaseId")) == comment["databaseId"]]
               for recorded in snapshot.history["threads"] if isinstance(recorded.get("comments"), list)]
    holders = [copies for copies in holders if copies]
    return len(holders) > 1 or any(c != comment for copies in holders for c in copies)


def _of_run(records: tuple[dict, ...], field: str, run: int) -> list[dict] | None:
    """The records of one run, or None when any record's run identity is missing or malformed: that record
    could belong to this run. A record with a valid other run ID belongs to that run and stays separate."""
    if any(not _number(record.get(field)) for record in records):
        return None
    return [record for record in records if record[field] == run]


def proof(snapshot: Snapshot, entry: str, instruction: Instruction) -> Proof | None:
    """A trusted, unedited triage verdict in the same thread, after its escalation and before the
    instruction, naming a landed commit and a successful latest run attempt at the instruction's revision.
    A green check, a closed thread, a handoff or a person's word alone is never proof (FR-003)."""
    if not instruction.revision or not all(snapshot.covered(s) for s in _PROOF_SOURCES):
        return None
    thread = _thread(snapshot, entry, instruction.thread)
    if not thread:
        return None
    comments = thread["comments"]
    escalations = [created for _, created in _escalations(comments)]
    # A verdict whose triage author can't be read is unknown, never skipped to revive an older one. Any
    # leading whitespace or case still makes a candidate, so a malformed newer verdict blocks older proof.
    timed_verdicts = [(c, _time(c.get("createdAt"))) for c in comments[1:] if isinstance(c, dict)
                      and trusted_reply(c) is not False
                      and _text(c.get("body")).lstrip().lower().startswith("applied in")]
    if "" in escalations or any(not created for _, created in timed_verdicts):
        return None
    since = next((created for created in escalations if created < instruction.created), "")
    verdicts = [c for c, created in timed_verdicts if since < created < instruction.created]
    if not verdicts:
        return None
    verdict = verdicts[-1]
    body = _text(verdict.get("body"))
    if (not trusted_reply(verdict) or verdict.get("lastEditedAt") or verdict.get("isMinimized")
            or not _number(verdict.get("databaseId"))):
        return None
    if _disputed(snapshot, verdict):
        return None
    reference = _proof_reference(snapshot, body, instruction.revision)
    if not reference or not _contains_commit(snapshot, instruction.revision, reference[0]):
        return None
    commit, (run, attempt) = reference
    attempts = _of_run(snapshot.history["runs"], "id", run)
    current = [r for r in attempts or () if _number(r.get("attempt")) == attempt]
    if (attempts is None or len(current) != 1 or any(not _number(r.get("attempt")) or r["attempt"] > attempt for r in attempts)
            or current[0].get("head_sha") != instruction.revision
            or current[0].get("ref") != f"refs/heads/{snapshot.pr.branch}"
            or current[0].get("status") != "completed" or current[0].get("conclusion") != "success"):
        return None
    # Every job of the cited run needs a valid attempt no later than the cited one, so a malformed or newer
    # record never disappears from the job set; earlier attempts stay their own evidence.
    recorded = _of_run(snapshot.history["jobs"], "run", run)
    if recorded is None:
        return None
    jobs = [j for j in recorded if _number(j.get("attempt")) == attempt]
    if (not jobs or any(not _number(j.get("attempt")) or j["attempt"] > attempt for j in recorded)
            or any(j.get("conclusion") != "success" or j.get("checkout") != "head"
                   or j.get("tested") != instruction.revision for j in jobs)):
        return None
    return Proof(thread["id"], verdict["databaseId"], commit, (run, attempt))


def _links(snapshot: Snapshot, entry: str | None, instruction: Instruction | None,
           found: Proof | None, grouped_source: int | None = None, *, inline_source: int | None = None,
           node: str | None = None) -> dict[str, str]:
    """Only public GitHub links built from validated numbers and hashes; nothing copied from input.
    The thread link needs the known node (`node`, else the instruction's), never a matching root alone."""
    pr = f"https://github.com/{snapshot.pr.repository}/pull/{snapshot.pr.number}"
    links = {}
    if instruction and _number(instruction.source):
        if not instruction.grouped:
            links["instruction"] = f"{pr}#discussion_r{instruction.source}"
        elif _public(snapshot, instruction.source):
            links["instruction"] = f"{pr}#issuecomment-{instruction.source}"
    elif grouped_source:
        links["instruction"] = f"{pr}#issuecomment-{grouped_source}"
    elif inline_source:
        links["instruction"] = f"{pr}#discussion_r{inline_source}"
    expected = node if node is not None else (instruction.thread if instruction else None)
    if entry and re.fullmatch(r"E[1-9][0-9]*", entry) and _thread(snapshot, entry, expected):
        links["thread"] = f"{pr}#discussion_r{entry[1:]}"
    if found:
        links["verdict"] = f"{pr}#discussion_r{found.verdict}"
        links["commit"] = f"{pr}/commits/{found.commit}"
        links["checks"] = (f"https://github.com/{snapshot.pr.repository}/actions/runs/"
                           f"{found.checks[0]}/attempts/{found.checks[1]}")
    return links


def judge(snapshot: Snapshot, chosen: Selection) -> Classification:
    """Within a valid selection, judge one target: an explicit reason or exact-head proof, or why not."""
    instruction, entry = chosen.instruction, chosen.entry
    via = ("grouped" if instruction.grouped else "inline") if instruction else "unknown"
    revision = (instruction.revision or None) if instruction else None
    if chosen.state:
        source = None
        if chosen.stale_inline_source:
            source, revision = chosen.stale_inline_source
            via = "inline"
        elif chosen.display_revision:
            revision = chosen.display_revision
        links = _links(snapshot, entry, instruction, None, chosen.grouped_source, inline_source=source,
                       node=None if instruction else chosen.issued_node)
        return Classification(entry, chosen.state, chosen.reason, revision, via, links)
    if not all(snapshot.covered(s) for s in ("threads", "permissions", "commits")):
        return Classification(entry, INCOMPLETE, GAP, revision, via, _links(snapshot, entry, instruction, None))
    found = None
    if instruction.action == "reject":
        state, reason = (DISMISSED, "explicit_reason") if instruction.reason.strip() else (OUTSTANDING, "missing_reason")
    elif instruction.action == "instructions":
        state, reason = OUTSTANDING, "judgment"
    elif (found := proof(snapshot, entry, instruction)):
        state, reason = PROVEN, "matching_proof"
    elif not all(snapshot.covered(s) for s in _PROOF_SOURCES):
        state, reason, found = "incomplete", GAP, None
    else:
        state, reason = OUTSTANDING, "edit" if instruction.action == "apply" else "missing_proof"
    return Classification(entry, state, reason, revision, via, _links(snapshot, entry, instruction, found))


def classify(snapshot: Snapshot) -> list[Classification]:
    return [judge(snapshot, chosen) for chosen in select(snapshot)]


CONFIRMED, ABSENT, UNCERTAIN = "confirmed", "absent", "uncertain"
KINDS = ("reply", "resolution")
OUTCOMES, READBACKS = ("success", "failure", "lost"), (CONFIRMED, ABSENT, "lost")
_EFFECT_SOURCES = ("threads", "publications", "runs")
_DISPOSITIONS = ("Applied in ", "Not applied:")
TRIAGE_WORKFLOW = ".github/workflows/sdd-review-triage.lock.yml"  # The recorded run's workflow file path.
# Every receipt field a reading uses: the effect identity, its run and attempt, and what was observed.
# An omitted field stays omitted, so a present null or other mistyped value is never read as absent.
RECEIPT_FIELDS = ("kind", "source", "root", "thread", "revision", "action", "reason", "run", "attempt",
                  "outcome", "readback", "reply")


@dataclass(frozen=True)
class ThreadIdentity:
    """A thread's root comment ID and node. The node is None unless exactly one recorded thread verifies it."""
    root: int
    node: str | None


def _identity(snapshot: Snapshot, entry: str, expected_node: str | None = None) -> ThreadIdentity:
    match = _thread(snapshot, entry, expected_node)
    node = _text(match.get("id")) if match else ""
    return ThreadIdentity(int(entry[1:]), node if _NODE.fullmatch(node) else None)


@dataclass(frozen=True)
class Effect:
    """One reply or resolution, keyed by instruction source, thread node/root, revision and kind (data-model.md)."""
    source: int
    thread: ThreadIdentity
    revision: str | None
    kind: str
    observations: Mapping[str, int | None]
    state: str
    missing: tuple[str, ...]
    links: Mapping[str, str]

    @property
    def blocking(self) -> bool:
        return self.state == UNCERTAIN


def _disposition_like(body: str) -> bool:
    """Whether a body reads as a disposition after leading whitespace and case, so a malformed one is
    noticed as a possible reply; completion itself stays strict."""
    return body.lstrip().lower().startswith(tuple(d.lower().rstrip() for d in _DISPOSITIONS))


def _possible_reply(comment: dict, body: str) -> bool:
    """Whether an attributed comment could publish the instruction's outcome: it reads as a disposition, or a
    possible triage author posted anything but an escalation (a handoff), so an unreadable outcome is noticed."""
    return _disposition_like(body) or (trusted_reply(comment) is not False and not _ESCALATION.match(body))


def _attribution(snapshot: Snapshot, entry: str) -> re.Pattern[str]:
    pr = re.escape(f"https://github.com/{snapshot.pr.repository}/pull/{snapshot.pr.number}")
    return re.compile(rf"^Decision {entry}: [^\n]*\({pr}#(issuecomment-|discussion_r)([1-9][0-9]*)\)", re.M)


def _reply_run(snapshot: Snapshot, body: str) -> int | None:
    """The run of the final footer's only `run:` declaration, which must be this repository's run URL.
    Any other declaration, bare, malformed, empty or repeated, makes the footer ambiguous."""
    footer = _FOOTER.findall(body)[-1]
    declarations = re.findall(r"\brun:\s*([^\s,]*)", footer, re.I)
    server = re.escape(f"https://github.com/{snapshot.pr.repository}/actions/runs/")
    run = re.fullmatch(rf"{server}([1-9][0-9]*)", declarations[0]) if len(declarations) == 1 else None
    return int(run.group(1)) if run else None


def _replies(snapshot: Snapshot, thread: dict, entry: str, instruction: Instruction,
             revision: str) -> tuple[list[tuple[int, int]], bool]:
    """Visible, unedited triage replies after the instruction that attribute it and complete its action,
    with the run their final footer names. A verdict, handoff or another bot's text never counts.
    Also reports whether an untrusted, incomplete or malformed comment attributes the instruction: that is
    never evidence of absence."""
    anchor = "issuecomment-" if instruction.grouped else "discussion_r"
    decision = _attribution(snapshot, entry)
    source = (anchor, str(instruction.source))
    url = f"https://github.com/{snapshot.pr.repository}/pull/{snapshot.pr.number}#{anchor}{instruction.source}"
    attribution = (f"Decision {entry}: {instruction.action} by `{instruction.actor}` ([source]({url}))"
                   if instruction.grouped else triage_decisions.recheck_line(int(entry[1:]), url))
    expected = proof(snapshot, entry, instruction) if instruction.action in ("apply", "resolve") else None
    found, doubtful = [], False
    for comment in thread["comments"][1:]:
        body, created = _text(comment.get("body")), _time(comment.get("createdAt"))
        if not isinstance(comment.get("body"), str) or not created:
            doubtful = True  # An unreadable comment could be the reply.
            continue
        references = decision.findall(body)
        if created < instruction.created or source not in references:
            continue
        if created == instruction.created:
            doubtful |= _possible_reply(comment, body)
            continue
        if not trusted_reply(comment) or comment.get("lastEditedAt") or comment.get("isMinimized"):
            doubtful = True
            continue
        if not triage_decisions.completed(body, instruction.action, revision):
            doubtful |= _possible_reply(comment, body)
            continue
        if references != [source] or attribution not in body.splitlines():
            doubtful = True
            continue
        observed = _observed_reply_revision(snapshot, comment, body)
        if observed is not None and observed != revision:
            doubtful = True  # Its recorded run tested another revision; never credit it to this one.
            continue
        if instruction.action == "reject":
            matches = bool(instruction.reason and body.splitlines()[0] == f"Not applied: {instruction.reason}")
        else:
            matches = bool(expected and _proof_reference(snapshot, body, revision) == (expected.commit, expected.checks))
        if not matches:
            doubtful = True
            continue
        origin = _reply_run(snapshot, body)
        if origin and _number(comment.get("databaseId")) and not _disputed(snapshot, comment):
            found.append((comment["databaseId"], origin))
        else:
            doubtful = True
    distinct = list(dict.fromkeys(found))
    return distinct, doubtful or len(distinct) > 1


def _receipt(snapshot: Snapshot, receipt: dict, instruction: Instruction | None, thread: dict | None) -> bool:
    """A receipt belongs to its instruction only if every recorded field matches the original records,
    including a triage workflow run on this PR's branch; a shared SHA alone never identifies the publisher."""
    run, attempt = _number(receipt.get("run")), _number(receipt.get("attempt"))
    # A record of the same run without a valid attempt could be this attempt, and so could a record without a
    # valid run ID: either way the run history is ambiguous.
    recorded = _of_run(snapshot.history["runs"], "id", run)
    runs = [r for r in recorded or () if _number(r.get("attempt")) == attempt]
    return bool(instruction and thread and run and attempt and recorded is not None and len(runs) == 1
                and all(_number(r.get("attempt")) for r in recorded)
                and receipt.get("thread") == thread.get("id") and receipt.get("revision") == instruction.revision
                and runs[0].get("head_sha") == instruction.revision
                and runs[0].get("ref") == f"refs/heads/{snapshot.pr.branch}"
                and runs[0].get("path") == TRIAGE_WORKFLOW and receipt.get("action") == instruction.action
                # An omitted reason records an action without one; a present reason must be the same string.
                and isinstance(reason := receipt.get("reason", ""), str) and reason == instruction.reason
                and receipt.get("outcome") in OUTCOMES and receipt.get("readback") in READBACKS
                and ("reply" not in receipt or _number(receipt["reply"])))


def _resolution_transitions(snapshot: Snapshot, source: int, entry: str, revision: str,
                            thread: dict) -> tuple[set[tuple[int, int]], bool]:
    observations: dict[tuple[int, int], set[tuple[bool, bool]]] = {}
    malformed = False
    for event in snapshot.history["timeline"]:
        if event.get("event") != "review_thread_resolution":
            continue
        known_source, known_root = _number(event.get("source")), _number(event.get("root"))
        recorded, node = _text(event.get("revision")), _text(event.get("thread"))
        # A valid other source, root or revision is that reading's evidence, never this one's; without a
        # root, a valid node naming another thread identifies that thread instead.
        if ((known_source and known_source != source) or (known_root and f"E{known_root}" != entry)
                or (_HEAD.fullmatch(recorded) and recorded != revision)
                or (not known_root and _NODE.fullmatch(node) and node != thread["id"])):
            continue
        if not known_source or not known_root or not _HEAD.fullmatch(recorded):
            malformed = True  # Missing its identity, it could be this one's: it can never prove absence.
            continue
        before, after = event.get("before"), event.get("after")
        run, attempt = _number(event.get("run")), _number(event.get("attempt"))
        if (event.get("thread") != thread["id"] or not isinstance(before, bool) or not isinstance(after, bool)
                or not run or not attempt):
            malformed = True
            continue
        observations.setdefault((run, attempt), set()).add((before, after))
    # Conflicting, reopening or no-op observations are uncertainty, never evidence of absence.
    doubtful = any(states != {(False, True)} for states in observations.values())
    return {origin for origin, states in observations.items() if states == {(False, True)}}, malformed or doubtful


def read(snapshot: Snapshot, key: tuple[int, str, str, str], receipts: list[dict],
         instruction: Instruction | None, *, context_missing: bool = False, source_missing: bool = False) -> Effect:
    """Confirmed only with a matching receipt and an independent observation; absent only with complete,
    trustworthy evidence of absence; otherwise uncertain, naming the missing observation (FR-013).
    An effect whose response can't be identified misses its source, never only history or a receipt."""
    source, entry, revision, kind = key
    thread = _thread(snapshot, entry, instruction.thread if instruction else None)
    links = _links(snapshot, entry, instruction, None)
    sources = (*_EFFECT_SOURCES, "timeline") if kind == "resolution" else _EFFECT_SOURCES
    known = all(snapshot.covered(s) for s in sources)

    def effect(state: str, *missing: str, seen: int | None = None) -> Effect:
        counts = {"receipts": len(receipts) if known else None, "readbacks": seen if known else None}
        identity = _identity(snapshot, entry, instruction.thread if instruction else None)
        return Effect(source, identity, revision, kind, counts, state, missing, links)

    if source_missing:
        return effect(UNCERTAIN, "source")
    if context_missing or not known:
        return effect(UNCERTAIN, "history")
    if not instruction or not thread or not all(_receipt(snapshot, r, instruction, thread) for r in receipts):
        return effect(UNCERTAIN, "receipt")
    if kind == "reply":
        seen, doubtful = _replies(snapshot, thread, entry, instruction, revision)
        present, origins = bool(seen), {origin for _, origin in seen}
        count = len(seen)
    else:
        closer = thread.get("resolvedBy") if isinstance(thread.get("resolvedBy"), dict) else {}
        present = thread.get("isResolved") is True and closer.get("__typename") == "Bot" \
            and closer.get("login") in _TRIAGE_AUTHORS
        seen, origins = [], set()
        transitions, doubtful = _resolution_transitions(snapshot, source, entry, revision, thread)
        count = len(transitions)  # Read before any verdict, so a count is never reported without inspection.
        if thread.get("isResolved") is not False and not present:
            return effect(UNCERTAIN, "transition", seen=count)  # A closed conversation alone proves nothing.
        if doubtful:
            return effect(UNCERTAIN, "transition", seen=count)
    receipt_states: dict[tuple[int, int], set[str]] = {}
    for r in receipts:
        receipt_states.setdefault((r["run"], r["attempt"]), set()).add(json.dumps(r, sort_keys=True))
    # A reply receipt naming a reply its readback did not confirm contradicts itself, whatever it names; a
    # resolution receipt's reply is the one it followed, never this reading's evidence.
    if (any(r["readback"] == "lost" or (r["outcome"] == "success" and r["readback"] == ABSENT)
            or (kind == "reply" and "reply" in r and r["readback"] != CONFIRMED) for r in receipts)
            or any(len(states) > 1 for states in receipt_states.values())):
        return effect(UNCERTAIN, "readback", seen=count)
    if kind == "resolution" and any(r["outcome"] != "success" and (r["run"], r["attempt"]) in transitions
                                    for r in receipts):
        return effect(UNCERTAIN, "transition", seen=count)  # An attempt's receipt contradicts its own transition.
    if doubtful:
        return effect(UNCERTAIN, "observation", seen=count)
    claimed = [r for r in receipts if r["outcome"] == "success" or r["readback"] == CONFIRMED]
    if present:
        if not claimed:
            return effect(UNCERTAIN, "receipt", seen=count)
        if kind == "reply":
            if any(r["outcome"] != "success" for r in claimed):
                return effect(UNCERTAIN, "readback", seen=count)  # A failed or lost write contradicts its readback.
            if any(r["run"] not in origins for r in claimed):
                return effect(UNCERTAIN, "receipt", seen=count)
            if any(_number(run.get("attempt")) != r["attempt"] for r in claimed
                   for run in snapshot.history["runs"] if _number(run.get("id")) == r["run"]):
                return effect(UNCERTAIN, "attempt", seen=count)  # The observation only identifies the run.
            if any(r.get("reply") is not None and (r["reply"], r["run"]) not in seen for r in claimed):
                return effect(UNCERTAIN, "readback", seen=count)  # A copied receipt names another reply.
            pr = f"https://github.com/{snapshot.pr.repository}/pull/{snapshot.pr.number}"
            links = {**links, "reply": f"{pr}#discussion_r{seen[0][0]}"}
        elif any(r["outcome"] != "success" or (r["run"], r["attempt"]) not in transitions for r in claimed):
            return effect(UNCERTAIN, "transition", seen=count)
        elif transitions - {(r["run"], r["attempt"]) for r in claimed}:
            return effect(UNCERTAIN, "receipt", seen=count)  # Each observed transition needs its own success.
        elif instruction.action == "reject" and not instruction.reason.strip():
            return effect(UNCERTAIN, "reason", seen=count)
        elif instruction.action != "reject" and not all(snapshot.covered(s) for s in _PROOF_SOURCES):
            return effect(UNCERTAIN, "history", seen=count)
        elif instruction.action != "reject" and (instruction.action not in ("apply", "resolve")
                                                 or not proof(snapshot, entry, instruction)):
            return effect(UNCERTAIN, "proof", seen=count)  # A transition never stands in for exact-head proof.
        return effect(CONFIRMED, seen=count)
    if kind == "resolution" and count:
        return effect(UNCERTAIN, "transition", seen=count)
    if claimed:
        return effect(UNCERTAIN, "observation", seen=count)
    if any(r["outcome"] == "lost" for r in receipts):
        return effect(UNCERTAIN, "readback", seen=count)  # A lost write's result is unknown, never absence.
    return effect(ABSENT, seen=count)


def _historical_inline(snapshot: Snapshot, source: int, thread: dict | None) -> Instruction | None:
    if not thread:
        return None
    comments = thread["comments"]
    positions = [pos for pos, comment in enumerate(comments[1:], 1) if isinstance(comment, dict)
                 and _number(comment.get("databaseId")) == source]
    if len(positions) != 1:
        return None
    # Reconstruct intent at the original comment, not at the current decision or escalation.
    result = inline(snapshot, dict(thread, comments=comments[:positions[0] + 1]), current=False)
    instruction = result.instruction if result else None
    if instruction and instruction.source == source:
        return instruction
    return None


def _historical_grouped(snapshot: Snapshot, source: int, entry: str) -> Instruction | None:
    events = _timeline_comments(snapshot, source)
    if len(events) != 1 or not isinstance(events[0].get("body"), str):
        return None
    response = triage_decisions.parse(events[0])
    if response and entry in response.ids and (revision := revision_at(snapshot, response.created)):
        return Instruction(response.id, response.login, response.action, response.reason, revision,
                           response.ids, response.created, True)
    return None


def _observed_reply_revision(snapshot: Snapshot, comment: dict, body: str) -> str | None:
    if not snapshot.covered("runs") or comment.get("lastEditedAt") or comment.get("isMinimized"):
        return None
    run = _reply_run(snapshot, body)
    if not run:
        return None
    records = [r for r in snapshot.history["runs"] if _number(r.get("id")) == run]
    if len(records) != 1 or not _number(records[0].get("attempt")) \
            or records[0].get("ref") != f"refs/heads/{snapshot.pr.branch}":
        return None
    head = _text(records[0].get("head_sha"))
    return head if _HEAD.fullmatch(head) else None


def _observed_replies(snapshot: Snapshot, selections: Mapping[tuple[int, str, bool], Instruction]
                      ) -> Iterator[tuple[tuple[int, str, str | None], bool, tuple[Instruction | None, bool]]]:
    """Each attributed reply with its source's comment type (grouped or inline), which the key keeps."""
    for thread in snapshot.history["threads"]:
        comments = thread.get("comments")
        if not isinstance(comments, list) or not comments or not isinstance(comments[0], dict):
            continue
        root = _number(comments[0].get("databaseId"))
        if not root:
            continue
        entry = f"E{root}"
        attribution = _attribution(snapshot, entry)
        for comment in comments[1:]:
            if not isinstance(comment, dict) or not _possible_reply(comment, body := _text(comment.get("body"))):
                continue
            references = attribution.findall(body)
            for anchor, reference in references:
                source = int(reference)
                context_missing, grouped = False, anchor != "discussion_r"
                if not grouped:
                    instruction = _historical_inline(snapshot, source, thread)
                else:
                    instruction = selections.get((source, entry, True))
                    if not instruction:
                        # The original response identifies the effect, not the full issued context.
                        instruction = _historical_grouped(snapshot, source, entry)
                        context_missing = True
                created = _time(comment.get("createdAt"))
                verified = (len(references) == 1 and _number(comment.get("databaseId")) and trusted_reply(comment)
                            and _thread(snapshot, entry) is thread)
                revision = _observed_reply_revision(snapshot, comment, body) if verified else None
                if instruction and instruction.revision and not (revision and revision != instruction.revision):
                    if not created or created >= instruction.created:
                        yield (source, entry, instruction.revision), grouped, (instruction, context_missing)
                elif verified:
                    # Unknown source, or a recorded run at another revision: history without credit.
                    yield (source, entry, revision), grouped, (None, True)


def effects(snapshot: Snapshot) -> list[Effect]:
    """Read both kinds independently for acknowledgments, receipts, replies and resolution observations.
    Repeated observations count once; an earlier revision stays history, never current credit."""
    selections = select(snapshot)
    # Keyed by comment type too: an inline and a grouped comment can share a numeric ID.
    instructions: dict[tuple[int, str, bool], Instruction] = {}
    targets: dict[tuple[int, str, str], None] = {}
    for chosen in selections:
        instruction = chosen.instruction
        if not instruction:
            continue
        # One selection per target: a grouped target's instruction carries that target's issued node.
        instructions.setdefault((instruction.source, chosen.entry, instruction.grouped), instruction)
        stale = chosen.state == RECONFIRM and chosen.reason == STALE and instruction.revision
        if stale or not chosen.state and judge(snapshot, chosen).state in (PROVEN, DISMISSED):
            targets[(instruction.source, chosen.entry, instruction.revision)] = None
    receipts: dict[tuple[int, str, str, str], list[dict]] = {}
    # Repeated observations of one attempt's effect count once; copies that disagree on any field the
    # reading uses stay separate, so read() reports them as uncertain.
    projected = ({field: r[field] for field in RECEIPT_FIELDS if field in r}
                 for r in snapshot.history["publications"])
    for text in dict.fromkeys(json.dumps(r, sort_keys=True) for r in projected):
        receipt = json.loads(text)
        source, root, revision = _number(receipt.get("source")), _number(receipt.get("root")), receipt.get("revision")
        if not source or not root or not isinstance(revision, str) or not _HEAD.fullmatch(revision) \
                or receipt.get("kind") not in KINDS:
            raise ValueError("receipt")  # A receipt without an identity is misshapen input.
        targets[(source, f"E{root}", revision)] = None
        receipts.setdefault((source, f"E{root}", revision, receipt["kind"]), []).append(receipt)
    observed: dict[tuple[int, str, str | None], dict[bool, tuple[Instruction | None, bool]]] = {}
    for target, grouped, observation in _observed_replies(snapshot, instructions):
        observed.setdefault(target, {})[grouped] = observation
        if observation[0] is not None and target[2] is not None:
            targets.setdefault(target, None)

    def typed(source: int, entry: str) -> dict[bool, Instruction]:
        """The identifiable instruction of each comment type with this numeric ID for this target."""
        found = {grouped: instructions.get((source, entry, grouped)) for grouped in (False, True)}
        found[False] = found[False] or _historical_inline(snapshot, source, _thread(snapshot, entry))
        found[True] = found[True] or _historical_grouped(snapshot, source, entry)
        return {grouped: instruction for grouped, instruction in found.items() if instruction}

    unattributed: dict[tuple[int, str, str | None], set[str]] = {}
    for event in snapshot.history["timeline"]:
        if event.get("event") != "review_thread_resolution":
            continue
        # Source, root and revision identify the candidate; read() validates the thread node without credit.
        source, root = _number(event.get("source")), _number(event.get("root"))
        revision, node = _text(event.get("revision")), _text(event.get("thread"))
        if source and root and _HEAD.fullmatch(revision):
            target = (source, f"E{root}", revision)
            targets.setdefault(target, None)
        elif source and (root or (root := _root_of(snapshot, node))):
            # Without a valid revision, or without a root but with a node that names one recorded thread
            # (display only, never proof), it is attributed to no full identity: blocking, never credit.
            known = revision if _HEAD.fullmatch(revision) else None
            unattributed.setdefault((source, f"E{root}", known), set()).add(node)
    results = []
    for target in dict.fromkeys((*targets, *observed)):
        source, entry, revision = target
        replies = observed.get(target, {})
        candidates = {grouped: instruction for grouped, instruction in typed(source, entry).items()
                      if instruction.revision == revision}
        kinds = {*replies, *candidates}
        if target in targets and len(kinds) > 1:
            # Receipts and transitions name only the numeric ID: with an inline and a grouped source at this
            # target and revision, neither can be bound uniquely, and one type's reply never picks the
            # other's evidence. Each source keeps its own blocking rows, with no credit and no counts.
            for grouped in sorted(kinds):
                instruction = (replies.get(grouped) or (None, True))[0] or candidates.get(grouped)
                identity = _identity(snapshot, entry, instruction.thread if instruction else None)
                for kind in KINDS:
                    results.append(Effect(source, identity, revision, kind, {"receipts": None, "readbacks": None},
                                          UNCERTAIN, ("source",), _links(snapshot, entry, instruction, None)))
            continue
        # Otherwise every attributed reply here has one comment type, or none identifies its source.
        observation = next(iter(replies.values()), None)
        orphan_reply = observation is not None and observation[0] is None
        if observation is not None:
            instruction, context_missing = observation
        else:
            # A selection at another revision never hides the original source of an answered decision.
            matching = [instructions[key] for key in ((source, entry, False), (source, entry, True))
                        if key in instructions and instructions[key].revision == revision]
            instruction = (matching or [None])[0] \
                or _historical_inline(snapshot, source, _thread(snapshot, entry))
            context_missing = False
            if not instruction:  # A receipt or transition alone still finds its original response.
                instruction = _historical_grouped(snapshot, source, entry)
                context_missing = bool(instruction)
        # No response of either comment type identifies this source for this target.
        source_missing = instruction is None and not typed(source, entry)
        if instruction and instruction.revision != revision:
            instruction = None
        for kind in KINDS:
            if kind == "reply" and orphan_reply:
                missing = ("source",) if revision and receipts.get((source, entry, revision, kind)) else ("source", "receipt")
                results.append(Effect(source, _identity(snapshot, entry), revision, kind,
                                      {"receipts": None, "readbacks": None},
                                      UNCERTAIN, missing, _links(snapshot, entry, None, None)))
            elif revision is not None and target in targets:
                key = (source, entry, revision, kind)
                results.append(read(snapshot, key, receipts.get(key, []), instruction,
                                    context_missing=context_missing, source_missing=source_missing))
    for (source, entry, known), nodes in unattributed.items():
        if any(target[:2] == (source, entry) and (known is None or target[2] == known) for target in targets):
            continue  # Each of its readings already treats the unattributed observation as uncertainty.
        # A transition without a full identity is never absence: one blocking row, attributed to no other revision.
        node = nodes.pop() if len(nodes) == 1 else ""
        # Display only: a link only when one source of either comment type can be meant.
        options = [i for i in typed(source, entry).values() if not known or i.revision == known]
        instruction = options[0] if len(options) == 1 else None
        if instruction and instruction.thread and instruction.thread != node:
            node = ""
        results.append(Effect(source, _identity(snapshot, entry, node), known, "resolution",
                              {"receipts": None, "readbacks": None}, UNCERTAIN, ("transition",),
                              _links(snapshot, entry, instruction, None, node=node)))
    return results


def _root_of(snapshot: Snapshot, node: str) -> int | None:
    """The root of the one recorded thread a valid node names, only to display a rootless observation."""
    holders = [t for t in snapshot.history["threads"] if _NODE.fullmatch(node) and t.get("id") == node]
    comments = holders[0].get("comments") if len(holders) == 1 else None
    root = _number(comments[0].get("databaseId")) if isinstance(comments, list) and comments \
        and isinstance(comments[0], dict) else None
    return root if root and _thread(snapshot, f"E{root}", node) is holders[0] else None


def _row(kind: str, state: str, reason: str, revision: str | None, links: Mapping[str, str], **extra: str) -> dict:
    actor, step = STEPS[(state, reason)]
    return {"kind": kind, "state": state, "reason": reason, "actor": actor, "step": step,
            "revision": revision, "links": dict(links), **extra}


def _review(snapshot: Snapshot, value: object) -> int | None:
    """A finding's review ID, only when the completely read reviews of this PR record it once; a recorded
    URL naming another PR or review disputes it. A positive ID alone links nothing."""
    review = _number(value)
    if not review or not snapshot.covered("reviews"):
        return None
    pr = f"https://github.com/{snapshot.pr.repository}/pull/{snapshot.pr.number}"
    urls = {"pull_request_url": f"https://api.github.com/repos/{snapshot.pr.repository}/pulls/{snapshot.pr.number}",
            "html_url": f"{pr}#pullrequestreview-{review}"}
    copies = {json.dumps(r, sort_keys=True) for r in snapshot.history["reviews"] if _number(r.get("id")) == review}
    if len(copies) != 1:
        return None
    record = json.loads(copies.pop())
    return review if all(record[field] == url for field, url in urls.items() if field in record) else None


def render(snapshot: Snapshot) -> dict:
    """Fixed vocabulary, validated links and local ordinals only: no raw history, people or reasons."""
    rows, targets = [], []
    for item in classify(snapshot):
        targets.append(item.entry)
        # A target ID is printed only when it names one recorded thread; otherwise the ordinal identifies it.
        named = item.entry and re.fullmatch(r"E[1-9][0-9]*", item.entry) and _thread(snapshot, item.entry)
        extra = {"entry": item.entry} if named else {}
        rows.append(_row("thread" if item.entry else "group", item.state, item.reason, item.revision,
                         item.links, via=item.via, **extra))
    pr = f"https://github.com/{snapshot.pr.repository}/pull/{snapshot.pr.number}"
    for finding in snapshot.history["findings"]:
        # Body-only and #185-specific findings wait for integration; never mirror them onto a thread (FR-017).
        review = _review(snapshot, finding.get("review"))
        rows.append(_row("finding", AWAITING, "unsupported_identity", snapshot.head,
                         {"review": f"{pr}#pullrequestreview-{review}"} if review else {}))
    for source, state in snapshot.gaps:
        rows.append(_row("history", "incomplete", GAP, snapshot.head, {}, source=source, coverage=state))
    for ordinal, row in enumerate(rows, 1):
        row["ordinal"] = ordinal
    items = {(entry, row["links"].get("instruction")): row["ordinal"]
             for entry, row in zip(targets, rows) if row["kind"] == "thread"}
    readings = []
    for ordinal, effect in enumerate(effects(snapshot), 1):
        # An earlier revision keeps its links as history but never counts as current (FR-012, FR-013).
        row = {"ordinal": ordinal, "kind": effect.kind, "revision": effect.revision,
               "current": effect.revision == snapshot.head, "state": effect.state, "blocking": effect.blocking,
               "missing": list(effect.missing), "observations": dict(effect.observations), "links": dict(effect.links)}
        if effect.thread.node:
            # Only a verified thread is identified, by its public root comment ID; the node is never printed.
            row["thread"] = effect.thread.root
        instruction = effect.links.get("instruction")
        item = items.get((f"E{effect.thread.root}", instruction)) if instruction else None
        if item:
            row["item"] = item
        readings.append(row)
    return {"head": snapshot.head, "complete": snapshot.complete, "items": rows, "effects": readings}


def main(stdin: IO[bytes], stdout: IO[str], stderr: IO[str]) -> int:
    try:
        snapshot = parse(stdin.read())
        try:
            result = render(snapshot)
        except (AttributeError, KeyError, TypeError, ValueError):
            # A recorded item of the wrong shape: refuse rather than guess, and never echo it.
            raise InvalidSnapshot(ENVELOPE) from None
    except InvalidSnapshot as error:
        stderr.write(f"triage_report: {error}\n")
        return 2
    stdout.write(json.dumps(result, ensure_ascii=True, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.stdin.buffer, sys.stdout, sys.stderr))
