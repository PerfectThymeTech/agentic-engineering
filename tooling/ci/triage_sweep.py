#!/usr/bin/env python3
"""Triage sweep: starts the SDD review triage after Copilot code reviews.

GitHub holds the workflow runs that Copilot code review's events trigger
(`pull_request_review`, `pull_request_review_comment`) for approval: they end
as `action_required` with no jobs, and the approval API refuses them. So a
Copilot review never starts the review triage by itself. This sweep runs on a
schedule, without AI, and dispatches the triage for each open pull request
with an unresolved Copilot review thread that has no triage reply yet.

It also dispatches the triage when a person's `triage:` reply (a decision
or a `triage: explain` question) in an unresolved thread waits without a
later triage reply. That reply's own review event normally starts triage,
but it can be lost: a pull request behind the default branch runs its own,
older copy of the triage workflow, and an event can be dropped. The sweep
runs from the default branch, so it catches those. It waits while a triage
run for the pull request is still going (a run that a person's event
started sweeps its pull request when it ends; the schedule catches the
rest), and skips when a round already started after the reply or a dispatch
since then is visible.

It skips a pull request that is a draft or comes from a fork, whose triage
round is running or requested (`sdd:review-triage`, `sdd:re-triage`), where a
round already started after the latest Copilot review (the lock label was
added), or where the triage was already dispatched since that review (a
dispatch that failed is retried, up to 3 times). The triage's own guards
(roles, pre-check, lock label, round limit) still apply.

A ready pull request from a fork gets only a check-only refresh
(`--refresh-forks`, its own job): an existing SDD gates run on its head is
rerun when a Copilot review, or the dismissal of one, made its result stale
(gates_refresh_point, refresh_gates). Nothing is dispatched for it, and it
never reaches triage, a waiter or CI recovery.

gh-aw runs a dispatched pull request round only on behalf of a person with
write access, named in `aw_context`. The sweep names the first of these with
write access: whoever requested the Copilot review, the pull request's
author, an assignee, or a person whose review was requested. When nobody
qualifies, it comments once and asks for the `sdd:re-triage` label.

The workflow also runs on pull request activity (a person's comment, or a
check or workflow finishing on the head commit, which covers pushes,
`ready_for_review`, and reopening). It then passes PR (the pull request) or
HEAD_SHA (the commit) so that only the pull requests the event concerns are
checked; the schedule checks all of them. The checks above make repeated
events harmless.

When a Copilot review is requested, `--wait-review` polls the pull request's
timeline until Copilot submits a review after its latest request and after this
run (GITHUB_RUN_ID) was created. A recovered request can also finish early
when the timeline and current reviewers confirm it already landed. The job
waits up to WAIT_SECONDS (10 minutes, including reads), and prints `landed=true`
or `landed=false` to GITHUB_OUTPUT. The workflow then sweeps that pull request
as usual either way: after a timeout the sweep still catches a review that
finished before this run started (#59). It decides and writes nothing else.

Some review requests start no waiting run, for example the ruleset's request
after a push that resolves a merge conflict (GitHub doesn't run pull request
workflows while the pull request still counts as conflicted). With
START_WAITER=true (activity and schedule runs, never the waiting runs
themselves), a sweep that finds a Copilot review requested at least
WAITER_GRACE ago, with no review after it and no waiting run created since,
dispatches this workflow with `wait=true` and the observed `requested_at`
time for that pull request. Waiting runs are recognized by their run name
(WAITER_TITLE).

Environment: GITHUB_REPOSITORY, GH_TOKEN, optional PR (check one pull request),
optional HEAD_SHA (check the open pull requests with this head commit),
optional BLOCKED_USERS (gh-aw's GH_AW_GITHUB_BLOCKED_USERS: never acted for),
optional DRY_RUN=1, GITHUB_STEP_SUMMARY, GITHUB_OUTPUT.

With `--resolve` it only prints `prs=[...]` (the pull request numbers the
trigger concerns) to GITHUB_OUTPUT. Known PRs bypass that job. In either
case the workflow runs `--sweep-one` with a canonical number in each job
under a per-pull-request concurrency key; each job re-reads the pull request,
its timeline, threads, and triage runs after the queue. After dispatching
triage, a job keeps its slot until the new run shows in the runs list (up to
DISPATCH_VISIBLE_SECONDS), so the next queued job for the same pull request
sees it and skips. Dedupe stays best-effort if GitHub takes longer than that
to list the run.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from contextlib import contextmanager
from functools import cache
from typing import Callable, Iterator
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import auto_continue  # noqa: E402  (tooling/ci, next to this script)
import continuation_wait  # noqa: E402
import triage_decisions  # noqa: E402

# Copilot code review's identity: `Copilot` in REST timelines, the app login in
# GraphQL, and the app's bot login in REST reviews.
COPILOT_REVIEWERS = frozenset({"Copilot", "copilot-pull-request-reviewer", "copilot-pull-request-reviewer[bot]"})
# Copilot posts its failures as ordinary COMMENTED reviews (also code_review.REVIEW_ERROR).
REVIEW_ERROR = re.compile(r"^\W*copilot encountered an error and was unable to review", re.I | re.M)
# gh-aw strips HTML comments that agents write (outside code) and adds its own
# footer, which names the workflow. A triage reply is a bot reply whose last
# footer names sdd-review-triage (an earlier one could be quoted in code).
GH_AW_FOOTER = re.compile(r"<!--\s*gh-aw-agentic-workflow:([^>]*?)-->")
TRIAGE_FOOTER = re.compile(r"workflow_id:\s*sdd-review-triage[\s,]")
TRIAGE_AUTHORS = frozenset({"github-actions", "github-actions[bot]"})
MARKER = "<!-- sdd-triage-sweep -->"
LOCK_LABEL = auto_continue.TRIAGE_LOCK_LABEL
WRITE_ROLES = frozenset({"admin", "maintain", "write"})
NON_WRITE_ROLES = frozenset({"read", "triage", "none"})
TRIAGE_WORKFLOW = "sdd-review-triage.lock.yml"
# The triage's run-name ends with "PR #<number>".
RUN_TITLE = re.compile(r"\bPR #(\d+)\s*$")
RUN_LOOKBACK_DAYS = 30
FAILED_CONCLUSIONS = frozenset({"failure", "cancelled", "timed_out", "startup_failure"})
MAX_FAILED_DISPATCHES = 3
# A person's reply that starts with `triage:`; its first word names the kind
# (`triage: explain <question>` asks for more detail).
# Reserve ID lists even with a malformed or missing code. Capture the verb on the same
# eligible line so a pasted group cannot change a later explanation into an apply.
DECISION = re.compile(r"^[ \t]*triage:(?![ \t]*(?:apply|resolve|reject)[ \t]+(?:E[0-9]+\b|R[0-9]+F[0-9]+\b|all\b|\*)"
                      r"(?:[^\r\n]*@|[ \t]*(?:[-,;.*]|E[0-9]+\b|R[0-9]+F[0-9]+\b|\r?$)))[ \t]*(\w*)", re.I | re.M)
# Triage runs created this long before a pending reply may still be going.
ACTIVE_RUN_WINDOW = timedelta(hours=3)
# --wait-review: how long to wait for a requested Copilot review, and how often to look.
WAIT_SECONDS = 600
POLL_SECONDS = 20
SWEEP_WORKFLOW = "sdd-triage-sweep.yml"
# After a triage dispatch: how long to hold this pull request's sweep slot until the new run is listed, how
# often to look, and how far before the dispatch a listed run may start (runner and GitHub clocks differ).
DISPATCH_VISIBLE_SECONDS = 30
DISPATCH_POLL_SECONDS = 5
DISPATCH_CLOCK_SKEW = timedelta(seconds=10)
# The run name of a sweep run that waits for a pull request's Copilot review (sdd-triage-sweep.yml run-name).
WAITER_TITLE = re.compile(r"\bwait for PR #(\d+)(?: requested (\S+))?\s*$")
# A review_requested run appears within seconds; give it this long before starting a waiting run instead.
WAITER_GRACE = timedelta(minutes=1)
# Grouped decision status (specs/253-recover-grouped-claims/contracts/grouped-status.md):
# code -> (stages it may be reported at, next actor, action).
_ALL_STAGES = ("selection", "preparation", "publication", "recovery")
_LOCKED_STAGES = ("preparation", "publication")
_NEW_DECISION = "None; a new decision is required."
_RESET = "Confirm nothing was published, then delete the index."
GROUP_STATUS = {
    "selection_missing": (_ALL_STAGES, "maintainer", "Answer the current index or reply inline."),
    "selection_ambiguous": (_ALL_STAGES, "maintainer", "Post one new response with the current code."),
    "selection_changed": (_ALL_STAGES, "maintainer", "Review the refreshed index and decide again."),
    "claim_mismatch": (_LOCKED_STAGES, "sweep", _NEW_DECISION),
    "response_mismatch": (_LOCKED_STAGES, "sweep", _NEW_DECISION),
    "history_incomplete": (_LOCKED_STAGES, "maintainer", "Restore access and refresh on a stable head."),
    "lock_incomplete": (_ALL_STAGES, "maintainer",
                        "Restore history access; at recovery, confirm nothing was published, then delete the index."),
    "lock_disagrees": (_ALL_STAGES, "maintainer",
                       "Reply inline, or wait for #241. At recovery, confirm nothing was published, then delete the index."),
    "lock_held": (("selection", "recovery"), "triage", "Wait for the round to finish."),
    "lock_missing": ((*_LOCKED_STAGES, "recovery"), "maintainer",
                     "At recovery, confirm nothing was published, then delete the index."),
    "lock_multiple": (_LOCKED_STAGES, "sweep", _NEW_DECISION),
    "lock_released": (_LOCKED_STAGES, "sweep", _NEW_DECISION),
    "original_unverified": (("selection", *_LOCKED_STAGES), "maintainer", "Post a new response with the current code."),
    "checkout_changed": (("preparation",), "maintainer", "Decide again on the new head."),
    "threads_changed": (("preparation",), "maintainer", "Decide again."),
    "outputs_invalid": (("publication",), "maintainer",
                        "Review the round summary; nothing more was published by this check."),
    "authority_unavailable": (_LOCKED_STAGES, "maintainer", "Retry when access data is available."),
    "waiting": (("recovery",), "triage", "Wait for the round to finish."),
    "run_missing": (("recovery",), "maintainer", _RESET),
    "run_ambiguous": (("recovery",), "maintainer", _RESET),
    "run_unverifiable": (("recovery",), "maintainer", _RESET),
    "publication_possible": (("recovery",), "maintainer", "Check the cited threads and branch, then delete the index."),
    "rotation_unproven": (("recovery",), "maintainer",
                          "Confirm the round's replies, then delete the index; the next sweep posts a fresh one."),
    "reset_required": (("recovery",), "maintainer",
                       "Confirm nothing was published, then delete the index. Automatic recovery is tracked in #267."),
}
# A code whose action differs by stage (contracts/grouped-status.md).
GROUP_STAGE_ACTIONS = {("original_unverified", "selection"): "Restore access and refresh; nothing was claimed."}
GROUP_ACTORS = frozenset({"maintainer", "triage", "sweep"})
# Only these take the caller's action: the recheck time, or the existing review-history message.
GROUP_DETAIL = frozenset({"waiting", "history_incomplete", "authority_unavailable"})
GROUP_STATUS_ONLY = frozenset({"waiting"})

THREADS_QUERY = """query($owner: String!, $name: String!, $pr: Int!, $after: String) {
  repository(owner: $owner, name: $name) { pullRequest(number: $pr) {
    headRefOid
    reviewThreads(first: 50, after: $after) { pageInfo { hasNextPage endCursor }
      nodes { id path isResolved isOutdated resolvedBy { login } comments(first: 100) { pageInfo { hasNextPage endCursor }
        nodes { databaseId: fullDatabaseId url createdAt lastEditedAt isMinimized body author { login __typename } } } } } } } }"""
COMMENTS_QUERY = """query($id: ID!, $after: String) { node(id: $id) {
  ... on PullRequestReviewThread { comments(first: 100, after: $after) { pageInfo { hasNextPage endCursor }
    nodes { databaseId: fullDatabaseId url createdAt lastEditedAt isMinimized body author { login __typename } } } } } }"""
LABELS_QUERY = """query($owner: String!, $name: String!, $pr: Int!, $after: String) {
  repository(owner: $owner, name: $name) { pullRequest(number: $pr) {
    headRefOid
    timelineItems(itemTypes: [LABELED_EVENT], first: 100, after: $after) { pageInfo { hasNextPage endCursor }
      nodes { ... on LabeledEvent { id createdAt label { name } } } } } } }"""
# A grouped claim's own lock history, independent of the REST timeline (lock-sequence contract).
LOCK_EVENTS_QUERY = """query($owner: String!, $name: String!, $pr: Int!, $after: String) {
  repository(owner: $owner, name: $name) { pullRequest(number: $pr) {
    headRefOid
    timelineItems(itemTypes: [LABELED_EVENT, UNLABELED_EVENT], first: 100, after: $after) {
      pageInfo { hasNextPage endCursor }
      nodes { __typename ... on LabeledEvent { id createdAt label { name } }
              ... on UnlabeledEvent { id createdAt label { name } } } } } } }"""
LOCK_EVENT_PAGES = 10
LOCK_STAGES = ("selection", "preparation", "publication", "recovery")


def _login(user: dict | None) -> str:
    return (user or {}).get("login") or ""


def _is_person(user: dict | None) -> bool:
    return bool(user) and user.get("type") == "User" and bool(user.get("login"))


def precheck(pr: dict) -> str:
    """Why the pull request can be skipped without more API calls; empty if it can't."""
    if pr.get("state", "open") != "open":
        return "not open"
    if pr.get("draft"):
        return "draft"
    head = ((pr.get("head") or {}).get("repo") or {}).get("full_name")
    base = ((pr.get("base") or {}).get("repo") or {}).get("full_name")
    if not head or head != base:
        return "the branch isn't in this repository"
    return auto_continue.triage_busy_reason(pr)


def latest_copilot_review(timeline: list[dict]) -> str:
    """Submission time of the latest Copilot code review, or empty."""
    times = [event.get("submitted_at") or "" for event in timeline
             if event.get("event") == "reviewed" and _login(event.get("user")) in COPILOT_REVIEWERS]
    return max(times, default="")


def latest_copilot_request(timeline: list[dict]) -> str:
    """Time of the latest request for a Copilot code review, or empty."""
    times = [event.get("created_at") or "" for event in timeline
             if event.get("event") == "review_requested" and _login(event.get("requested_reviewer")) in COPILOT_REVIEWERS]
    return max(times, default="")


def review_landed(timeline: list[dict], not_before: str = "") -> bool:
    """Whether Copilot submitted a review at or after its latest review request and at or after
    `not_before`: the creation time of the run that waits. GitHub creates that run within seconds of
    the request and a review takes minutes, so the review the run waits for lands after it, and an
    earlier review (one a stale timeline still shows) lands before it. No request identifier needed."""
    requested = latest_copilot_request(timeline)
    return bool(requested) and latest_copilot_review(timeline) >= max(requested, not_before)


def latest_completed_copilot_review(timeline: list[dict]) -> str:
    """Submission time of the latest Copilot review that completed: not an error, a change request or dismissed."""
    times = [event.get("submitted_at") or "" for event in timeline
             if event.get("event") == "reviewed" and _login(event.get("user")) in COPILOT_REVIEWERS
             and str(event.get("state") or "").lower() in ("commented", "approved")
             and not REVIEW_ERROR.search(event.get("body") or "")]
    return max(times, default="")


def gates_refresh_point(timeline: list[dict]) -> tuple[str, bool]:
    """When Copilot's reviews last changed what SDD gates decides (empty: never), and whether its change request is
    outstanding: only a later approval or a dismissal ends one (the rule of code_review.change_request)."""
    reviews = [event for event in timeline
               if event.get("event") == "reviewed" and _login(event.get("user")) in COPILOT_REVIEWERS]
    ids = {event["id"] for event in reviews if event.get("id")}
    decisions = [(event.get("submitted_at") or "", str(event["state"]).lower()) for event in reviews
                 if str(event.get("state") or "").lower() in ("approved", "changes_requested")]
    decided, state = max(decisions, key=lambda decision: decision[0], default=("", ""))
    outstanding = state == "changes_requested"
    undone = "approved" if outstanding else "changes_requested"
    dismissed = [event.get("created_at") or "" for event in timeline if event.get("event") == "review_dismissed"
                 and (event.get("dismissed_review") or {}).get("review_id") in ids
                 and str(event["dismissed_review"].get("state") or "").lower() == undone]
    return max([decided if outstanding else latest_completed_copilot_review(timeline), *dismissed]), outstanding


def review_pending(timeline: list[dict]) -> str:
    """The latest Copilot review request when no Copilot review followed it and nobody removed it, else empty."""
    changes = [((event.get("created_at") or "", index), event["event"]) for index, event in enumerate(timeline)
               if event.get("event") in ("review_requested", "review_request_removed")
               and _login(event.get("requested_reviewer")) in COPILOT_REVIEWERS]
    if not changes or max(changes)[1] != "review_requested":
        return ""
    requested = max(changes)[0][0]
    return requested if requested and latest_copilot_review(timeline) < requested else ""


def waiter_since(runs: list[dict], number: int, since: str) -> bool:
    """Whether a sweep run that waits for this pull request's Copilot review was created at or after `since`."""
    for run in runs:
        match = WAITER_TITLE.search(run.get("display_title") or "")
        if (match and int(match.group(1)) == number and (run.get("created_at") or "") >= since
                and match.group(2) in (None, since)):
            return True
    return False


