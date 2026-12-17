"""Validate one feature's clarify or analyze records, from JSON stdin to JSON stdout.

The caller supplies the original scan independently of the grouped choices.
Structural validity neither authenticates a source nor passes a gate.
"""

import json
import re
import sys
from collections import Counter, defaultdict
from copy import deepcopy
from urllib.parse import urlsplit


def _record(value, name, required, optional=()):
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")
    missing = set(required) - value.keys()
    if missing:
        raise ValueError(f"{name} missing {', '.join(sorted(missing))}")
    if value.keys() - set(required) - set(optional):
        raise ValueError(f"unexpected field in {name}")


def _text(value, name):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(f"invalid {name}")


def _link(value):
    _text(value, "link")
    url = urlsplit(value)
    if re.search(r"[\s\\]", value) or value.startswith("/"):
        raise ValueError("invalid link")
    if url.scheme:
        if url.scheme != "https" or not url.hostname or url.username is not None or url.port == 0:
            raise ValueError("invalid HTTPS link")
    elif not url.path.endswith(".md") and not (value.startswith("#") and url.fragment):
        raise ValueError("expected an HTTPS or document link")


def _array(value, name):
    if not isinstance(value, list):
        raise ValueError(f"{name} must be an array")
    return value


def _identifier(value, pattern, name):
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError(f"invalid {name}")


def _qid(value):
    _identifier(value, r"Q[1-9][0-9]*", "question ID")


def _finding_id(value):
    _identifier(value, r"[A-Za-z][A-Za-z0-9_-]*", "finding ID")


def _pass(value):
    if type(value) is not int or value < 1:
        raise ValueError("invalid analysis pass")


def _stage(record):
    if record["gate"] not in ("clarify", "analyze"):
        raise ValueError("expected clarify or analyze")
    _text(record["revision"], "revision")


def _scope(record, feature):
    if record["feature"] != feature:
        raise ValueError("record belongs to another feature")
    for key in ("scope", "rationale"):
        _text(record[key], key)
    for premise in _array(record["premises"], "premises"):
        _text(premise, "premise")


def _evidence(record, feature):
    _record(record, "evidence", ("feature", "authority", "author", "answer", "source",
                                 "revision", "scope", "premises", "rationale"), ("supersedes",))
    _scope(record, feature)
    if record["authority"] not in ("human", "rule"):
        raise ValueError("invalid evidence authority")
    for key in ("author", "answer", "revision"):
        _text(record[key], key)
    _link(record["source"])
    if "supersedes" in record:
        _link(record["supersedes"])


def _reply(record, feature):
    _record(record, "reply", ("feature", "gate", "revision", "author", "source", "answers"))
    if record["feature"] != feature:
        raise ValueError("reply belongs to another feature")
    _stage(record)
    _text(record["author"], "author")
    _link(record["source"])
    if not isinstance(record["answers"], dict) or not record["answers"]:
        raise ValueError("expected named answers")
    for qid, answer in record["answers"].items():
        _qid(qid)
        _text(answer, "answer")


def _finding(record):
    _record(record, "finding", ("revision", "pass", "id", "severity", "location", "summary", "source"))
    _finding_id(record["id"])
    _pass(record["pass"])
    if record["severity"] not in ("LOW", "MEDIUM", "HIGH", "CRITICAL"):
        raise ValueError("invalid finding severity")
    for key in ("revision", "location", "summary"):
        _text(record[key], key)
    _link(record["source"])


def _choice(record, feature):
    _record(record, "choice", ("feature", "id", "question", "scope", "premises", "consequences",
                               "prerequisites", "options", "recommendation", "rationale",
                               "requirements", "findings", "evidence"), ("decision", "presented"))
    _qid(record["id"])
    if "decision" in record:
        _text(record["decision"], "decision")
    if "presented" in record:
        shown = record["presented"]
        _record(shown, "presentation", ("gate", "revision", "status"))
        _stage(shown)
        if shown["status"] not in ("ready", "blocked", "settled", "superseded"):
            raise ValueError("invalid presentation status")
    _scope(record, feature)
    for key in ("question", "consequences", "recommendation"):
        _text(record[key], key)
    for qid in _array(record["prerequisites"], "prerequisites"):
        _qid(qid)
    options = record["options"]
    if not isinstance(options, dict) or record["recommendation"] not in options:
        raise ValueError("recommendation must name a current option")
    for name, description in options.items():
        _text(name, "option")
        _text(description, "option description")
    if not _array(record["requirements"], "requirements"):
        raise ValueError("missing requirement links")
    for link in record["requirements"]:
        _link(link)
    for finding in _array(record["findings"], "findings"):
        _finding(finding)
    for evidence in _array(record["evidence"], "evidence"):
        _evidence(evidence, feature)


