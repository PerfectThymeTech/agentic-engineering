#!/usr/bin/env python3
"""Offline review acknowledgment report (#180, Delivery 1).

Reads one recorded snapshot of a pull request's review history as UTF-8
JSON on stdin and prints one JSON report on stdout. It never calls GitHub,
a model or a subprocess, and writes nothing else: no reply, resolution,
index refresh, label, ledger change, push, claim or code rotation. Live
triage, the sweep and SDD gates never import it.

Every conclusion holds only for the recorded observations. A source that
was not read completely is a gap, never an empty result. Invalid input
exits 2 with a fixed diagnostic and never echoes the input.
"""

from __future__ import annotations

import copy
import json
import re
import sys
from dataclasses import dataclass
from types import MappingProxyType
from typing import IO, Mapping

SOURCES = ("threads", "timeline", "permissions", "indexes", "reviews", "commits", "runs", "jobs",
           "publications", "findings")
COMPLETE = "complete"
GAPS = frozenset({"timeout", "missing_page", "rate_limit", "read_failure", "untrusted"})
UNRECORDED = "unrecorded"

NOT_JSON = "invalid snapshot: not UTF-8 JSON"
DUPLICATE = "invalid snapshot: duplicate key"
ENVELOPE = "invalid snapshot: unexpected envelope"
DIAGNOSTICS = (NOT_JSON, DUPLICATE, ENVELOPE)

_HEAD = re.compile(r"[0-9a-f]{40}")
_REPOSITORY = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+")


class InvalidSnapshot(ValueError):
    """Raised with one of DIAGNOSTICS only; the message never includes input."""


@dataclass(frozen=True)
class PullRequest:
    repository: str
    number: int
    branch: str


@dataclass(frozen=True)
class Snapshot:
    pr: PullRequest
    head: str
    coverage: Mapping[str, str]
    history: Mapping[str, tuple[dict, ...]]

    def covered(self, source: str) -> bool:
        return self.coverage[source] == COMPLETE

    @property
    def gaps(self) -> tuple[tuple[str, str], ...]:
        return tuple((source, state) for source, state in self.coverage.items() if state != COMPLETE)

    @property
    def complete(self) -> bool:
        return not self.gaps


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise InvalidSnapshot(DUPLICATE)
    return result


def _constant(_: str) -> object:
    raise InvalidSnapshot(NOT_JSON)


def parse(data: bytes) -> Snapshot:
    """Decode and validate one snapshot without echoing any of it."""
    try:
        document = json.loads(data.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_constant)
    except InvalidSnapshot:
        raise
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise InvalidSnapshot(NOT_JSON) from None
    return load(document)


def _pr(value: object) -> PullRequest:
    if not isinstance(value, dict) or set(value) != {"repository", "number", "branch"}:
        raise InvalidSnapshot(ENVELOPE)
    repository, number, branch = value["repository"], value["number"], value["branch"]
    if (not isinstance(repository, str) or not _REPOSITORY.fullmatch(repository)
            or type(number) is not int or number < 1
            or not isinstance(branch, str) or not branch.strip() or branch != branch.strip()):
        raise InvalidSnapshot(ENVELOPE)
    return PullRequest(repository, number, branch)


def load(document: object) -> Snapshot:
    """Validate a decoded snapshot. The input is copied, never mutated."""
    if not isinstance(document, dict) or set(document) != {"pr", "head", "coverage", "history"}:
        raise InvalidSnapshot(ENVELOPE)
    head, coverage, history = document["head"], document["coverage"], document["history"]
    if not isinstance(head, str) or not _HEAD.fullmatch(head):
        raise InvalidSnapshot(ENVELOPE)
    if (not isinstance(coverage, dict) or not isinstance(history, dict)
            or not set(coverage) <= set(SOURCES) or not set(history) <= set(SOURCES)):
        raise InvalidSnapshot(ENVELOPE)
    states: dict[str, str] = {}
    collections: dict[str, tuple[dict, ...]] = {}
    for source in SOURCES:
        state = coverage.get(source, UNRECORDED)
        if state != UNRECORDED and state != COMPLETE and state not in GAPS:
            raise InvalidSnapshot(ENVELOPE)
        items = history.get(source)
        if items is None:
            # An absent collection is acceptable only when coverage admits it wasn't read.
            if state == COMPLETE:
                raise InvalidSnapshot(ENVELOPE)
            items = []
        if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
            raise InvalidSnapshot(ENVELOPE)
        states[source] = state
        collections[source] = tuple(copy.deepcopy(items))
    return Snapshot(_pr(document["pr"]), head, MappingProxyType(states), MappingProxyType(collections))


def render(snapshot: Snapshot) -> dict:
    return {"head": snapshot.head, "complete": snapshot.complete, "items": [], "effects": []}


def main(stdin: IO[bytes], stdout: IO[str], stderr: IO[str]) -> int:
    try:
        snapshot = parse(stdin.read())
    except InvalidSnapshot as error:
        stderr.write(f"triage_report: {error}\n")
        return 2
    stdout.write(json.dumps(render(snapshot), ensure_ascii=True, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.stdin.buffer, sys.stdout, sys.stderr))