def needs_waiter(timeline: list[dict], number: int, load_sweep_runs: Callable[[str], list[dict]],
                 now: datetime) -> str:
    """The pending Copilot review request that no waiting run covers, or empty. Requests younger than
    WAITER_GRACE get their own review_requested run, and ones older than ACTIVE_RUN_WINDOW are left to
    the scheduled sweep."""
    requested = review_pending(timeline)
    if not requested:
        return ""
    at = datetime.strptime(requested, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    if not (now - ACTIVE_RUN_WINDOW <= at <= now - WAITER_GRACE):
        return ""
    return "" if waiter_since(load_sweep_runs(requested), number, requested) else requested


def recovered_review_landed(timeline: list[dict], live: dict, requested_at: str, not_before: str) -> bool:
    """A stale timeline alone cannot prove there isn't a newer outstanding request."""
    reviewers = live.get("requested_reviewers")
    return bool(requested_at and requested_at == latest_copilot_request(timeline)
                and requested_at < latest_copilot_review(timeline) < not_before
                and live.get("state") == "open" and live.get("draft") is False
                and isinstance(reviewers, list)
                and all(isinstance(r, dict) and _login(r) and _login(r) not in COPILOT_REVIEWERS for r in reviewers))


def wait_for_review(load_timeline: Callable[[float], list[dict]], sleep: Callable[[float], None],
                    timeout: float = WAIT_SECONDS, interval: int = POLL_SECONDS, not_before: str = "", *,
                    requested_at: str = "", load_pr: Callable[[float], dict] | None = None) -> bool | None:
    """True on completion, False on timeout, None when the PR is no longer reviewable."""
    deadline = time.monotonic() + timeout
    previous = None
    while (started := time.monotonic()) < deadline:
        try:
            timeline = load_timeline(deadline - started)
            if time.monotonic() >= deadline:
                return False
            if review_landed(timeline, not_before):
                return True
            # Check eligibility on entry and when the timeline changes. Do not
            # double every poll's API traffic while a review is still pending.
            early = requested_at and requested_at < latest_copilot_review(timeline) < not_before
            if load_pr and (early or timeline != previous) and (remaining := deadline - time.monotonic()) > 0:
                try:
                    live = load_pr(remaining)
                except (subprocess.CalledProcessError, json.JSONDecodeError) as err:
                    print(f"::warning::Couldn't verify current reviewers; keeping the run creation floor: {err}")
                else:
                    previous = timeline
                    if time.monotonic() >= deadline:
                        return False
                    if live.get("state") == "closed" or live.get("draft") is True:
                        return None
                    if recovered_review_landed(timeline, live, requested_at, not_before):
                        return True
        except subprocess.TimeoutExpired:
            return False
        delay = min(started + interval, deadline) - time.monotonic()
        if delay > 0:
            sleep(delay)
    return False


def wait_until_dispatched(load_runs: Callable[[], list[dict]], number: int, since: str,
                          known_ids: set[int], sleep: Callable[[float], None], timeout: int = DISPATCH_VISIBLE_SECONDS,
                          interval: int = DISPATCH_POLL_SECONDS) -> bool:
    """Polls until a triage run for the pull request created at or after `since` with an ID not
    seen before dispatch is listed (True), or `timeout` seconds pass (False). A failed listing
    counts as not listed yet."""
    deadline = time.monotonic() + timeout
    while True:
        try:
            runs = load_runs()
        except (subprocess.CalledProcessError, json.JSONDecodeError):
            runs = []
        if any((run_id := run.get("id")) is not None and run_id not in known_ids
               and (run.get("created_at") or "") >= since for run in _runs_for(runs, number)):
            return True
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        sleep(min(interval, remaining))


def is_triage_reply(comment: dict) -> bool:
    # Only the workflows' own GITHUB_TOKEN (github-actions[bot]) posts triage
    # replies; another app could copy the footer.
    footers = GH_AW_FOOTER.findall(comment.get("body") or "")
    if not footers or not TRIAGE_FOOTER.search(footers[-1] + " "):
        return False
    author = comment.get("author") or {}
    if not author.get("__typename") or not author.get("login"):
        raise HistoryIncomplete("missing triage reply author")
    return author["__typename"] == "Bot" and author["login"] in TRIAGE_AUTHORS


def untriaged_copilot_threads(threads: list[dict]) -> int:
    """Unresolved threads that Copilot started and that have no triage reply."""
    count = 0
    for thread in threads:
        comments = thread.get("comments") or []
        if thread.get("isResolved") or not comments:
            continue
        if _login(comments[0].get("author")) not in COPILOT_REVIEWERS:
            continue
        # Only replies count: Copilot's own comment may quote the footer.
        if not any(is_triage_reply(c) for c in comments[1:]):
            count += 1
    return count


def lock_times(timeline: list[dict]) -> list[str]:
    return [event.get("created_at") or "" for event in timeline
            if event.get("event") == "labeled" and (event.get("label") or {}).get("name") == LOCK_LABEL]


def _kind(comment: dict) -> str:
    """The kind of a `triage:` reply, as the triage workflow's thread snapshot names it: apply, reject,
    explain, or instructions."""
    found = DECISION.search(comment.get("body") or "")
    word = found.group(1).lower() if found else ""
    return word if word in ("apply", "reject", "explain") else "instructions"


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


def pending_decision(threads: list[dict], timeline: list[dict], decides: Callable[[str], bool]) -> tuple[str, str]:
    """The newest person's `triage:` reply that triage still has to carry out (awaited_decision), in any
    thread: (its time, its author), or ("", "")."""
    locks = lock_times(timeline)
    found = ("", "")
    for thread in threads:
        newest = awaited_decision(thread, decides, locks)
        if newest and (newest.get("createdAt") or "") > found[0]:
            found = (newest.get("createdAt") or "", _login(newest.get("author")))
    return found


def _runs_for(runs: list[dict], number: int) -> list[dict]:
    return [run for run in runs if (m := RUN_TITLE.search(run.get("display_title") or "")) and int(m.group(1)) == number]


def round_started_since(timeline: list[dict], since: str) -> bool:
    return any(event.get("event") == "labeled" and (event.get("label") or {}).get("name") == LOCK_LABEL
               and (event.get("created_at") or "") >= since for event in timeline)


def dispatched_since(runs: list[dict], number: int, since: str, what: str = "the latest Copilot review") -> str:
    """Why triage needn't be dispatched again for the pull request; empty if it should be.

    A dispatched run that ended unsuccessfully doesn't count, so a transient
    failure is retried, up to MAX_FAILED_DISPATCHES times per review.
    """
    failed = 0
    for run in runs:
        match = RUN_TITLE.search(run.get("display_title") or "")
        if not match or int(match.group(1)) != number or (run.get("created_at") or "") < since:
            continue
        if run.get("status") == "completed" and run.get("conclusion") in FAILED_CONCLUSIONS:
            failed += 1
        else:
            return f"triage was already started after {what}"
    if failed >= MAX_FAILED_DISPATCHES:
        return f"triage failed {failed} times after {what}; check its runs, then add `sdd:re-triage`"
    return ""


def asked_since(timeline: list[dict], since: str) -> bool:
    return any(event.get("event") == "commented" and MARKER in (event.get("body") or "")
               and (event.get("created_at") or "") >= since for event in timeline)


def candidates(pr: dict, timeline: list[dict]) -> list[str]:
    """People who could start the round, most specific first."""
    requests = sorted((e for e in timeline if e.get("event") == "review_requested"),
                      key=lambda e: e.get("created_at") or "", reverse=True)
    found = [_login(e.get("actor")) for e in requests
             if _login(e.get("requested_reviewer")) in COPILOT_REVIEWERS and _is_person(e.get("actor"))]
    if _is_person(pr.get("user")):
        found.append(_login(pr.get("user")))
    found += [_login(a) for a in pr.get("assignees") or [] if _is_person(a)]
    found += [_login(e.get("requested_reviewer")) for e in requests if _is_person(e.get("requested_reviewer"))]
    return list(dict.fromkeys(found))


def plan(pr: dict, timeline: list[dict], load_threads: Callable[[], list[dict]], load_runs: Callable[[], list[dict]],
         has_write: Callable[[str], bool],
         load_recent_runs: Callable[[str], list[dict]] = lambda since: []) -> tuple[str, str, str]:
    """Decide one pull request: (`skip` | `dispatch` | `ask`, reason, actor). No I/O of its own.
    `load_recent_runs(since)` returns the triage runs of every event created around `since`."""
    reason = precheck(pr)
    if reason:
        return "skip", reason, ""
    number = int(pr["number"])
    decided_at, decider = pending_decision(load_threads(), timeline, has_write)
    held = ""
    if decided_at:
        what = "the latest `triage:` reply"
        if round_started_since(timeline, decided_at):
            held = f"a triage round already started after {what}; add `sdd:re-triage` for another"
        elif any(run.get("status") != "completed" for run in _runs_for(load_recent_runs(decided_at), number)):
            return "skip", f"a triage run for it is still going; the sweep checks {what} again when it ends", ""
        else:
            held = dispatched_since(load_runs(), number, decided_at, what)
        if not held:
            return "dispatch", f"a `triage:` reply waits for triage; started for @{decider}", decider
    action, reason, actor = copilot_plan(pr, timeline, load_threads, load_runs, has_write)
    return ("skip", held, "") if action == "skip" and held else (action, reason, actor)


def copilot_plan(pr: dict, timeline: list[dict], load_threads: Callable[[], list[dict]],
                 load_runs: Callable[[], list[dict]], has_write: Callable[[str], bool]) -> tuple[str, str, str]:
    """The Copilot code review part of `plan`, after the pre-check."""
    since = latest_copilot_review(timeline)
    if not since:
        return "skip", "no Copilot code review", ""
    pending = untriaged_copilot_threads(load_threads())
    if not pending:
        return "skip", "no Copilot thread waits for triage", ""
    if round_started_since(timeline, since):
        return "skip", "a triage round already ran after the latest Copilot review; add `sdd:re-triage` for another", ""
    reason = dispatched_since(load_runs(), int(pr["number"]), since)
    if reason:
        return "skip", reason, ""
    for login in candidates(pr, timeline):
        if has_write(login):
            return "dispatch", f"{pending} Copilot thread(s) wait for triage; started for @{login}", login
    if asked_since(timeline, since):
        return "skip", "nobody with write access to act for; already asked for `sdd:re-triage`", ""
    return "ask", f"{pending} Copilot thread(s) wait for triage; nobody with write access to act for", ""


def dispatch_command(repo: str, ref: str, number: int, head_sha: str, actor: str, decision_id: int | None = None,
                     finding_context: str = "") -> list[str]:
    # gh-aw reads item_number in aw_context as a string.
    context = {"item_type": "pull_request", "item_number": str(number), "repo": repo, "pr_head_sha": head_sha,
               "trigger_label": "sdd:re-triage", "actor": actor}
    command = ["workflow", "run", TRIAGE_WORKFLOW, "--repo", repo, "--ref", ref,
               "-f", f"item_number={number}", "-f", f"aw_context={json.dumps(context, separators=(',', ':'))}"]
    if decision_id:
        command += ["-f", f"decision_id={decision_id}"]
    if finding_context:
        command += ["-f", f"finding_context={finding_context}"]
    return command


def ask_comment(pending: int) -> str:
    return (
        f"{MARKER}\n"
        f"Copilot code review left {pending} thread(s) that review triage hasn't handled. GitHub doesn't start "
        "workflows for Copilot's reviews, so the triage sweep starts the triage on behalf of the person who "
        "requested the review, the author, or an assignee, but none of them has write access.\n\n"
        "**Maintainers:** add the `sdd:re-triage` label to start the triage."
    )


_read_deadline: float | None = None


@contextmanager
def read_deadline(seconds: float) -> Iterator[None]:
    """Bound every gh_text read in the block by one overall deadline, so optional reads can't outlast a job."""
    global _read_deadline
    previous = _read_deadline
    deadline = time.monotonic() + seconds
    _read_deadline = deadline if previous is None else min(previous, deadline)
    try:
        yield
    finally:
        _read_deadline = previous


def remaining_read_time(timeout: float | None = None) -> float | None:
    """The timeout for the next read: `timeout`, capped by any active read_deadline; expired raises."""
    if _read_deadline is None:
        return timeout
    left = _read_deadline - time.monotonic()
    if left <= 0:
        raise subprocess.TimeoutExpired("gh", 0)
    return left if timeout is None else min(timeout, left)


def gh_text(args: list[str], *, timeout: float | None = None) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True, encoding="utf-8",
                          timeout=remaining_read_time(timeout)).stdout


def gh_pages(path: str, *, timeout: float | None = None) -> list:
    return json.loads(gh_text(["api", "--paginate", "--slurp", path], timeout=timeout) or "[]")


def select_prs(repo: str, only: str, head_sha: str) -> list[dict]:
    """The pull requests to check: one by number, the open ones whose head is the commit, or all open ones."""
    if only:
        return [json.loads(gh_text(["api", f"repos/{repo}/pulls/{only}"]))]
    if head_sha:
        return [pr for page in gh_pages(f"repos/{repo}/commits/{head_sha}/pulls?per_page=100") for pr in page
                if pr.get("state") == "open" and (pr.get("head") or {}).get("sha") == head_sha]
    return [pr for page in gh_pages(f"repos/{repo}/pulls?state=open&per_page=100") for pr in page]


def resolve_numbers(repo: str, only: str, head_sha: str) -> list[int]:
    """Every trigger resolved to pull request numbers: the one named, or the open same-repository pull requests
    matching the commit, or all open ones. Reads nothing else, so it stays cheap and decides nothing."""
    if only:
        return [int(only)]
    return [int(pr["number"]) for pr in select_prs(repo, "", head_sha)
            if ((pr.get("head") or {}).get("repo") or {}).get("full_name", repo) == repo]


def publication_blocker(repo: str, pr: dict, snapshot: list[dict]) -> str:
    """The sweep lock excludes other sweeps, not pushes or event-triggered triage."""
    number = pr["number"]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if (any(run.get("status") != "completed" for run in snapshot)
            or any(run.get("status") != "completed" for run in _runs_for(fetch_recent_triage_runs(repo, now), number))):
        return "a review triage run is queued or active"
    return target_blocker(repo, pr)


def target_blocker(repo: str, pr: dict) -> str:
    number = pr["number"]
    live, = select_prs(repo, str(number), "")
    if reason := precheck(live):
        return reason
    head = live["head"]
    if (live.get("number") != number or live.get("state") != "open" or head["repo"]["full_name"] != repo
            or not head.get("ref") or not head.get("sha")
            or any(head[key] != pr["head"].get(key) for key in ("ref", "sha"))):
        return "the pull request changed while checking triage"
    return ""


class HistoryIncomplete(ValueError):
    """Only fixed categories, never API payloads, belong in the gate diagnostic."""


def group_status(stage: str, code: str, *, actor: str = "", action: str = "") -> str:
    """One grouped decision status line. Logins, comment bodies, codes and raw history never reach it."""
    if code not in GROUP_STATUS:
        raise ValueError(f"unknown grouped status: {code}")
    stages, default_actor, default_action = GROUP_STATUS[code]
    default_action = GROUP_STAGE_ACTIONS.get((code, stage), default_action)
    if (stage not in stages or (actor and actor not in GROUP_ACTORS)
            or (actor and actor != default_actor and code != "waiting") or (action and code not in GROUP_DETAIL)):
        raise ValueError(f"invalid grouped status for {code}")
    action = action or default_action
    if any(c in action for c in "\r\n@") or "triage:" in action or re.search(r"\b[0-9a-f]{12}\b", action):
        raise ValueError("a grouped status must not carry logins, comment text or codes")
    return f"Grouped decision {stage}: {code}. Next: {actor or default_actor}. {action}"


class GroupRefusal(ValueError):
    """The first failed check of a grouped decision; its text is the status line."""

    def __init__(self, stage: str, code: str, *, actor: str = "", action: str = ""):
        if code in GROUP_STATUS_ONLY:
            raise ValueError(f"{code} is a status, not a refusal")
        line = group_status(stage, code, actor=actor, action=action)
        _, default_actor, default_action = GROUP_STATUS[code]
        default_action = GROUP_STAGE_ACTIONS.get((code, stage), default_action)
        self.stage, self.code = stage, code
        self.actor, self.action = actor or default_actor, action or default_action
        super().__init__(line)


def fetch_timeline(repo: str, number: int, *, timeout: float | None = None, verify: bool = False,
                   stats: dict | None = None) -> list[dict]:
    pages = gh_pages(f"repos/{repo}/issues/{number}/timeline?per_page=100", timeout=timeout)
    if verify:
        if not isinstance(pages, list) or not pages or any(
                not isinstance(page, list) or (not page and len(pages) > 1) for page in pages):
            raise HistoryIncomplete("missing timeline page")
        seen = set()
        for page in pages:
            for event in page:
                if (not isinstance(event, dict) or not isinstance(event.get("event"), str) or not event["event"]
                        or (event.get("id") is not None and type(event["id"]) not in (int, str))):
                    raise HistoryIncomplete("invalid timeline event")
                if event["event"] == "labeled" and not event.get("id"):
                    raise HistoryIncomplete("invalid label history")
                # Timeline entries come from several ID namespaces (and some have no ID).
                if event.get("id") is not None:
                    key = (event["event"], event["id"])
                    if key in seen:
                        raise HistoryIncomplete("repeated timeline event")
                    seen.add(key)
    events = [event for page in pages for event in page]
    if stats is not None:
        stats.update(pages=len(pages), events=len(events))
    return events


# --- Escalated threads that wait on a person ---------------------------------------

