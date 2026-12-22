"""Pure review policy for snapshots supplied by the trusted SDD collector."""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import secrets
import subprocess
import sys
import zipfile
from collections.abc import Callable
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote

FINDING_FIELDS = {"id", "severity", "intent", "disposition", "location", "requirement", "rationale", "prior_id"}
WORKFLOW = ".github/workflows/sdd-spec-review.lock.yml"
TRIAGE = ".github/workflows/sdd-review-triage.lock.yml"
BOT = "github-actions[bot]"
REQUEST_MARKER = "<!-- sdd-spec-request-v1 -->\n"
OUTSTANDING_VERSION = 1
HISTORY_RECOVERY = (
    "Cannot establish complete review history. Maintainer: restore original authenticated "
    "publication evidence (source reviews, receipts, inline mirrors and complete finding and disposition history). "
    "A fresh review cannot replace missing history. If restoration is impossible, keep the PR blocked."
)


class InvalidReview(ValueError):
    """A fixed diagnostic safe to show in the required check."""


class IncompleteHistory(InvalidReview):
    """A new review cannot establish the missing publication history."""

    @staticmethod
    def diagnostic(missing: str) -> str:
        if missing == "run":
            return f"Maintainer: restore access to the retained publishing run and its evidence. {HISTORY_RECOVERY}"
        if missing in ("mirror", "closure", "publication"):
            return f"Retained {missing} evidence is unavailable or changed. {HISTORY_RECOVERY}"
        return HISTORY_RECOVERY

    def __init__(self, missing: str = ""):
        self.missing = missing
        super().__init__(self.diagnostic(missing))


class PendingReview(InvalidReview):
    """The coordinator is waiting for an explicit failing gate."""


def require_installation(root: Path) -> None:
    """Check the v1 entry points in one trusted checkout. CI verifies exact lock generation."""
    required = {
        "tooling/ci/spec_findings.py": ('os.environ.get("SDD_SPEC_FINDINGS")', "sdd-spec-findings-v1"),
        "tooling/ci/sdd_gates.py": ('os.environ.get("SDD_SPEC_FINDINGS")', "snapshot_review("),
        "tooling/ci/triage_sweep.py": ('os.environ.get("SDD_SPEC_FINDINGS")', "trusted_checkout("),
        "tooling/ci/triage_decisions.py": ("def check_findings(", "def finding_prefix("),
        ".github/workflows/sdd-gates.yml": ("sdd-spec-findings-v1", "TRUSTED_REVISION"),
        ".github/workflows/sdd-triage-sweep.yml": ("--coordinate-review", "--sweep-one"),
    }
    for lock, guard in ((WORKFLOW, "Validate spec proposal"), (TRIAGE, "--verify-decisions")):
        required[lock] = required[lock.removesuffix(".lock.yml") + ".md"] = (
            "sdd-spec-request-v1", "process.env.SDD_SPEC_FINDINGS", guard)
    for path, markers in required.items():
        file = root / path
        if file.is_file() and not file.is_symlink():
            text = file.read_text(encoding="utf-8")
            if path.startswith(".github/"):
                text = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
                markers += ("SDD_SPEC_FINDINGS: ${{ vars.SDD_SPEC_FINDINGS }}", "AGENTIC_WORKFLOWS: ${{ vars.AGENTIC_WORKFLOWS }}")
            if all(marker in text for marker in markers):
                continue
        raise InvalidReview(f"Restore compatible {path} on the default branch and refresh the PR")


def require_current(revision: str) -> None:
    if (os.environ.get("AGENTIC_WORKFLOWS") != "on" or os.environ.get("SDD_SPEC_FINDINGS") != "on"
            or not re.fullmatch("[0-9a-f]{40}", revision)
            or api("git/ref/heads/" + quote(os.environ["DEFAULT_BRANCH"]))["object"]["sha"] != revision):
        raise InvalidReview("Refresh the trusted checkout from the current default branch")


def in_scope(*, enabled: bool, draft: bool, exempt: bool, owned: bool) -> bool:
    return enabled and owned and not draft and not exempt


