"""Validate one feature's clarify or analyze records, from JSON stdin to JSON stdout.

The caller supplies the original scan independently of the grouped choices.
Structural validity neither authenticates a source nor passes a gate.
"""

import json
import re
import sys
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
                               "requirements", "findings", "evidence"))
    _qid(record["id"])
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


def reconcile(data):
    """Return a read-only view. Evidence and replies alone do not settle choices."""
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
    current_ids = set()
    for choice in _array(data["candidates"], "candidates"):
        _choice(choice, feature)
        if choice["id"] in current_ids:
            raise ValueError(f"duplicate current choice: {choice['id']}")
        current_ids.add(choice["id"])
        status = "blocked" if choice["prerequisites"] else "ready"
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