# Triage's escalation reply starts with this (review-triager.agent.md, step 6).
ESCALATION = re.compile(r"\s*🙋\s*\*\*Escalated")
NEEDS_INPUT = auto_continue.NEEDS_INPUT_LABEL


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


def with_group_history(repo: str, number: int, threads: list[dict], timeline: list[dict],
                       decides: Callable[[str], bool], *, graphql: Callable[..., dict] | None = None) -> list[dict]:
    """A completed grouped decision needs both the live source and triage's own reply after the escalation."""
    url = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{repo}/pull/{number}"
    sources = {c["id"]: c for c in timeline if c.get("event") == "commented" and c.get("id")}

    @cache
    def verified(source_id: int) -> triage_decisions.Response | None:
        source = triage_decisions.parse(sources.get(source_id, {}))
        if source and decides(source.login) and original_response(timeline, source, graphql=graphql):
            return source._replace(created=_ordered_time(source.created, ""))
        return None

    checked = []
    for thread in threads:
        comments = thread["comments"]
        escalation = None
        for c in comments[1:]:
            if not is_triage_reply(c):
                continue
            body = c.get("body") or ""
            if ESCALATION.match(body):
                escalation = c
                receipt = triage_decisions.handoff(c)
                if receipt and receipt.entry == f"E{comments[0].get('databaseId')}" and "#issuecomment-" in receipt.source:
                    source = verified(int(receipt.source.rsplit("-", 1)[1]))
                    if (source and receipt.source == f"{url}#issuecomment-{source.id}" and receipt.entry in source.ids
                            and source.action in ("apply", "resolve") and source.created < c["createdAt"]
                            and triage_decisions.audit_line(url, receipt.entry, source) in body.splitlines()):
                        thread = dict(thread, grouped_handoff=c["databaseId"])
                continue
            if not escalation or c.get("lastEditedAt") or c.get("isMinimized"):
                continue
            key = f"E{comments[0].get('databaseId')}"
            found = re.search(rf"^Decision {key}: [^\n]+#issuecomment-([0-9]+)\)\)$", body, re.M)
            if not found:
                continue
            source = verified(int(found[1]))
            if (source and key in source.ids and escalation["createdAt"] < source.created < c["createdAt"]
                    and triage_decisions.audit_line(url, key, source) == found[0]
                    and triage_decisions.completed(body, source.action)):
                thread = dict(thread, grouped_completed=source.created, completed_action=source.action,
                              completed_reply=c["databaseId"])
        checked.append(thread)
    return checked


def decision_view(repo: str, pr: dict, threads: list[dict], decides: Callable[[str], bool],
                  timeline: list[dict], findings: dict | None = None) -> triage_decisions.View:
    locks = lock_times(timeline)
    entries = []
    for thread in threads:
        escalation = next((c for c in reversed(thread["comments"][1:])
                           if is_triage_reply(c) and ESCALATION.match(c.get("body") or "")), None)
        if not escalation:
            continue
        pending = awaited_decision(thread, decides, locks)
        waiting = pending_escalation(thread, decides, locks)
        receipt = blocked_fix(thread, escalation, decides)
        if waiting and receipt and not pending:
            entries.append((dict(thread, handoff=receipt), escalation, "handoff"))
        elif pending or waiting:
            entries.append((thread, escalation, _kind(pending) if pending else ""))
        elif not thread["isResolved"] and thread.get("grouped_completed", "") > escalation["createdAt"]:
            # The reply landed but its dependent resolution didn't. Never repeat the fix.
            entries.append((thread, escalation, "resolution pending"))
        elif not thread["isResolved"] and receipt:
            source = next((c for c in reversed(thread["comments"]) if (c.get("createdAt") or "") > escalation["createdAt"]
                           and DECISION.search(c.get("body") or "") and (c.get("author") or {}).get("__typename") == "User"
                           and decides(_login(c["author"]))), None)
            if source and (reply := verified_recheck(thread["comments"], source)):
                entries.append((dict(thread, completed_action="apply", completed_reply=reply["databaseId"]),
                                escalation, "resolution pending"))
    view = triage_decisions.View(repo, pr, timeline, entries, findings, threads)
    # Recovery scans every thread, not only the escalated entries, for replies citing a claim.
    view.threads = threads
    return view


def refresh_index(view: triage_decisions.View, dry_run: bool) -> None:
    body = view.render()
    if view.index:
        if view.index["body"] == body:
            return
        method, endpoint = "PATCH", f"issues/comments/{view.index['id']}"
    elif view.entries or view.findings or not view.complete:
        method, endpoint = "POST", f"issues/{view.number}/comments"
    else:
        return
    run_gh(["api", f"repos/{view.repo}/{endpoint}", "--method", method, "--silent", "-f", f"body={body}"], dry_run)


def has_response_attempt(view: triage_decisions.View, timeline: list[dict], decides: Callable[[str], bool]) -> bool:
    """A later authorized attempt matters even when an invalid command or tie leaves no winner."""
    return any(c.get("event") == "commented" and isinstance(c.get("created_at"), str) and c["created_at"] > view.issued
               and (c.get("body") or "").startswith("triage:") and _is_person(c.get("user"))
               and decides(c["user"]["login"]) for c in timeline)


def _choose_group(view: triage_decisions.View, timeline: list[dict],
                  decides: Callable[[str], bool]) -> triage_decisions.Response | None:
    # Never let an unorderable or unattributed response revive an older claim.
    candidates = []
    if view.index and view.selectable and not view.index.get("minimized"):
        for event in timeline:
            if event.get("event") != "commented" or not (event.get("body") or "").startswith("triage:"):
                continue
            user = event.get("user") or {}
            if user.get("type") == "Bot":
                continue
            try:
                created = _ordered_time(event.get("created_at"), "")
                if created != event["created_at"]:
                    raise ValueError
            except (TypeError, ValueError, OverflowError) as err:
                if _is_person(user) and not decides(user["login"]):
                    continue
                raise HistoryIncomplete("invalid grouped response time") from err
            if created > view.issued and (not user.get("type") or not _login(user)):
                raise HistoryIncomplete("missing grouped response author")
            candidates.append(event)
    return view.choose(candidates, decides)


def grouped_decision(view: triage_decisions.View, timeline: list[dict], decides: Callable[[str], bool],
                     dry_run: bool, *, load_lock_events: Callable[[], list[dict]]) -> triage_decisions.Response | None:
    """Prepare a new claim in memory; only the dispatch path may persist it. `view.status` names a stopped claim."""
    view.status = ""
    selected = None
    if not view.claim:
        # A spent claim is judged on recovery evidence alone; only a new selection reads the original (E8).
        selected = _choose_group(view, timeline, decides)
        if selected:
            try:
                verified = original_response(timeline, selected)
            except (HistoryIncomplete, subprocess.SubprocessError, OSError, ValueError, KeyError, TypeError):
                view.status = group_status("selection", "original_unverified")
                return None
            if not verified:
                # An edited or hidden original is no eligible response.
                selected, view.refusal = None, "selection_missing"
    if view.claim:
        # Never replay, retry, unlock or retire a claim, and never rewrite a claimed index (Q18, Q23).
        _, code, actor, action = claim_recovery(view, timeline, load_lock_events)
        view.status = group_status("recovery", code, actor=actor, action=action)
        return None
    if selected:
        if any(r.get("status") != "completed" for r in _runs_for(
                fetch_recent_triage_runs(view.repo, selected.created), view.number)):
            return None
        # Never claim what preparation could not prove: both lock histories must end alike, unheld.
        try:
            code = claim_lock_check("selection", timeline, load_lock_events())
        except HistoryIncomplete:
            code = "lock_incomplete"
        if code:
            view.status = group_status("selection", code)
            return None
        view.claim = selected.id
        view.response = selected
        return selected
    elif view.index:
        rejected = has_response_attempt(view, timeline, decides)
        if rejected:
            view.status = group_status("selection", view.refusal or "selection_missing")
        if rejected or view.render() != view.index["body"]:
            view.rotate(rejected)
    refresh_index(view, dry_run)
    return None


def _cites_claim(view: triage_decisions.View) -> bool:
    """A trusted triage reply anywhere that links the claimed response may be a published effect of it."""
    source = f"{view.url}#issuecomment-{view.claim}"
    citation = re.compile(re.escape(source) + r"(?![0-9])")
    return any(is_triage_reply(c) and citation.search(c.get("body") or "")
               for thread in getattr(view, "threads", None) or () for c in thread["comments"][1:])


def claim_recovery(view: triage_decisions.View, timeline: list[dict],
                   load_lock_events: Callable[[], list[dict]]) -> tuple[str, str, str, str]:
    """(outcome, code, actor, action) for a claimed index (contracts/recovery-rules.md, rows in order).
    Outcomes: blocked or waiting. None writes: a claimed index is never rewritten or retired (Q18, Q23)."""
    claimed_at = view.index["updated_at"]
    try:
        lock = claim_lock_check("recovery", timeline, load_lock_events(), claimed_at)
    except HistoryIncomplete:
        lock = "lock_incomplete"
    if lock in ("lock_incomplete", "lock_disagrees"):
        return "blocked", lock, "", ""
    if lock == "lock_held":
        return "waiting", "lock_held", "", ""
    try:
        runs = _runs_for(fetch_recent_triage_runs(view.repo, claimed_at, verify=True), view.number)
    except (subprocess.SubprocessError, OSError, ValueError, OverflowError):
        return "blocked", "run_unverifiable", "", ""
    if any(run.get("status") != "completed" for run in runs):
        return "waiting", "waiting", "", ""
    evidence = run_evidence(view.repo, view.number, claimed_at, runs)
    if any(not run["complete"] for run in evidence):
        return "blocked", "run_unverifiable", "", ""
    # A run of unknown kind whose publisher ran in any attempt, success included, may have acted on the claim (Q19).
    if any(run["grouped"] is None and run["publication"] != "none" for run in evidence):
        return "blocked", "publication_possible", "", ""
    grouped = [run for run in evidence if run["grouped"]]
    if len(grouped) == 1 and grouped[0]["publication"] == "succeeded":
        return "blocked", "rotation_unproven", "", ""
    if any(run["grouped"] and run["publication"] == "started" for run in evidence) or _cites_claim(view):
        return "blocked", "publication_possible", "", ""
    expiry = datetime.fromisoformat(claimed_at.replace("Z", "+00:00")) + ACTIVE_RUN_WINDOW
    if datetime.now(timezone.utc) < expiry:
        return "waiting", "waiting", "sweep", f"Recheck after {expiry.strftime('%Y-%m-%dT%H:%M:%SZ')}."
    if not grouped:
        return "blocked", "run_missing", "", ""
    if len(grouped) > 1:
        return "blocked", "run_ambiguous", "", ""
    if lock == "lock_missing":
        return "blocked", "lock_missing", "", ""
    if grouped[0]["conclusion"] not in FAILED_CONCLUSIONS:
        return "blocked", "run_unverifiable", "", ""
    # Neither the run's locator nor exclusive writer control can be proven here: keep the claim (Q18, #267).
    return "blocked", "reset_required", "", ""


def original_response(timeline: list[dict], selected: triage_decisions.Response, *,
                      graphql: Callable[..., dict] | None = None) -> bool:
    """REST timestamps can hide same-second edits. Confirm the original IssueComment, not a quote."""
    source = next(c for c in timeline if c.get("event") == "commented" and c.get("id") == selected.id)
    query = """query($id: ID!) { node(id: $id) { ... on IssueComment {
      databaseId: fullDatabaseId createdAt lastEditedAt isMinimized body author { __typename login } } } }"""
    if graphql is None:
        data = _review_query(query, ["-f", f"id={source['node_id']}"], None)
    else:
        data = graphql(query, id=source["node_id"])
    node = data["node"]
    return bool(node and str(node["databaseId"]) == str(selected.id) and node["body"] == source["body"]
                and node["createdAt"] == selected.created and node["lastEditedAt"] is None and node["isMinimized"] is False
                and node["author"] == {"__typename": "User", "login": selected.login})


def validate_group(view: triage_decisions.View, timeline: list[dict], decides: Callable[[str], bool],
                   locator: int, snapshot: dict | None = None, *, lock_events: list[dict] | None) -> None:
    """Recompute the claim both before the agent and before publishing. Never manufacture a human reply.
    `lock_events` is the independent lock history, or None when it could not be read."""
    stage = "publication" if snapshot is None else "preparation"
    selected = _choose_group(view, timeline, decides)
    if not selected:
        raise GroupRefusal(stage, view.refusal or "selection_missing")
    if view.claim != locator:
        raise GroupRefusal(stage, "claim_mismatch")
    if selected.id != locator:
        raise GroupRefusal(stage, "response_mismatch")
    # Exactly one acquisition since the claim, still held, in both histories (lock-sequence contract).
    if code := ("lock_incomplete" if lock_events is None
                else claim_lock_check(stage, timeline, lock_events, view.index["updated_at"])):
        raise GroupRefusal(stage, code)
    try:
        verified = original_response(timeline, selected)
    except (subprocess.SubprocessError, OSError, json.JSONDecodeError, UnicodeError, HistoryIncomplete,
            AttributeError, KeyError, TypeError, StopIteration):
        raise GroupRefusal(stage, "original_unverified") from None
    if not verified:
        raise GroupRefusal(stage, "original_unverified")
    if snapshot is None:
        return
    if snapshot["evidence"]["head"] != view.head:
        raise GroupRefusal(stage, "checkout_changed")
    def bind_thread(live, key, group):
        rows = snapshot["resolved_threads" if live["isResolved"] else "unresolved_threads"]
        row = next((t for t in rows if t["thread_id"] == live["id"]), None)
        if (not row or row["reply_to_comment_id"] != live["comments"][0]["databaseId"]
                or [c["comment_id"] for c in row["comments"]] != [c["databaseId"] for c in live["comments"]]
                or any(a["readable"] and a["body"] != b["body"] for a, b in zip(row["comments"], live["comments"]))):
            raise GroupRefusal(stage, "threads_changed")
        row.update(needs_action=True, explain_only=False, decision=selected.action, grouped=group)
        row["handoff_line"] = triage_decisions.Handoff(key, row["grouped"]["url"], view.branch, view.head).line()

    for key in selected.ids:
        group = {"entry": key, "author": selected.login, "reason": selected.reason,
                 "audit": triage_decisions.audit_line(view.url, key, selected),
                 "url": f"{view.url}#issuecomment-{selected.id}"}
        if key in view.findings:
            snapshot.setdefault("findings", {})[key] = dict(view.findings[key], grouped=group,
                                                            decision=selected.action)
            for live in view.mirrors[key]:
                bind_thread(live, key, group)
        else:
            bind_thread(view.entries[key][0], key, group)
    snapshot["resolved_threads"] = [t for t in snapshot["resolved_threads"] if t["needs_action"]]
    snapshot["explain_only"] = False


def finding_context(view: triage_decisions.View, snapshot: dict, automatic: list[str]) -> str:
    """Pass only locators and hashes from the artifact-reading sweep to the read-only agent."""
    import spec_findings as reviews

    publications = {entry["review"]["id"]: [entry["attempt"]["run_id"], entry["attempt"]["run_attempt"],
                                           entry["review"]["commit_id"], reviews.digest(entry["review"]["body"])]
                    for entry in [snapshot, *snapshot["history"]]}
    context = dict(request=snapshot["request_id"], publications=publications, digest=view.digest,
                   completions=snapshot.get("mirror_completions", []),
                   handoffs={k: row["handoff"] for k, row in view.findings.items() if "handoff" in row},
                   roots={k: row["roots"] for k, row in view.findings.items()}, automatic=automatic)
    encoded = json.dumps(context, separators=(",", ":"))
    if len(encoded) > 60000:
        raise ValueError("Review context too large; request a maintainer review.")
    return encoded


def live_findings(repo: str, pr: dict, context: dict) -> dict:
    """Neither the agent nor safe outputs can read Actions artifacts. Re-read the exact bot publications."""
    import spec_findings as reviews

    env = os.environ
    target = reviews.live_target(pr, int(env["GITHUB_REPOSITORY_ID"]))
    request = reviews.reservation(target)
    if (env["GITHUB_ACTOR"] != reviews.BOT or env["GITHUB_RUN_ATTEMPT"] != "1"
            or env["GITHUB_EVENT_NAME"] != "workflow_dispatch" or env["GITHUB_REF"] != "refs/heads/" + env["TRUSTED_BRANCH"]
            or request["request_id"] != context["request"] or request["state"] != "dispatched"):
        raise ValueError("Stale finding dispatch.")
    base = f"{env['GITHUB_SERVER_URL']}/{repo}"
    rows = {}
    published = {r["id"]: r for r in reviews.entries(f"pulls/{pr['number']}/reviews")}
    # Read retained records in the same order as reviews.reconcile() so carried sources match.
    for retained in (request.get("link_record"), request.get("outstanding_record")):
        if retained is None:
            continue
        reviews.validate_outstanding_record(retained, target, request["request_id"])
        for saved in retained["findings"]:
            key, rid = saved["id"], saved["source_review_id"]
            if key not in context["roots"] or str(rid) in context["publications"]:
                continue
            sources = [entry for entry in retained.get("coverage", [])
                       if entry["review"] == rid and entry["sha256"] == saved["receipt"]["sha256"]]
            review = published.get(rid)
            if len(sources) != 1 or not review:
                raise ValueError("Retained finding source is unavailable.")
            source = sources[0]
            body = reviews.published_body(review, f"{base}/actions/runs/{source['run']}", source["attempt"])
            record = reviews.parse_record(body) if body else {}
            if (not body or review.get("commit_id") != saved["source_target"]["head"]
                    or review.get("html_url") != saved["source_url"]
                    or reviews.digest(record) != source["sha256"] or saved["item"] not in record["findings"]
                    or key != saved["item"].get("prior_id", f"R{rid}{saved['item']['id']}")):
                raise ValueError("Retained finding source changed since dispatch.")
            row = rows.setdefault(key, dict(sources=[], roots=context["roots"][key]))
            if saved["source_url"] not in row["sources"]:
                row["sources"].append(saved["source_url"])
            row.update(item=saved["item"], review_id=rid)
            if key in context["handoffs"]:
                rows[key]["handoff"] = context["handoffs"][key]
    for rid in sorted(context["publications"], key=int):
        run, attempt, head, expected = context["publications"][rid]
        review = published[int(rid)]
        body = reviews.published_body(review, f"{base}/actions/runs/{run}", attempt)
        if (not body or reviews.digest(body) != expected or review["commit_id"] != head
                or review["html_url"] != f"{base}/pull/{pr['number']}#pullrequestreview-{rid}"):
            raise ValueError("Review changed since dispatch.")
        for item in reviews.parse_record(body)["findings"]:
            key = item.get("prior_id", f"R{rid}{item['id']}")
            if key in context["roots"] and item["intent"] == "change":
                row = rows.setdefault(key, dict(sources=[], roots=context["roots"][key]))
                row.update(item=item, review_id=int(rid))
                if review["html_url"] not in row["sources"]:
                    row["sources"].append(review["html_url"])
                if key in context["handoffs"]:
                    row["handoff"] = context["handoffs"][key]
    return rows


