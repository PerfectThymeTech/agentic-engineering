"""The review decision index is a view of the threads, never a source of consent."""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
from bisect import bisect_left
from typing import Callable, NamedTuple
from urllib.parse import quote


MARK = "<!-- sdd-review-decisions:v1 "
HEADER = re.compile(re.escape(MARK) + r"([0-9a-f]{16})(?: ([1-9]\d*) ([0-9T:Z-]+))?( refresh)? -->\n")
LIMIT = 60000  # Leave room under GitHub's limit, even with non-ASCII excerpts.
SUMMARY_LINKS = 120  # add-comment.max-links: 30 grouped audits link review, decision source and job.
FINDING = r"R[1-9][0-9]*F[1-9][0-9]*"
COMMAND = re.compile(rf"triage: (apply|resolve|reject)((?: (?:E[1-9][0-9]*|{FINDING})){{1,30}}) "
                     r"@([0-9a-f]{12})(?: -- ([^\r\n]+))?")
HANDOFF = re.compile(r"^Handoff (E[1-9][0-9]*): \[decision\]\((https://[^()\s]+#(?:discussion_r|issuecomment-)[0-9]+)\)"
                     r" on `([a-zA-Z0-9_./%~-]+)` at `([0-9a-f]{40})`$", re.M)


class Handoff(NamedTuple):
    entry: str
    source: str
    branch: str
    revision: str

    @property
    def key(self) -> tuple[str, str, str]:
        return self.entry, self.source, self.revision

    def line(self) -> str:
        return f"Handoff {self.entry}: [decision]({self.source}) on `{self.branch}` at `{self.revision}`"


def handoff(reply: dict) -> Handoff | None:
    """Parse only a trusted escalation's visible receipt; callers verify author and source."""
    body = reply.get("body") or ""
    if reply.get("lastEditedAt") or reply.get("isMinimized") or not body.startswith("🙋 **Escalated:**"):
        return None
    matches = HANDOFF.findall(body)
    return Handoff(*matches[0]) if len(matches) == 1 else None


def check_handoff(body: str, expected: Handoff, previous: Handoff | None = None) -> None:
    if (not expected.branch or handoff({"body": body}) != expected
            or (previous and previous.key == expected.key)
            or not re.search(r"^🙋 \*\*Escalated:\*\* \S", body)
            or not re.search(r"^\*\*Recommended:\*\* \S", body, re.M)
            or not re.search(r"^\*\*Evidence:\*\* \S", body, re.M)
            or not re.search(r"^Maintainer: [^\n]*`triage: apply`", body, re.M)):
        raise ValueError(f"{expected.entry} needs one actionable handoff for the original branch and decision.")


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


def audit_line(url: str, key: str, selected: Response) -> str:
    return (f"Decision {key}: {selected.action} by `{selected.login}` "
            f"([source]({url}#issuecomment-{selected.id}))")


def publication_safe_reason(reason: str) -> str:
    """Use the same canonical publisher rendering as review records and mirrors."""
    import spec_findings

    return spec_findings.publication_safe_text(reason)


def recheck_line(root: int, source: str) -> str:
    return f"Decision E{root}: [decision]({source})"


def completed(body: str, action: str, head: str = "", pushed: bool = False) -> bool:
    if action == "reject":
        return bool(re.match(r"Not applied: [^\s]", body))
    if not body.startswith("Applied in "):
        return False
    matching = re.search(r"^Evidence: passed on matching patch: \S", body, re.M)
    # A starting-head result predates the pushed patch; never promote it (FR-002, FR-009).
    if action == "apply" and pushed:
        return bool(matching)
    # On historical replies the branch may have moved since publication.
    if action == "apply" and not head and matching:
        return True
    proof = re.search(r"^Evidence: passed at `([0-9a-f]{12})`: \S", body, re.M)
    return bool(proof and (not head or proof[1] == head[:12]))


def check_completion(key: str, action: str, head: str, answer: dict, pushes: list[dict],
                     closures: list[dict], resolved: bool) -> None:
    if not completed(answer.get("body") or "", action, head, bool(pushes)):
        raise ValueError(f"{key} lacks a verified fix or reasoned rejection.")
    if action == "apply" and pushes and (
            not pushes[0].get("output_id") or answer.get("depends-on") != pushes[0]["output_id"]):
        raise ValueError(f"{key} must wait for the patch to land.")
    check_resolution(key, answer, closures, resolved)


