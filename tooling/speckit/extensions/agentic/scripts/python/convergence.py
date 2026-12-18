"""Select convergence work from a verified snapshot, from JSON stdin to stdout.

The caller authenticates approval and inventories sources independently of
their impact relationships. Selection is not evidence that any check ran.
"""

import json
import re
import sys
from collections import defaultdict


INPUTS = {"spec", "plan", "tasks", "constitution", "implementation", "tests", "config"}
SOURCES = {
    "requirements": r"FR-[0-9]+",
    "acceptance": r"US[0-9]+/AC[0-9]+",
    "success": r"SC-[0-9]+",
    "plan": r"plan:\S+",
    "tasks": r"T[0-9]+",
    "constitution": r"constitution:\S+",
    "tests": r"test:\S+",
}
SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW")


class _Incomplete(ValueError):
    """Missing context can broaden selection, but missing current inputs must stop it."""


def _record(value, fields, name, optional=()):
    if not isinstance(value, dict) or value.keys() - fields - set(optional):
        raise ValueError(f"invalid {name} fields")
    if fields - value.keys():
        raise _Incomplete(f"missing {name} fields")


def _text(value, name):
    if not isinstance(value, str) or not value or not value.isprintable() or value != value.strip():
        raise ValueError(f"invalid {name}")


def _references(values, name, *, required=False):
    if not isinstance(values, list) or (required and not values):
        raise ValueError(f"invalid {name} list")
    for value in values:
        _text(value, name)
    unique = set(values)
    if len(unique) != len(values):
        raise ValueError(f"duplicate {name}")
    return unique


def _snapshot(snapshot):
    revisions = {"approval", "head", "base", "tree"}
    _record(snapshot, revisions | {"feature", "inputs"}, "snapshot")
    _text(snapshot["feature"], "feature")
    _record(snapshot["inputs"], INPUTS, "snapshot input")
    versions = [snapshot[key] for key in revisions]
    versions.extend(snapshot["inputs"].values())
    for revision in versions:
        if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", revision):
            raise ValueError("expected a full revision or content digest")


def _source_keys(sources):
    _record(sources, SOURCES.keys(), "source")
    keys = set()
    for category, pattern in SOURCES.items():
        group = _references(sources[category], category, required=True)
        if any(not re.fullmatch(pattern, key) for key in group):
            raise ValueError(f"invalid {category} key")
        keys.update(group)
    return keys


def _inventory(sources, inventory, checks):
    keys = _source_keys(sources)
    _record(inventory, keys, "inventory")
    tests = set(sources["tests"])
    for key, item in inventory.items():
        _record(item, {"inputs", "dependents", "checks"}, "obligation")
        _references(item["inputs"], "input", required=True)
        if not _references(item["dependents"], "dependent") <= keys:
            raise _Incomplete("unknown dependent")
        related = _references(item["checks"], "related check", required=key in tests)
        if not related <= checks:
            raise _Incomplete("unknown check")


def _validate_inputs(record):
    _snapshot(record["snapshot"])
    checks = _references(record["checks"], "check", required=True)
    _inventory(record["sources"], record["inventory"], checks)


def _full(request, reason):
    return {
        "type": "full", "reason": reason,
        "selected": list(request["inventory"]), "omitted": [], "checks": request["checks"],
    }


def _closure(records, seeds, changed):
    """Union earlier and current edges so deletions and reversions retain their consumers."""
    consumers = defaultdict(set)
    related = defaultdict(set)
    tests = defaultdict(set)
    unmapped = changed.copy()
    for record in records:
        for key, item in record["inventory"].items():
            for source in item["inputs"]:
                if source in changed:
                    seeds.add(key)
                    unmapped.discard(source)
            consumers[key].update(item["dependents"])
            related[key].update(item["checks"])
        for key in record["sources"]["tests"]:
            for check in record["inventory"][key]["checks"]:
                tests[check].add(key)

    selected, checks = set(), set()
    pending = list(seeds)
    while pending:
        key = pending.pop()
        if key in selected:
            continue
        selected.add(key)
        pending.extend(consumers[key])
        for check in related[key] - checks:
            checks.add(check)
            pending.extend(tests[check])
    return selected, checks, unmapped


def _outstanding(history, current):
    unresolved = set()
    for index, record in enumerate(history):
        _record(record, {"ordinal", "type", "snapshot", "sources", "inventory", "checks",
                         "checked", "unresolved"}, "pass")
        _validate_inputs(record)
        if type(record["ordinal"]) is not int or record["ordinal"] < 1 or record["type"] not in ("full", "focused"):
            raise ValueError("invalid comparison identity")
        if index and record["ordinal"] != history[index - 1]["ordinal"] + 1:
            raise _Incomplete("missing intervening comparison")
        if not index and record["type"] != "full":
            raise _Incomplete("missing full baseline")
        if any(record["snapshot"][field] != current[field] for field in ("feature", "approval")):
            raise _Incomplete("unrelated baseline")
        checked = _references(record["checked"], "checked key")
        gaps = _references(record["unresolved"], "unresolved key")
        keys = record["inventory"].keys()
        if not checked or not checked <= keys or not gaps <= keys or (record["type"] == "full" and checked != keys):
            raise _Incomplete("incomplete baseline or intervening coverage")
        unresolved.difference_update(checked)
        unresolved.update(gaps)
    return unresolved


