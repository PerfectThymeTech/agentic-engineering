#!/usr/bin/env python3
"""Whether a completed Copilot code review covers a pull request's head.

A review covers the head when nothing reviewable changed since: the head's tree
equals the clean merge of the reviewed commit and the merge base, except for
bookkeeping in the pull request's own feature ledger. Anything that can't be
read or compared means that a review is required.
"""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import triage_sweep as sweep  # noqa: E402  (tooling/ci, next to this script)

SHA = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
# Copilot posts its failures as ordinary COMMENTED reviews.
REVIEW_ERROR = re.compile(r"^\W*copilot encountered an error and was unable to review", re.I | re.M)
LEDGER = re.compile(r"specs/[0-9]+-[^/]+/gates\.md")
BOOKKEEPING = frozenset({"clarify_rounds", "analyze_passes", "converge_passes", "converge_gap_passes",
                         "review_rounds", "updated"})
FRONT_MATTER = re.compile(r"---\n(.*?)\n---\n(.*)", re.DOTALL)
# HISTORY_ENTRY_RE of gates.py, copied: the checked-out gates.py is the pull request's own.
HISTORY_ENTRY = re.compile(r"- \d{4}-\d{2}-\d{2} — (.+)")
SHOWN_PATHS = 3


@dataclass(frozen=True)
class Coverage:
    reviewed: str
    reason: str

    @property
    def covered(self) -> bool:
        return not self.reason


def completed_review(reviews: list[dict]) -> dict | None:
    """The latest review that Copilot completed and nobody dismissed."""
    completed = [r for r in reviews
                 if (r.get("user") or {}).get("login") in sweep.COPILOT_REVIEWERS and r["user"].get("type") == "Bot"
                 and r.get("state") in ("COMMENTED", "APPROVED")
                 and not REVIEW_ERROR.search(r.get("body") or "")
                 and SHA.fullmatch(r.get("commit_id") or "") and r.get("submitted_at")]
    return max(completed, key=lambda r: r["submitted_at"], default=None)


def _git(*args: str) -> str:
    """Exact output: no newline translation, and undecodable content is an error."""
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout.decode("utf-8")


def bookkeeping_only(old: str, new: str) -> bool:
    """Whether a ledger changed only its counters, its date and appended History entries."""
    before, after = FRONT_MATTER.fullmatch(old), FRONT_MATTER.fullmatch(new)
    if not before or not after:
        return False
    fields, changed = before[1].splitlines(), after[1].splitlines()
    if len(fields) != len(changed):
        return False
    for was, now in zip(fields, changed):
        key = was.partition(":")[0]
        if was != now and (key != now.partition(":")[0] or key not in BOOKKEEPING):
            return False
    body, added = before[2], after[2][len(before[2]):]
    if not after[2].startswith(body):
        return False
    return not added or (body.rpartition("\n## ")[2].startswith("History\n") and body.endswith("\n")
                         and all(HISTORY_ENTRY.fullmatch(line) for line in added.splitlines()))


def _material_changes(reviewed: str, base: str, head: str) -> list[str]:
    """The paths that changed since the review, other than through the base branch."""
    fork = _git("merge-base", base, head).strip()
    # Exits non-zero on a conflict: its resolution in the head was never reviewed.
    expected = _git("merge-tree", "--write-tree", reviewed, fork).strip()
    raw = _git("diff-tree", "-r", "-z", "--raw", "--no-renames", expected, f"{head}^{{tree}}").split("\0")[:-1]
    changes = list(zip(raw[::2], raw[1::2]))
    if len(changes) == 1:
        (meta, path), = changes
        old_mode, mode, old, new, status = meta.removeprefix(":").split(" ")
        if status == "M" and old_mode == mode and LEDGER.fullmatch(path):
            own = {"/".join(p.split("/")[:2]) for p in
                   _git("diff-tree", "-r", "-z", "--name-only", "--no-renames", fork, head).split("\0")
                   if p.startswith("specs/") and p.count("/") > 1}
            if own == {path.rpartition("/")[0]} and bookkeeping_only(_git("cat-file", "blob", old),
                                                                     _git("cat-file", "blob", new)):
                return []
    return [path for _, path in changes]


def coverage(reviews: list[dict], base: str, head: str) -> Coverage:
    """Whether the latest completed review covers `head`; `base` is the fetched tip of the base branch."""
    review = completed_review(reviews)
    if review is None:
        return Coverage("", "no completed Copilot review")
    reviewed = review["commit_id"]
    since = f"the last completed review covers `{reviewed[:7]}`, and "
    try:
        changed = _material_changes(reviewed, base, head)
    except (subprocess.CalledProcessError, OSError, ValueError):
        return Coverage(reviewed, since + "the changes since can't be compared (a merge conflict or a missing commit)")
    if not changed:
        return Coverage(reviewed, "")
    shown = ", ".join(f"`{re.sub(r'[^ -_a-~]', '?', path)}`" for path in changed[:SHOWN_PATHS])
    more = f" and {len(changed) - SHOWN_PATHS} more" if len(changed) > SHOWN_PATHS else ""
    return Coverage(reviewed, f"{since}{shown}{more} changed since")