def check_resolution(key: str, answer: dict, closures: list[dict], resolved: bool) -> None:
    if resolved:
        if closures:
            raise ValueError(f"{key} was already resolved.")
    elif not closures or not answer.get("output_id") or closures[0].get("depends-on") != answer["output_id"]:
        raise ValueError(f"{key} must resolve only after its verified reply.")


def check_inline_outputs(guards: list[dict], items: list[dict], *, grouped: tuple = ()) -> None:
    """Check decided handoffs and explicit rechecks against the lock job's original targets."""
    roots = {str(g["root"]) for g in guards} | {root for root, _ in grouped}
    threads = {g["thread"] for g in guards} | {thread for _, thread in grouped}
    for item in items:
        if item["type"] == "reply_to_pull_request_review_comment" and str(item.get("comment_id")) not in roots:
            raise ValueError("Reply is outside the locked review batch.")
        if item["type"] == "resolve_pull_request_review_thread" and item.get("thread_id") not in threads:
            raise ValueError("Resolution is outside the locked review batch.")
    pushes = [i for i in items if i["type"] == "push_to_pull_request_branch"]
    for guard in guards:
        key = f"E{guard['root']}"
        answers = [i for i in items if i["type"] == "reply_to_pull_request_review_comment"
                   and str(i.get("comment_id")) == str(guard["root"])]
        closures = [i for i in items if i["type"] == "resolve_pull_request_review_thread"
                    and i.get("thread_id") == guard["thread"]]
        if len(answers) != 1 or len(closures) > 1 or (guard["resolved"] and closures):
            raise ValueError(f"{key} needs one reply in the original thread; never resolve twice.")
        answer = answers[0]
        body = answer.get("body") or ""
        action = guard.get("action", "apply")
        previous = HANDOFF.fullmatch(guard.get("previous", ""))
        if not body.strip():
            raise ValueError(f"{key} needs a nonempty acknowledgment.")
        if action == "explain":
            if closures or not body.startswith(f"💬 **Explained** ([question]({guard['source']})):"):
                raise ValueError(f"{key} needs an answer linked to the question, not a resolution.")
        elif action == "reject":
            check_completion(key, action, guard["head"], answer, pushes, closures, guard["resolved"])
        elif body.startswith("🙋 **Escalated:**"):
            if closures:
                raise ValueError(f"{key} cannot resolve while blocked.")
            if action == "review":
                continue
            expected = Handoff(key, guard["source"], guard["branch"], guard["head"])
            check_handoff(body, expected, Handoff(*previous.groups()) if previous else None)
        elif previous or action == "apply" or body.startswith("Applied in "):
            if previous and recheck_line(guard["root"], guard["source"]) not in body.splitlines():
                raise ValueError(f"{key} must link the exact inline recheck decision.")
            check_completion(key, "apply", guard["head"], answer, pushes, closures, guard["resolved"])
        else:
            # Instructions may ask for an acknowledgment without a code change.
            check_resolution(key, answer, closures, guard["resolved"])


def finding_prefix(view: View, key: str) -> str:
    link = view.findings[key]["sources"][-1]
    source = audit_line(view.url, key, view.response) if view.response else "triage"
    return f"Finding {key}: [review]({link}) · `{view.branch}` at `{view.head}` · {source} · "