def _intermediate(request):
    history = request.get("history", [])
    impact = request.get("impact", {})
    if not isinstance(history, list) or not isinstance(impact, dict):
        raise ValueError("invalid comparison context")
    if not history or not impact:
        return _full(request, "missing baseline or impact evidence")

    _record(impact, {"from", "scope", "reason", "changed", "affected", "regressions"},
            "impact", optional={"bookkeeping"})
    _text(impact["scope"], "impact scope")
    if impact["scope"] != "bounded" or impact["reason"] == "":
        return _full(request, "broad or uncertain impact")
    _text(impact["reason"], "impact reason")
    if "bookkeeping" in impact:
        _text(impact["bookkeeping"], "bookkeeping evidence")
    current = request["snapshot"]
    seeds = _outstanding(history, current)
    seeds.update(_references(impact["affected"], "affected use"))
    seeds.update(_references(impact["regressions"], "risk"))
    previous = history[-1]
    _snapshot(impact["from"])
    if impact["from"] != previous["snapshot"]:
        return _full(request, "stale change comparison")
    changes = impact["changed"]
    if not isinstance(changes, dict) or changes.keys() - INPUTS:
        raise ValueError("invalid change inventory")
    changed = set()
    for refs in changes.values():
        changed.update(_references(refs, "changed input", required=True))
    before = previous["snapshot"]
    if any(before["inputs"][key] != current["inputs"][key] for key in INPUTS - changes.keys()):
        return _full(request, "unexplained input changes")
    if before != current and not changed and "bookkeeping" not in impact:
        return _full(request, "unexplained revision change")

    inventory = request["inventory"]
    if previous["inventory"].keys() - inventory.keys() or set(previous["checks"]) != set(request["checks"]):
        return _full(request, "removed obligations or changed validation scope")
    seeds.update(key for key, item in inventory.items() if previous["inventory"].get(key) != item)
    selected, checks, unmapped = _closure([*history, request], seeds, changed)
    if unmapped or not selected <= inventory.keys() or not checks <= set(request["checks"]):
        return _full(request, "incomplete impact relationships")
    if not selected:
        return _full(request, "no focused work; verify the whole feature")
    return {
        "type": "focused", "reason": "bounded impact and outstanding findings",
        "selected": [key for key in inventory if key in selected],
        "omitted": [key for key in inventory if key not in selected],
        "checks": [check for check in request["checks"] if check in checks],
    }


def select(request):
    """Return required coverage, never a verdict on the supplied feature."""
    _record(request, {"operation", "purpose", "snapshot", "sources", "inventory", "checks"},
            "request", optional={"history", "impact"})
    if request["operation"] != "select" or request["purpose"] not in ("initial", "intermediate", "final"):
        raise ValueError("unsupported operation or purpose")
    _validate_inputs(request)
    if request["purpose"] == "intermediate":
        try:
            return _intermediate(request)
        except _Incomplete as exc:
            return _full(request, str(exc))
    return _full(request, f"{request['purpose']} comparison")


def _by_gap(records, fields):
    if not isinstance(records, list):
        raise ValueError("expected gap records")
    indexed = {}
    for record in records:
        _record(record, {"source", "outcome"} | fields, "gap")
        _text(record["source"], "gap source")
        _text(record["outcome"], "unmet outcome")
        identity = (record["source"], record["outcome"])
        if identity in indexed:
            raise ValueError("duplicate gap identity")
        indexed[identity] = record
    return indexed


def route_repairs(sources, gaps, matches, open_tasks):
    """Plan checkbox changes without editing tasks. Only an explicit empty match means new work."""
    keys = _source_keys(sources)
    tasks = sources["tasks"]
    known = set(tasks)
    opened = _references(open_tasks, "open task")
    if not opened <= known:
        raise ValueError("unknown open task")
    findings = _by_gap(gaps, {"severity", "evidence", "in_scope"})
    for gap in findings.values():
        _text(gap["evidence"], "gap evidence")
        if gap["source"] not in keys or gap["severity"] not in SEVERITIES or type(gap["in_scope"]) is not bool:
            raise ValueError("invalid gap")
    candidates = {identity: _references(record["tasks"], "task match")
                  for identity, record in _by_gap(matches, {"tasks"}).items()}

    if any(not gap["in_scope"] for gap in gaps):
        return {"action": "reopen_gates"}
    if findings.keys() != candidates.keys() or any(
        len(ids) > 1 or not ids <= known for ids in candidates.values()
    ):
        return {"action": "investigate"}
    if not findings:
        return {"action": "none"}

    existing = set()
    new = []
    for identity, gap in findings.items():
        if candidates[identity]:
            existing.update(candidates[identity])
        else:
            new.append(gap)
    principles = set(sources["constitution"])
    new.sort(key=lambda gap: (gap["source"] not in principles, SEVERITIES.index(gap["severity"])))
    maximum = max(int(task[1:]) for task in tasks)
    return {
        "action": "repair",
        "reopen": [task for task in tasks if task in existing and task not in opened],
        "keep_open": [task for task in tasks if task in existing and task in opened],
        "append": [{"task": f"T{number:03d}", "source": gap["source"], "outcome": gap["outcome"]}
                   for number, gap in enumerate(new, maximum + 1)],
    }


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON field")
    return result


def main():
    try:
        request = json.load(sys.stdin.buffer, object_pairs_hook=_unique_object)
        result = select(request)
    except (ValueError, RecursionError):
        print("Invalid convergence request: check JSON, snapshot and inventory", file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
