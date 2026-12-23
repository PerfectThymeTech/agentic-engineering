"""Manual, read-only check: is the #185 timeline an ordered omission of its label history?

The only output is one line from a fixed vocabulary (specs/278-timeline-omission-check
contracts/output.md). Nothing read from GitHub is ever printed.
"""

import os
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass

REPOSITORY = "PerfectThymeTech/agentic-engineering"
PULL_REQUEST = 185
LOCK_LABEL = "sdd:review-triage"
WORKFLOW = ".github/workflows/timeline-omission-check.yml"

ORDERED_OMISSION = "ordered-omission"
AGREEMENT = "agreement"
NOT_ORDERED_OMISSION = "not-ordered-omission"
KINDS = (ORDERED_OMISSION, AGREEMENT, NOT_ORDERED_OMISSION)
POSITIONS = ("internal", "end", "both")

STOP_REASONS = (
    "not_default_branch", "not_first_attempt", "wrong_repository",
    "authorization_missing", "authorization_mismatch", "source_unavailable",
    "incomplete_read", "repeated_page", "invalid_event", "untrusted_actor",
    "no_starts", "ambiguous_order", "head_changed", "passes_differ",
    "page_limit", "request_limit", "time_limit", "rate_reserve", "internal_error",
)


def _count(value: object) -> bool:
    return type(value) is int and value >= 1


@dataclass(frozen=True)
class Classified:
    kind: str
    timeline: int
    history: int
    position: str | None = None

    def __post_init__(self):
        if self.kind not in KINDS or not (_count(self.timeline) and _count(self.history)):
            raise ValueError("invalid classification")
        if self.kind == AGREEMENT:
            valid = self.timeline == self.history and self.position is None
        elif self.kind == ORDERED_OMISSION:
            valid = self.timeline < self.history and self.position in POSITIONS
        else:
            valid = self.position is None
        if not valid:
            raise ValueError("invalid classification")


@dataclass(frozen=True)
class Stopped:
    reason: str

    def __post_init__(self):
        if self.reason not in STOP_REASONS:
            raise ValueError("invalid stop reason")


Outcome = Classified | Stopped


class Stop(Exception):
    """Raised anywhere in the run to stop with one fixed reason."""

    def __init__(self, reason: str):
        Stopped(reason)
        super().__init__(reason)
        self.reason = reason


def render(outcome: Outcome) -> str:
    """Return the single output line for an outcome."""
    if type(outcome) is Stopped:
        return f"stopped={outcome.reason}"
    if type(outcome) is Classified:
        line = f"classification={outcome.kind} timeline={outcome.timeline} history={outcome.history}"
        return line + (f" omission={outcome.position}" if outcome.position else "")
    raise ValueError("invalid outcome")


def run() -> Outcome:
    """The hosted run; the read path is added by later tasks."""
    raise Stop("internal_error")


def _emit(line: str, env: Mapping[str, str]) -> None:
    summary = env.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")
    print(line)


def main(runner: Callable[[], Outcome] | None = None,
         env: Mapping[str, str] | None = None) -> int:
    """Print exactly one line; exit 0 when classified and 1 when stopped."""
    env = os.environ if env is None else env
    try:
        try:
            outcome = (runner or run)()
        except Stop as stop:
            outcome = Stopped(stop.reason)
        line = render(outcome)
        _emit(line, env)
        return 0 if type(outcome) is Classified else 1
    except BaseException:  # noqa: BLE001 - nothing but the fixed line may leave the process
        print(render(Stopped("internal_error")))
        return 1


if __name__ == "__main__":
    sys.exit(main())