def check_findings(view: View, keys: list[str], items: list[dict], limit: bool) -> dict:
    """Commit to keyed lines before safe outputs. Publication and landing are checked separately."""
    summaries = [i for i in items if i["type"] == "add_comment"]
    pushes = [i for i in items if i["type"] == "push_to_pull_request_branch"]
    if len(summaries) != 1 or len(pushes) > 1 or "### Review triage: round" not in summaries[0]["body"]:
        raise ValueError("Expected one triage round summary.")
    summary = summaries[0]
    if len(re.findall(r"https?://(?=\S)", summary["body"])) > SUMMARY_LINKS:
        raise ValueError("Round summary exceeds the publisher's link limit.")
    # Seal what the publisher renders: it code-formats mentions after this check.
    lines = [line for line in publication_safe_reason(summary["body"]).splitlines() if line.startswith("Finding R")]
    if len(lines) != len(keys) or not 1 <= len(keys) <= 30:
        raise ValueError("Expected one audit per selected finding.")
    action = view.response.action if view.response else "review"
    if pushes and (action in ("resolve", "reject") or (not view.response and limit)
                   or not pushes[0].get("output_id") or summary.get("depends-on") != pushes[0]["output_id"]):
        raise ValueError("A verification-only round cannot push; a fix must land before its audit.")
    if not view.response:
        check_inline_outputs([], items, grouped=tuple((str(t["comments"][0]["databaseId"]), t["id"])
                                                     for key in keys for t in view.mirrors[key]))
    outcomes = {}
    for key in keys:
        prefix = finding_prefix(view, key)
        matches = [line for line in lines if line.startswith(prefix)]
        if len(matches) != 1:
            raise ValueError(f"{key} needs one linked summary entry.")
        line = matches[0]
        text = line[len(prefix):]
        row = view.findings[key]
        identity = {k: row[k] for k in ("sources", "roots", "review_id", "item")}
        encoded = json.dumps(identity, sort_keys=True, separators=(",", ":"))
        result = {"digest": hashlib.sha256(line.encode()).hexdigest(), "review_id": row["review_id"],
                  "finding": hashlib.sha256(encoded.encode()).hexdigest()}
        if action == "reject":
            if text != "Not applied: " + publication_safe_reason(view.response.reason):
                raise ValueError("Dismissal requires the original reason.")
            result["action"] = "dismissed"
            result["reason_digest"] = hashlib.sha256(view.response.reason.encode()).hexdigest()
        elif re.fullmatch(r"Escalated: \S.+; Maintainer: \S.+; Verify: \S.+", text):
            result["action"] = "escalated"
        else:
            proof = re.fullmatch(r"Applied in `([0-9a-f]{40})`\. Evidence: passed "
                                 r"(at `[0-9a-f]{12}`|on matching patch): (\S.+)", text)
            protected = re.search(r"(?:^|[\s`])(?:\.github/|\.agents/|AGENTS\.md\b|\.specify/assessments/)",
                                  row["item"].get("location", ""))
            if (not proof or (not view.response and (limit or protected))
                    or not re.fullmatch(r"(?:\S.+; unaffected by restored files: \S.+|"
                                        r"https://\S+/actions/runs/\d+/job/\d+; verifies: \S.+)", proof[3])
                    or (pushes and (proof[1] == view.head or proof[2] != "on matching patch"))
                    or (not pushes and (proof[1] != view.head or proof[2] != f"at `{view.head[:12]}`"))):
                raise ValueError(f"{key} needs relevant passing evidence or an original-branch handoff.")
            result.update(action="fixed", commit=proof[1], pushed=bool(pushes))
        for thread in view.mirrors[key]:
            root = thread["comments"][0]["databaseId"]
            replies = [i for i in items if i["type"] == "reply_to_pull_request_review_comment"
                       and str(i.get("comment_id")) == str(root)]
            resolves = [i for i in items if i["type"] == "resolve_pull_request_review_thread"
                        and i.get("thread_id") == thread["id"]]
            if (len(replies) != 1 or len(resolves) > 1
                    or line not in publication_safe_reason(replies[0]["body"]).splitlines()):
                raise ValueError(f"{key} needs a matching audit in the real thread.")
            if result["action"] == "escalated":
                if resolves or not replies[0]["body"].startswith("🙋 **Escalated:**"):
                    raise ValueError("An escalation cannot resolve its mirror.")
            else:
                check_completion(key, "reject" if action == "reject" else "apply", view.head,
                                 replies[0], pushes, resolves, thread["isResolved"])
        outcomes[key] = result
    if pushes and not any(r["action"] == "fixed" for r in outcomes.values()):
        raise ValueError("An escalation-only round cannot push.")
    return outcomes


