"""The review decision index is a view of the threads, never a source of consent."""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets


MARK = "<!-- sdd-review-decisions:v1 "
HEADER = re.compile(re.escape(MARK) + r"([0-9a-f]{16}) -->\n")
LIMIT = 60000  # Leave room under GitHub's limit, even with non-ASCII excerpts.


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

    def render(self) -> str:
        lines = [f"{MARK}{self.nonce} -->", "### Review decisions",
                 f"**{len(self.entries)} outstanding** · head `{self.head[:7]}`"]
        if not self.complete:
            return "\n".join(lines[:2] + ["Incomplete or oversized index. Use inline replies."])
        if self.selectable:
            example = min(self.selectable)
            lines += [f"Code `@{self.code}` · Comment once, naming each ID: `triage: apply {example} @{self.code}`",
                      "Use `resolve` for a verified fix, or `reject` with ` -- reason` after the code."]
        for key in sorted(self.entries, key=lambda k: (k not in self.selectable, k)):
            thread, escalation, decision = self.entries[key]
            link = f"{self.url}#discussion_r{escalation['databaseId']}"
            body = "" if escalation.get("isMinimized") else escalation["body"]
            state = f"{decision} · Next: triage" if decision else "undecided · Next: maintainer"
            lines += ["", f"**[{key}]({self.url}#discussion_r{key[1:]})** · {state}",
                      f"- Recommended: {excerpt(body, 'Recommended')}",
                      f"- Evidence: {excerpt(body, 'Evidence')} ([escalation]({link}))"]
        return "\n".join(lines)
