"""Offline policy for cloud SDD draft readiness."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

HOLD_LABEL = "sdd:hold-ready"
TRACKING_LABEL = "sdd:ready-tracked"


@dataclass(frozen=True)
class Policy:
    revision: str
    mode: str

    @property
    def automatic(self) -> bool:
        return self.mode == "auto"


def _policy_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    # Check before converting to a dict so a second mode cannot override the first.
    if len(pairs) != 1 or pairs[0][0] != "mode":
        raise ValueError("Readiness policy requires exactly one mode")
    return dict(pairs)


def read_policy(root: Path, *, checkout_sha: str, default_sha: str) -> Policy:
    """Read only the trusted default-branch checkout. Invalid policy blocks promotion."""
    if (not isinstance(checkout_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", checkout_sha)
            or checkout_sha != default_sha):
        raise ValueError("Readiness policy checkout does not match the current default revision")

    path = root / ".github/sdd-readiness.json"
    try:
        if path.parent.is_symlink() or path.is_symlink() or not path.is_file():
            raise ValueError("Expected a regular readiness policy file")
        document = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_policy_object)
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Cannot read readiness policy JSON") from exc
    if not isinstance(document, dict) or document["mode"] not in ("auto", "manual"):
        raise ValueError("Readiness policy mode must be auto or manual")
    return Policy(checkout_sha, document["mode"])