def check_outputs(view: View, selected: Response, items: list[dict], guards: list[dict] | None = None) -> None:
    """Require a source-linked safe-output reply before resolving any grouped thread."""
    replies = [i for i in items if i["type"] == "reply_to_pull_request_review_comment"]
    resolves = [i for i in items if i["type"] == "resolve_pull_request_review_thread"]
    pushes = [i for i in items if i["type"] == "push_to_pull_request_branch"]
    if len(replies) > 30 or len(resolves) > 30:
        raise ValueError("Round exceeds the review safe-output limit.")
    if selected.action == "resolve" and (pushes or guards):
        raise ValueError("Grouped resolve verifies the existing head; it cannot share edits or push.")
    targets = tuple((str(t["comments"][0]["databaseId"]), t["id"]) for key in selected.ids
                    for t in (view.mirrors[key] if key in view.findings else [view.entries[key][0]]))
    check_inline_outputs(guards or [], items, grouped=targets)
    for key, (thread, _, pending) in view.entries.items():
        answers = [i for i in replies if str(i.get("comment_id")) == key[1:]]
        closures = [i for i in resolves if i.get("thread_id") == thread["id"]]
        if key not in selected.ids:
            if pending in ("", "resolution pending", "handoff") and (answers or closures):
                raise ValueError(f"{key} was not selected.")
            continue
        if len(answers) != 1 or len(closures) > 1:
            raise ValueError(f"{key} needs exactly one audit reply and at most one resolution.")
        answer = answers[0]
        body = answer.get("body") or ""
        if audit_line(view.url, key, selected) not in body.splitlines():
            raise ValueError(f"{key} is missing its original decision link.")
        if selected.action != "reject" and body.startswith("🙋 **Escalated:**") and not closures:
            check_handoff(body, Handoff(key, f"{view.url}#issuecomment-{selected.id}", view.branch, view.head))
            continue
        check_completion(key, selected.action, view.head, answer, pushes, closures, thread["isResolved"])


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
    def __init__(self, repo: str, pr: dict, timeline: list[dict], entries: list[tuple],
                 findings: dict | None = None, threads: list[dict] | None = None):
        self.repo, self.number, self.head = repo, pr["number"], pr["head"]["sha"]
        self.branch = quote(pr["head"].get("ref") or "")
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
        self.refusal = ""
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
        self.findings = {}
        self.mirrors = {}
        by_root = {t["comments"][0].get("databaseId"): t for t in threads or []}
        used = set()
        for key, row in (findings or {}).items():
            if row["item"]["intent"] != "change":
                continue
            self.findings[key] = row
            self.mirrors[key] = []
            self.selectable.add(key)
            for root in row["roots"]:
                alias = f"E{root}"
                if root in used or root not in by_root:
                    self.complete = False
                    continue
                used.add(root)
                self.mirrors[key].append(by_root[root])
                if alias in self.entries and alias not in self.selectable:
                    self.selectable.discard(key)
                self.selectable.discard(alias)
                self.entries.pop(alias, None)
        data = [repo, self.number, self.head, pr["head"].get("ref"), self.entries]
        if self.findings:
            projection = {key: {field: row[field] for field in ("item", "sources", "roots", "review_id", "handoff")
                                if field in row} for key, row in self.findings.items()}
            data.extend([projection, self.mirrors])
        context = json.dumps(data, sort_keys=True, separators=(",", ":"))
        self.digest = hashlib.sha256(context.encode()).hexdigest()
        if len(self.render().encode()) > LIMIT:
            self.complete = False
        if not self.complete:
            self.selectable.clear()

    @property
    def code(self) -> str:
        return hashlib.sha256((self.nonce + self.digest).encode()).hexdigest()[:12]

    def choose(self, timeline: list[dict], decides: Callable[[str], bool]) -> Response | None:
        """Only the original response grants authority. A stored claim can narrow, never expand it.
        When nothing is selected, `refusal` names the first failed check (grouped-status contract)."""
        self.refusal = "selection_missing"
        if not self.index or not self.issued or not self.selectable or self.index.get("minimized"):
            return None
        candidates = []
        for c in timeline:
            user = c.get("user") or {}
            if (c.get("event") != "commented" or user.get("type") != "User" or not user.get("login")
                    or (c.get("created_at") or "") <= self.issued or not (c.get("body") or "").startswith("triage:")):
                continue
            candidates.append(c)
        # Check newest first. Only a confirmed denial permits looking further back.
        # At the winning timestamp check every competing author before accepting.
        latest = None
        for c in sorted(candidates, key=lambda item: item["created_at"], reverse=True):
            if latest and c["created_at"] < latest["created_at"]:
                break
            if decides(c["user"]["login"]):
                if latest:
                    self.refusal = "selection_ambiguous"
                    return None
                latest = c
        winner = parse(latest) if latest else None
        if not winner:
            return None
        if winner.code != self.code or not self.selectable.issuperset(winner.ids):
            self.refusal = "selection_changed"
            return None
        if sum(max(1, len(self.mirrors.get(k, []))) for k in winner.ids) > 30:
            # Like a command over 30 IDs, a selection over 30 threads is no eligible response.
            self.refusal = "selection_missing"
            return None
        if self.claim:
            if self.issued < self.index["created_at"]:
                self.refusal = "claim_mismatch"
                return None
            if self.claim != winner.id:
                self.refusal = "response_mismatch"
                return None
            if winner.created > self.index["updated_at"]:
                self.refusal = "claim_mismatch"
                return None
            self.response = winner
        if self.render() != self.index["body"]:
            self.response = None
            self.refusal = "selection_changed"
            return None
        self.refusal = ""
        return winner

    def rotate(self, notice: bool) -> None:
        self.nonce = secrets.token_hex(8)
        self.claim = self.response = None
        self.notice = notice

    def render(self) -> str:
        """Resolved-thread markers never cost an index that fit without them its entries (#261)."""
        text = self._text()
        if len(text.encode()) <= LIMIT:
            return text
        unmarked = self._text(mark=False)
        if len(unmarked.encode()) > LIMIT:
            return unmarked  # Already oversized without markers: __init__ keeps the inline-only fallback.
        # Shorten marked entries' excerpts to the longest common length that fits, else drop the markers.
        fitting = bisect_left(range(140), True, key=lambda length: len(self._text(length).encode()) > LIMIT)
        return self._text(fitting - 1) if fitting else unmarked

    def _text(self, length: int | None = None, mark: bool = True) -> str:
        claim = f" {self.claim} {self.issued}" if self.claim else ""
        lines = [f"{MARK}{self.nonce}{claim}{' refresh' if self.notice else ''} -->", "### Review decisions",
                 f"**{len(self.entries) + len(self.findings)} outstanding** · head `{self.head[:7]}`"]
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
        for key, row in sorted(self.findings.items()):
            item = row["item"]
            links = " ".join(f"[inline]({self.url}#discussion_r{root})" for root in row["roots"])
            state = "Next: triage"
            if row.get("handoff"):
                state = f"[handoff]({self.url}#issuecomment-{row['handoff']}) · Next: maintainer"
            if key in claimed:
                state = f"{self.response.action} requested · Next: triage"
            location = item.get("location") or item["requirement"]
            lines += ["", f"**[{key}]({row['sources'][-1]})** · {item['severity']} · {state} {links}".rstrip(),
                      "- " + excerpt(f"Finding: {location} — {item['rationale']}", "Finding")]

        def triage_next(key):
            return key in claimed or self.entries[key][2] not in ("", "resolution pending", "handoff")

        for key in sorted(self.entries, key=lambda k: (triage_next(k), k)):
            thread, escalation, decision = self.entries[key]
            link = f"{self.url}#discussion_r{escalation['databaseId']}"
            body = "" if escalation.get("isMinimized") else escalation["body"]
            marked = mark and not decision and thread["isResolved"] and key not in claimed
            hidden = "resolved on GitHub, not a decision · " if marked else ""
            shown = length if marked else None
            state = f"{decision} · Next: triage" if decision else f"undecided · {hidden}Next: maintainer"
            extra = ""
            if key in claimed:
                state = f"{self.response.action} requested · Next: triage"
            elif decision == "handoff":
                blocked = thread["handoff"]
                state = (f"[handoff]({link}) · [decision]({blocked.source}) blocked on "
                         f"`{blocked.branch}` at `{blocked.revision[:7]}` · Next: maintainer")
                extra = "- After the fix lands, reply `triage: apply` in the original thread."
            elif decision == "resolution pending":
                receipt = f"{self.url}#discussion_r{thread['completed_reply']}"
                state = f"[{thread['completed_action']} recorded]({receipt}), resolution pending · Next: maintainer"
            lines += ["", f"**[{key}]({self.url}#discussion_r{key[1:]})** · {state}",
                      f"- Recommended: {excerpt(body, 'Recommended')[:shown]}",
                      f"- Evidence: {excerpt(body, 'Evidence')[:shown]} ([escalation]({link}))"]
            if extra:
                lines.append(extra)
        return "\n".join(lines)