def _unique_object(pairs: list[tuple]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise InvalidReview("Duplicate JSON key")
        result[key] = value
    return result


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def publication_safe_text(text: str) -> str:
    """Apply the pinned publisher's inert-mention rendering outside Markdown code spans."""
    if "@" not in text:
        return text
    mention = re.compile(
        r"(?<![A-Za-z0-9])@[A-Za-z0-9](?:[A-Za-z0-9_-]{0,37}[A-Za-z0-9])?(?:/[A-Za-z0-9._-]+)?"
    )
    used = {len(run) for run in re.findall(r"`+", text)}
    delimiter = next(("`" * n for n in range(1, 17) if n not in used), "")

    def wrap(match):
        if not delimiter:
            return f"<code>{match[0]}</code>"
        before = " " if match.start() and text[match.start() - 1] == "`" else ""
        after = " " if text[match.end():match.end() + 1] == "`" else ""
        return f"{before}{delimiter}{match[0]}{delimiter}{after}"

    rendered = []

    def render_plain(start, end):
        for match in mention.finditer(text, start, end):
            rendered.extend((text[start:match.start()], wrap(match)))
            start = match.end()
        rendered.append(text[start:end])

    def render_inline(start, end):
        # Pair equal-length runs; an unmatched opener must not hide later spans.
        runs = list(re.compile(r"`+").finditer(text, start, end))
        following, closes = {}, {}
        for run in reversed(runs):
            size = len(run[0])
            if size in following:
                closes[run.start()] = following[size]
            following[size] = run.end()
        plain = start
        for run in runs:
            if run.start() >= plain and run.start() in closes:
                render_plain(plain, run.start())
                plain = closes[run.start()]
                rendered.append(text[run.start():plain])
        render_plain(plain, end)

    position, fence = 0, None
    for line in re.finditer(r"^ {0,3}(`{3,}|~{3,})([^\n]*)\n?", text, re.M):
        if fence is None:
            if line[1][0] == "`" and "`" in line[2]:
                continue
            render_inline(position, line.start())
            position, fence = line.start(), line[1]
        elif line[1].startswith(fence) and not line[2].strip():
            rendered.append(text[position:line.end()])
            position, fence = line.end(), None
    if fence:
        rendered.append(text[position:])
    else:
        render_inline(position, len(text))
    return "".join(rendered)


def _positive(value: object) -> bool:
    return type(value) is int and value > 0


def parse_record(body: str) -> dict:
    """Read the single visible v1 record; neither verdict can override the finding list."""
    if not isinstance(body, str) or len(body) > 65_000:
        raise InvalidReview("Missing or oversized review body")
    match = re.fullmatch(r"\*\*(Conformant|Changes requested)\*\*\n+```sdd-review-v1\n(.*?)\n```\s*",
                         body.replace("\r\n", "\n"), re.DOTALL)
    if not match:
        raise InvalidReview("Expected one complete sdd-review-v1 record")
    record = json.loads(match[2], object_pairs_hook=_unique_object)
    if (not isinstance(record, dict) or set(record) != {"version", "verdict", "count", "findings"}
            or type(record["version"]) is not int or record["version"] != 1
            or not isinstance(record["findings"], list) or type(record["count"]) is not int
            or record["count"] != len(record["findings"])):
        raise InvalidReview("Invalid review version, count or finding list")

    seen = set()
    required = False
    for item in record["findings"]:
        if not isinstance(item, dict) or item.keys() - FINDING_FIELDS:
            raise InvalidReview("Invalid finding")
        key = item.get("id")
        if not isinstance(key, str) or not re.fullmatch(r"F[1-9][0-9]*", key) or key in seen:
            raise InvalidReview("Invalid or duplicate finding ID")
        seen.add(key)
        references = item.keys() & {"location", "requirement"}
        if (not references or not all(_text(item[field]) for field in references)
                or not _text(item.get("rationale"))
                or item.get("severity") not in ("BLOCKING", "MAJOR", "MINOR")):
            raise InvalidReview("Invalid finding severity, location or rationale")
        if "prior_id" in item and (item.get("intent") != "change" or not isinstance(item["prior_id"], str)
                                   or not re.fullmatch(r"R[1-9][0-9]*F[1-9][0-9]*", item["prior_id"])):
            raise InvalidReview("Invalid prior finding ID")
        if item.get("intent") == "change" and item.get("disposition") == "open":
            required = True
        elif not (item.get("intent") == "advice" and item["severity"] == "MINOR"
                  and item.get("disposition") == "advisory"):
            raise InvalidReview("Inconsistent finding intent, severity or disposition")
    expected = ("Changes requested", "changes-requested") if required else ("Conformant", "conformant")
    if (match[1], record["verdict"]) != expected:
        raise InvalidReview("Verdict disagrees with the finding list")
    for item in record["findings"]:
        for field in ("location", "requirement", "rationale"):
            if field in item:
                item[field] = publication_safe_text(item[field])
    return record


def _excerpt(text: str) -> str:
    # One plain-text row, never a mention, Markdown link or Actions command.
    text = re.sub(r"https?://\S+", "", text, flags=re.I)
    return " ".join(re.sub(r"[^\w .,;()+/-]|_", " ", text).split())[:160]


def digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def change_digest(item: dict) -> str:
    return digest({k: item.get(k) for k in ("intent", "severity", "location", "requirement", "rationale")})


def finding_digest(row: dict) -> str:
    return digest({key: row[key] for key in ("sources", "roots", "review_id", "item")})


def _review_source_url(url: str, pr: int, review_id: int) -> bool:
    return bool(re.search(rf"/pull/{pr}#pullrequestreview-{review_id}\Z", url))


def _seal_outstanding(target: dict, request_id: str, predecessor: str | None, findings: list[dict],
                      coverage: list[dict] | None = None, closures: list[dict] | None = None) -> dict:
    if (not isinstance(target, dict) or not _positive(target.get("repository_id")) or not _positive(target.get("pr"))
            or not _text(target.get("branch")) or not re.fullmatch("[0-9a-f]{40}", target.get("head", ""))
            or not _text(request_id) or (predecessor is not None
                                         and not re.fullmatch("[0-9a-f]{64}", predecessor))):
        raise InvalidReview("Invalid outstanding-finding record binding")
    payload = {"version": OUTSTANDING_VERSION, "complete": True, "repository_id": target["repository_id"],
               "pr": target["pr"], "target": target, "request_id": request_id, "predecessor": predecessor,
               "count": len(findings), "findings": findings, "coverage": coverage or [], "closures": closures or []}
    return {**payload, "sha256": digest(payload)}


def make_outstanding_record(target: dict, request_id: str, predecessor: str | None, findings: dict,
                            coverage: list[dict] | None = None, closures: list[dict] | None = None) -> dict:
    """Persist only unresolved changes whose current source has a verified receipt."""
    items = []
    for key, row in sorted(findings.items()):
        item = row.get("item")
        if (isinstance(item, dict) and item.get("intent") == "advice"
                and item.get("severity") == "MINOR" and item.get("disposition") == "advisory"):
            continue
        source_target = row.get("target")
        source_request = row.get("request_id")
        receipt = row.get("receipt")
        review_id = row.get("review_id")
        sources = row.get("sources")
        if (not isinstance(key, str) or not re.fullmatch(r"R[1-9][0-9]*F[1-9][0-9]*", key)
                or not isinstance(item, dict) or item.get("intent") != "change" or item.get("disposition") != "open"
                or not isinstance(source_target, dict) or source_target.get("repository_id") != target.get("repository_id")
                or source_target.get("pr") != target.get("pr") or not _text(source_request)
                or not _positive(review_id) or not isinstance(receipt, dict)
                or receipt.get("review_id") != review_id or receipt.get("request_id") != source_request
                or receipt.get("target") != source_target
                or not re.fullmatch("[0-9a-f]{64}", receipt.get("sha256", ""))
                or not isinstance(sources, list) or not sources or not _text(sources[-1])
                or not _review_source_url(sources[-1], target["pr"], review_id)):
            raise InvalidReview("Outstanding finding lacks a verified publication receipt")
        items.append({"id": key, "item": item, "source_review_id": review_id, "source_url": sources[-1],
                      "source_target": source_target, "source_request_id": source_request,
                      "receipt": {"review_id": review_id, "request_id": source_request,
                                  "target": source_target, "sha256": receipt["sha256"]},
                      "item_sha256": change_digest(item), "mirrors": row.get("mirrors", [])})
    return _seal_outstanding(target, request_id, predecessor, items, coverage, closures)


def validate_outstanding_record(record: dict, target: dict, request_id: str) -> dict:
    """Validate schema, binding, completeness, count, digest and every source receipt link."""
    fields = {"version", "complete", "repository_id", "pr", "target", "request_id", "predecessor", "count",
              "findings", "coverage", "closures", "sha256"}
    if (not isinstance(record, dict) or set(record) != fields
            or record.get("version") != OUTSTANDING_VERSION
            or record.get("complete") is not True or record.get("repository_id") != target.get("repository_id")
            or record.get("pr") != target.get("pr") or record.get("target") != target
            or record.get("request_id") != request_id or type(record.get("count")) is not int
            or not isinstance(record.get("findings"), list) or record["count"] != len(record["findings"])
            or (record.get("predecessor") is not None
                and not re.fullmatch("[0-9a-f]{64}", record["predecessor"]))):
        raise InvalidReview("Missing or incomplete outstanding-finding record")
    payload = {key: value for key, value in record.items() if key != "sha256"}
    if not re.fullmatch("[0-9a-f]{64}", record.get("sha256", "")) or digest(payload) != record["sha256"]:
        raise InvalidReview("Outstanding-finding record digest mismatch")
    coverage = record["coverage"]
    if not isinstance(coverage, list):
        raise InvalidReview("Invalid publication coverage")
    covered = set()
    for entry in coverage:
        if (not isinstance(entry, dict) or set(entry) != {"run", "attempt", "review", "sha256"}
                or not all(_positive(entry.get(k)) for k in ("run", "attempt", "review"))
                or not isinstance(entry.get("sha256"), str)
                or not re.fullmatch("[0-9a-f]{64}", entry["sha256"])
                or (entry["run"], entry["attempt"]) in covered):
            raise InvalidReview("Invalid publication coverage")
        covered.add((entry["run"], entry["attempt"]))
    seen = set()
    for row in record["findings"]:
        if (not isinstance(row, dict)
                or set(row) != {"id", "item", "source_review_id", "source_url", "source_target",
                                "source_request_id", "receipt", "item_sha256", "mirrors"}
                or not isinstance(row.get("id"), str)
                or not re.fullmatch(r"R[1-9][0-9]*F[1-9][0-9]*", row["id"])
                or row["id"] in seen or not isinstance(row.get("item"), dict)
                or row["item"].get("intent") != "change" or row["item"].get("disposition") != "open"
                or not _positive(row.get("source_review_id"))
                or not _text(row.get("source_request_id"))
                or not isinstance(row.get("source_target"), dict)
                or row["source_target"].get("repository_id") != record["repository_id"]
                or row["source_target"].get("pr") != record["pr"]
                or not isinstance(row.get("source_url"), str)
                or not _review_source_url(row["source_url"], record["pr"], row["source_review_id"])
                or not isinstance(row.get("receipt"), dict)
                or set(row["receipt"]) != {"review_id", "request_id", "target", "sha256"}
                or row["receipt"].get("review_id") != row["source_review_id"]
                or row["receipt"].get("request_id") != row["source_request_id"]
                or row["receipt"].get("target") != row["source_target"]
                or not re.fullmatch("[0-9a-f]{64}", row["receipt"].get("sha256", ""))
                or row.get("item_sha256") != change_digest(row["item"])
                or not isinstance(row.get("mirrors"), list)):
            raise InvalidReview("Invalid outstanding finding or publication provenance")
        mirror_roots = set()
        for mirror in row["mirrors"]:
            if (not isinstance(mirror, dict) or set(mirror) != {"review_id", "root", "sha256"}
                    or not _positive(mirror.get("review_id")) or not _positive(mirror.get("root"))
                    or mirror["root"] in mirror_roots
                    or not isinstance(mirror.get("sha256"), str)
                    or not re.fullmatch("[0-9a-f]{64}", mirror["sha256"])):
                raise InvalidReview("Invalid retained mirror evidence")
            mirror_roots.add(mirror["root"])
        seen.add(row["id"])
    closures = record["closures"]
    if not isinstance(closures, list):
        raise InvalidReview("Invalid closure history")
    closure_ids = set()
    for closure in closures:
        action = closure.get("action") if isinstance(closure, dict) else None
        expected = ({"id", "finding", "run", "summary", "time", "action", "detail", "commit"}
                    if action == "fixed" else
                    {"id", "finding", "run", "summary", "time", "action", "detail",
                     "source", "actor", "reason_digest"} if action == "dismissed" else set())
        if (not expected or set(closure) != expected
                or not isinstance(closure.get("id"), str)
                or not re.fullmatch(r"R[1-9][0-9]*F[1-9][0-9]*", closure["id"])
                or not re.fullmatch("[0-9a-f]{64}", closure.get("finding", ""))
                or not all(_positive(closure.get(k)) for k in ("run", "summary"))
                or not _text(closure.get("time")) or not _text(closure.get("detail"))
                or (action == "fixed" and not re.fullmatch("[0-9a-f]{40}", closure.get("commit", "")))
                or (action == "dismissed" and (
                    not _positive(closure.get("source")) or not _text(closure.get("actor"))
                    or not re.fullmatch("[0-9a-f]{64}", closure.get("reason_digest", ""))))
                or digest(closure) in closure_ids):
            raise InvalidReview("Invalid closure evidence")
        closure_ids.add(digest(closure))
    return record


def outstanding_open(record: dict) -> dict:
    return {row["id"]: row["item_sha256"] for row in record["findings"]}


def carry_outstanding_record(record: dict, target: dict, request_id: str) -> dict:
    validate_outstanding_record(record, record["target"], record["request_id"])
    return _seal_outstanding(target, request_id, record["sha256"], record["findings"], record["coverage"],
                             record["closures"])


def verified_closures(snapshot: dict) -> list[dict]:
    rows = snapshot.get("verified_closures", snapshot.get("dispositions", []))
    if not isinstance(rows, list):
        raise InvalidReview("Incomplete closure evidence")
    return [row for row in rows if isinstance(row, dict) and row.get("action") in ("fixed", "dismissed")]


def validate_outstanding_closures(snapshot: dict) -> bool:
    """Require retained closures to match independently verified live disposition evidence."""
    records = [snapshot.get("link_record"), snapshot.get("outstanding_record")]
    closures = [row for record in records if isinstance(record, dict) for row in record.get("closures", [])]
    if not closures:
        return True
    verified = {digest(row) for row in verified_closures(snapshot)}
    for record in records:
        if record is None:
            continue
        validate_outstanding_record(record, record["target"], record["request_id"])
        if any(digest(row) not in verified for row in record["closures"]):
            raise IncompleteHistory("closure")
    return True


def publication_coverage(snapshot: dict, previous: dict | None = None) -> list[dict]:
    covered = {(row["run"], row["attempt"]): row for row in (previous or {}).get("coverage", [])}
    for entry in [snapshot, *snapshot["history"]]:
        receipt, attempt, review = entry.get("receipt"), entry["attempt"], entry["review"]
        if not isinstance(receipt, dict):
            raise InvalidReview("Cannot cover a partial publication")
        row = {"run": attempt["run_id"], "attempt": attempt["run_attempt"],
               "review": review["id"], "sha256": receipt["sha256"]}
        identity = (row["run"], row["attempt"])
        if identity in covered and covered[identity] != row:
            raise InvalidReview("Conflicting publication coverage")
        covered[identity] = row
    return [covered[key] for key in sorted(covered)]


def restore_outstanding_record(snapshot: dict, request_id: str, pr_url: str,
                               predecessor: str | None = None) -> dict:
    """Rebuild the complete record only from a complete, verified publication snapshot."""
    if snapshot.get("complete") is not True:
        raise InvalidReview("Cannot restore complete review history")
    findings, partial = reconcile(snapshot, pr_url)
    validate_outstanding_closures(snapshot)
    if partial:
        raise InvalidReview("Cannot restore history from a partial publication")
    return make_outstanding_record(snapshot["target"], request_id, predecessor, findings,
                                   publication_coverage(snapshot), verified_closures(snapshot))


def _validate_links(record: dict, prior: dict) -> None:
    linked = set()
    for item in record["findings"]:
        key = item.get("prior_id")
        if key and (key in linked or prior.get(key) != change_digest(item)):
            raise InvalidReview("Invalid carry-forward link")
        if key:
            linked.add(key)


def mirror_digest(comment: dict) -> str:
    """Bind the content and the original anchor, even after a push moves the line."""
    line = comment.get("original_line", comment.get("line"))
    start = comment.get("original_start_line", comment.get("start_line"))
    side = comment.get("side", "RIGHT")
    if (not _text(comment.get("path")) or not _text(comment.get("body")) or not _positive(line)
            or (start is not None and (not _positive(start) or start > line)) or side not in ("LEFT", "RIGHT")):
        raise InvalidReview("Invalid inline anchor")
    # The pinned publisher trims inline bodies, so proposals and read-backs hash the same text.
    return digest({"body": publication_safe_text(comment["body"].strip()),
                   "path": comment["path"], "line": line, "start_line": start,
                   "side": side})


def _bot(entry: dict) -> bool:
    user = entry.get("user")
    return isinstance(user, dict) and user.get("login") == BOT


def _publication(item: dict, target: dict, ref: str, pr_url: str) -> dict:
    review, attempt = item.get("review"), item.get("attempt")
    evidence = item.get("receipt", item.get("manifest"))
    if not all(isinstance(part, dict) for part in (review, evidence, attempt)):
        raise InvalidReview("Missing review, receipt or attempt")
    bound = item.get("target")
    if (not isinstance(bound, dict) or any(not _positive(bound.get(k)) or bound[k] != target[k]
                                          for k in ("repository_id", "pr"))
            or not _text(bound.get("branch")) or not _text(bound.get("head"))
            or not re.fullmatch("[0-9a-f]{40}", bound["head"]) or evidence.get("target") != bound):
        raise InvalidReview("Wrong publication target")
    head = bound["head"]
    review_id = review.get("id")
    source = f"{pr_url}#pullrequestreview-{review_id}"
    if (not _positive(review_id) or not _bot(review) or review.get("state") != "COMMENTED"
            or review.get("html_url") != source or review.get("commit_id") != head
            or attempt.get("workflow") != WORKFLOW or attempt.get("ref") != ref
            or not _positive(attempt.get("run_id")) or not _positive(attempt.get("run_attempt"))
            or attempt.get("checkout") != head or not _text(attempt.get("request_id"))
            or evidence.get("expired", False) is not False
            or evidence.get("attempt", attempt) != attempt):
        raise InvalidReview("Review does not match the publication receipt")

    record = parse_record(review.get("body"))
    if "receipt" in item and (not _positive(evidence.get("review_id")) or evidence["review_id"] != review_id
                              or evidence.get("request_id") != attempt["request_id"]
                              or evidence.get("verdict") != record["verdict"]):
        raise InvalidReview("Receipt does not identify this review")
    if (evidence.get("sha256") != digest(record) or type(evidence.get("count")) is not int
            or evidence["count"] != record["count"]):
        raise InvalidReview("Published findings differ from the receipt")
    return record


def read_mirrors(comments: list, keys: set[str]) -> dict:
    mirrors = {}
    for comment in comments:
        key = (comment.get("body") or "").partition(": ")[0] if isinstance(comment.get("body"), str) else ""
        if (key not in keys or key in mirrors or not _bot(comment) or not _positive(comment.get("id"))
                or len(mirrors) >= 30 or comment.get("in_reply_to_id")):
            raise InvalidReview("Conflicting inline mirror")
        mirrors[key] = {"root": comment["id"], "sha256": mirror_digest(comment)}
    return mirrors


def reconcile(snapshot: dict, pr_url: str, *, closed=frozenset(), prior_versions: dict | None = None,
              strict_mirrors: bool = False, retained_reviews=frozenset()) -> tuple[dict, bool]:
    """Replay verified sources in publication order. Only independently verified closures count."""
    history, threads, ref = snapshot.get("history"), snapshot.get("threads"), snapshot.get("default_ref")
    if (snapshot.get("complete") is not True or not isinstance(history, list) or not isinstance(threads, list)
            or not _text(ref) or not ref.startswith("refs/heads/")):
        raise InvalidReview("Incomplete review history")
    target = snapshot["target"]
    publications, attempts, requests = {}, set(), set()
    for entry in [snapshot, *history]:
        if not isinstance(entry, dict):
            raise InvalidReview("Invalid publication")
        record = _publication(entry, target, ref, pr_url)
        attempt = entry["attempt"]
        identity = (attempt["run_id"], attempt["run_attempt"])
        review_id = entry["review"]["id"]
        if entry is snapshot and attempt["request_id"] != snapshot.get("request_id"):
            raise InvalidReview("Wrong active request")
        if review_id in publications:
            previous = publications[review_id][0]
            if any(previous.get(k) != entry.get(k) for k in ("review", "receipt", "manifest", "attempt")):
                raise InvalidReview("Conflicting copies of one review")
            continue
        if identity in attempts or attempt["request_id"] in requests:
            raise InvalidReview("Replayed publication")
        attempts.add(identity)
        requests.add(attempt["request_id"])
        publications[review_id] = (entry, record)
    if max(publications) != snapshot["review"]["id"]:
        raise InvalidReview("Superseded review")

    comments, roots = {}, set()
    for comment in threads:
        if not isinstance(comment, dict) or not _positive(comment.get("pull_request_review_id")):
            raise InvalidReview("Incomplete thread metadata")
        if comment["pull_request_review_id"] in publications:
            if not _positive(comment.get("id")) or comment["id"] in roots:
                raise InvalidReview("Conflicting thread root")
            roots.add(comment["id"])
            comments.setdefault(comment["pull_request_review_id"], []).append(comment)

    findings = {}
    for retained in (snapshot.get("link_record"), snapshot.get("outstanding_record")):
        if retained is None:
            continue
        validate_outstanding_record(retained, target, snapshot.get("request_id"))
        for row in retained["findings"]:
            if row["source_review_id"] not in publications:
                if row["source_review_id"] >= snapshot["review"]["id"]:
                    raise InvalidReview("Outstanding finding source is not historical")
                mirrors = []
                for mirror in row["mirrors"]:
                    matches = [comment for comment in threads if comment.get("id") == mirror["root"]
                               and comment.get("pull_request_review_id") == mirror["review_id"]]
                    if len(matches) != 1 or mirror_digest(matches[0]) != mirror["sha256"]:
                        raise IncompleteHistory("mirror")
                    mirrors.append(mirror)
                finding = findings.setdefault(row["id"], dict(sources=[], roots=[], mirrors=[]))
                if row["source_url"] not in finding["sources"]:
                    finding["sources"].append(row["source_url"])
                for mirror in mirrors:
                    if mirror not in finding["mirrors"]:
                        finding["mirrors"].append(mirror)
                    if mirror["root"] not in finding["roots"]:
                        finding["roots"].append(mirror["root"])
                finding.update(item=row["item"], review_id=row["source_review_id"],
                               target=row["source_target"], request_id=row["source_request_id"],
                               receipt=row["receipt"])
    partial = False
    for review_id, (entry, record) in sorted(publications.items()):
        mirrors = entry.get("receipt", {}).get("mirrors")
        keys = {f["id"] for f in record["findings"]}
        try:
            actual = read_mirrors(comments.get(review_id, []), keys)
            if actual != mirrors:
                raise InvalidReview("Incomplete inline publication")
        except InvalidReview:
            if review_id in retained_reviews:
                raise IncompleteHistory("mirror")
            if strict_mirrors:
                raise
            # An incomplete historical publication cannot close its findings.
            # Only a complete replacement can satisfy current readiness.
            partial |= entry is snapshot
            actual = {}
        linked = set()
        for item in record["findings"]:
            key = item["id"]
            stable = item.get("prior_id", f"R{review_id}{key}")
            if "prior_id" in item:
                previous = findings.get(stable)
                if (not previous or stable in closed or stable in linked or previous["review_id"] == review_id
                        or change_digest(previous["item"]) != change_digest(item)):
                    raise InvalidReview("Unknown, closed or conflicting prior finding")
                if prior_versions is not None:
                    # Capture the audit identity before this link extends the source and mirror lists.
                    prior_versions[stable, previous["review_id"]] = (
                        review_id, finding_digest(previous), tuple(previous["roots"]))
                linked.add(stable)
            finding = findings.setdefault(stable, {"sources": [], "roots": [], "mirrors": []})
            finding.update(item=item, review_id=review_id, target=entry["target"],
                           request_id=entry["attempt"]["request_id"], receipt=entry.get("receipt"))
            finding["sources"].append(entry["review"]["html_url"])
            if key in actual:
                mirror = {"review_id": review_id, **actual[key]}
                if mirror not in finding["mirrors"]:
                    finding["mirrors"].append(mirror)
                if mirror["root"] not in finding["roots"]:
                    finding["roots"].append(mirror["root"])
    outcomes = snapshot.get("dispositions", [])
    if not isinstance(outcomes, list):
        raise InvalidReview("Invalid disposition history")
    for outcome in outcomes:
        if not isinstance(outcome, dict):
            raise InvalidReview("Invalid disposition")
        key = outcome.get("id")
        row = findings.get(key) if isinstance(key, str) else None
        if (not row or row["item"]["intent"] != "change" or outcome.get("finding") != finding_digest(row)
                or not _positive(outcome.get("summary")) or not _positive(outcome.get("run"))
                or not _text(outcome.get("time")) or not _text(outcome.get("detail"))
                or outcome.get("action") not in ("fixed", "dismissed", "escalated")
                or (outcome["action"] == "dismissed" and
                    (not _positive(outcome.get("source")) or not _text(outcome.get("actor"))
                     or not re.fullmatch("[0-9a-f]{64}", outcome.get("reason_digest", ""))))
                or (outcome["action"] == "fixed" and outcome.get("commit") != target["head"])):
            raise InvalidReview("Missing or inconsistent disposition evidence")
        if outcome["action"] == "escalated":
            row["handoff"] = outcome["summary"]
        else:
            del findings[key]
    return {k: v for k, v in findings.items() if k not in closed}, partial


def validate_retained_record_sources(snapshot: dict, pr_url: str) -> None:
    """Rebuild retained claims from authenticated publications; a reservation digest is not provenance."""
    records = [record for record in (snapshot.get("link_record"), snapshot.get("outstanding_record"))
               if record is not None]
    if not records:
        return
    replay = {key: value for key, value in snapshot.items() if key not in ("link_record", "outstanding_record")}
    retained_reviews = {row["review"] for record in records for row in record["coverage"]}
    findings, _ = reconcile(replay, pr_url, strict_mirrors=True, retained_reviews=retained_reviews)
    publications = [snapshot, *snapshot["history"]]
    by_review = {entry["review"]["id"]: entry for entry in publications}
    history_coverage = []
    current_coverage = []
    historical_findings = set()
    for entry in publications:
        receipt, attempt, review = entry.get("receipt"), entry["attempt"], entry["review"]
        if not isinstance(receipt, dict):
            if entry is not snapshot:
                raise InvalidReview("Cannot establish complete review history")
            continue
        if entry is not snapshot:
            source_record = _publication(entry, snapshot["target"], snapshot["default_ref"], pr_url)
            historical_findings.update(
                item.get("prior_id", f"R{review['id']}{item['id']}")
                for item in source_record["findings"] if item.get("intent") == "change")
        covered = {"run": attempt["run_id"], "attempt": attempt["run_attempt"],
                   "review": review["id"], "sha256": receipt["sha256"]}
        (current_coverage if attempt["request_id"] == snapshot["request_id"] else history_coverage).append(covered)
    history_coverage.sort(key=lambda row: (row["run"], row["attempt"]))
    full_coverage = sorted([*history_coverage, *current_coverage], key=lambda row: (row["run"], row["attempt"]))

    for retained in records:
        validate_outstanding_record(retained, snapshot["target"], snapshot["request_id"])
        if retained["coverage"] not in (history_coverage, full_coverage):
            raise InvalidReview("Retained publication coverage differs from verified history")
        retained_ids = {row["id"] for row in retained["findings"]}
        closed_ids = {row["id"] for row in retained["closures"]}
        current_new = {key for key, finding in findings.items()
                       if finding["review_id"] == snapshot["review"]["id"]
                       and key not in historical_findings}
        changes = {key for key, row in findings.items() if row["item"]["intent"] == "change"}
        if changes - retained_ids - closed_ids - current_new:
            raise InvalidReview("Retained record omits a verified outstanding finding")
        for row in retained["findings"]:
            entry = by_review.get(row["source_review_id"])
            if not entry or not isinstance(entry.get("receipt"), dict):
                raise InvalidReview("Retained finding source is unavailable")
            record = _publication(entry, snapshot["target"], snapshot["default_ref"], pr_url)
            matches = [item for item in record["findings"]
                       if item.get("prior_id", f"R{entry['review']['id']}{item['id']}") == row["id"]]
            actual = findings.get(row["id"])
            if (len(matches) != 1 or not actual or matches[0] != row["item"]
                    or change_digest(row["item"]) != change_digest(actual["item"])
                    or row["source_url"] != entry["review"]["html_url"]
                    or row["source_target"] != entry["target"]
                    or row["source_request_id"] != entry["attempt"]["request_id"]
                    or row["receipt"] != {
                        "review_id": entry["receipt"].get("review_id"),
                        "request_id": entry["receipt"].get("request_id"),
                        "target": entry["receipt"].get("target"),
                        "sha256": entry["receipt"].get("sha256"),
                    }):
                raise InvalidReview("Retained finding differs from its verified publication")
            source_ids = [int(url.rsplit("#pullrequestreview-", 1)[1]) for url in actual["sources"]]
            if row["source_review_id"] not in source_ids:
                raise InvalidReview("Retained finding source is not in verified lineage")
            retained_lineage = source_ids[:source_ids.index(row["source_review_id"]) + 1]
            mirrors = [mirror for mirror in actual["mirrors"] if mirror["review_id"] in retained_lineage]
            if row["mirrors"] != mirrors:
                raise IncompleteHistory("mirror")


def evaluate(raw: str, *, repository_id: str, pr: str, head: str, branch: str, pr_url: str,
             unresolved: int | None = None, handoffs: list[str] | None = None) -> tuple[bool, list[str]]:
    """Return whether the review blocks, and the check summary. Only an explicit fork is excluded."""
    snapshot = json.loads(raw, object_pairs_hook=_unique_object)
    if not isinstance(snapshot, dict) or type(snapshot.get("same_repo")) is not bool:
        raise InvalidReview("Unknown review scope")
    if not snapshot["same_repo"]:
        return False, []
    if snapshot.get("history_incomplete") is True:
        revision = f"`{head}`" if re.fullmatch("[0-9a-f]{40}", head) else "an unknown revision"
        recovery = IncompleteHistory.diagnostic(snapshot.get("missing_evidence", ""))
        return True, [f"1 blocker at {revision}: {recovery}", ""]
    if snapshot.get("pending") is True:
        request_id = snapshot.get("request_id")
        if not isinstance(request_id, str) or not re.fullmatch("[0-9a-f]{32}", request_id):
            raise InvalidReview("Invalid pending reservation")
        raise PendingReview(f"Independent review pending for reservation `{request_id}`")
    if snapshot.get("complete") is not True:
        raise InvalidReview("Required review evidence is unavailable or incomplete")

    target = snapshot.get("target")
    if (not isinstance(target, dict) or not _positive(target.get("repository_id"))
            or str(target["repository_id"]) != repository_id or not _positive(target.get("pr"))
            or str(target["pr"]) != pr or not re.fullmatch(r"[0-9a-f]{40}", head)
            or target.get("head") != head or not _text(target.get("branch"))
            or (branch and target["branch"] != branch)):
        raise InvalidReview("Review target does not match the current PR")
    findings, partial = reconcile(snapshot, pr_url)
    roots = snapshot.get("blocking_roots", [])
    if (not isinstance(roots, list) or not all(_positive(root) for root in roots)
            or len(set(roots)) != len(roots) or (unresolved is not None and unresolved != len(roots))):
        raise InvalidReview("Incomplete blocking thread list")
    outstanding = set(roots)
    escalated = snapshot.get("escalated_roots", [])
    if (not isinstance(escalated, list) or not all(_positive(root) for root in escalated)
            or not outstanding.issuperset(escalated)):
        raise InvalidReview("Inconsistent escalation metadata")
    escalated = set(escalated)

    index = snapshot.get("index_url")
    if isinstance(index, str) and re.fullmatch(re.escape(pr_url) + r"#issuecomment-[1-9][0-9]*", index):
        action = f"see the [triage index]({index})"
    else:
        action = "add `sdd:re-triage` to refresh the index"

    def next_action(roots):
        actor = "Maintainer: decide" if escalated.intersection(roots) else "Triage: fix or escalate"
        return f"{actor}; {action}."

    blockers, advice = [], []
    for stable, finding in findings.items():
        item = finding["item"]
        location = item.get("location") or item["requirement"]
        links = [f"[review]({url})" for url in finding["sources"]]
        links += [f"[inline]({pr_url}#discussion_r{root})" for root in finding["roots"]]
        row = (f"- `{stable}` {item['severity']} {' '.join(links)} "
               f"{_excerpt(location)} — {_excerpt(item['rationale'])}")
        if item["intent"] == "change":
            outstanding.difference_update(finding["roots"])
            if "handoff" in finding:
                if handoffs is not None:
                    handoffs.append(stable)
                handoff = f"{pr_url}#issuecomment-{finding['handoff']}"
                blockers.append(f"{row} — Maintainer: verify on the original branch "
                                f"([handoff]({handoff})); {action}.")
            else:
                blockers.append(f"{row} — {next_action(finding['roots'])}")
        else:
            advice.append(row)
    for root in sorted(outstanding):
        blockers.append(f"- `E{root}` [review thread]({pr_url}#discussion_r{root}) — {next_action([root])}")
    if partial:
        blockers.append("- Incomplete publication. Request a fresh review with `sdd:re-review`.")
    if not blockers:
        saved = snapshot.get("outstanding_record")
        if (not saved or saved["findings"] or saved["coverage"] != publication_coverage(snapshot)
                or {digest(row) for row in saved["closures"]} !=
                {digest(row) for row in verified_closures(snapshot)}):
            blockers.append("- Maintainer: wait for the sweep to persist and verify the current review "
                            "record. Check the reservation and its size if persistence fails.")
    count = len(blockers)
    lines = [f"{count} blocker{'s' if count != 1 else ''} at `{head}`", ""]
    if blockers:
        lines += [*blockers, ""]
    for outcome in snapshot.get("dispositions", []):
        if outcome["action"] == "escalated":
            continue
        evidence = f"[audit]({pr_url}#issuecomment-{outcome['summary']})"
        if outcome["action"] == "dismissed":
            evidence += f" by [{_excerpt(outcome['actor'])}]({pr_url}#issuecomment-{outcome['source']})"
        lines.append(f"- `{outcome['id']}` {outcome['action']} — {evidence}: {_excerpt(outcome['detail'])}")
    if advice:
        lines += ["Advisory notes:", "", *advice, ""]
    return bool(blockers), lines


def proposal(items: list, target: dict, attempt: dict, repo: str, prior: dict) -> dict:
    """Commit to the complete detected proposal, without storing agent text."""
    reviews, mirrors = [], {}
    for item in items:
        if item["type"] not in ("create_pull_request_review_comment", "submit_pull_request_review"):
            continue
        if item.get("repo", repo) != repo or str(item.get("pull_request_number", target["pr"])) != str(target["pr"]):
            raise InvalidReview("Wrong review destination")
        if item["type"] == "submit_pull_request_review":
            if item.get("event") != "COMMENT":
                raise InvalidReview("Expected a COMMENT review")
            reviews.append(parse_record(item["body"]))
        else:
            key, sep, text = item["body"].partition(": ")
            if not sep or not text.strip() or key in mirrors or len(mirrors) >= 30:
                raise InvalidReview("Invalid proposed mirror")
            mirrors[key] = mirror_digest(item)
    if len(reviews) != 1:
        raise InvalidReview("Expected one review")
    record = reviews[0]
    if mirrors.keys() - {item["id"] for item in record["findings"] if item["intent"] == "change"}:
        raise InvalidReview("Only listed change requests may have inline mirrors")
    _validate_links(record, prior)
    return {"target": target, "attempt": attempt, "sha256": digest(record), "count": record["count"],
            "mirrors": mirrors}


def published_body(review: dict, run_url: str, attempt: int) -> str | None:
    """Only the publisher's final metadata can associate a bot COMMENT with this attempt."""
    body = review.get("body") or ""
    if not _bot(review) or review.get("state") != "COMMENTED" or len(body) > 65_000:
        return None
    content, _, footer = body.replace("\r\n", "\n").rpartition("<!-- gh-aw-agentic-workflow:")
    marker, end, suffix = footer.partition("-->")
    if (not end or not re.search(r"(?:^|,)\s*workflow_id:\s*sdd-spec-review,", marker)
            or not re.search(r",\s*run:\s*" + re.escape(run_url) + r"\s*(?:,|$)", marker)):
        return None
    repo = "/".join(run_url.rsplit("/actions/runs/", 1)[0].rsplit("/", 2)[-2:])
    call_id = quote(f"{repo}/sdd-spec-review", safe="")
    suffix = suffix.replace("\r\n", "\n")
    call_marker = f'[gh-aw-workflow-call-id]: # "{call_id}"'
    call_lines = [line.strip() for line in suffix.splitlines() if "gh-aw-workflow-call-id" in line]
    if call_lines and call_lines != [call_marker]:
        return None
    if call_lines:
        suffix = "\n".join(line for line in suffix.splitlines() if line.strip() != call_marker)
    execution = re.fullmatch(r"\s*<!-- gh-aw-execution:\s*(\{.*\})\s*-->\s*", suffix)
    if execution:
        data = json.loads(execution[1], object_pairs_hook=_unique_object)
        if str(data.get("run_attempt")) != str(attempt):
            return None
    elif suffix.strip() or attempt != 1:
        return None
    return re.sub(r"\n+> Generated by [^\n]+(?:\n>[^\n]*)*\s*\Z", "", content).rstrip()


def read_back(manifest: dict, target: dict, attempt: dict, run_url: str, pr_url: str,
              reviews: list, comments: list, prior: dict) -> dict:
    matches = [(review, body) for review in reviews
               if (body := published_body(review, run_url, attempt["run_attempt"])) is not None]
    if len(matches) != 1:
        raise InvalidReview("Expected one matching bot publication")
    review, body = matches[0]
    review_id = review["id"]
    if (not _positive(review_id) or review["commit_id"] != target["head"]
            or review["html_url"] != f"{pr_url}#pullrequestreview-{review_id}"):
        raise InvalidReview("Publication moved to a different target")
    record = parse_record(body)
    _validate_links(record, prior)
    mirrors = read_mirrors([c for c in comments if c["pull_request_review_id"] == review_id
                            and not c.get("in_reply_to_id")], {f["id"] for f in record["findings"]})
    expected = {"target": target, "attempt": attempt, "sha256": digest(record), "count": record["count"],
                "mirrors": {key: value["sha256"] for key, value in mirrors.items()}}
    if not isinstance(manifest, dict) or digest(manifest) != digest(expected):
        raise InvalidReview("Publication differs from the validated manifest")
    return dict(expected, review_id=review_id, request_id=attempt["request_id"], mirrors=mirrors,
                verdict=record["verdict"])


def api(path: str, *, pages=False):
    args = ["gh", "api"]
    if pages:
        args += ["--paginate", "--slurp"]
    response = subprocess.run([*args, f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}"], check=True,
                              capture_output=True, timeout=60)
    return json.loads(response.stdout, object_pairs_hook=_unique_object)


def entries(path: str, key: str = "") -> list:
    pages = api(path + ("&" if "?" in path else "?") + "per_page=100", pages=True)
    if not isinstance(pages, list) or not pages:
        raise InvalidReview("No response pages")
    rows = []
    for page in pages:
        values = page[key] if key else page
        if not isinstance(values, list) or not all(isinstance(row, dict) for row in values):
            raise InvalidReview("Invalid response page")
        rows.extend(values)
    if key and any(page["total_count"] != len(rows) for page in pages):
        raise InvalidReview("Incomplete response pages")
    return rows


def artifact(run_id: int, number: int, kind: str, artifacts: list) -> dict:
    name = f"sdd-{kind}-{run_id}-{number}"
    matches = [a for a in artifacts if a["name"] == name]
    if len(matches) != 1:
        raise InvalidReview("Missing or duplicate publication artifact")
    meta = matches[0]
    if (meta["expired"] is not False or meta["workflow_run"]["id"] != run_id
            or not _positive(meta["id"]) or not 0 < meta["size_in_bytes"] <= 131072):
        raise InvalidReview("Unusable publication artifact")
    path = f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/artifacts/{meta['id']}/zip"
    with subprocess.Popen(["gh", "api", path], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        raw = proc.stdout.read(131073)
        if len(raw) > 131072:
            proc.kill()
        if proc.wait(timeout=30) or len(raw) > 131072 or meta["digest"] != "sha256:" + hashlib.sha256(raw).hexdigest():
            raise InvalidReview("Artifact download failed")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if archive.namelist() != [kind + ".json"] or archive.infolist()[0].file_size > 131072:
            raise InvalidReview("Unexpected publication archive")
        return json.loads(archive.read(kind + ".json"), object_pairs_hook=_unique_object)


def _workflow_run(run_id: int, number: int, repo_id: int, workflow: str, ref: str, revision: str | None = None) -> dict:
    if not _positive(run_id) or not _positive(number):
        raise InvalidReview("Invalid run identity")
    path = f"actions/runs/{run_id}/attempts/{number}"
    run = api(path)
    if (run["id"] != run_id or run["run_attempt"] != number or run["repository"]["id"] != repo_id
            or run["head_repository"]["id"] != repo_id or run["path"] != workflow
            or run["event"] != "workflow_dispatch" or "refs/heads/" + run["head_branch"] != ref
            or (revision is not None and run["head_sha"] != revision)
            or not re.fullmatch("[0-9a-f]{40}", run["head_sha"])
            or run["workflow_id"] != api(f"actions/workflows/{Path(workflow).name}")["id"]):
        raise InvalidReview("Wrong workflow revision or attempt")
    comparison = api(f"compare/{run['head_sha']}...{quote(run['head_branch'], safe='')}?per_page=1")
    if (comparison["status"] not in ("identical", "ahead")
            or comparison["merge_base_commit"]["sha"] != run["head_sha"]):
        raise InvalidReview("Workflow revision is not on the trusted branch")
    return run


def verify_run(attempt: dict, repo_id: int, *, finished: bool) -> None:
    run_id, number = attempt["run_id"], attempt["run_attempt"]
    run = _workflow_run(run_id, number, repo_id, WORKFLOW, attempt["ref"], attempt["revision"])
    if (not attempt["revision"] or attempt["workflow"] != WORKFLOW
            or (finished and (run["status"] != "completed" or run["conclusion"] != "success"))):
        raise InvalidReview("Wrong workflow revision or attempt")
    expected = {"safe_outputs": ["Validate spec proposal", "Upload spec manifest", "Process Safe Outputs"]}
    if finished:
        expected["start_triage"] = ["Verify spec publication", "Upload spec receipt"]
    _verify_steps(run_id, number, expected)


def _verify_steps(run_id: int, number: int, expected: dict, *, partial_writes: bool = False) -> None:
    jobs = entries(f"actions/runs/{run_id}/attempts/{number}/jobs", "jobs")
    for name, steps in expected.items():
        matches = [job for job in jobs if job["name"] == name]
        if len(matches) != 1:
            raise InvalidReview("Missing or ambiguous publication job")
        # Safe outputs can fail after posting some IDs. Only the actual writes
        # matching the successful guard and both uploads can receive credit.
        partial = partial_writes and name == "safe_outputs" and matches[0]["conclusion"] == "failure"
        if not partial and matches[0]["conclusion"] != "success":
            raise InvalidReview("Required publication job did not succeed")
        completed = [s["name"] for s in matches[0]["steps"] if s["name"] in steps and
                     (s["conclusion"] == "success" or
                      (partial and s["name"] == "Process Safe Outputs" and s["conclusion"] == "failure"))]
        if completed != steps:
            raise InvalidReview("Missing publication steps")


def audit_artifacts(run_id: int, target: dict) -> tuple[dict, dict]:
    """Authenticate the pre-write audit and the separate post-write push output."""
    ref = "refs/heads/" + os.environ["DEFAULT_BRANCH"]
    run = _workflow_run(run_id, 1, target["repository_id"], TRIAGE, ref)
    if (run["status"] != "completed" or run["actor"]["login"] != BOT
            or run["display_title"] != f"SDD review triage: findings PR #{target['pr']}"):
        raise InvalidReview("Not a completed finding dispatch")
    _verify_steps(run_id, 1, {
        "safe_outputs": ["Verify live decisions and handoffs before publication", "Upload finding audit",
                         "Process Safe Outputs"],
        "finish": ["Record actual landing and starting checks", "Upload finding landing"],
    }, partial_writes=True)
    artifacts = entries(f"actions/runs/{run_id}/artifacts", "artifacts")
    return artifact(run_id, 1, "disposition", artifacts), artifact(run_id, 1, "landing", artifacts)


def live_target(pr: dict, repo_id: int) -> dict:
    head = pr["head"]
    if (pr["state"] != "open" or pr["draft"] is not False or head["repo"]["id"] != repo_id
            or pr["base"]["repo"]["id"] != repo_id or not _positive(pr["number"])
            or any(label["name"] == "sdd:exempt" for label in pr["labels"])
            or not re.fullmatch("[0-9a-f]{40}", head["sha"]) or not _text(head["ref"])):
        raise InvalidReview("Ineligible pull request")
    return {"repository_id": repo_id, "pr": pr["number"], "branch": head["ref"], "head": head["sha"]}


def queue_target(target: dict, base: str, entry: dict | None, refs: list) -> dict | None:
    """A squash queue need not have the PR head as an ancestor."""
    if entry is None and not refs:
        return None
    prefix = f"refs/heads/gh-readonly-queue/{base}/pr-{target['pr']}-"
    if (not entry or not _text(entry.get("id")) or len(refs) != 1
            or not re.fullmatch(re.escape(prefix) + "[0-9a-f]{40}", refs[0].get("ref") or "")
            or entry.get("pullRequest") != {"number": target["pr"], "headRefOid": target["head"]}):
        raise InvalidReview("Ambiguous merge queue membership")
    branch = refs[0]["ref"].removeprefix("refs/heads/")
    sha = (refs[0].get("object") or {}).get("sha")
    if not re.fullmatch("[0-9a-f]{40}", sha or "") or (entry.get("headCommit") or {}).get("oid") != sha:
        raise InvalidReview("Stale merge queue revision")
    return dict(target, queue_ref=branch, queue_sha=sha, queue_entry=entry["id"])


def active_queue(pr: dict, target: dict) -> dict | None:
    owner, name = os.environ["GITHUB_REPOSITORY"].split("/")
    query = """query($owner:String!, $name:String!, $number:Int!) {
      repository(owner:$owner, name:$name) { pullRequest(number:$number) {
        mergeQueueEntry { id headCommit { oid } pullRequest { number headRefOid } }
      } }
    }"""
    result = subprocess.run(["gh", "api", "graphql", "-f", "query=" + query, "-f", f"owner={owner}",
                             "-f", f"name={name}", "-F", f"number={target['pr']}"],
                            capture_output=True, check=True, timeout=30)
    data = json.loads(result.stdout)
    if data.get("errors"):
        raise InvalidReview("Cannot verify merge queue")
    entry = data["data"]["repository"]["pullRequest"]["mergeQueueEntry"]
    base = pr["base"]["ref"]
    prefix = f"heads/gh-readonly-queue/{base}/pr-{target['pr']}-"
    refs = entries("git/matching-refs/" + quote(prefix))
    return queue_target(target, base, entry, refs)


def check_targets(pr: dict, target: dict) -> list[dict]:
    if live_target(pr, target["repository_id"]) != target:
        raise InvalidReview("Review target changed")
    queue = active_queue(pr, target)
    return [target, queue] if queue else [target]


def new_request(target: dict, previous: dict | None, revision: str, actor: str, retry: int,
                outstanding: dict) -> dict | None:
    """Reserve once per head, except for a new explicit recovery event."""
    seen = []
    if previous:
        if any(previous["target"][k] != target[k] for k in ("repository_id", "pr")):
            raise InvalidReview("Foreign reservation")
        seen = previous["heads"]
        if target["head"] in seen and retry <= previous["retry"]:
            return None
        retry = max(retry, previous["retry"])
    if not _text(actor) or not re.fullmatch("[0-9a-f]{40}", revision):
        raise InvalidReview("Missing review authority or workflow revision")
    request_id = secrets.token_hex(16)
    if previous and "outstanding_record" in previous:
        record = validate_outstanding_record(previous["outstanding_record"], previous["target"],
                                             previous["request_id"])
        record = carry_outstanding_record(record, target, request_id)
        outstanding = outstanding_open(record)
    elif previous:
        record = None
        outstanding = dict(previous.get("open", outstanding))
    else:
        record = make_outstanding_record(target, request_id, None, {})
        outstanding = {}
    request = dict(target=target, request_id=request_id, revision=revision, actor=actor, state="pending",
                   retry=retry, heads=list(dict.fromkeys([*seen, target["head"]])), open=outstanding,
                   link_open=dict(outstanding), refresh={})
    if record is not None:
        request["outstanding_record"] = record
        request["link_record"] = record
    return request


def validate_reservation_history(request: dict) -> None:
    if "outstanding_record" in request:
        record = validate_outstanding_record(request["outstanding_record"], request["target"], request["request_id"])
        if request["open"] != outstanding_open(record):
            raise InvalidReview("Reservation outstanding findings do not match its complete record")
    if "link_record" in request:
        record = validate_outstanding_record(request["link_record"], request["target"], request["request_id"])
        if request.get("link_open") != outstanding_open(record):
            raise InvalidReview("Reservation link authorization does not match its original record")


def reservation_comments(number: int) -> list[dict]:
    comments = entries(f"issues/{number}/comments")
    return [c for c in comments if _bot(c) and (c.get("body") or "").startswith(REQUEST_MARKER)]


def scheduling_record(number: int, *, validate_history: bool = True) -> tuple[int | None, dict | None]:
    return parse_reservation(reservation_comments(number), validate_history=validate_history)


def parse_reservation(records: list[dict], *, validate_history: bool = True) -> tuple[int | None, dict | None]:
    if not records:
        return None, None
    if len(records) != 1:
        raise InvalidReview("Expected one active review reservation")
    if len(records[0]["body"].encode()) > 65000:
        raise InvalidReview("Review reservation too large")
    request = json.loads(records[0]["body"][len(REQUEST_MARKER):], object_pairs_hook=_unique_object)
    if (not _positive(records[0]["id"]) or not isinstance(request, dict)
            or not _text(request.get("request_id")) or not re.fullmatch("[0-9a-f]{32}", request["request_id"])
            or request.get("state") not in ("pending", "sending", "dispatched")
            or not isinstance(request.get("target"), dict) or not isinstance(request.get("open"), dict)):
        raise InvalidReview("Malformed review reservation")
    target = request["target"]
    if (not _positive(target.get("repository_id")) or not _positive(target.get("pr"))
            or not _text(target.get("branch")) or not re.fullmatch("[0-9a-f]{40}", target.get("head", ""))
            or not isinstance(request.get("heads"), list) or target["head"] not in request["heads"]
            or not isinstance(request.get("refresh"), dict) or type(request.get("retry")) is not int
            or (request["state"] == "dispatched" and
                (not _positive(request.get("run_id")) or not _positive(request.get("run_attempt"))))):
        raise InvalidReview("Malformed review scheduling state")
    if "link_open" in request and (not isinstance(request["link_open"], dict)
            or any(not isinstance(key, str) or not re.fullmatch(r"R[1-9][0-9]*F[1-9][0-9]*", key)
                   or not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value)
                   for key, value in request["link_open"].items())):
        raise InvalidReview("Malformed review link authorization")
    if validate_history:
        validate_reservation_history(request)
    return records[0]["id"], request


def reservation(target: dict) -> dict:
    _, request = scheduling_record(target["pr"])
    if not request or request["target"] != target:
        raise InvalidReview("Stale review reservation")
    return request


def reserved_attempt(request: dict, run_id: int, attempt: int) -> bool:
    return (request["state"] == "dispatched" and request["run_id"] == run_id
            and request["run_attempt"] == attempt == 1)


def _gate_event(target: dict, run: dict) -> bool:
    if "queue_sha" in target:
        return run["event"] == "merge_group" and run["head_branch"] == target["queue_ref"]
    return (run["event"] in ("pull_request", "pull_request_review")
            and run["head_branch"] == target["branch"]
            and [p["number"] for p in run["pull_requests"]] == [target["pr"]])


def required_run(target: dict, runs: list[dict], workflow_id: int) -> dict | None:
    """Select by run number, not delivery or rerun time. None means wait."""
    matching, other = [], []
    for run in runs:
        if (run["head_sha"] != target.get("queue_sha", target["head"])
                or run["repository"]["id"] != target["repository_id"]
                or run["workflow_id"] != workflow_id or run["path"] != ".github/workflows/sdd-gates.yml"):
            continue
        if not _gate_event(target, run):
            other.append(run)
            continue
        if not all(_positive(run[k]) for k in ("id", "run_number", "run_attempt")):
            raise InvalidReview("Malformed required check")
        matching.append(run)
    if not matching:
        raise InvalidReview("Missing required SDD gates run")
    current = max(matching, key=lambda r: r["run_number"])
    if any(r["status"] != "completed" for r in matching + other):
        return None
    if (sum(r["run_number"] == current["run_number"] for r in matching) != 1
            or any(r is not current and r["conclusion"] == "success" and r["updated_at"] >= current["updated_at"]
                   for r in matching + other)):
        raise InvalidReview("Competing SDD gates results")
    return current


def current_gate(target: dict, workflow_id: int) -> dict | None:
    sha = target.get("queue_sha", target["head"])
    runs = entries(f"actions/workflows/sdd-gates.yml/runs?head_sha={sha}", "workflow_runs")
    return required_run(target, runs, workflow_id)


def prior_gate_evidence(target: dict, published: set[str]) -> tuple[list[str], list[str]]:
    """Use even superseded evaluations of this PR or active queue target only as a veto."""
    workflow = api("actions/workflows/sdd-gates.yml")["id"]
    sha = target.get("queue_sha", target["head"])
    runs = entries(f"actions/workflows/sdd-gates.yml/runs?head_sha={sha}", "workflow_runs")
    starts, requests = [], []
    for run in runs:
        if (run["head_sha"] != sha or run["repository"]["id"] != target["repository_id"]
                or run["workflow_id"] != workflow or run["path"] != ".github/workflows/sdd-gates.yml"
                or not _gate_event(target, run)):
            continue
        run_id = run["id"]
        if not _positive(run_id) or not _positive(run["run_attempt"]):
            raise InvalidReview("Invalid prior gate run")
        starts.append(run["created_at"])
        artifacts = entries(f"actions/runs/{run_id}/artifacts", "artifacts")
        for meta in artifacts:
            match = re.fullmatch(rf"sdd-evaluation-{run_id}-([1-9][0-9]*)", meta["name"])
            if not match:
                continue
            attempt = int(match[1])
            stamp = artifact(run_id, attempt, "evaluation", artifacts)
            if (attempt > run["run_attempt"] or stamp["target"] != target
                    or not _positive(stamp["run_id"]) or stamp["run_id"] != run_id
                    or not _positive(stamp["run_attempt"]) or stamp["run_attempt"] != attempt
                    or type(stamp["pending"]) is not bool
                    or not re.fullmatch("[0-9a-f]{32}", stamp["request_id"])):
                raise InvalidReview("Conflicting prior gate evaluation")
            if stamp["request_id"] not in published:
                requests.append(meta["created_at"])
    return starts, requests


def reviewed_other_target(run: dict, target: dict) -> bool:
    """Only a verified dispatch receipt can disambiguate another PR or head."""
    if run["conclusion"] != "success" or run["run_attempt"] != 1 or not _positive(run["id"]):
        return False
    run_id = run["id"]
    artifacts = entries(f"actions/runs/{run_id}/artifacts", "artifacts")
    receipt = artifact(run_id, 1, "receipt", artifacts)
    attempt, bound = receipt["attempt"], receipt["target"]
    if (attempt["run_id"] != run_id or attempt["run_attempt"] != 1
            or attempt["ref"] != "refs/heads/" + os.environ["DEFAULT_BRANCH"]
            or attempt["request_id"] != receipt["request_id"] or attempt["checkout"] != bound["head"]
            or bound["repository_id"] != target["repository_id"] or not _positive(bound["pr"])
            or not re.fullmatch("[0-9a-f]{40}", bound["head"])):
        return False
    verify_run(attempt, target["repository_id"], finished=True)
    return bound["pr"] != target["pr"] or bound["head"] != target["head"]


def evaluation(target: dict, request: dict, run_id: int, attempt: int, snapshot: dict) -> dict:
    return dict(target=target, request_id=request["request_id"], run_id=run_id, run_attempt=attempt,
                pending=request["state"] == "pending", digest=digest(snapshot))


def require_fresh(original: dict, current: dict, run: dict) -> None:
    target = current["target"]
    if (original != current or current["pending"] or run["id"] != current["run_id"]
            or run["run_attempt"] != current["run_attempt"] or run["status"] != "in_progress"
            or run["head_sha"] != target.get("queue_sha", target["head"])):
        raise InvalidReview("Stale evaluation")


def gate_stamp(*, final: bool) -> None:
    env = os.environ
    tmp = Path(env["RUNNER_TEMP"])
    output = tmp / "evaluation.json"
    pr = json.loads((tmp / "pr.json").read_bytes())
    source = live_target(pr, int(env["GITHUB_REPOSITORY_ID"]))
    target = source
    snapshot = json.loads(Path(env["SPEC_REVIEW_SNAPSHOT"]).read_bytes(), object_pairs_hook=_unique_object)
    if env.get("QUEUE_REF"):
        target = active_queue(pr, target)
        if not target or "refs/heads/" + target["queue_ref"] != env["QUEUE_REF"]:
            raise InvalidReview("Inactive queue ref")
    if target.get("queue_sha", target["head"]) != env["HEAD_SHA"] or str(target["pr"]) != env["PR"]:
        raise InvalidReview("Stale event revision")
    if not snapshot.get("request_id") and not final and snapshot.get("complete") is False:
        return  # No receipt or reservation: let the evaluator report the recovery path.
    request = reservation(source)
    if (request["request_id"] != snapshot["request_id"]
            or (request["state"] == "pending") != snapshot.get("pending", False)):
        raise InvalidReview("Reservation changed")
    stamp = evaluation(target, request, int(env["GITHUB_RUN_ID"]), int(env["GITHUB_RUN_ATTEMPT"]), snapshot)
    if final:
        run = api(f"actions/runs/{stamp['run_id']}")
        live = api(f"pulls/{source['pr']}")
        if (live_target(live, source["repository_id"]) != source
                or any(label["name"] == "sdd:review-triage" for label in live["labels"])):
            raise InvalidReview("Pull request changed")
        require_fresh(json.loads(output.read_bytes()), stamp, run)
    require_current(env["TRUSTED_REVISION"])
    if not final:
        output.write_text(json.dumps(stamp), encoding="utf-8")


def pending_failure(run: dict, stamp: dict, target: dict, request: dict) -> bool:
    return (run["status"] == "completed" and run["conclusion"] == "failure"
            and stamp.get("pending") is True and stamp.get("request_id") == request["request_id"]
            and stamp.get("target") == target and stamp.get("run_id") == run["id"]
            and stamp.get("run_attempt") == run["run_attempt"])


def check_evaluation(run: dict) -> dict:
    """Only an attempt's own SDD gates job may attest to its evaluation."""
    run_id, attempt = run["id"], run["run_attempt"]
    jobs = entries(f"actions/runs/{run_id}/attempts/{attempt}/jobs", "jobs")
    matching = [j for j in jobs if j["name"] == "SDD gates"]
    if len(matching) != 1:
        raise InvalidReview("Missing or ambiguous required job")
    job = matching[0]
    if (job["run_id"] != run_id or job["run_attempt"] != attempt or job["head_sha"] != run["head_sha"]
            or job["status"] != "completed" or job["conclusion"] != run["conclusion"]
            or not re.search(r"/check-runs/[1-9]\d*$", job["check_run_url"])):
        raise InvalidReview("Wrong required job or attempt")
    steps = {s["name"]: s["conclusion"] for s in job["steps"]}
    if (steps.get("Record gate evaluation") != "success"
            or steps.get("Confirm the review is still current") not in ("success", "skipped")):
        return {}  # A failed final confirmation leaves the stamp unproven: refresh, never accept.
    artifacts = entries(f"actions/runs/{run_id}/artifacts", "artifacts")
    if not any(a["name"] == f"sdd-evaluation-{run_id}-{attempt}" for a in artifacts):
        return {}  # No reservation existed at the first evaluation. Rerun; never admit.
    stamp = artifact(run_id, attempt, "evaluation", artifacts)
    if stamp.get("pending") and steps.get("Evaluate gates") != "failure":
        raise InvalidReview("Unrelated failure cannot authorize a review")
    return stamp


def collect(pr: dict, *, recovery_request: dict | None = None, for_replacement: bool = False,
            timeline=(), read_prior_dispositions: Callable[[dict], None] | None = None) -> dict:
    """Discover candidates from the PR; authorize only by matching run artifacts and live read-back."""
    target = live_target(pr, int(os.environ["GITHUB_REPOSITORY_ID"]))
    if recovery_request is not None:
        if recovery_request.get("target") != target or {"outstanding_record", "link_record"} & recovery_request.keys():
            raise InvalidReview("Invalid recovery reservation")
        return _collect_reserved(target, recovery_request, timeline=timeline)
    try:
        _, request = scheduling_record(target["pr"])
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, RecursionError) as exc:
        # A damaged reservation can conceal prior findings, not just a failed start.
        raise IncompleteHistory() from exc
    if not request:
        # Surface missing publication evidence, but never use history to pass the gate.
        try:
            collect_history(target, timeline=timeline)
        except (ValueError, KeyError, IndexError, TypeError, AttributeError, RecursionError,
                OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
            raise IncompleteHistory() from exc
        raise InvalidReview("Missing review reservation")
    prior = request["target"]
    if prior != target:
        # Replay only for IncompleteHistory diagnostics. Never return stale evidence.
        if (prior == dict(target, head=prior.get("head")) and re.fullmatch("[0-9a-f]{40}", prior["head"])
                and request["state"] == "dispatched"):
            snapshot = _collect_reserved(prior, request, for_replacement=True, timeline=timeline)
            if any(request.get(key, {}).get("closures") for key in ("link_record", "outstanding_record")):
                if read_prior_dispositions is not None:
                    read_prior_dispositions(snapshot)
                validate_outstanding_closures(snapshot)
        raise InvalidReview("Stale review reservation")
    return _collect_reserved(target, request, for_replacement=for_replacement, timeline=timeline)


@contextmanager
def _retained_evidence(covered: bool, kind: str):
    """A read failure for verified history needs restoration, not a replacement review."""
    try:
        yield
    except IncompleteHistory:
        raise
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, RecursionError,
            OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        if not covered:
            raise
        raise IncompleteHistory(kind) from exc


def _read_publications(target: dict, request: dict | None, *, for_replacement: bool,
                       timeline=()) -> tuple[list, list, list]:
    unreserved = request is None
    if unreserved:
        request = {}
    number = target["pr"]
    ref = "refs/heads/" + os.environ["DEFAULT_BRANCH"]
    repo_url = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}"
    coverage = request.get("outstanding_record", {}).get("coverage", [])
    with _retained_evidence(bool(coverage), "publication"):
        reviews = entries(f"pulls/{number}/reviews")
        comments = entries(f"pulls/{number}/comments")
    runs = {}
    spec_footer = r"(?:^|,)\s*workflow_id:\s*sdd-spec-review,"
    run_link = r",\s*run:\s*" + re.escape(repo_url) + r"/actions/runs/([1-9][0-9]*)\s*(?:,|$)"

    def footer_of(body: str) -> str:
        return body.rpartition("<!-- gh-aw-agentic-workflow:")[2].partition("-->")[0]

    # Legacy spec reviews have a footer but no record. Without a reservation,
    # any bot review must be accounted for: edited markers cannot prove origin.
    missing_sources = {event["id"] for event in timeline if event.get("event") == "reviewed" and _bot(event)
                       and (unreserved or not isinstance(body := event.get("body") or "", str)
                            or "```sdd-review-v1" in body or re.search(spec_footer, footer_of(body)))}
    for review in reviews:
        if not _bot(review):
            continue
        body = review.get("body") or ""
        if not isinstance(body, str):
            if any(row["review"] == review.get("id") for row in coverage):
                raise IncompleteHistory("publication")
            raise InvalidReview("Malformed review body")
        footer = footer_of(body)
        match = re.search(run_link, footer)
        if not re.search(spec_footer, footer):
            if unreserved:
                # Only an authenticated run of another workflow confirms an unrelated review.
                origin = api(f"actions/runs/{match[1]}") if match and "```sdd-review-v1" not in body else {}
                if (not origin or origin.get("id") != int(match[1])
                        or origin.get("repository", {}).get("id") != target["repository_id"]
                        or not _text(origin.get("path")) or origin["path"] == WORKFLOW
                        or not _positive(origin.get("workflow_id"))
                        or origin["workflow_id"] == api(f"actions/workflows/{Path(WORKFLOW).name}")["id"]):
                    raise IncompleteHistory()
                missing_sources.discard(review["id"])
            continue
        if match:
            runs.setdefault(int(match[1]), []).append(review)
            missing_sources.discard(review["id"])
        elif unreserved:
            raise IncompleteHistory()
    if missing_sources:
        raise IncompleteHistory("publication")

    for covered in coverage:
        with _retained_evidence(True, "publication"):
            copies = [review for review in runs.get(covered["run"], []) if review["id"] == covered["review"]]
            run_url = f"{repo_url}/actions/runs/{covered['run']}"
            body = published_body(copies[0], run_url, covered["attempt"]) if len(copies) == 1 else None
            if not body or digest(parse_record(body)) != covered["sha256"]:
                raise IncompleteHistory("publication")

    active, history = [], []

    def add_publication(entry: dict, *, restored: dict | None = None) -> None:
        attempt = entry["attempt"]
        # Receipt-only evidence may reconstruct the prior reservation for
        # replacement, but cannot serve as a current gate result.
        if restored is not None and not for_replacement:
            history.append(entry)
            return
        if attempt["request_id"] != request.get("request_id"):
            if restored is not None and attempt["run_id"] == request.get("run_id"):
                raise IncompleteHistory()
            history.append(entry)
            return
        if ((restored is not None and restored not in coverage)
                or entry["target"] != target or attempt["revision"] != request.get("revision")
                or not reserved_attempt(request, attempt["run_id"], attempt["run_attempt"])):
            if restored is not None:
                raise IncompleteHistory()
            raise InvalidReview("Reserved review no longer matches the target")
        active.append(entry)

    def covered_receipt(run_id: int, ordinal: int, artifacts: list) -> dict:
        with _retained_evidence(True, "publication"):
            return artifact(run_id, ordinal, "receipt", artifacts)

    def restore_covered(run_id: int, row: dict | None, artifacts: list) -> dict:
        ordinal = row["attempt"] if row is not None else 1
        receipt = covered_receipt(run_id, ordinal, artifacts)
        attempt = receipt.get("attempt")
        receipt_target = receipt.get("target")
        if (not isinstance(attempt, dict) or attempt.get("run_id") != run_id
                or attempt.get("run_attempt") != ordinal
                or (row is not None and (receipt.get("review_id") != row["review"]
                                         or receipt.get("sha256") != row["sha256"]))
                or not isinstance(receipt_target, dict)
                or receipt_target.get("repository_id") != target["repository_id"]
                or receipt_target.get("pr") != number
                or receipt.get("request_id") != attempt.get("request_id")):
            raise IncompleteHistory()
        with _retained_evidence(True, "run"):
            verify_run(attempt, target["repository_id"], finished=True)
        review = next((candidate for candidate in runs[run_id] if candidate["id"] == receipt["review_id"]), None)
        run_url = f"{repo_url}/actions/runs/{run_id}"
        body = published_body(review, run_url, ordinal) if review else None
        if not body or digest(parse_record(body)) != receipt["sha256"]:
            raise IncompleteHistory()
        return {"target": receipt_target, "attempt": attempt, "receipt": receipt,
                "review": dict(review, body=body)}

    known_runs = {row["run"] for record in (request.get("link_record"), request.get("outstanding_record"))
                  if record for row in record["coverage"]}
    with _retained_evidence(bool(known_runs), "run"):
        workflow_id = api(f"actions/workflows/{Path(WORKFLOW).name}")["id"]
    for run_id in sorted(runs):
        with _retained_evidence(run_id in known_runs, "run"):
            origin = api(f"actions/runs/{run_id}")
            if (origin.get("id") != run_id or origin.get("repository", {}).get("id") != target["repository_id"]
                    or not _positive(workflow_id) or not _positive(origin.get("workflow_id"))
                    or not _text(origin.get("path"))):
                raise IncompleteHistory("run" if run_id in known_runs else "")
            if origin["path"] != WORKFLOW or origin["workflow_id"] != workflow_id:
                if (origin["path"] != WORKFLOW and origin["workflow_id"] != workflow_id
                        and run_id not in known_runs and run_id != request.get("run_id")):
                    continue
                raise IncompleteHistory()
            artifacts = entries(f"actions/runs/{run_id}/artifacts", "artifacts")
            names = {meta["name"] for meta in artifacts}
            manifests = [meta for meta in artifacts
                         if re.fullmatch(rf"sdd-manifest-{run_id}-([1-9][0-9]*)", meta["name"])]
        expired_manifests = [meta for meta in manifests if meta.get("expired") is True]
        if unreserved:
            # Without a reservation only the original, uniquely receipted dispatch can seed history.
            receipts = [a for a in artifacts if a["name"].startswith(f"sdd-receipt-{run_id}-")]
            if (len(runs[run_id]) != 1 or len(receipts) != 1 or receipts[0]["expired"] is not False
                    or receipts[0]["name"] != f"sdd-receipt-{run_id}-1" or len(manifests) > 1
                    or (manifests and manifests[0]["name"] != f"sdd-manifest-{run_id}-1")):
                raise IncompleteHistory()
            if not manifests or expired_manifests:
                history.append(restore_covered(run_id, None, artifacts))
                continue
        covered = {
            (row["run"], row["attempt"]): row
            for record in (request.get("link_record"), request.get("outstanding_record"))
            if isinstance(record, dict)
            for row in record.get("coverage", [])
            if row["run"] == run_id
        }
        # A manifest can describe a new partial publication, not replace a lost receipt.
        for row in covered.values():
            receipts = [meta for meta in artifacts if meta["name"] == f"sdd-receipt-{run_id}-{row['attempt']}"]
            if len(receipts) != 1 or receipts[0].get("expired") is not False:
                raise IncompleteHistory("publication")
        if not manifests or len(expired_manifests) == len(manifests):
            if not covered or {row["review"] for row in covered.values()} != {review["id"] for review in runs[run_id]}:
                raise IncompleteHistory()
            for row in covered.values():
                add_publication(restore_covered(run_id, row, artifacts), restored=row)
            continue
        represented = set()
        for meta in manifests:
            match = re.fullmatch(rf"sdd-manifest-{run_id}-([1-9][0-9]*)", meta["name"])
            ordinal = int(match[1])
            if meta.get("expired") is True:
                row = covered.get((run_id, ordinal))
                if row is None:
                    raise IncompleteHistory()
                add_publication(restore_covered(run_id, row, artifacts), restored=row)
                represented.add(row["review"])
                continue
            with _retained_evidence((run_id, ordinal) in covered, "publication"):
                manifest = artifact(run_id, ordinal, "manifest", artifacts)
            bound, attempt = manifest["target"], manifest["attempt"]
            if bound["pr"] != number or bound["repository_id"] != target["repository_id"]:
                if unreserved:
                    raise IncompleteHistory()
                continue
            if (attempt["run_id"] != run_id or attempt["run_attempt"] != ordinal or attempt["ref"] != ref
                    or attempt["workflow"] != WORKFLOW):
                raise InvalidReview("Wrong publication origin")
            finished = f"sdd-receipt-{run_id}-{ordinal}" in names
            with _retained_evidence((run_id, ordinal) in covered, "run"):
                verify_run(attempt, target["repository_id"], finished=finished)
            run_url = f"{repo_url}/actions/runs/{run_id}"
            candidates = runs[run_id]
            entry = {"target": bound, "attempt": attempt}
            if finished:
                receipt = (covered_receipt(run_id, ordinal, artifacts) if (run_id, ordinal) in covered
                           else artifact(run_id, ordinal, "receipt", artifacts))
                candidates = [r for r in candidates if r["id"] == receipt["review_id"]]
                expected = {"target": receipt["target"], "attempt": receipt["attempt"],
                            "sha256": receipt["sha256"], "count": receipt["count"],
                            "mirrors": {k: v["sha256"] for k, v in receipt["mirrors"].items()}}
                if digest(manifest) != digest(expected):
                    raise InvalidReview("Receipt differs from the publication manifest")
                entry["receipt"] = receipt
            else:
                entry["manifest"] = manifest
            matches = [dict(r, body=body) for r in candidates if (body := published_body(r, run_url, ordinal))]
            if len(matches) != 1:
                raise InvalidReview("Missing or ambiguous publication")
            entry["review"] = matches[0]
            if expired_manifests:
                represented.add(matches[0]["id"])
            add_publication(entry)
        if expired_manifests and represented != {review["id"] for review in runs[run_id]}:
            raise IncompleteHistory()
    sources = {p["review"]["id"] for p in [*history, *active]}
    retained_roots = {
        mirror["root"]
        for record in (request.get("link_record"), request.get("outstanding_record"))
        if isinstance(record, dict)
        for finding in record.get("findings", [])
        for mirror in finding.get("mirrors", [])
        if isinstance(mirror, dict) and _positive(mirror.get("root"))
    }
    roots = [c for c in comments if not c.get("in_reply_to_id")
             and (c["pull_request_review_id"] in sources or c.get("id") in retained_roots)]
    return active, history, roots