def mirror_completion(thread: dict, reply: dict, summary: dict, selected: triage_decisions.Response) -> dict:
    import spec_findings as reviews

    root = thread["comments"][0]
    return dict(root=root["databaseId"], reply=reply["databaseId"], summary=summary["id"], source=selected.id,
                digest=reviews.digest([selected, root.get("body"), reply["body"], summary["body"]]))


def restore_mirror_completions(context: dict, threads: list, timeline: list, decides: Callable) -> None:
    """Recheck the artifact-reading sweep's commitments before rebuilding the mixed selection."""
    import spec_findings as reviews

    comments = {c["id"]: c for c in timeline if c.get("event") == "commented" and c.get("id")}
    by_root = {t["comments"][0]["databaseId"]: t for t in threads}
    for proof in context.get("completions", []):
        thread = by_root.get(proof["root"])
        selected = triage_decisions.parse(comments.get(proof["source"], {}))
        summary = comments.get(proof["summary"])
        replies = [c for c in thread["comments"][1:] if c["databaseId"] == proof["reply"]] if thread else []
        if (not selected or not decides(selected.login) or not original_response(timeline, selected)
                or not summary or summary.get("minimized") or summary["user"]["login"] != reviews.BOT
                or len(replies) != 1 or not is_triage_reply(replies[0])
                or replies[0].get("lastEditedAt") or replies[0].get("isMinimized")
                or mirror_completion(thread, replies[0], summary, selected) != proof):
            raise ValueError("Mirror disposition changed after dispatch.")
        thread.update(grouped_completed=selected.created, completed_action=selected.action,
                      completed_reply=proof["reply"])


def prepare_findings(view: triage_decisions.View, keys: list[str], snapshot: dict) -> None:
    if snapshot["evidence"]["head"] != view.head:
        raise ValueError("The finding checkout changed.")
    selected = set()
    for key in keys:
        row = snapshot.setdefault("findings", {}).setdefault(key, dict(view.findings[key], decision="review"))
        row["audit_prefix"] = triage_decisions.finding_prefix(view, key)
        row["original_branch"] = view.branch
        selected.update(row["roots"])
    for thread in snapshot["unresolved_threads"] + snapshot["resolved_threads"]:
        if "grouped" not in thread:
            thread["needs_action"] = thread["reply_to_comment_id"] in selected
    snapshot["explain_only"] = False


def findings_enabled() -> bool:
    return os.environ.get("AGENTIC_WORKFLOWS") == "on" and os.environ.get("SDD_SPEC_FINDINGS") == "on"


def validate_live_decisions(repo: str, number: int, decides: Callable[[str], bool]) -> None:
    locator = os.environ.get("DECISION_ID")
    if os.environ.get("FINDING_CONTEXT") and not findings_enabled():
        raise ValueError("Structured finding triage is inactive; request a fresh round after activation.")
    context = json.loads(os.environ.get("FINDING_CONTEXT") or "null")
    guards = json.loads(os.environ.get("INLINE_GUARDS") or "[]")
    pr = select_prs(repo, str(number), "")[0]
    if (pr["state"] != "open" or pr["draft"] or pr["head"]["repo"]["full_name"] != repo
            or LOCK_LABEL not in {label["name"] for label in pr["labels"]} or not (locator or guards or context)
            or (locator and os.environ["GITHUB_RUN_ATTEMPT"] != "1")):
        raise ValueError("Decisions require the original locked round on an open same-repository PR.")
    timeline, threads = verified_review_history(repo, number, decides, head=pr["head"].get("sha") or "")
    path = Path(os.environ["THREADS_JSON"]) if "--prepare-group" in sys.argv else None
    snapshot = json.loads(path.read_text(encoding="utf-8")) if path else None
    if locator or context:
        findings = live_findings(repo, pr, context) if context else None
        if context:
            restore_mirror_completions(context, threads, timeline, decides)
        view = decision_view(repo, pr, threads, decides, timeline, findings)
    if locator:
        try:
            lock_events = fetch_lock_events(repo, number, pr["head"].get("sha") or "")
        except HistoryIncomplete:
            # Reported as lock_incomplete after the selection checks, in evaluation order.
            lock_events = None
        validate_group(view, timeline, decides, int(locator), snapshot, lock_events=lock_events)
    if context:
        keys = [k for k in view.response.ids if k in findings] if locator else context["automatic"]
        if (not view.complete or context["digest"] != view.digest or (not locator and
                (not keys or view.claim or view.choose(timeline, decides) or not view.selectable.issuperset(keys)))):
            raise ValueError("The finding selection changed after dispatch.")
        if path:
            prepare_findings(view, keys, snapshot)
    if path:
        path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
        return

    items = json.loads(Path(os.environ["GH_AW_AGENT_OUTPUT"]).read_text(encoding="utf-8"))["items"]
    by_id = {t["id"]: t for t in threads}
    locks = lock_times(timeline)
    for guard in guards:
        thread = by_id.get(guard["thread"])
        current = awaited_decision(thread, decides, locks) if thread else None
        # An edit after this round's lock may postdate the snapshot: the latest wording must govern.
        edited = (current or {}).get("lastEditedAt") or ""
        if (not thread or thread["comments"][0]["databaseId"] != guard["root"] or thread["isResolved"] != guard["resolved"]
                or (pr["head"]["sha"], quote(pr["head"]["ref"])) != (guard["head"], guard["branch"])):
            raise ValueError("The original branch or review thread changed before publication.")
        if guard.get("action") == "review":
            if current or any(is_triage_reply(c) for c in thread["comments"][1:]):
                raise ValueError("A new decision or triage reply superseded this review.")
        elif (not current or current["url"] != guard["source"] or _kind(current) != guard.get("action", "apply")
              or (edited and edited >= max(locks, default=""))):
            raise ValueError("The inline decision changed before publication.")
    if locator:
        try:
            triage_decisions.check_outputs(view, view.response, items, guards)
        except (HistoryIncomplete, GroupRefusal):
            raise
        except ValueError as err:
            raise GroupRefusal("publication", "outputs_invalid") from err
    elif not context:
        triage_decisions.check_inline_outputs(guards, items)
    if context:
        import spec_findings as reviews

        results = triage_decisions.check_findings(view, keys, items, os.environ["ROUND_LIMIT"] != "false") if keys else {}
        manifest = dict(target=reviews.live_target(pr, int(os.environ["GITHUB_REPOSITORY_ID"])),
                        request=context["request"], snapshot=view.digest, code=view.code, nonce=view.nonce,
                        source=int(locator) if locator else None, response=reviews.digest(view.response), results=results)
        (Path(os.environ["RUNNER_TEMP"]) / "disposition.json").write_text(json.dumps(manifest), encoding="utf-8")


def undecided_resolutions(threads: list[dict], decides: Callable[[str], bool],
                          locks: list[str] = ()) -> list[dict]:
    """Resolved threads that still wait on a person (pending_escalation): Copilot code review resolves its
    own threads when a re-review finds them addressed, outdated or not, and a person can select Resolve;
    neither decides.
    (The workflows' GITHUB_TOKEN can't unresolve a thread someone else resolved, so they're flagged
    instead: SDD gates keeps counting them.)"""
    return [t for t in threads if t.get("isResolved") and pending_escalation(t, decides, list(locks))]


def blocking_threads(threads: list[dict], decides: Callable[[str], bool],
                     locks: list[str] = ()) -> tuple[list[dict], list[str]]:
    """SDD gates' blocking threads and IDs of the escalated ones, which wait on a person.
    An escalation resolved without a decision still counts as both: unresolved and escalated. A resolved
    thread with a decision that triage still has to carry out (awaited_decision) blocks too (#109)."""
    locks = list(locks)
    open_threads = [t for t in threads if not t.get("isResolved")]
    undecided = undecided_resolutions(threads, decides, locks)
    awaiting = [t for t in threads if t.get("isResolved") and t not in undecided
                and awaited_decision(t, decides, locks)]
    escalated = [t["id"] for t in open_threads if pending_escalation(t, decides, locks)] + [t["id"] for t in undecided]
    return open_threads + undecided + awaiting, sorted(escalated)


def review_thread_counts(threads: list[dict], decides: Callable[[str], bool],
                         locks: list[str] = ()) -> tuple[int, list[str]]:
    blocking, escalated = blocking_threads(threads, decides, locks)
    return len(blocking), escalated


def audit_run(body: str, base: str) -> int | None:
    """Only a final workflow footer with first-attempt execution metadata identifies a summary."""
    return _audit_run(body, base, allow_missing_execution=False)


def _audit_run(body: str, base: str, *, allow_missing_execution: bool) -> int | None:
    footer = body.rpartition("<!-- gh-aw-agentic-workflow:")[2]
    marker, separator, suffix = footer.partition("-->")
    run = re.search(r",\s*run:\s*" + re.escape(base) + r"/actions/runs/([1-9][0-9]*)\s*(?:,|$)", marker)
    execution = re.fullmatch(r"\s*<!-- gh-aw-execution:\s*(\{.*\})\s*-->\s*", suffix)
    if not separator or not run or not TRIAGE_FOOTER.search(marker):
        return None
    if not execution:
        return int(run[1]) if allow_missing_execution and not suffix.strip() else None
    try:
        metadata = json.loads(execution[1])
    except (ValueError, TypeError):
        return None
    if (str(metadata.get("run_attempt")) == "1" and str(metadata.get("run_id", run[1])) == run[1]
            and metadata.get("publishing_job", {}).get("key", "safe_outputs") == "safe_outputs"):
        return int(run[1])
    return None


def inline_audit_run(comment: dict, base: str) -> int | None:
    """Allow footer-only inline mirrors only when the workflow-bot reply is original."""
    if (comment.get("lastEditedAt") or comment.get("isMinimized")
            or not is_triage_reply(comment)):
        return None
    return _audit_run(comment.get("body") or "", base, allow_missing_execution=True)


def verified_fix(result: dict, landing: dict, head: str, detail: str) -> bool:
    """Never inherit a check from the pre-push head or from a synthetic merge checkout."""
    import spec_findings as reviews

    if result["commit"] != head or landing["pushed"] != (head if result["pushed"] else ""):
        return False
    start = landing["start"]
    if result["pushed"] != (head != start["head"]):
        return False
    tested = "on matching patch" if result["pushed"] else f"at `{head[:12]}`"
    prefix = f"Applied in `{head}`. Evidence: passed {tested}: "
    if not detail.startswith(prefix):
        return False
    proof = detail[len(prefix):]
    if re.fullmatch(r"\S.+; unaffected by restored files: \S.+", proof):
        return True
    url, _, reason = proof.partition("; verifies: ")
    base = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}"
    match = re.fullmatch(re.escape(base) + r"/actions/runs/(\d+)/job/(\d+)", url)
    if not match or not reason.strip() or result["pushed"]:
        return False
    for check in start["checks"]:
        if (check["url"] == url and check["result"] == "success" and check["checkout"] == "head"
                and check["tested"] == head and check["name"] != "SDD gates"):
            run = reviews.api(f"actions/runs/{match[1]}")
            job = reviews.api(f"actions/jobs/{match[2]}")
            return (run["run_attempt"] == job["run_attempt"] == check["attempt"]
                    and job["run_id"] == run["id"] == int(match[1]) and job["id"] == int(match[2])
                    and job["head_sha"] == run["head_sha"] == head and job["conclusion"] == "success")
    return False


def read_dispositions(snapshot: dict, timeline: list[dict], threads: list[dict], decides: Callable) -> None:
    """Derive credit per published ID, never from the mutable index or a thread's resolution."""
    import spec_findings as reviews
    import zipfile

    target = snapshot["target"]
    base = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}"
    url = f"{base}/pull/{target['pr']}"
    snapshot["dispositions"] = []
    snapshot["verified_closures"] = []
    snapshot["mirror_completions"] = []
    prior_versions = {}
    findings, _ = reviews.reconcile(snapshot, url, prior_versions=prior_versions)
    sources = {entry["attempt"]["request_id"]: entry for entry in [snapshot, *snapshot["history"]]}
    by_root = {t["comments"][0]["databaseId"]: t for t in threads}
    comments = {c["id"]: c for c in timeline if c.get("event") == "commented" and c.get("id")}
    summaries = {}
    for c in comments.values():
        body = c.get("body") or ""
        if ((c.get("user") or {}).get("login") == reviews.BOT and "### Review triage: round" in body
                and "\nFinding R" in body and (run := audit_run(body, base))):
            summaries.setdefault(run, []).append(c)

    outcomes = {}
    for run, copies in sorted(summaries.items()):
        if len(copies) != 1:
            continue
        summary = copies[0]
        try:
            audit, landing = reviews.audit_artifacts(run, target)
            entry = sources[audit["request"]]
            start = landing["start"]
            code = hashlib.sha256((audit["nonce"] + audit["snapshot"]).encode()).hexdigest()[:12]
            if (entry["target"] != audit["target"] or entry["target"]["branch"] != start["branch"]
                    or start["branch"] != target["branch"] or start["head"] != entry["target"]["head"]
                    or code != audit["code"] or summary.get("minimized")):
                continue
            selected = None
            if audit["source"] is not None:
                selected = triage_decisions.parse(comments[audit["source"]])
                if (not selected or selected.code != code or selected.created >= summary["created_at"]
                        or not decides(selected.login) or not original_response(timeline, selected)):
                    continue
            if reviews.digest(selected) != audit["response"]:
                continue
            for key, result in audit["results"].items():
                row = findings.get(key)
                if (not row or row["item"]["intent"] != "change" or (selected and key not in selected.ids)
                        or result["review_id"] > entry["review"]["id"]):
                    continue
                historical = result["review_id"] != row["review_id"]
                if historical:
                    version = prior_versions.get((key, result["review_id"]))
                    if not version or result["action"] != "fixed":
                        continue
                    next_review, expected, roots = version
                    if entry["review"]["id"] >= next_review:
                        continue
                else:
                    expected, roots = reviews.finding_digest(row), row["roots"]
                if result["finding"] != expected:
                    continue
                lines = [s for s in summary["body"].splitlines() if s.startswith(f"Finding {key}: ")]
                if len(lines) != 1 or hashlib.sha256(lines[0].encode()).hexdigest() != result["digest"]:
                    continue
                line = lines[0]
                action = result["action"]
                detail = line.split(" · ", 3)[-1]
                outcome = dict(id=key, finding=result["finding"], run=run, summary=summary["id"],
                               time=summary["created_at"], action=action, detail=detail)
                if action == "dismissed":
                    reason_digest = hashlib.sha256(selected.reason.encode()).hexdigest() if selected else ""
                    if (not selected or selected.action != "reject" or landing["pushed"]
                            or result.get("reason_digest") != reason_digest
                            or detail != "Not applied: " + triage_decisions.publication_safe_reason(selected.reason)):
                        continue
                    outcome.update(source=selected.id, actor=selected.login, reason_digest=reason_digest)
                elif action == "fixed":
                    if not verified_fix(result, landing, result["commit"], detail):
                        outcome["action"] = "escalated"
                    else:
                        outcome["commit"] = result["commit"]
                elif action != "escalated":
                    continue
                mirrors = []
                for root in roots:
                    replies = [c for c in by_root.get(root, {}).get("comments", [])[1:]
                               if is_triage_reply(c) and not c.get("lastEditedAt") and not c.get("isMinimized")
                               and inline_audit_run(c, base) == run
                               and c["body"].splitlines().count(line) == 1
                               and len([entry for entry in c["body"].splitlines()
                                        if entry.startswith("Finding R")]) == 1]
                    if len(replies) != 1:
                        outcome["action"] = "escalated"
                        break
                    mirrors.append((by_root[root], replies[0]))
                if outcome["action"] != "escalated":
                    snapshot["verified_closures"].append(outcome)
                if historical:
                    continue
                if outcome["action"] == "fixed" and outcome["commit"] != target["head"]:
                    outcome = dict(outcome, action="escalated")
                    del outcome["commit"]
                if selected and outcome["action"] != "escalated":
                    for thread, reply in mirrors:
                        snapshot["mirror_completions"].append(mirror_completion(thread, reply, summary, selected))
                        thread.update(grouped_completed=selected.created, completed_action=selected.action,
                                      completed_reply=reply["databaseId"])
                outcomes[key] = outcome
        except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError, zipfile.BadZipFile):
            # Missing or expired evidence reopens the item. Never treat a
            # failed read as successful publication or repeat a branch push.
            continue
    snapshot["dispositions"] = [outcomes[k] for k in sorted(outcomes)]