def _inventory(scan, revision):
    _record(scan, "scan", ("revision", "pass", "finding_ids"))
    if scan["revision"] != revision:
        raise ValueError("stale scan revision")
    _pass(scan["pass"])
    expected = set()
    for fid in _array(scan["finding_ids"], "finding_ids"):
        _finding_id(fid)
        if fid in expected:
            raise ValueError(f"duplicate scan ID: {fid}")
        expected.add(fid)
    return expected


def _dispositions(view, scan, expected):
    """Count only current output, never historical or superseded coverage."""
    dispositions = {}
    for status in ("ready", "blocked", "settled"):
        for choice in view[status]:
            for finding in choice["findings"]:
                fid = finding["id"]
                if not scan or finding["revision"] != scan["revision"] or finding["pass"] != scan["pass"]:
                    raise ValueError(f"finding {fid} does not belong to this scan")
                if fid in dispositions:
                    raise ValueError(f"multiple dispositions for {fid}")
                dispositions[fid] = {
                    "choice": choice["id"], "status": status, "source": finding["source"],
                    "revision": finding["revision"], "pass": finding["pass"],
                }
    missing = expected - dispositions.keys()
    unknown = dispositions.keys() - expected
    if missing or unknown:
        raise ValueError(f"finding coverage mismatch: missing {sorted(missing)}, unknown {sorted(unknown)}")
    return dispositions


def _identity(item):
    # The caller supplies the same decision label only after checking equivalence.
    return item.get("decision", item["question"]), item["scope"], item["consequences"]


def _terms(item):
    return (_identity(item), tuple(sorted(item["premises"])), tuple(sorted(item["options"].items())),
            item["recommendation"], tuple(sorted(item["prerequisites"])))


def _add_evidence(item, evidence):
    normalized = dict(evidence, premises=sorted(evidence["premises"]))
    if not any(dict(old, premises=sorted(old["premises"])) == normalized for old in item["evidence"]):
        item["evidence"].append(evidence)


def _coalesce(candidates):
    items = deepcopy(candidates)
    ids = set()
    for item in items:
        if item["id"] in ids:
            raise ValueError(f"duplicate current choice: {item['id']}")
        ids.add(item["id"])
        item.pop("presented", None)

    # Each merge can make dependents equivalent, even when listed before their prerequisites.
    while True:
        groups = {}
        aliases = {}
        for item in items:
            group = groups.setdefault(_terms(item), item)
            if group is item:
                continue
            aliases[item["id"]] = group["id"]
            group["requirements"] = list(dict.fromkeys(group["requirements"] + item["requirements"]))
            group["findings"].extend(item["findings"])
            for evidence in item["evidence"]:
                _add_evidence(group, evidence)
        if not aliases:
            return items
        items = list(groups.values())
        for item in items:
            item["prerequisites"] = list(dict.fromkeys(aliases.get(q, q) for q in item["prerequisites"]))


def _group(previous, candidates):
    """Map scan-local numbers to stable IDs without assigning a legacy collision."""
    historical = defaultdict(set)
    exact = defaultdict(set)
    owners = defaultdict(set)
    for item in previous:
        owners[item["id"]].add(_identity(item))
    for item in previous:
        if len(owners[item["id"]]) == 1:
            historical[_identity(item)].add(item["id"])
            exact[_terms(item)].add(item["id"])
    highest = max((int(qid[1:]) for qid in owners), default=0)
    groups = _coalesce(candidates)
    aliases = {item["id"]: item for item in groups}
    variants = Counter(_identity(item) for item in groups)
    used = set()
    next_number = highest + 1
    for item in groups:
        ids = exact[_terms(item)]
        if not ids and variants[_identity(item)] == 1:
            ids = historical[_identity(item)]
        qid = next(iter(ids)) if len(ids) == 1 else None
        if not qid or qid in used:
            qid = item["id"]
            if int(qid[1:]) <= highest:
                while f"Q{next_number}" in aliases or f"Q{next_number}" in used:
                    next_number += 1
                qid = f"Q{next_number}"
        item["id"] = qid
        used.add(qid)
    for item in groups:
        item["prerequisites"] = list(dict.fromkeys(
            aliases[qid]["id"] if qid in aliases else qid for qid in item["prerequisites"]))
    return groups


