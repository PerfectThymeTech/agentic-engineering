"""The review decision index is a view of the threads, never a source of consent."""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
from typing import Callable, NamedTuple


MARK = "<!-- sdd-review-decisions:v1 "
HEADER = re.compile(re.escape(MARK) + r"([0-9a-f]{16})(?: ([1-9]\d*) ([0-9T:Z-]+))?( refresh)? -->\n")
LIMIT = 60000  # Leave room under GitHub's limit, even with non-ASCII excerpts.
COMMAND = re.compile(r"triage: (apply|resolve|reject)((?: E[1-9][0-9]*){1,30}) @([0-9a-f]{12})(?: -- ([^\r\n]+))?")


class Response(NamedTuple):
    id: int
    login: str
    created: str
    action: str
    ids: tuple[str, ...]
    code: str
    reason: str


def parse(c: dict) -> Response | None:
    match = COMMAND.fullmatch(c.get("body") or "")
    if (not match or not c.get("id") or not c.get("created_at") or c.get("minimized")
            or c.get("updated_at") != c["created_at"] or c.get("performed_via_github_app")
            or (c.get("user") or {}).get("type") != "User" or not c["user"].get("login")):
        return None
    action, targets, code, reason = match.groups()
    ids = tuple(targets.split())
    if len(set(ids)) != len(ids) or (action == "reject") != (reason is not None) or (reason and not reason.strip()):
        return None
    return Response(c["id"], c["user"]["login"], c["created_at"], action, ids, code, (reason or "").strip())


def excerpt(body: str, label: str) -> str:
    match = re.search(rf"^\s*(?:[-*] )?\**{label}\**\s*:\**\s*([^\n]+)", body, re.I | re.M)
    if not match:
        return "see linked escalation"
    # Don't turn quoted review text into mentions, links, markup or commands.
    text = re.sub(r"https?://\S+", "", match[1], flags=re.I)
    text = " ".join(re.sub(r"[^\w .,;:()/+-]", " ", text).split())
    return text[:140] or "see linked escalation"


def index_comments(timeline: list[dict]) -> list[dict]:
    return [c for c in timeline if c.get("event") == "commented"
            and (c.get("user") or {}).get("type") == "Bot"
            and c["user"].get("login") == "github-actions[bot]"
            and (c.get("body") or "").startswith(MARK)]


class View:
    def __init__(self, repo: str, pr: dict, timeline: list[dict], entries: list[tuple]):
        self.repo, self.number, self.head = repo, pr["number"], pr["head"]["sha"]
        self.url = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{repo}/pull/{self.number}"
        indexes = index_comments(timeline)
        if len(indexes) > 1:
            raise ValueError("multiple decision indexes; use inline replies until reconciled")
        self.index = indexes[0] if indexes else None
        body = self.index["body"] if self.index else ""
        header = HEADER.match(body)
        self.nonce = header[1] if header else secrets.token_hex(8)
        self.claim = int(header[2]) if header and header[2] else None
        self.issued = header[3] if self.claim else (self.index or {}).get("updated_at", "")
        self.notice = bool(header and header[4])
        self.response = None
        self.entries = {}
        self.selectable = set()
        self.complete = bool(re.fullmatch("[0-9a-f]{40}", self.head))
        for thread, escalation, decision in entries:
            root = thread["comments"][0].get("databaseId")
            key = f"E{root}"
            if (key in self.entries or not root or not thread.get("id") or not escalation.get("databaseId")
                    or any(not c.get("databaseId") or not c.get("createdAt") or c.get("body") is None
                           for c in thread["comments"])):
                self.complete = False
                continue
            self.entries[key] = (thread, escalation, decision)
            if not decision:
                self.selectable.add(key)
        context = json.dumps([repo, self.number, self.head, pr["head"].get("ref"), self.entries],
                             sort_keys=True, separators=(",", ":"))
        self.digest = hashlib.sha256(context.encode()).hexdigest()
        if len(self.render().encode()) > LIMIT:
            self.complete = False
        if not self.complete:
            self.selectable.clear()

    @property
    def code(self) -> str:
        return hashlib.sha256((self.nonce + self.digest).encode()).hexdigest()[:12]

    def choose(self, timeline: list[dict], decides: Callable[[str], bool]) -> Response | None:
        """Only the original response grants authority. A stored claim can narrow, never expand it."""
        if not self.index or not self.issued or not self.selectable or self.index.get("minimized"):
            return None
        candidates = []
        for c in timeline:
            user = c.get("user") or {}
            if (c.get("event") != "commented" or user.get("type") != "User" or not user.get("login")
                    or (c.get("created_at") or "") <= self.issued or not (c.get("body") or "").startswith("triage:")
                    or not decides(user["login"])):
                continue
            candidates.append(c)
        if not candidates:
            return None
        newest = max(c["created_at"] for c in candidates)
        latest = [c for c in candidates if c["created_at"] == newest]
        winner = parse(latest[0]) if len(latest) == 1 else None
        if (not winner or winner.code != self.code or not self.selectable.issuperset(winner.ids)
                or (self.claim and self.claim != winner.id)):
            return None
        if self.claim:
            self.response = winner
        if self.render() != self.index["body"]:
            self.response = None
            return None
        return winner

    def rotate(self, notice: bool) -> None:
        self.nonce = secrets.token_hex(8)
        self.claim = self.response = None
        self.notice = notice

    def render(self) -> str:
        claim = f" {self.claim} {self.issued}" if self.claim else ""
        lines = [f"{MARK}{self.nonce}{claim}{' refresh' if self.notice else ''} -->", "### Review decisions",
                 f"**{len(self.entries)} outstanding** · head `{self.head[:7]}`"]
        if not self.complete:
            return "\n".join(lines[:2] + ["Incomplete or oversized index. Use inline replies."])
        if self.claim:
            lines.append(f"[Grouped response]({self.url}#issuecomment-{self.claim}) awaiting verification.")
        elif self.selectable:
            example = min(self.selectable)
            lines += [f"Code `@{self.code}` · Comment once, naming each ID: `triage: apply {example} @{self.code}`",
                      "Use `resolve` for a verified fix, or `reject` with ` -- reason` after the code."]
            if self.notice:
                lines.append("Previous selection no longer applies. Review the current entries and use the new code.")
        claimed = set(self.response.ids) if self.response else set()
        for key in sorted(self.entries, key=lambda k: (k not in self.selectable or k in claimed, k)):
            thread, escalation, decision = self.entries[key]
            link = f"{self.url}#discussion_r{escalation['databaseId']}"
            body = "" if escalation.get("isMinimized") else escalation["body"]
            state = f"{decision} · Next: triage" if decision else "undecided · Next: maintainer"
            if key in claimed:
                state = f"{self.response.action} requested · Next: triage"
            lines += ["", f"**[{key}]({self.url}#discussion_r{key[1:]})** · {state}",
                      f"- Recommended: {excerpt(body, 'Recommended')}",
                      f"- Evidence: {excerpt(body, 'Evidence')} ([escalation]({link}))"]
        return "\n".join(lines)