def review_snapshot(pr: dict, threads: list[dict], timeline: list[dict], decides: Callable,
                    recovery_request: dict | None = None, *, for_replacement: bool = False) -> dict:
    # Only the trusted gate harness includes this module, not the isolated triage bundles.
    import spec_findings
    import zipfile

    try:
        if for_replacement:
            snapshot = spec_findings.collect(pr, for_replacement=True, timeline=timeline)
        elif recovery_request is not None:
            snapshot = spec_findings.collect(pr, recovery_request=recovery_request, timeline=timeline)
        else:
            def read_prior_dispositions(prior):
                # Historical mirror completions must not update current threads.
                read_dispositions(prior, timeline, [dict(t) for t in threads], decides)

            snapshot = spec_findings.collect(pr, timeline=timeline, read_prior_dispositions=read_prior_dispositions)
        if snapshot.get("complete"):
            read_dispositions(snapshot, timeline, threads, decides)
            spec_findings.validate_outstanding_closures(snapshot)
        blocking, escalated = blocking_threads(threads, decides, lock_times(timeline))
        snapshot["blocking_roots"] = [t["comments"][0]["databaseId"] for t in blocking]
        waiting = set(escalated)
        snapshot["escalated_roots"] = [t["comments"][0]["databaseId"] for t in blocking if t["id"] in waiting]
        indexes = triage_decisions.index_comments(timeline)
        if len(indexes) == 1:
            snapshot["index_url"] = indexes[0].get("html_url")
    except spec_findings.IncompleteHistory as exc:
        snapshot = {"same_repo": True, "complete": False, "history_incomplete": True}
        if exc.missing:
            snapshot["missing_evidence"] = exc.missing
    except (ValueError, KeyError, IndexError, AttributeError, TypeError, OSError, RecursionError,
            subprocess.SubprocessError, zipfile.BadZipFile):
        # Still run the ledger and render the gate's recovery instructions.
        snapshot = {"same_repo": True, "complete": False}
    snapshot["triage_running"] = any(label["name"] == "sdd:review-triage" for label in pr["labels"])
    return snapshot


def live_review_snapshot(repo: str, pr: dict, timeline: list[dict], decides: Callable,
                         recovery_request: dict | None = None, *, for_replacement: bool = False) -> dict:
    number = pr["number"]
    threads = with_group_history(repo, number, fetch_threads(repo, number), timeline, decides)
    return review_snapshot(pr, threads, timeline, decides, recovery_request, for_replacement=for_replacement)


def finding_batch(repo: str, pr: dict, timeline: list[dict], threads: list[dict], decides: Callable):
    import spec_findings as reviews

    if not any(c.get("event") == "commented" and (c.get("body") or "").startswith(reviews.REQUEST_MARKER)
               and (c.get("user") or {}).get("login") == reviews.BOT for c in timeline):
        return {}, {}
    snapshot = review_snapshot(pr, threads, timeline, decides)
    if not snapshot.get("complete"):
        return {}, {}
    url = f"{os.environ['GITHUB_SERVER_URL']}/{repo}/pull/{pr['number']}"
    findings, _ = reviews.reconcile(snapshot, url)
    return snapshot, {k: row for k, row in findings.items() if row["item"]["intent"] == "change"}


def gates_stale_since(pr: dict, threads: list[dict], decides: Callable[[str], bool], locks: list[str]) -> str:
    """The latest escalation still waiting on a person without `sdd:needs-input`, or empty."""
    labels = {label.get("name") for label in pr.get("labels") or []}
    if NEEDS_INPUT in labels:
        return ""
    return max((reply["createdAt"] for thread in threads if (reply := pending_escalation(thread, decides, locks))),
               default="")


def refresh_review_gate(repo: str, request: dict, run: dict, expected: str, save: Callable) -> None:
    """Persist before POST. A lost response must not cause an endless rerun loop."""
    key = str(run["id"])
    prior = request["refresh"].get(key, {})
    if prior.get("digest") == expected and (
            run["conclusion"] != "success" or run["run_attempt"] <= prior["attempt"]):
        return
    refresh = {**request["refresh"], key: {"digest": expected, "attempt": run["run_attempt"]}}
    save(dict(request, refresh=refresh))
    request["refresh"] = refresh
    run_gh(["run", "rerun", key, "--repo", repo], False)


def dispatch_reserved(repo: str, ref: str, request: dict, save: Callable, send: Callable) -> None:
    if request["state"] != "pending":
        return
    target = request["target"]
    context = dict(item_type="pull_request", item_number=str(target["pr"]), repo=repo, pr_head_sha=target["head"],
                   trigger_label="sdd:re-review", actor=request["actor"])
    request["state"] = "sending"
    save(request)
    response = send(["api", f"repos/{repo}/actions/workflows/sdd-spec-review.lock.yml/dispatches",
                     "-H", "X-GitHub-Api-Version: 2026-03-10", "-f", f"ref={ref}",
                     "-f", f"inputs[item_number]={target['pr']}", "-f", f"inputs[review_head]={target['head']}",
                     "-f", f"inputs[request_id]={request['request_id']}",
                     "-f", f"inputs[aw_context]={json.dumps(context, separators=(',', ':'))}"])
    run_id = json.loads(response)["workflow_run_id"]
    if type(run_id) is not int or run_id <= 0:
        raise ValueError("Missing dispatch identity")
    request.update(state="dispatched", run_id=run_id, run_attempt=1)
    save(request)


def save_reservation(number: int, comment: int | None, request: dict) -> int:
    import spec_findings as reviews

    path = f"comments/{comment}" if comment else f"{number}/comments"
    body = reviews.REQUEST_MARKER + json.dumps(request, sort_keys=True, separators=(",", ":"))
    if len(body) > 65000:
        raise reviews.InvalidReview("Review reservation too large")
    result = gh_text(["api", "--method", "PATCH" if comment else "POST",
                      f"repos/{os.environ['GITHUB_REPOSITORY']}/issues/{path}", "-f", "body=" + body], timeout=30)
    return json.loads(result)["id"]


def review_checks(pr: dict, request: dict) -> list:
    import spec_findings as reviews
    import zipfile

    targets = reviews.check_targets(pr, request["target"])
    if request["state"] == "pending" and request.get("check_targets") != targets:
        raise reviews.InvalidReview("Reserved SDD gates targets missing or changed")
    workflow = reviews.api("actions/workflows/sdd-gates.yml")["id"]
    checks = []
    for checked in targets:
        run = None
        try:
            run = reviews.current_gate(checked, workflow)
            stamp = reviews.check_evaluation(run) if run else None
        except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.SubprocessError, zipfile.BadZipFile):
            # A selected success can still be invalidated without its evaluation.
            stamp = None
        checks.append((checked, run, stamp))
    return checks


def refresh_blocked_successes(repo: str, pr: dict, target: dict, revision: str, comments: list[dict]) -> None:
    """An absent or unusable reservation cannot support a green gate."""
    import spec_findings as reviews

    workflow = reviews.api("actions/workflows/sdd-gates.yml")["id"]
    targets = reviews.check_targets(pr, target)
    incomplete = False
    for checked in targets:
        try:
            run = reviews.current_gate(checked, workflow)
            if not run or run["conclusion"] != "success":
                continue
            live = reviews.api(f"pulls/{target['pr']}")
            if (reviews.check_targets(live, target) != targets
                    or reviews.reservation_comments(target["pr"]) != comments):
                raise reviews.InvalidReview("Review targets or reservation changed")
            reviews.require_current(revision)
            if reviews.current_gate(checked, workflow) != run:
                raise reviews.InvalidReview("Required attempt changed")
            run_gh(["run", "rerun", str(run["id"]), "--repo", repo], False)
        except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
            incomplete = True  # A missing PR run must not leave a known queue success untouched.
    if incomplete:
        raise reviews.InvalidReview("Cannot refresh all required checks")


def trusted_gate_definitions(checks: list, revision: str) -> bool:
    """A PR-supplied workflow must not manufacture admission evidence."""
    import spec_findings as reviews

    blobs = set()
    for sha in [revision, *(run["head_sha"] for _, run, _ in checks)]:
        blob = reviews.api(f"contents/.github/workflows/sdd-gates.yml?ref={sha}")
        if blob["type"] != "file" or not re.fullmatch("[0-9a-f]{40}", blob["sha"]):
            return False
        blobs.add(blob["sha"])
    return len(blobs) == 1


def trusted_checkout() -> str:
    import spec_findings as reviews

    root = Path(__file__).resolve().parents[2]
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    reviews.require_installation(root)
    reviews.require_current(revision)
    return revision


def review_authority(pr: dict, timeline: list[dict], decides: Callable) -> tuple[str, int]:
    retry = 0
    people = []
    if any(label["name"] == "sdd:re-review" for label in pr["labels"]):
        events = [e for e in timeline if e.get("event") == "labeled" and e["label"]["name"] == "sdd:re-review"]
        if events and _is_person(events[-1]["actor"]) and decides(events[-1]["actor"]["login"]):
            people.append(events[-1]["actor"]["login"])
            retry = int(events[-1]["id"])
    people.extend(e["actor"]["login"] for e in reversed(timeline)
                  if e.get("event") == "ready_for_review" and _is_person(e.get("actor")))
    people.extend(candidates(pr, timeline))
    return next((login for login in dict.fromkeys(people) if decides(login)), ""), retry


def outstanding_record_from_snapshot(reviews, snapshot: dict, target: dict, request_id: str,
                                     previous: dict | None, known_open: dict, pr_url: str,
                                     source_target: dict | None = None) -> dict:
    expected_source = source_target or (previous["target"] if previous else target)
    if (snapshot.get("complete") is not True or snapshot.get("target") != expected_source
            or snapshot.get("request_id") != snapshot.get("attempt", {}).get("request_id")):
        raise reviews.InvalidReview("Cannot confirm complete review history")
    findings, partial = reviews.reconcile(snapshot, pr_url)
    if partial:
        raise reviews.InvalidReview("Cannot reconcile a partial publication")
    if previous:
        reviews.validate_outstanding_record(previous, previous["target"], previous["request_id"])
    validation_snapshot = dict(snapshot)
    if previous and "outstanding_record" not in validation_snapshot:
        validation_snapshot["outstanding_record"] = previous
    reviews.validate_outstanding_closures(validation_snapshot)
    closures = {reviews.digest(row): row for row in reviews.verified_closures(snapshot)}
    record = reviews.make_outstanding_record(
        target, request_id, previous.get("sha256") if previous else None, findings,
        reviews.publication_coverage(snapshot, previous), [closures[key] for key in sorted(closures)])
    current_open = reviews.outstanding_open(record)
    dispositions = {item["id"] for item in snapshot.get("dispositions", [])
                    if isinstance(item, dict) and item.get("action") in ("fixed", "dismissed")}
    for key, expected in known_open.items():
        if current_open.get(key) != expected and key not in dispositions:
            raise reviews.InvalidReview("Verified history does not cover every previously open finding")
    if previous and previous.get("target") == target and previous.get("request_id") == request_id:
        reviews.validate_outstanding_record(previous, target, request_id)
        if all(previous[field] == record[field] for field in ("findings", "coverage", "closures")):
            return previous
    return record


def retry_after_lost_request(targets: list[dict], timeline: list[dict], retry: int, published: set[str]) -> bool:
    """An unpublished request may still be running, even if its reservation disappeared."""
    import spec_findings as reviews

    evidence = [reviews.prior_gate_evidence(target, published) for target in targets]
    pending = [_ordered_time(created, "") for _, requests in evidence for created in requests]
    if pending and not retry:
        return False
    # A dispatch needs a PR gate first. If all stamps disappeared, search
    # from the earliest matching PR run, not its most recent rerun.
    pr_starts, _ = evidence[0]
    starts = pending or [_ordered_time(created, "") for created in pr_starts]
    # Dispatch runs use the default branch, not the PR head. Do not guess the
    # owner of an overlapping bot run when the reservation-to-run link is lost.
    path = "actions/workflows/sdd-spec-review.lock.yml/runs?event=workflow_dispatch"
    if starts:
        path += f"&created={quote('>=' + min(starts))}"
    runs = reviews.entries(path, "workflow_runs")
    bots = [run for run in runs if run["actor"]["login"] == reviews.BOT]
    if any(run["status"] != "completed" for run in bots):
        return False
    if not pending and not bots:
        return True
    if not retry:
        return all(reviews.reviewed_other_target(run, targets[0]) for run in bots)
    event, = (e for e in timeline if e.get("event") == "labeled" and e.get("id") == retry)
    requested = _ordered_time(event["created_at"], "")
    return (all(created < requested for created in pending)
            and all(_ordered_time(run["updated_at"], "") < requested for run in bots))