def _answer(item, raw, gate):
    text = raw.strip()
    options = item["options"]
    if re.match(r'''[>@`"']|(?:approve|accept|defer|stop|done|proceed|all|skip|not sure|either)\b''', text, re.I):
        return None
    if text.casefold() in ("yes", "recommended", "suggested"):
        text = item["recommendation"]
    matches = [name for name in options if name.casefold() == text.casefold()]
    if len(matches) == 1 and matches[0].casefold() != "short":
        answer = options[matches[0]]
    elif not matches and "Short" in options and len(text.split()) <= (5 if gate == "clarify" else 10):
        if text.endswith("?") or re.fullmatch(r"[A-Za-z](?:\s*(?:or|and|[/,])\s*[A-Za-z])?", text, re.I):
            return None
        answer = text
    else:
        return None
    if re.match(r"approve\b|accept\b.*\brisk\b", answer.strip(), re.I):
        return None
    return answer


def _unchanged(old, item):
    return (_terms(old) == _terms(item) and set(old["requirements"]) == set(item["requirements"])
            and {f["id"]: f for f in old["findings"]} == {f["id"]: f for f in item["findings"]})


def _apply_replies(data, choices):
    """Resolve against the frozen presentation, never a newly allocated or unblocked ID."""
    shown = defaultdict(list)
    for old in data["previous"]:
        presentation = old.get("presented")
        if presentation and all(presentation[k] == data[k] for k in ("gate", "revision")):
            shown[old["id"]].append(old)
    available = {}
    for item in choices:
        records = shown[item["id"]]
        if (len(records) == 1 and records[0]["presented"]["status"] == "ready"
                and not item["prerequisites"] and _unchanged(records[0], item)):
            available[item["id"]] = item

    settled = set()
    for reply in data["replies"]:
        if reply["revision"] != data["revision"] or reply["gate"] != data["gate"]:
            continue
        for qid, raw in reply["answers"].items():
            item = available.get(qid)
            if not item:
                continue
            answer = _answer(item, raw, data["gate"])
            if not answer:
                continue
            evidence = {
                "feature": data["feature"], "authority": "human", "author": reply["author"],
                "answer": answer, "source": reply["source"], "revision": reply["revision"],
                "scope": item["scope"], "premises": item["premises"],
                "rationale": f"Explicit reply to {qid} in {data['gate']}",
            }
            _add_evidence(item, evidence)
            settled.add(qid)
    return {qid for qid in settled if len({e["answer"] for e in available[qid]["evidence"]}) == 1}


def reconcile(data):
    """Return a read-only decision view, not a gate result."""
    _record(data, "input", ("feature", "gate", "revision", "previous", "candidates", "replies"), ("scan",))
    feature = data["feature"]
    _identifier(feature, r"[0-9]{3,}-[a-z0-9]+(?:-[a-z0-9]+)*", "feature")
    _stage(data)
    if data["gate"] == "clarify" and "scan" in data:
        raise ValueError("analysis scan supplied for clarification")
    scan = data.get("scan")
    expected = _inventory(scan, data["revision"]) if data["gate"] == "analyze" else set()
    for previous in _array(data["previous"], "previous"):
        _choice(previous, feature)
    for reply in _array(data["replies"], "replies"):
        _reply(reply, feature)

    view = {"ready": [], "blocked": [], "settled": [], "superseded": []}
    for choice in _array(data["candidates"], "candidates"):
        _choice(choice, feature)
    choices = _group(data["previous"], data["candidates"])
    settled = _apply_replies(data, choices)
    for choice in choices:
        status = "blocked" if choice["prerequisites"] else "ready"
        if choice["id"] in settled:
            status = "settled"
        view[status].append(choice)
    view["dispositions"] = _dispositions(view, scan, expected)
    return view


def _unique_object(pairs):
    # A normal JSON decoder silently keeps the last of two conflicting answers.
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def main():
    try:
        data = json.load(sys.stdin, object_pairs_hook=_unique_object)
        view = reconcile(data)
    except (ValueError, RecursionError) as exc:
        print(f"Invalid decision records: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(view))
    return 0


if __name__ == "__main__":
    sys.exit(main())
