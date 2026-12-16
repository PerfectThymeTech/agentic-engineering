"""Pure review policy for snapshots supplied by the trusted SDD collector."""

from __future__ import annotations

import hashlib
import json
import re

FINDING_FIELDS = {"id", "severity", "intent", "disposition", "location", "requirement", "rationale", "prior_id"}
WORKFLOW = ".github/workflows/sdd-spec-review.lock.yml"
BOT = "github-actions[bot]"


class InvalidReview(ValueError):
    """A fixed diagnostic safe to show in the required check."""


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
    return record


def _excerpt(text: str) -> str:
    # One plain-text row, never a mention, Markdown link or Actions command.
    text = re.sub(r"https?://\S+", "", text, flags=re.I)
    return " ".join(re.sub(r"[^\w .,;()+/-]|_", " ", text).split())[:160]


def digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def mirror_digest(comment: dict) -> str:
    """Bind the content and the original anchor, even after a push moves the line."""
    line = comment.get("original_line", comment.get("line"))
    start = comment.get("original_start_line", comment.get("start_line"))
    side = comment.get("side", "RIGHT")
    if (not _text(comment.get("path")) or not _text(comment.get("body")) or not _positive(line)
            or (start is not None and (not _positive(start) or start > line)) or side not in ("LEFT", "RIGHT")):
        raise InvalidReview("Invalid inline anchor")
    return digest({"body": comment["body"], "path": comment["path"], "line": line, "start_line": start, "side": side})


def _bot(entry: dict) -> bool:
    user = entry.get("user")
    return isinstance(user, dict) and user.get("login") == BOT


def _publication(item: dict, target: dict, ref: str, pr_url: str) -> dict:
    review, receipt, attempt = item.get("review"), item.get("receipt"), item.get("attempt")
    if not all(isinstance(part, dict) for part in (review, receipt, attempt)):
        raise InvalidReview("Missing review, receipt or attempt")
    bound = item.get("target")
    if (not isinstance(bound, dict) or any(not _positive(bound.get(k)) or bound[k] != target[k]
                                          for k in ("repository_id", "pr"))
            or not _text(bound.get("branch")) or not _text(bound.get("head"))
            or not re.fullmatch("[0-9a-f]{40}", bound["head"]) or receipt.get("target") != bound):
        raise InvalidReview("Wrong publication target")
    head = bound["head"]
    review_id = review.get("id")
    source = f"{pr_url}#pullrequestreview-{review_id}"
    if (not _positive(review_id) or not _bot(review) or review.get("state") != "COMMENTED"
            or review.get("html_url") != source or review.get("commit_id") != head
            or attempt.get("workflow") != WORKFLOW or attempt.get("ref") != ref
            or not _positive(attempt.get("run_id")) or not _positive(attempt.get("run_attempt"))
            or attempt.get("checkout") != head or not _text(attempt.get("request_id"))
            or receipt.get("expired", False) is not False or not _positive(receipt.get("review_id"))
            or receipt["review_id"] != review_id
            or receipt.get("request_id") != attempt["request_id"]):
        raise InvalidReview("Review does not match the publication receipt")

    record = parse_record(review.get("body"))
    if (receipt.get("sha256") != digest(record)
            or receipt.get("verdict") != record["verdict"] or type(receipt.get("count")) is not int
            or receipt["count"] != record["count"]):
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


def reconcile(snapshot: dict, pr_url: str, *, closed=frozenset()) -> tuple[dict, bool]:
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
            if any(previous[k] != entry[k] for k in ("review", "receipt", "attempt")):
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
    partial = False
    for review_id, (entry, record) in sorted(publications.items()):
        mirrors = entry["receipt"].get("mirrors")
        keys = {f["id"] for f in record["findings"]}
        try:
            actual = read_mirrors(comments.get(review_id, []), keys)
            if actual != mirrors:
                raise InvalidReview("Incomplete inline publication")
        except InvalidReview:
            partial, actual = True, {}
        linked = set()
        for item in record["findings"]:
            key = item["id"]
            stable = item.get("prior_id", f"R{review_id}{key}")
            if "prior_id" in item:
                previous = findings.get(stable)
                if (not previous or stable in closed or stable in linked or previous["review_id"] == review_id
                        or any(previous["item"].get(k) != item.get(k)
                               for k in ("intent", "severity", "location", "requirement", "rationale"))):
                    raise InvalidReview("Unknown, closed or conflicting prior finding")
                linked.add(stable)
            finding = findings.setdefault(stable, {"sources": [], "roots": []})
            finding.update(item=item, review_id=review_id)
            finding["sources"].append(entry["review"]["html_url"])
            if key in actual:
                finding["roots"].append(actual[key]["root"])
    return {k: v for k, v in findings.items() if k not in closed}, partial


def evaluate(raw: str, *, repository_id: str, pr: str, head: str, branch: str, pr_url: str) -> tuple[bool, list[str]]:
    """Return whether the review blocks, and the check summary. Only an explicit fork is excluded."""
    snapshot = json.loads(raw, object_pairs_hook=_unique_object)
    if not isinstance(snapshot, dict) or type(snapshot.get("same_repo")) is not bool:
        raise InvalidReview("Unknown review scope")
    if not snapshot["same_repo"]:
        return False, []

    target = snapshot.get("target")
    if (not isinstance(target, dict) or not _positive(target.get("repository_id"))
            or str(target["repository_id"]) != repository_id or not _positive(target.get("pr"))
            or str(target["pr"]) != pr or not re.fullmatch(r"[0-9a-f]{40}", head)
            or target.get("head") != head or not _text(target.get("branch"))
            or (branch and target["branch"] != branch)):
        raise InvalidReview("Review target does not match the current PR")
    findings, partial = reconcile(snapshot, pr_url)

    index = snapshot.get("index_url")
    if isinstance(index, str) and re.fullmatch(re.escape(pr_url) + r"#issuecomment-[1-9][0-9]*", index):
        action = f"see the [triage index]({index})"
    else:
        action = "add `sdd:re-triage` to refresh the index"
    blockers, advice = [], []
    for stable, finding in findings.items():
        item = finding["item"]
        location = item.get("location") or item["requirement"]
        links = [f"[review]({url})" for url in finding["sources"]]
        links += [f"[inline]({pr_url}#discussion_r{root})" for root in finding["roots"]]
        row = (f"- `{stable}` {item['severity']} {' '.join(links)} "
               f"{_excerpt(location)} — {_excerpt(item['rationale'])}")
        if item["intent"] == "change":
            blockers.append(f"{row} — Triage: fix or escalate; {action}.")
        else:
            advice.append(row)
    if partial:
        blockers.append("- Incomplete inline publication. Request a fresh review with `sdd:re-review`.")
    count = len(blockers)
    lines = [f"{count} blocker{'s' if count != 1 else ''} at `{head}`", ""]
    if blockers:
        lines += [*blockers, ""]
    if advice:
        lines += ["Advisory notes:", "", *advice, ""]
    return bool(blockers), lines