def coordinate_review(repo: str, number: int, decides: Callable) -> str:
    """Run only under the default-branch sweep's per-PR writer lock."""
    if not findings_enabled():
        return "Structured spec review off."
    import spec_findings as reviews
    import zipfile

    recovery = ("Cannot confirm required checks. Request a fresh PR event or a maintainer queue rebuild; "
                "remove and reapply sdd:re-review for deliberate recovery.")
    try:
        pr = reviews.api(f"pulls/{number}")
        repo_id = int(os.environ["GITHUB_REPOSITORY_ID"])
        try:
            target = reviews.live_target(pr, repo_id)
        except reviews.InvalidReview:
            return "Outside automated review scope."
        history_recovery = f"Review history recovery at {target['head']}: {reviews.HISTORY_RECOVERY}"
        files = reviews.entries(f"pulls/{number}/files")
        if len(files) != pr["changed_files"] or target["pr"] != number:
            return recovery
        if not any(re.match(r"^(specs|\.specify/assessments)/[^/]+/", f.get(k, ""))
                   for f in files for k in ("filename", "previous_filename")):
            return "No owned review paths."
        timeline = fetch_timeline(repo, number)
        actor, retry = review_authority(pr, timeline, decides)
        ref = os.environ["DEFAULT_BRANCH"]
        try:
            revision, incompatible = trusted_checkout(), ""
        except reviews.InvalidReview as exc:
            # Dispatch stays blocked, but old PR and queue successes must not outlive incompatible prerequisites.
            revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parents[2],
                                               text=True).strip()
            incompatible = f"{exc}."
        comments = reviews.reservation_comments(number)

        def blocked(reason):
            try:
                refresh_blocked_successes(repo, pr, target, revision, comments)
            except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
                return f"{reason} Request a fresh PR event or a maintainer queue rebuild."
            return reason

        if incompatible:
            return blocked(incompatible)
        try:
            comment, previous = reviews.parse_reservation(comments, validate_history=False)
            if previous and any(previous["target"][key] != target[key] for key in ("repository_id", "pr")):
                raise reviews.InvalidReview("Foreign reservation")
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
            return blocked(history_recovery)

        if not actor and (not previous or previous["target"] != target):
            return blocked("No unblocked writer. A maintainer with write access must add sdd:re-review.")

        def save(record):
            nonlocal comment
            live = reviews.api(f"pulls/{number}")
            if reviews.live_target(live, repo_id) != target:
                raise reviews.InvalidReview("Review target changed")
            comment = save_reservation(number, comment, record)
            if reviews.scheduling_record(number) != (comment, record):
                raise reviews.InvalidReview("Unconfirmed reservation")

        def replay(history, events, record=None):
            threads = with_group_history(repo, number, fetch_threads(repo, number), events, decides)
            read_dispositions(history, events, threads, decides)
            url = f"{os.environ['GITHUB_SERVER_URL']}/{repo}/pull/{number}"
            binding = record or history
            return outstanding_record_from_snapshot(
                reviews, history, binding["target"], binding["request_id"], record,
                reviews.outstanding_open(record) if record else {}, url, history["target"])

        if previous:
            try:
                reviews.validate_reservation_history(previous)
            except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
                original = previous
                previous = {key: value for key, value in previous.items()
                            if key not in ("outstanding_record", "link_record")}
                prior = previous["target"]
                old_pr = dict(pr, head=dict(pr["head"], ref=prior["branch"], sha=prior["head"]))
                url = f"{os.environ['GITHUB_SERVER_URL']}/{repo}/pull/{number}"
                try:
                    snapshot = live_review_snapshot(repo, old_pr, timeline, decides, recovery_request=previous)
                    restored = outstanding_record_from_snapshot(
                        reviews, snapshot, prior, previous["request_id"], None, previous["open"], url, prior)
                    if reviews.scheduling_record(number, validate_history=False) != (comment, original):
                        raise reviews.InvalidReview("Reservation changed during history restoration")
                    previous["outstanding_record"] = restored
                    previous["open"] = reviews.outstanding_open(restored)
                    save(previous)
                except (ValueError, TypeError, KeyError, AttributeError, IndexError, RecursionError,
                        OSError, PermissionUnavailable, subprocess.SubprocessError, zipfile.BadZipFile):
                    return blocked(history_recovery)

        request = reviews.new_request(target, previous, revision, actor, retry, {})
        published = set()
        if previous is None:
            try:
                history = reviews.collect_history(target, timeline=timeline)
                if history is not None:
                    restored = replay(history, timeline)
                    publications = [*history["history"], history]
                    heads = [entry["target"]["head"] for entry in publications]
                    published = {entry["attempt"]["request_id"] for entry in publications if entry["target"] == target}
                    if target["head"] in heads:
                        # Only an explicit retry after the latest publication can repeat a reviewed head.
                        position = next((i for i, event in enumerate(timeline)
                                         if event.get("event") == "reviewed"
                                         and event.get("id") == history["review"]["id"]), None)
                        if not retry or position is None or not any(
                                event.get("event") == "labeled" and event.get("id") == retry
                                for event in timeline[position + 1:]):
                            return blocked("Already reviewed. Remove and reapply sdd:re-review for deliberate recovery.")
                    request["heads"] = list(dict.fromkeys([*heads, target["head"]]))
                    request["outstanding_record"] = reviews.carry_outstanding_record(
                        restored, target, request["request_id"])
                    request["open"] = reviews.outstanding_open(restored)
            except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, PermissionUnavailable,
                    RecursionError, subprocess.SubprocessError, zipfile.BadZipFile):
                return blocked(history_recovery)
        if request and previous:
            prior = previous["target"]
            old_pr = dict(pr, head=dict(pr["head"], ref=prior["branch"], sha=prior["head"]))
            snapshot = live_review_snapshot(repo, old_pr, timeline, decides, for_replacement=True)
            covered = any(row["run"] == previous.get("run_id") and row["attempt"] == previous.get("run_attempt")
                          for row in previous.get("outstanding_record", {}).get("coverage", []))
            if covered and not snapshot.get("complete") and not snapshot.get("history_incomplete"):
                return blocked(history_recovery)
            if snapshot.get("history_incomplete"):
                # Keep the existing reservation and refresh its stale checks, not the review.
                if prior != target or previous["state"] != "dispatched":
                    return blocked(history_recovery)
                request = None
            elif snapshot.get("complete"):
                url = f"{os.environ['GITHUB_SERVER_URL']}/{repo}/pull/{number}"
                try:
                    record = outstanding_record_from_snapshot(
                        reviews, snapshot, target, request["request_id"],
                        request.get("outstanding_record"), previous.get("open", {}), url, prior)
                except reviews.InvalidReview:
                    if covered:
                        return blocked(history_recovery)
                    if "outstanding_record" not in request:
                        return recovery
                else:
                    request["outstanding_record"] = record
                    request["open"] = reviews.outstanding_open(record)
            elif "outstanding_record" not in request:
                return recovery
        if request:
            request["link_open"] = dict(request["open"])
            if "outstanding_record" in request:
                request["link_record"] = request["outstanding_record"]
            request["check_targets"] = reviews.check_targets(pr, target)
            if not previous or target["head"] not in previous["heads"]:
                try:
                    eligible = retry_after_lost_request(request["check_targets"], timeline, retry, published)
                except (ValueError, KeyError, TypeError, AttributeError, RecursionError, OSError,
                        subprocess.SubprocessError, zipfile.BadZipFile):
                    eligible = False
                if not eligible:
                    return blocked("Cannot exclude a prior independent review. Verify its outcome, then remove and "
                                   "reapply sdd:re-review for deliberate recovery.")
                if reviews.check_targets(reviews.api(f"pulls/{number}"), target) != request["check_targets"]:
                    return recovery
            if reviews.scheduling_record(number) != (comment, previous):
                return recovery
            save(request)
        else:
            request = previous
        if request["target"] != target or request["state"] == "sending":
            return recovery

        deadline = time.monotonic() + DISPATCH_VISIBLE_SECONDS
        pending = request["state"] == "pending"
        publication_unavailable = False
        if not pending:
            while True:
                try:
                    status = reviews.api(f"actions/runs/{request['run_id']}")["status"]
                except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
                    publication_unavailable = True
                    break
                if status == "completed":
                    break
                if time.monotonic() >= deadline:
                    return "Review still active; the next sweep will reconcile."
                time.sleep(DISPATCH_POLL_SECONDS)
        if publication_unavailable:
            # A failed lookup can invalidate successes, never attest to a publication.
            snapshot = {"same_repo": True, "complete": False, "history_incomplete": True, "missing_evidence": "run"}
        else:
            snapshot = live_review_snapshot(repo, pr, timeline, decides)
        persisted = False
        if snapshot.get("history_incomplete"):
            diagnostic = reviews.IncompleteHistory.diagnostic(snapshot.get("missing_evidence", ""))
            history_recovery = f"Review history recovery at {target['head']}: {diagnostic}"
            recovery = history_recovery
        if not pending and snapshot.get("complete") and snapshot.get("request_id") == request["request_id"]:
            url = f"{os.environ['GITHUB_SERVER_URL']}/{repo}/pull/{number}"
            try:
                record = outstanding_record_from_snapshot(
                    reviews, snapshot, target, request["request_id"], request.get("outstanding_record"),
                    request.get("open", {}), url)
            except reviews.InvalidReview as exc:
                recovery = f"{exc}. {recovery}"
            else:
                if request.get("outstanding_record") != record:
                    updated = dict(request, outstanding_record=record, open=reviews.outstanding_open(record))
                    save(updated)
                    request = updated
                snapshot = dict(snapshot, outstanding_record=record)
                persisted = True
        expected = reviews.digest(snapshot)
        while True:
            checks = review_checks(pr, request)
            stale = not checks
            unavailable = []
            for checked, run, stamp in checks:
                if publication_unavailable and run and run["conclusion"] != "success":
                    continue
                if not isinstance(stamp, dict):
                    unavailable.append("queue" if "queue_sha" in checked else "PR")
                    if run is None or run["conclusion"] != "success":
                        continue
                elif pending:
                    prior = request["refresh"].get(str(run["id"]), {})
                    if (reviews.pending_failure(run, stamp, checked, request)
                            and stamp.get("digest") == expected
                            and run["run_attempt"] > prior.get("attempt", 0)):
                        continue
                elif not publication_unavailable and stamp == reviews.evaluation(
                        checked, request, run["id"], run["run_attempt"], snapshot):
                    continue
                stale = True

                def save_refresh(record):
                    live = reviews.api(f"pulls/{number}")
                    if (reviews.check_targets(live, target) != [item[0] for item in checks]
                            or reviews.scheduling_record(number) != (comment, request)
                            or reviews.current_gate(checked, run["workflow_id"]) != run):
                        raise reviews.InvalidReview("Required targets or attempt changed")
                    reviews.require_current(revision)
                    save(record)

                refresh_review_gate(repo, request, run, expected, save_refresh)
            if not stale and not unavailable:
                break
            if time.monotonic() >= deadline or (checks and not pending and not unavailable):
                if unavailable:
                    if snapshot.get("history_incomplete"):
                        recovery += " Request a fresh PR event or a maintainer queue rebuild."
                    return f"Unavailable SDD gates attempts ({', '.join(unavailable)}). " + recovery
                return "Waiting for completed SDD gates attempts. If they do not appear: " + recovery
            time.sleep(DISPATCH_POLL_SECONDS)
            pr = reviews.api(f"pulls/{number}")
        if snapshot.get("history_incomplete"):
            return history_recovery
        if not pending:
            return "Review checks current." if persisted else recovery

        # A new queue entry, competing attempt, or changed permission invalidates admission.
        if not trusted_gate_definitions(checks, revision):
            return "Update the reviewed gate workflow from the default branch. " + recovery
        # Pending gate snapshots deliberately contain no publication evidence.
        # Rebuild the carried record after polling, including on a resumed sweep.
        try:
            timeline = fetch_timeline(repo, number)
            carried = reviews.collect_carried(request, timeline)
            if carried is not None:
                record = request["outstanding_record"]
                if replay(carried, timeline, record) != record:
                    return history_recovery
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, PermissionUnavailable,
                RecursionError, subprocess.SubprocessError, zipfile.BadZipFile):
            return history_recovery
        live = reviews.api(f"pulls/{number}")
        if (reviews.live_target(live, repo_id) != target or request["revision"] != revision
                or not decides(request["actor"]) or reviews.scheduling_record(number) != (comment, request)
                or live_review_snapshot(repo, live, timeline, decides) != snapshot
                or review_checks(live, request) != checks):
            return recovery
        reviews.require_current(revision)
        dispatch_reserved(repo, ref, request, save, lambda args: gh_text(args, timeout=30))
        return "Dispatched the reserved independent review."
    except reviews.InvalidReview as exc:
        return f"{exc}. {recovery}"
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, PermissionUnavailable,
            subprocess.SubprocessError, zipfile.BadZipFile):
        return "Review evidence or Actions access unavailable. " + recovery


def owns_run(repo: str, pr: dict, run: dict) -> bool:
    """Whether an SDD gates run provably belongs to a fork's pull request. Runs of forks usually link no pull
    request, and several can share one commit, so then only one pull request may have the run's branch and commit."""
    head, links = pr["head"], run.get("pull_requests")
    if links:
        return all(link.get("number") == pr["number"] for link in links)
    source = head["repo"]["full_name"]
    if (run.get("head_repository") or {}).get("full_name") != source or run.get("head_branch") != head["ref"]:
        return False
    branch = quote(f"{source.partition('/')[0]}:{head['ref']}", safe=":/")
    pages = gh_pages(f"repos/{repo}/pulls?state=all&head={branch}&per_page=100")
    return [other["number"] for page in pages for other in page
            if other["head"]["sha"] == head["sha"]] == [pr["number"]]


def copilot_review_run(run: dict) -> bool:
    return run.get("event") == "pull_request_review" and _login(run.get("actor")) in COPILOT_REVIEWERS


def tried_thread_refresh(repo: str, pr: dict, runs: list[dict], escalated_since: str) -> bool:
    """A check ran after the latest escalation, even if its label sync failed."""
    for run in runs:
        if ((run.get("run_started_at") or "") < escalated_since or run.get("conclusion") not in ("success", "failure")
                or copilot_review_run(run)):
            continue
        if run.get("event") in ("pull_request", "pull_request_review") and owns_run(repo, pr, run):
            return True
        if run.get("event") == "workflow_dispatch" and (attempt := run.get("run_attempt")):
            # A dispatch on the same commit can name another PR. Use its attempt-specific input marker.
            marker = f"Load the pull request (run {run['id']}, PR {pr['number']})"
            for page in fetch_attempt_jobs(repo, run["id"], attempt):
                for job in page["jobs"]:
                    if (job.get("name") == "SDD gates" and job.get("run_id") == run["id"]
                            and job.get("run_attempt") == attempt and job.get("head_sha") == pr["head"]["sha"]
                            and any(step.get("name") == marker and step.get("conclusion") == "success"
                                    for step in job.get("steps") or [])):
                        return True
    return False


def refresh_gates(repo: str, pr: dict, dry_run: bool, since: str = "", outstanding: bool = False,
                  *, escalated_since: str = "") -> None:
    """Refresh stale gates once, using the run-selection policy of triage's finish job. With `since` (from
    gates_refresh_point), only rerun a run whose latest attempt started before it: a rerun moves
    `run_started_at`, so each run is repeated at most once per change, and the next sweep takes the next one.
    While a change request is `outstanding`, a pass is stale too, but only the newest run decides the check.
    The list can lag behind an overlapping sweep's rerun, so the chosen run is read again on its own."""
    number, head_sha = pr["number"], pr["head"]["sha"]
    pages = gh_pages(f"repos/{repo}/actions/workflows/sdd-gates.yml/runs?head_sha={head_sha}&per_page=100")
    if not pages or any(not isinstance(page, dict) or not isinstance(page.get("workflow_runs"), list)
                        for page in pages):
        print(f"::warning::PR #{number}: couldn't list SDD gates runs; deferring refresh.")
        return
    runs = [run for page in pages for run in page["workflow_runs"]]
    if any(run.get("status") != "completed" for run in runs):
        print(f"PR #{number}: an SDD gates run is already going; deferring refresh.")
        return

    if escalated_since and not (outstanding and tried_thread_refresh(repo, pr, runs, escalated_since)):
        # Give the thread refresh first chance. Once a check ran for it, don't keep preferring it
        # over a stale green check just because the needs-input label is still missing.
        since, outstanding = "", False

    # A dispatch can't repair the merge-box check. Prefer rerunning a failed or cancelled PR event.
    def candidate(run: dict) -> bool:
        # GitHub holds the runs of Copilot's own reviews or gives them no job, so they don't hide a stale pass.
        return (run.get("event") in ("pull_request", "pull_request_review")
                and run.get("conclusion") in ("failure", "cancelled", *(["success"] if outstanding else []))
                and (not run.get("pull_requests")
                     or any(link.get("number") == number for link in run["pull_requests"]))
                and not (outstanding and copilot_review_run(run)))

    def stale(run: dict) -> bool:
        return not since or (run.get("run_started_at") or since) < since

    def owned(run: dict) -> bool:
        return not since or not ready_fork(pr, repo) or owns_run(repo, pr, run)

    rerun = None
    for run in sorted(filter(candidate, runs), key=lambda run: run.get("created_at", ""), reverse=outstanding):
        if not outstanding and not stale(run):
            continue
        if owned(run):
            rerun = run if stale(run) else None
            break
        print(f"PR #{number}: SDD gates run {run['id']} may belong to another pull request; skipping it. "
              "Rerun it by hand if the check stays stale.")
    if since and not rerun:
        return
    # Both actions share the PR's cancel-in-progress group, including with runs on a newer head.
    current = gh_text(["api", f"repos/{repo}/pulls/{number}", "--jq", ".head.sha"]).strip()
    if not current or current != head_sha:
        print(f"PR #{number}: couldn't confirm the head is still {head_sha[:7]}; deferring SDD gates refresh.")
        return
    if since:
        latest = json.loads(gh_text(["api", f"repos/{repo}/actions/runs/{rerun['id']}"]))
        if latest.get("status") != "completed" or not candidate(latest) or not stale(latest):
            print(f"PR #{number}: SDD gates run {rerun['id']} already ran again; deferring refresh.")
            return
        if not owned(latest):
            print(f"PR #{number}: SDD gates run {rerun['id']} may belong to another pull request; rerun it by hand.")
            return
    if rerun:
        print(f"PR #{number}: rerunning SDD gates run {rerun['id']} for the merge box.")
        run_gh(["run", "rerun", str(rerun["id"]), "--repo", repo], dry_run)
    else:
        print(f"PR #{number}: no PR run to rerun; dispatching SDD gates.")
        run_gh(["workflow", "run", "sdd-gates.yml", "--repo", repo, "--ref", pr["head"]["ref"],
                "-f", f"pr={number}"], dry_run)


def ready_fork(pr: dict, repo: str) -> bool:
    """An open, non-draft pull request whose branch is in another, still existing repository."""
    head = ((pr.get("head") or {}).get("repo") or {}).get("full_name")
    base = ((pr.get("base") or {}).get("repo") or {}).get("full_name")
    return pr.get("state") == "open" and pr.get("draft") is False and base == repo and bool(head) and head != base


def refresh_fork(repo: str, pr: dict, dry_run: bool) -> None:
    """Check only: a fork never gets triage, a waiter or CI recovery, just a rerun of an existing SDD
    gates run that a Copilot review or its dismissal made stale. With such a time, refresh_gates never dispatches."""
    number = pr["number"]
    try:
        since, outstanding = gates_refresh_point(fetch_timeline(repo, number))
        if since:
            refresh_gates(repo, pr, dry_run, since, outstanding)
    except (subprocess.CalledProcessError, json.JSONDecodeError) as err:
        print(f"::warning::PR #{number}: couldn't rerun SDD gates: "
              f"{(getattr(err, 'stderr', None) or '').strip() or err}")


def _review_query(query: str, args: list[str], after: str | None) -> dict:
    command = ["api", "graphql", "-f", f"query={query}", *args]
    if after:
        command += ["-f", f"after={after}"]
    response = json.loads(gh_text(command))
    if response.get("errors"):
        raise HistoryIncomplete("partial review history response")
    return response["data"]


def _review_nodes(first: dict, next_page: Callable[[str], dict], *, verify: bool) -> Iterator[dict]:
    page = first
    cursors = set()
    while True:
        nodes, info = page["nodes"], page["pageInfo"]
        if not isinstance(nodes, list) or not isinstance(info["hasNextPage"], bool):
            raise HistoryIncomplete("invalid review history page")
        if not nodes and (cursors or info["hasNextPage"]):
            raise HistoryIncomplete("missing review history page")
        cursor = info.get("endCursor")
        if verify and cursor in cursors:
            raise HistoryIncomplete("repeated review history cursor")
        yield from nodes
        if not info["hasNextPage"]:
            return
        if not isinstance(cursor, str) or not cursor or cursor in cursors:
            raise HistoryIncomplete("review history cursor did not advance")
        cursors.add(cursor)
        page = next_page(cursor)


def _pr_nodes(repo: str, number: int, query: str, field: str, head: str | None,
              stats: dict | None = None, *, max_pages: int | None = None) -> Iterator[dict]:
    """`max_pages` stops before a request beyond the limit; routine readers pass none."""
    owner, name = repo.split("/", 1)
    args = ["-f", f"owner={owner}", "-f", f"name={name}", "-F", f"pr={number}"]
    requested = 0

    def load(after):
        nonlocal requested
        if max_pages is not None and requested >= max_pages:
            raise HistoryIncomplete("lock history exceeds the page limit")
        requested += 1
        pr = _review_query(query, args, after)["repository"]["pullRequest"]
        if head and pr["headRefOid"] != head:
            raise HistoryIncomplete("PR head changed")
        if stats is not None:
            stats["pages"] = stats.get("pages", 0) + 1
            stats["events"] = stats.get("events", 0) + len(pr[field]["nodes"])
        return pr[field]

    return _review_nodes(load(None), load, verify=bool(head))


def _ordered_time(value: str, previous: str) -> str:
    # Compare the same UTC second in REST, GraphQL and the existing decision policy.
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(Z|[+-]\d\d:\d\d)", value):
        raise HistoryIncomplete("invalid review history time")
    stamp = datetime.strptime(value, "%Y-%m-%dT%H:%M:%S%z").astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if stamp < previous:
        raise HistoryIncomplete("review history out of order")
    return stamp


