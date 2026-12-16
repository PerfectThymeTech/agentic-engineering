"""Pure review policy for snapshots supplied by the trusted SDD collector."""

from __future__ import annotations

import hashlib
import json
import re

FINDING_FIELDS = {"id", "severity", "intent", "disposition", "location", "requirement", "rationale", "prior_id"}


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

    review, receipt, attempt = snapshot.get("review"), snapshot.get("receipt"), snapshot.get("attempt")
    if not all(isinstance(part, dict) for part in (review, receipt, attempt)):
        raise InvalidReview("Missing review, receipt or attempt")
    review_id = review.get("id")
    source = f"{pr_url}#pullrequestreview-{review_id}"
    if (not _positive(review_id) or review.get("html_url") != source or review.get("commit_id") != head
            or attempt.get("checkout") != head or not _text(attempt.get("request_id"))
            or receipt.get("target") != target or not _positive(receipt.get("review_id"))
            or receipt["review_id"] != review_id
            or receipt.get("request_id") != attempt["request_id"]):
        raise InvalidReview("Review does not match the publication receipt")

    record = parse_record(review.get("body"))
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    if (receipt.get("sha256") != hashlib.sha256(canonical).hexdigest()
            or receipt.get("verdict") != record["verdict"] or type(receipt.get("count")) is not int
            or receipt["count"] != record["count"]):
        raise InvalidReview("Published findings differ from the receipt")

    index = snapshot.get("index_url")
    if isinstance(index, str) and re.fullmatch(re.escape(pr_url) + r"#issuecomment-[1-9][0-9]*", index):
        action = f"see the [triage index]({index})"
    else:
        action = "add `sdd:re-triage` to refresh the index"
    blockers, advice = [], []
    for item in record["findings"]:
        location = item.get("location") or item["requirement"]
        row = (f"- `R{review_id}{item['id']}` {item['severity']} [review]({source}) "
               f"{_excerpt(location)} — {_excerpt(item['rationale'])}")
        if item["intent"] == "change":
            blockers.append(f"{row} — Triage: fix or escalate; {action}.")
        else:
            advice.append(row)
    count = len(blockers)
    lines = [f"{count} blocker{'s' if count != 1 else ''} at `{head}`", ""]
    if blockers:
        lines += [*blockers, ""]
    if advice:
        lines += ["Advisory notes:", "", *advice, ""]
    return bool(blockers), lines