def collect_carried(request: dict, timeline=()) -> dict | None:
    """Replay only historical evidence for dispatch, never as a pending head's gate result."""
    record = request["outstanding_record"]
    if request["state"] != "pending" or request.get("link_record") != record:
        raise IncompleteHistory()
    validate_reservation_history(request)
    return collect_history(request["target"], request, timeline=timeline)


def collect_history(target: dict, request: dict | None = None, *, timeline=()) -> dict | None:
    """Rebuild publication history for scheduling, with or without a pending reservation."""
    record = request["outstanding_record"] if request is not None else None
    active, history, roots = _read_publications(target, request, for_replacement=True, timeline=timeline)
    if active:
        raise IncompleteHistory()
    if not history:
        if record and (record["coverage"] or record["findings"] or record["closures"]):
            raise IncompleteHistory()
        return None
    history.sort(key=lambda entry: entry["review"]["id"])
    latest = history.pop()
    snapshot = dict(latest, history=history, complete=True, default_ref="refs/heads/" + os.environ["DEFAULT_BRANCH"],
                    request_id=latest["attempt"]["request_id"], threads=roots)
    coverage = publication_coverage(snapshot)
    if record and coverage != record["coverage"]:
        raise IncompleteHistory()
    pr_url = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}/pull/{target['pr']}"
    reconcile(snapshot, pr_url, strict_mirrors=True)
    return snapshot