def fetch_threads(repo: str, number: int, *, head: str | None = None) -> list[dict]:
    threads = []
    thread_ids, comment_ids = set(), set()
    for node in _pr_nodes(repo, number, THREADS_QUERY, "reviewThreads", head):
        tid = node["id"]
        if head:
            if (not re.fullmatch(r"[A-Za-z0-9_+/=-]+", tid) or tid in thread_ids
                    or not isinstance(node["isResolved"], bool)):
                raise HistoryIncomplete("invalid review thread")
            thread_ids.add(tid)

        def load(after):
            return _review_query(COMMENTS_QUERY, ["-f", f"id={tid}"], after)["node"]["comments"]

        comments = []
        previous = ""
        for comment in _review_nodes(node["comments"], load, verify=bool(head)):
            # GitHub serializes fullDatabaseId (BigInt) as a decimal string.
            if isinstance(comment.get("databaseId"), str):
                comment["databaseId"] = int(comment["databaseId"])
            if head:
                cid = comment["databaseId"]
                if (type(cid) is not int or cid <= 0 or cid in comment_ids or not isinstance(comment["body"], str)
                        or not isinstance(comment.get("url"), str) or not comment["url"]):
                    raise HistoryIncomplete("invalid review comment")
                comment_ids.add(cid)
                previous = comment["createdAt"] = _ordered_time(comment["createdAt"], previous)
            comments.append(comment)
        if head and not comments:
            raise HistoryIncomplete("missing review comments")
        threads.append(dict(node, comments=comments))
    return threads


def decisive_boundaries(threads: list[dict], decides: Callable[[str], bool], locks: list[str]) -> set[str]:
    """Check decision authority and find sensitive replies before reporting coverage."""
    boundaries = set()
    for thread in threads:
        if not thread["isResolved"]:
            # Open threads use the observed starts and never need a second history.
            awaited_decision(thread, decides, locks)
            pending_escalation(thread, decides, locks)
            continue
        decision = awaited_decision(thread, decides, [""])
        replies = [c for c in thread["comments"][1:] if is_triage_reply(c)]
        if not replies:
            continue
        # An earliest possible start includes every candidate. Moving it to the
        # reply excludes the newest one iff it arrived no later than the reply.
        latest = replies[-1]["createdAt"]
        if decision and decision["createdAt"] <= latest:
            boundaries.add(latest)
        escalation = next((c for c in reversed(replies) if ESCALATION.match(c["body"])), None)
        if escalation:
            at = escalation["createdAt"]
            if pending_escalation(thread, decides, [""]) != pending_escalation(thread, decides, [at]):
                boundaries.add(at)
    return boundaries


def _label_locks(events: Iterator[dict], time_field: str) -> list[str]:
    locks = []
    seen = set()
    previous = ""
    for event in events:
        if time_field == "createdAt":
            if not isinstance(event["id"], str) or not event["id"] or event["id"] in seen:
                raise HistoryIncomplete("invalid label event identity")
            seen.add(event["id"])
        name = event["label"]["name"]
        if not isinstance(name, str) or not name:
            raise HistoryIncomplete("missing label identity")
        previous = event[time_field] = _ordered_time(event[time_field], previous)
        if name == LOCK_LABEL:
            locks.append(previous)
    return locks


def fetch_lock_events(repo: str, number: int, head: str) -> list[dict]:
    """The independent lock history: bounded, bound to `head`, and never a partial read."""
    if not _is_revision(head):
        # An empty or invalid head (including the "unknown" sentinel) would leave the read unbound.
        raise HistoryIncomplete("missing or invalid PR head")
    stats = {}
    events = []
    try:
        for node in _pr_nodes(repo, number, LOCK_EVENTS_QUERY, "timelineItems", head, stats,
                              max_pages=LOCK_EVENT_PAGES):
            events.append(node)
    except HistoryIncomplete:
        raise
    except (subprocess.SubprocessError, OSError, ValueError, KeyError, TypeError) as err:
        raise HistoryIncomplete("lock history unavailable") from err
    return events


def _lock_sequence(events: list[dict], rest: bool) -> list[tuple[str, str, str]]:
    """Ordered (kind, identity, UTC second) lock changes. Unprovable identity or order is incomplete."""
    kinds = ({"labeled": "acquire", "unlabeled": "release"} if rest
             else {"LabeledEvent": "acquire", "UnlabeledEvent": "release"})
    sequence, seen, previous = [], set(), ""
    for event in events:
        if not isinstance(event, dict):
            raise HistoryIncomplete("invalid lock event")
        kind = kinds.get(event.get("event" if rest else "__typename"))
        label = event.get("label")
        name = label.get("name") if isinstance(label, dict) else None
        if not kind:
            # REST lists every timeline event; only an unknown kind on the lock label is unprovable.
            if rest and name != LOCK_LABEL:
                continue
            raise HistoryIncomplete("invalid lock event")
        if not isinstance(name, str) or not name:
            raise HistoryIncomplete("missing label identity")
        if name != LOCK_LABEL:
            continue
        node, when = (event.get("node_id"), event.get("created_at")) if rest else (event.get("id"), event.get("createdAt"))
        if not isinstance(node, str) or not node or node in seen or not isinstance(when, str):
            raise HistoryIncomplete("invalid lock event identity")
        seen.add(node)
        at = _ordered_time(when, previous)
        if at == previous:
            raise HistoryIncomplete("ambiguous lock event order")
        previous = at
        sequence.append((kind, node, at))
    return sequence


def claim_lock_check(stage: str, timeline: list[dict], lock_events: list[dict], claimed_at: str = "") -> str:
    """The lock code that stops `stage` for this claim, or "" (lock-sequence contract).

    Compares the REST timeline with the independent history one for one: kind, identity and second.
    Selection compares the latest lock change; later stages compare everything from `claimed_at` on.
    """
    if stage not in LOCK_STAGES:
        raise ValueError(f"unknown lock stage: {stage}")
    try:
        rest, independent = _lock_sequence(timeline, True), _lock_sequence(lock_events, False)
        since = _ordered_time(claimed_at, "") if stage != "selection" else ""
    except (TypeError, ValueError, OverflowError):
        return "lock_incomplete"
    if stage == "selection":
        if rest[-1:] != independent[-1:]:
            return "lock_disagrees"
        return "lock_held" if rest and rest[-1][0] == "acquire" else ""
    rest = [event for event in rest if event[2] >= since]
    if rest != [event for event in independent if event[2] >= since]:
        return "lock_disagrees"
    kinds = [kind for kind, _, _ in rest]
    if stage in ("preparation", "publication"):
        if "acquire" not in kinds:
            return "lock_missing"
        if kinds.count("acquire") > 1:
            return "lock_multiple"
        return "" if kinds == ["acquire"] else "lock_released"
    if not kinds:
        return "lock_missing"
    if kinds[0] != "acquire" or any(a == b for a, b in zip(kinds, kinds[1:])):
        return "lock_incomplete"
    return "lock_held" if kinds[-1] == "acquire" else ""


def _review_head(repo: str, number: int) -> str:
    return gh_text(["api", f"repos/{repo}/pulls/{number}", "--jq", ".head.sha"]).strip()


