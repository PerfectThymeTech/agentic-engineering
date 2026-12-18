"""Select convergence work from a verified snapshot, from JSON stdin to stdout.

The caller authenticates approval and inventories sources independently of
their impact relationships. Selection is not evidence that any check ran.
"""

import json
import re
import sys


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


def _record(value, fields, name):
    if not isinstance(value, dict) or value.keys() != fields:
        raise ValueError(f"invalid {name} fields")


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


def _inventory(sources, inventory, checks):
    _record(sources, SOURCES.keys(), "source")
    keys = set()
    for category, pattern in SOURCES.items():
        group = _references(sources[category], category, required=True)
        if any(not re.fullmatch(pattern, key) for key in group):
            raise ValueError(f"invalid {category} key")
        keys.update(group)
    _record(inventory, keys, "inventory")
    tests = set(sources["tests"])
    for key, item in inventory.items():
        _record(item, {"inputs", "dependents", "checks"}, "obligation")
        _references(item["inputs"], "input", required=True)
        if not _references(item["dependents"], "dependent") <= keys:
            raise ValueError("unknown dependent")
        related = _references(item["checks"], "related check", required=key in tests)
        if not related <= checks:
            raise ValueError("unknown check")


def select(request):
    """Return required coverage, never a verdict on the supplied feature."""
    _record(request, {"operation", "purpose", "snapshot", "sources", "inventory", "checks"}, "request")
    if request["operation"] != "select" or request["purpose"] != "initial":
        raise ValueError("unsupported operation or purpose")
    _snapshot(request["snapshot"])
    checks = _references(request["checks"], "check", required=True)
    _inventory(request["sources"], request["inventory"], checks)
    return {
        "type": "full", "reason": "initial comparison",
        "selected": list(request["inventory"]), "omitted": [], "checks": request["checks"],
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