def _collect_reserved(target: dict, request: dict, *, for_replacement: bool = False, timeline=()) -> dict:
    if request["state"] == "pending":
        if "outstanding_record" in request or "link_record" in request or request.get("open"):
            try:
                collect_carried(request, timeline)
            except KeyError as exc:
                raise IncompleteHistory() from exc
        return dict(same_repo=True, complete=False, pending=True, target=target, request_id=request["request_id"])
    active, history, roots = _read_publications(target, request, for_replacement=for_replacement, timeline=timeline)
    if len(active) != 1:
        raise InvalidReview("Expected a complete current review")
    ref = "refs/heads/" + os.environ["DEFAULT_BRANCH"]
    pr_url = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}/pull/{target['pr']}"
    snapshot = dict(active[0], history=history, complete=True, same_repo=True, default_ref=ref,
                    request_id=request["request_id"], threads=roots)
    if "outstanding_record" in request:
        snapshot["outstanding_record"] = request["outstanding_record"]
    if "link_record" in request:
        snapshot["link_record"] = request["link_record"]
    validate_retained_record_sources(snapshot, pr_url)
    findings, _ = reconcile(snapshot, pr_url)
    _validate_links(parse_record(snapshot["review"]["body"]), request.get("link_open", request["open"]))
    for key, expected in request["open"].items():
        if key not in findings or change_digest(findings[key]["item"]) != expected:
            raise IncompleteHistory()
    return snapshot