def _is_revision(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def _revision(value: str | None) -> str:
    return value if _is_revision(value) else "unknown"


def _reader_revision(reader: str) -> str:
    if reader != "sweep":
        return _revision(os.environ.get("HARNESS_SHA"))
    # The sweep checks out the default branch, not necessarily the triggering SHA.
    try:
        return _revision(subprocess.run(["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parent,
                                        check=True, capture_output=True, text=True).stdout.strip())
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def verified_review_history(repo: str, number: int, decides: Callable[[str], bool], *,
                            head: str | None = None) -> tuple[list[dict], list[dict]]:
    """Bind the read to the selected PR head. Gates has no prior selection."""
    reader = ("gates" if "--count-review-threads" in sys.argv else "prepare" if "--prepare-group" in sys.argv
              else "publish" if "--verify-decisions" in sys.argv else "sweep")
    report = {"reader": reader, "revision": _reader_revision(reader), "head": "unknown",
              "started": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "timeline": "unknown", "labels": "unknown", "coverage": "incomplete", "reason": ""}
    try:
        report["head"] = _revision(_review_head(repo, number) if head is None else head)
        result = _read_review_history(repo, number, decides, report)
        report["coverage"] = "complete"
        return result
    except HistoryIncomplete as err:
        report["reason"] = str(err)
        raise
    except (PermissionUnavailable, subprocess.SubprocessError, OSError, ValueError, KeyError,
            TypeError, AttributeError, OverflowError) as err:
        report["reason"] = "permission unavailable" if isinstance(err, PermissionUnavailable) else "review data unavailable or invalid"
        raise HistoryIncomplete(report["reason"]) from err
    finally:
        report["finished"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        print("Review history: " + json.dumps(report))


def _read_review_history(repo: str, number: int, decides: Callable[[str], bool],
                         report: dict) -> tuple[list[dict], list[dict]]:
    """Read one stable observation. Confirm only starts that could affect resolved work."""
    head = report["head"]
    if head == "unknown":
        raise HistoryIncomplete("missing PR head")
    stats = {}
    timeline = fetch_timeline(repo, number, verify=True, stats=stats)
    locks = _label_locks((e for e in timeline if e["event"] == "labeled"), "created_at")
    report["timeline"] = dict(stats, locks=len(locks))
    threads = with_group_history(repo, number, fetch_threads(repo, number, head=head), timeline, decides)
    boundaries = decisive_boundaries(threads, decides, locks)
    if boundaries:
        stats = {}
        labels = _pr_nodes(repo, number, LABELS_QUERY, "timelineItems", head, stats)
        independent = _label_locks(labels, "createdAt")
        report["labels"] = dict(stats, locks=len(independent))
        for reply in sorted(boundaries):
            primary = max((t for t in locks if t <= reply), default=None)
            other = max((t for t in independent if t <= reply), default=None)
            if not primary or not other:
                raise HistoryIncomplete("missing round start")
            if primary != other:
                raise HistoryIncomplete("round starts disagree")
    else:
        report["labels"] = "not required"
    if _review_head(repo, number) != head:
        raise HistoryIncomplete("PR head changed")
    return timeline, threads


def fetch_triage_runs(repo: str) -> list[dict]:
    since = (datetime.now(timezone.utc) - timedelta(days=RUN_LOOKBACK_DAYS)).strftime("%Y-%m-%d")
    pages = gh_pages(f"repos/{repo}/actions/workflows/{TRIAGE_WORKFLOW}/runs"
                     f"?event=workflow_dispatch&created=%3E%3D{since}&per_page=100")
    return [run for page in pages for run in page.get("workflow_runs", [])]


def fetch_recent_triage_runs(repo: str, since: str, *, verify: bool = False) -> list[dict]:
    """Triage runs of every event created from ACTIVE_RUN_WINDOW before `since` on."""
    start = datetime.strptime(since, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) - ACTIVE_RUN_WINDOW
    pages = gh_pages(f"repos/{repo}/actions/workflows/{TRIAGE_WORKFLOW}/runs"
                     f"?created=%3E%3D{start.strftime('%Y-%m-%dT%H:%M:%SZ')}&per_page=100")
    if not verify:
        return [run for page in pages for run in page.get("workflow_runs", [])]
    if not isinstance(pages, list) or not pages or any(
            not isinstance(page, dict) or type(page.get("total_count")) is not int
            or not isinstance(page.get("workflow_runs"), list) for page in pages):
        raise ValueError("invalid triage run inventory")
    runs = [run for page in pages for run in page["workflow_runs"]]
    # GitHub caps filtered workflow-run searches at 1,000 results.
    if len(runs) >= 1000 or any(page["total_count"] != len(runs) for page in pages):
        raise ValueError("incomplete triage run inventory")
    seen = set()
    for run in runs:
        if not isinstance(run, dict):
            raise ValueError("invalid triage run")
        run_id, title, created, status = (run.get(key) for key in ("id", "display_title", "created_at", "status"))
        if (type(run_id) is not int or run_id < 1 or run_id in seen
                or not isinstance(title, str) or not RUN_TITLE.search(title)
                or not isinstance(created, str) or _ordered_time(created, "") != created
                or not isinstance(status, str) or not status):
            raise ValueError("invalid triage run metadata")
        seen.add(run_id)
    return runs


# Only a round dispatched with a grouped decision runs this step (sdd-review-triage.md); safe_outputs publishes.
GROUP_BINDING_STEP = "Bind the original grouped response to the locked threads"
PUBLISH_JOB = "safe_outputs"
# Local job-listing budget per run, matching the ceiling used by CI recovery.
MAX_RECOVERY_ATTEMPTS = 51


def fetch_attempt_jobs(repo: str, run_id: int, attempt: int) -> list:
    return gh_pages(f"repos/{repo}/actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100")


def run_evidence(repo: str, number: int, claimed_at: str, runs: list[dict]) -> list[dict]:
    """What each #N triage run created since the claim did, from every attempt's jobs (data-model RunEvidence).
    Each attempt is classified on its own: `grouped` is None when no attempt shows the binding step, or when an
    attempt without it ran the publisher (another attempt's marker never masks it); `complete` is False on any
    missing listing or an attempt count outside the read budget."""
    evidence = []
    for run in _runs_for(runs, number):
        created = run.get("created_at")
        if not isinstance(created, str) or created < claimed_at:
            continue
        item = {key: run.get(key) for key in ("id", "status", "conclusion", "run_attempt", "created_at")}
        item.update(grouped=None, publication="none", complete=False)
        evidence.append(item)
        attempts = item["run_attempt"]
        if (type(item["id"]) is not int or item["id"] < 1
                or type(attempts) is not int or not 1 <= attempts <= MAX_RECOVERY_ATTEMPTS):
            continue
        bound = skipped = succeeded = started = unclassified = False
        try:
            for attempt in range(1, attempts + 1):
                marked = published = False
                pages = fetch_attempt_jobs(repo, item["id"], attempt)
                if not isinstance(pages, list) or not pages or any(
                        not isinstance(page, dict) or type(page.get("total_count")) is not int
                        or not isinstance(page.get("jobs"), list) for page in pages):
                    raise ValueError("invalid job listing")
                jobs = [job for page in pages for job in page["jobs"]]
                if any(page["total_count"] != len(jobs) for page in pages):
                    raise ValueError("incomplete job listing")
                seen = set()
                for job in jobs:
                    if not isinstance(job, dict):
                        raise ValueError("invalid job record")
                    job_id, name, steps = (job.get(key) for key in ("id", "name", "steps"))
                    if (type(job_id) is not int or job_id < 1 or job_id in seen
                            or not isinstance(name, str) or not name.strip() or not isinstance(steps, list)):
                        raise ValueError("invalid job metadata")
                    seen.add(job_id)
                    for step in steps:
                        step_name = step.get("name") if isinstance(step, dict) else None
                        if not isinstance(step_name, str) or not step_name.strip():
                            raise ValueError("invalid job step name")
                        if step_name == GROUP_BINDING_STEP:
                            conclusion = step.get("conclusion")
                            if not isinstance(conclusion, str) or not conclusion.strip():
                                raise ValueError("invalid binding step conclusion")
                            marked = True
                            skipped |= conclusion == "skipped"
                            bound |= conclusion != "skipped"
                    if name == PUBLISH_JOB:
                        conclusion = job.get("conclusion")
                        if "conclusion" not in job or (conclusion is not None
                                                       and (not isinstance(conclusion, str) or not conclusion.strip())):
                            raise ValueError("invalid publisher conclusion")
                        succeeded |= conclusion == "success"
                        started |= conclusion not in ("success", "skipped")
                        published |= conclusion != "skipped"
                unclassified |= published and not marked
        except (subprocess.SubprocessError, OSError, ValueError):
            continue
        item.update(grouped=None if unclassified else True if bound else False if skipped else None,
                    publication="started" if started else "succeeded" if succeeded else "none", complete=True)
    return evidence


def fetch_dispatched_triage_runs(repo: str, since: str) -> list[dict]:
    """Dispatched triage runs created at or after `since`, from the list the next sweep's dedupe reads."""
    pages = gh_pages(f"repos/{repo}/actions/workflows/{TRIAGE_WORKFLOW}/runs"
                     f"?event=workflow_dispatch&created=%3E%3D{since}&per_page=100")
    return [run for page in pages for run in page.get("workflow_runs", [])]


def fetch_sweep_runs(repo: str, since: str) -> list[dict]:
    """This workflow's runs of every event created at or after `since`."""
    pages = gh_pages(f"repos/{repo}/actions/workflows/{SWEEP_WORKFLOW}/runs?created=%3E%3D{since}&per_page=100")
    return [run for page in pages for run in page.get("workflow_runs", [])]


class PermissionUnavailable(RuntimeError):
    """An indeterminate writer cannot be skipped in favor of an older decision."""


def permission_checker(repo: str) -> Callable[[str], bool]:
    @cache
    def has_write(login: str) -> bool:
        message = f"Cannot confirm repository permission for @{login}; retry triage when access data is available."
        try:
            data = json.loads(gh_text(["api", f"repos/{repo}/collaborators/{login}/permission"]))
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, json.JSONDecodeError) as err:
            raise PermissionUnavailable(message) from err
        if not isinstance(data, dict):
            raise PermissionUnavailable(message)
        # A custom role may only be recognizable by its base permission.
        roles = [data.get("permission"), data.get("role_name")]
        grants = {role in WRITE_ROLES for role in roles
                  if isinstance(role, str) and (role in WRITE_ROLES or role in NON_WRITE_ROLES)}
        if len(grants) != 1:
            raise PermissionUnavailable(message)
        return grants.pop()

    return has_write


def decision_checker(repo: str) -> Callable[[str], bool]:
    """Only unblocked writers can decide; an unknown permission is not a denial."""
    writer = permission_checker(repo)
    blocked = {u.lower().removesuffix("[bot]") for u in re.split(r"[\s,]+", os.environ.get("BLOCKED_USERS", "")) if u}

    def has_write(login: str) -> bool:
        return login.lower().removesuffix("[bot]") not in blocked and writer(login)

    return has_write


def run_gh(args: list[str], dry_run: bool) -> None:
    if dry_run:
        print("DRY RUN: gh " + " ".join(args))
    else:
        subprocess.run(["gh", *args], check=True)


def run_created(repo: str, run_id: str, *, timeout: float | None = None) -> str:
    """When this workflow run was created (shortly after the review request that started it); empty
    outside Actions."""
    if not run_id:
        return ""
    return gh_text(["api", f"repos/{repo}/actions/runs/{run_id}", "--jq", ".created_at"], timeout=timeout).strip()


def write_output(line: str) -> None:
    print(line)
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")


def history_error(err: HistoryIncomplete | PermissionUnavailable) -> str:
    reason = str(err) if isinstance(err, HistoryIncomplete) else "repository permission unavailable"
    return (f"Review history incomplete: {reason}. "
            "Check timeline, review and permission access and refresh the check on a stable PR head.")


def _grouped_stage() -> str:
    """The grouped stage this run validates, or "" for the sweep, gates and inline-only rounds."""
    if not re.fullmatch(r"[1-9][0-9]*", os.environ.get("DECISION_ID", "")):
        return ""
    return ("preparation" if "--prepare-group" in sys.argv
            else "publication" if "--verify-decisions" in sys.argv else "")


def main() -> int:
    try:
        return _main()
    except GroupRefusal as err:
        print(f"::error::{err}")
        return 1
    except (HistoryIncomplete, PermissionUnavailable) as err:
        stage = _grouped_stage()
        if stage and isinstance(err.__cause__, PermissionUnavailable):
            err = err.__cause__
        message = history_error(err)
        if stage:
            code = "authority_unavailable" if isinstance(err, PermissionUnavailable) else "history_incomplete"
            try:
                message = group_status(stage, code, action=message)
            except ValueError:
                pass
        print(f"::error::{message}")
        return 1


def _main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--recover-ci" in sys.argv[1:]:
        # This is a standalone protected job, never part of the PR-context waiter.
        import ci_recovery_github
        return ci_recovery_github.run_from_environment(sys.modules[__name__])
    repo = os.environ["GITHUB_REPOSITORY"]
    handoff = os.environ.get("HANDOFF", "")
    if handoff and not continuation_wait.valid_inputs(os.environ.get("PR", ""), handoff):
        print("::error::A continuation recheck requires a positive PR number and full handoff digest.")
        return 1
    raw_pr = os.environ.get("PR", "")
    only = raw_pr.strip().removeprefix("#").lstrip("0")
    if raw_pr and not re.fullmatch(r"[1-9][0-9]*", only):
        print("::error::PR must be a positive pull request number.")
        return 1
    if "--sweep-one" in sys.argv[1:] and (not only or raw_pr != only):
        print("::error::A sweep writer requires exactly one canonical pull request number.")
        return 1
    head_sha = os.environ.get("HEAD_SHA", "").strip()
    if head_sha and not re.fullmatch(r"[0-9a-f]{40}", head_sha):
        print(f"::error::HEAD_SHA must be a full commit SHA, not '{head_sha}'.")
        return 1
    if "--wait-review" in sys.argv[1:]:
        if not only:
            print("::error::--wait-review needs PR.")
            return 1
        requested_at = os.environ.get("REQUESTED_AT", "")
        if requested_at:
            try:
                datetime.strptime(requested_at, "%Y-%m-%dT%H:%M:%SZ")
            except ValueError:
                print("::error::REQUESTED_AT must be a UTC timestamp (YYYY-MM-DDTHH:MM:SSZ).")
                return 1
        timeout = min(int(os.environ.get("WAIT_SECONDS") or WAIT_SECONDS), WAIT_SECONDS)
        deadline = time.monotonic() + timeout
        try:
            floor = run_created(repo, os.environ.get("GITHUB_RUN_ID", ""), timeout=timeout)
            landed = wait_for_review(
                lambda remaining: fetch_timeline(repo, int(only), timeout=remaining),
                time.sleep, deadline - time.monotonic(), not_before=floor, requested_at=requested_at,
                load_pr=lambda remaining: json.loads(gh_text(["api", f"repos/{repo}/pulls/{only}"], timeout=remaining)))
        except subprocess.TimeoutExpired:
            landed = False
        if landed is None:
            print(f"PR #{only}: closed or draft; ending the review wait.")
        elif landed:
            print(f"PR #{only}: Copilot's review landed.")
        else:
            print(f"PR #{only}: Copilot's review didn't land within {timeout} seconds; sweeping anyway, "
                  "which catches a review that finished before this run started.")
        write_output(f"landed={str(bool(landed)).lower()}")
        return 0
    if "--resolve" in sys.argv[1:]:
        if not only and not head_sha and os.environ.get("GITHUB_EVENT_NAME") not in (None, "schedule", "workflow_dispatch"):
            print("::error::A targeted event cannot resolve all open pull requests.")
            return 1
        numbers = resolve_numbers(repo, only, head_sha)
        write_output(f"prs={json.dumps(sorted(set(numbers)))}")
        return 0
    dry_run = os.environ.get("DRY_RUN", "") in ("1", "true")
    if "--refresh-forks" in sys.argv[1:]:
        # Forks stay out of the candidates (`--resolve`), so they never reach triage or CI recovery.
        for pr in select_prs(repo, only, head_sha):
            if ready_fork(pr, repo):
                refresh_fork(repo, pr, dry_run)
        return 0
    has_write = decision_checker(repo)

    if "--coordinate-review" in sys.argv:
        if not only or only != raw_pr or dry_run or os.environ.get("GITHUB_REF") != "refs/heads/" + os.environ["DEFAULT_BRANCH"]:
            return 1
        def current_writer(login):
            # A fresh checker per lookup keeps the blocklist and reads the current permission.
            return decision_checker(repo)(login)

        result = coordinate_review(repo, int(only), current_writer)
        print(f"PR #{only}: {result}")
        if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(summary, "a", encoding="utf-8") as fh:
                fh.write(f"### Independent review for #{only}\n\n{result}\n")
        return 0

    if "--prepare-group" in sys.argv or "--verify-decisions" in sys.argv:
        validate_live_decisions(repo, int(only), has_write)
        return 0

    if "--count-review-threads" in sys.argv[1:]:
        # SDD gates: unresolved threads, and the escalated ones that wait on a person. Reads every page of
        # threads and comments, so a plain reply after an escalation doesn't hide it.
        if not only:
            print("::error::--count-review-threads needs PR.")
            return 1
        timeline, checked = verified_review_history(repo, int(only), has_write)
        if findings_enabled() and (path := os.environ.get("SPEC_REVIEW_SNAPSHOT")):
            pr = json.loads((Path(os.environ["RUNNER_TEMP"]) / "pr.json").read_text(encoding="utf-8"))
            snapshot = review_snapshot(pr, checked, timeline, has_write)
            Path(path).write_text(json.dumps(snapshot), encoding="utf-8")
        unresolved, escalated = review_thread_counts(checked, has_write, lock_times(timeline))
        write_output(f"unresolved={unresolved}")
        write_output(f"escalated={len(escalated)}")
        write_output(f"escalated_ids={','.join(escalated)}")
        return 0
    prs = select_prs(repo, only, head_sha)

    @cache
    def load_runs() -> list[dict]:
        return fetch_triage_runs(repo)

    ref = None
    start_waiter = os.environ.get("START_WAITER", "") == "true"
    continue_on = auto_continue.enabled(os.environ.get("SDD_AUTO_CONTINUE"))
    relay_token = os.environ.get("RELAY_TOKEN", "")
    rows = []
    failed = False
    for pr in prs:
        number = int(pr["number"])
        action, reason, actor = "skip", precheck(pr), ""
        grouped = None
        context = ""
        escalated_since = ""
        if not reason:
            try:
                timeline, threads = verified_review_history(repo, number, has_write, head=pr["head"].get("sha") or "")
                escalated_since = gates_stale_since(pr, threads, has_write, lock_times(timeline))
                action, reason, actor = plan(pr, timeline, lambda: threads, load_runs, has_write,
                                             lambda since: fetch_recent_triage_runs(repo, since))
            except (HistoryIncomplete, PermissionUnavailable) as err:
                failed = True
                reason = history_error(err)
                print(f"::error::PR #{number}: {reason}")
                rows.append(f"| #{number} | blocked | {reason} |")
                continue
            try:
                # SDD gates depends on Copilot's reviews, but their own events can't start it.
                since, outstanding = gates_refresh_point(timeline)
                if escalated_since or since:
                    refresh_gates(repo, pr, dry_run, since, outstanding, escalated_since=escalated_since)
            except (subprocess.CalledProcessError, json.JSONDecodeError) as err:
                # Retried on the next sweep; triage dispatch below doesn't depend on it.
                print(f"::warning::PR #{number}: couldn't rerun SDD gates: "
                      f"{(getattr(err, 'stderr', None) or '').strip() or err}")
            indexes = triage_decisions.index_comments(timeline)
            review, findings = {}, {}
            if findings_enabled():
                review, findings = finding_batch(repo, pr, timeline, threads, has_write)
            if len(indexes) > 1:
                print(f"::warning::PR #{number}: multiple decision indexes; use inline replies until reconciled.")
            elif indexes and not findings_enabled() and re.search(r"^\*\*\[" + triage_decisions.FINDING + r"\]",
                                                                 indexes[0]["body"], re.M):
                print(f"PR #{number}: preserving the finding index while inactive; use inline thread replies.")
            elif findings or indexes or any(
                    is_triage_reply(c) and ESCALATION.match(c.get("body") or "")
                    for t in threads for c in t["comments"][1:]):
                view = decision_view(repo, pr, threads, has_write, timeline, findings)
                # Maintaining an existing index can itself write to the PR.
                if blocker := target_blocker(repo, pr):
                    print(f"PR #{number}: skip: {blocker}.")
                    rows.append(f"| #{number} | skip | {blocker} |")
                    continue
                try:
                    grouped = grouped_decision(view, timeline, has_write, dry_run, load_lock_events=lambda: (
                        fetch_lock_events(repo, number, pr["head"].get("sha") or "")))
                except (HistoryIncomplete, PermissionUnavailable) as err:
                    failed = True
                    reason = history_error(err)
                    print(f"::error::PR #{number}: {reason}")
                    rows.append(f"| #{number} | blocked | {reason} |")
                    continue
                if view.status:
                    # The claim waits; other work for this pull request continues.
                    print(f"PR #{number}: {view.status}")
                    rows.append(f"| #{number} | grouped | {view.status} |")
                if grouped:
                    action, reason, actor = "dispatch", f"grouped response {grouped.id}", grouped.login
                    if findings:
                        context = finding_context(view, review, [])
                elif findings and view.complete and not view.claim and action != "dispatch":
                    submitted = review["review"]["submitted_at"]
                    retries = [e["created_at"] for e in timeline if e.get("event") == "labeled"
                               and e["label"]["name"] == "sdd:re-triage" and _is_person(e.get("actor"))
                               and has_write(e["actor"]["login"])]
                    since = max([submitted, *retries])
                    batch, capacity = [], 30
                    for key in sorted(view.selectable.intersection(findings)):
                        if findings[key].get("handoff") or any(
                                awaited_decision(t, has_write, lock_times(timeline)) for t in view.mirrors[key]):
                            continue
                        capacity -= max(1, len(view.mirrors[key]))
                        if capacity < 0:
                            break
                        batch.append(key)
                    runs = [r for r in load_runs() if "triage: findings PR #" in r.get("display_title", "")]
                    if batch and not dispatched_since(runs, number, since, "the spec review"):
                        writer, _ = review_authority(pr, timeline, has_write)
                        if writer:
                            context = finding_context(view, review, batch)
                            action, reason, actor = "dispatch", "required spec findings", writer
            if start_waiter:
                try:
                    requested = needs_waiter(timeline, number, lambda since: fetch_sweep_runs(repo, since),
                                             datetime.now(timezone.utc))
                    if requested:
                        if ref is None:
                            ref = gh_text(["api", f"repos/{repo}", "--jq", ".default_branch"]).strip()
                        print(f"PR #{number}: Copilot's review requested at {requested} has no waiting run; "
                              "starting one.")
                        run_gh(["workflow", "run", SWEEP_WORKFLOW, "--repo", repo, "--ref", ref,
                                "-f", f"pr={number}", "-f", "wait=true", "-f", f"requested_at={requested}"], dry_run)
                        reason += "; started a run that waits for the requested Copilot review"
                except (subprocess.CalledProcessError, json.JSONDecodeError) as err:
                    # The next activity or scheduled sweep tries again.
                    print(f"::warning::PR #{number}: couldn't start a run that waits for Copilot's review: "
                          f"{(getattr(err, 'stderr', None) or '').strip() or err}")
        snapshot = []
        known_ids: set[int] = set()
        if action == "dispatch":
            if ref is None:
                ref = gh_text(["api", f"repos/{repo}", "--jq", ".default_branch"]).strip()
            since = (datetime.now(timezone.utc) - DISPATCH_CLOCK_SKEW).strftime("%Y-%m-%dT%H:%M:%SZ")
            # A failed run inside the clock-skew window can trigger a retry but isn't the new run. A failed
            # snapshot doesn't block the dispatch; the hold then counts any run listed since `since`.
            if not dry_run:
                try:
                    snapshot = _runs_for(fetch_dispatched_triage_runs(repo, since), number)
                    known_ids = {run["id"] for run in snapshot if "id" in run}
                except (subprocess.CalledProcessError, json.JSONDecodeError) as err:
                    print(f"::warning::PR #{number}: couldn't list triage runs before dispatching: "
                          f"{(getattr(err, 'stderr', None) or '').strip() or err}")
        if action in ("dispatch", "ask"):
            blocker = publication_blocker(repo, pr, snapshot)
            # Grouped responses have their own one-use claim. A completed
            # dispatch for another decision is not evidence of that claim.
            if not blocker and snapshot and not grouped and not context:
                # A newly visible dispatch may already cover this decision, but a
                # completed run before the decision must not suppress a later one.
                decided_at, _ = pending_decision(threads, timeline, has_write)
                blocker = dispatched_since(snapshot, number, max(decided_at, latest_copilot_review(timeline)),
                                           "the pending work")
            if blocker:
                print(f"PR #{number}: skip: {blocker}.")
                rows.append(f"| #{number} | skip | {blocker} |")
                continue
        print(f"PR #{number}: {action}: {reason}.")
        if action == "dispatch":
            # A blocked dispatch leaves the original response selectable. Once
            # we attempt dispatch, the claim must survive even a lost receipt.
            if context:
                trusted_checkout()
            if grouped:
                refresh_index(view, dry_run)
            run_gh(dispatch_command(repo, ref, number, pr["head"]["sha"], actor,
                                    grouped.id if grouped else None, context), dry_run)
            # Hold this pull request's slot until the run is listed: the next queued sweep job for it reads
            # the same list and would otherwise start triage again (#99 got two runs 9 seconds apart).
            if not dry_run and not wait_until_dispatched(lambda: fetch_dispatched_triage_runs(repo, since),
                                                         number, since, known_ids, time.sleep):
                print(f"::warning::PR #{number}: the dispatched triage run wasn't listed within "
                      f"{DISPATCH_VISIBLE_SECONDS} seconds; a sweep right after this one may start it again.")
        elif action == "ask":
            body = ask_comment(untriaged_copilot_threads(threads))
            run_gh(["pr", "comment", str(number), "--repo", repo, "--body", body], dry_run)
        rows.append(f"| #{number} | {action} | {reason} |")
        if continue_on and ((pr.get("head") or {}).get("ref") or "").startswith("copilot/"):
            # Give triage priority; a queued run may not have taken the label lock yet.
            done = "skip"
            try:
                if action == "dispatch":
                    why = "review triage was dispatched in this sweep"
                elif escalated_since:
                    why = "an escalated review thread waits for a human decision"
                elif not (why := auto_continue.pr_skip_reason(repo, pr)):
                    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                    runs = _runs_for(fetch_recent_triage_runs(repo, now), number)
                    if any(run.get("status") != "completed" for run in runs):
                        why = "a review triage run is queued or active"
                    else:
                        done, why = auto_continue.check_pr(
                            repo, pr, auto_continue.write_checker(repo, os.environ.get("BLOCKED_USERS", ""), strict=True),
                            relay_token, dry_run, handoff=handoff,
                            start_wait=continuation_wait.start if start_waiter and not handoff else None)
                        if done == "stop" and auto_continue.CONTINUES_MARK in (pr.get("body") or ""):
                            # The status block still says the next session starts by itself: rerun SDD
                            # gates, whose status refresh shows the stop.
                            refresh_gates(repo, pr, dry_run)
            except (subprocess.CalledProcessError, json.JSONDecodeError, KeyError, ValueError) as err:
                done, why = "skip", f"couldn't check: {(getattr(err, 'stderr', None) or '').strip() or err}"
                print(f"::warning::PR #{number}: automatic continuation {why}")
            print(f"PR #{number}: continue: {done}: {why}.")
            rows.append(f"| #{number} | continue: {done} | {why} |")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        table = "| PR | Result | Why |\n| --- | --- | --- |\n" + "\n".join(rows) if rows else "No open pull requests."
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(f"### Triage sweep\n\n{table}\n")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