def publish(stage: str) -> None:
    env = os.environ
    repo, pr = env["GITHUB_REPOSITORY"], int(env["PR"])
    run_id, number = int(env["GITHUB_RUN_ID"]), int(env["GITHUB_RUN_ATTEMPT"])
    target = live_target(api(f"pulls/{pr}"), int(env["GITHUB_REPOSITORY_ID"]))
    request = reservation(target)
    if (env["GITHUB_EVENT_NAME"] != "workflow_dispatch" or env["GITHUB_REF"] != "refs/heads/" + env["DEFAULT_BRANCH"]
            or request["request_id"] != env["REQUEST_ID"] or target["head"] != env["REVIEW_HEAD"]
            or target["pr"] != pr or request["revision"] != env["GITHUB_SHA"]
            or not reserved_attempt(request, run_id, number)):
        raise InvalidReview("Stale publication request")
    attempt = {"request_id": request["request_id"], "run_id": run_id, "run_attempt": number,
               "revision": env["GITHUB_SHA"], "ref": env["GITHUB_REF"], "workflow": WORKFLOW,
               "checkout": target["head"]}
    if stage == "manifest":
        output = json.loads(Path(env["GH_AW_AGENT_OUTPUT"]).read_bytes(), object_pairs_hook=_unique_object)
        data = proposal(output["items"], target, attempt, repo, request.get("link_open", request["open"]))
    elif stage == "receipt":
        verify_run(attempt, target["repository_id"], finished=False)
        artifacts = entries(f"actions/runs/{run_id}/artifacts", "artifacts")
        manifest = artifact(run_id, number, "manifest", artifacts)
        url = f"{env['GITHUB_SERVER_URL']}/{repo}"
        data = read_back(manifest, target, attempt, f"{url}/actions/runs/{run_id}", f"{url}/pull/{pr}",
                         entries(f"pulls/{pr}/reviews"), entries(f"pulls/{pr}/comments"),
                         request.get("link_open", request["open"]))
        if live_target(api(f"pulls/{pr}"), target["repository_id"]) != target or reservation(target) != request:
            raise InvalidReview("Request moved during read-back")
    else:
        raise InvalidReview("Unknown publication stage")
    (Path(env["RUNNER_TEMP"]) / f"{stage}.json").write_text(json.dumps(data), encoding="utf-8")


if __name__ == "__main__":
    try:
        if sys.argv[1] == "installation":
            require_installation(Path(__file__).resolve().parents[2])
            print("sdd-spec-findings-v1")
        elif sys.argv[1] in ("stamp", "verify"):
            gate_stamp(final=sys.argv[1] == "verify")
        else:
            publish(sys.argv[1])
    except (InvalidReview, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError,
            zipfile.BadZipFile, RecursionError):
        if sys.argv[1] in ("installation", "stamp", "verify"):
            sys.exit("::error::Verify the default branch installation and revision. Request a fresh PR event or rebuild the merge queue.")
        sys.exit("Cannot verify spec publication. Request a fresh review with sdd:re-review.")
