#!/usr/bin/env python3
"""Architecture Design Workbench helper (stdlib only).

The arch-* skills call this script for every rule a model shouldn't compute
itself: the project tree, IDs, schema checks, the six-choice contract, mode
selection, maturity, question priority and depth gating, routing, the review
outcome, the opt-in gates, the lock, and the ordered cycle commit. It follows
the pattern of the SDD harness's gates.py: deterministic, standard library
only, one subcommand per rule.

A project has two trees with the same layout (design §6.1):

- the record: {project}/Architecture/ in the SharePoint library, a
  OneDrive-synced copy of it, or a local folder for tests;
- the working copy of one cycle (the Cowork workspace, or a local folder).
  Skills read and write the working copy. `cycle commit` writes the changed
  files to the record in protocol order, manifest last (§21).

Usage (ROOT is an Architecture folder: the record or a working copy):
  workbench.py init        --root ROOT --name N --customer C --initiative I --classification L --primary-owner P [...]
  workbench.py readiness   --root ROOT [--attest R6=pass ...] [--write]
  workbench.py validate    --root ROOT [FILE ...]
  workbench.py lint        --root ROOT
  workbench.py next-id     --root ROOT PREFIX
  workbench.py add         --root ROOT --prefix PREFIX --file ITEM.json|-
  workbench.py assess      --root ROOT
  workbench.py depth       --root ROOT --topic TOP-x [--level L1] [--applies yes|no] [--basis ID ...]
  workbench.py question    add|next|card|answer ...
  workbench.py option      select --root ROOT --dp DP-### --option OPT-### --by NAME
  workbench.py adr         accept --root ROOT --id ADR-### --by NAME
  workbench.py route       [--root ROOT] [--type TYPE]
  workbench.py review      checks|outcome --root ROOT
  workbench.py finding     dispose --root ROOT --id F-### --disposition D --by NAME
  workbench.py envelope    check --root ROOT FILE
  workbench.py gate        spike|demo --root ROOT --id ID
  workbench.py approve     --root ROOT --checkpoint CPn --by NAME --decision TEXT [--ref ID ...]
  workbench.py lock        acquire|release|status --record RECORD [--user U]
  workbench.py cycle       start|status|summary|delta|commit|discard --record RECORD --work WORK ...
  workbench.py mediated    check | compare --source FILE --download FILE
  workbench.py transfer    pack --root RECORD --file ITEMS --out FILE | show --file FILE
                           | apply --root WORK --file FILE --digest DIGEST --confirmed-by NAME
  workbench.py upload      prepare --folder DIR [--pc-path PATH --user NAME] [--helper-path PATH] | check --folder DIR
  workbench.py confirm-access --root ROOT --by NAME --out PRIVATE.json
  workbench.py meeting     --root WORK [--date yyyy-mm-dd|TBD] [--title TEXT]
  workbench.py render      start-here|current-status|backlog|context-summary --root ROOT

Most commands print JSON. Exit codes: 0 ok; 1 a check failed or a rule
refused the action; 2 usage or input error; 3 the lock is held by someone
else; 4 an uncommitted cycle is in the working copy; 5 partial commit;
10 no valid manifest (run onboarding first).
"""

from __future__ import annotations

import argparse
import copy
import datetime as _dt
import hashlib
import html
import json
import os
import posixpath
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import textwrap
import time
import unicodedata
import uuid
import xml.etree.ElementTree as ET
from collections.abc import Iterable, Iterator, Sequence
from contextlib import ExitStack, contextmanager, nullcontext, suppress
from functools import wraps
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

VERSION = "2.0.0"
SCHEMA_VERSION = "1.0"
STALE_LOCK_HOURS = 8
MAX_REVIEW_ITERATIONS = 3
MAX_BATCH = 3
SPARSE_MAX_QUESTIONS = 8
STOP_REASONS = ("no-blocking-questions", "person-stopped", "cap-reached")
FROM_REQUEST = "answered in the person's request"
PERSON_REQUESTED = "the person asked to go through open questions"
TECHNICAL_ROUND = "technical lead discovery round"
DECIDING_QUESTION = "needed for a provisional technology decision"
SPARSE_EVIDENCE_PER_TOPIC = 3
MAX_DELETE_ATTEMPTS = 3
LOCK_WAITS = (0.1, 0.2, 0.4, 0.8, 1.6, 3.2)  # Seconds between the tries: OneDrive can hold a file for several seconds.
SUGGEST_UNKNOWN_AFTER_EXPLAINS = 2

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_USAGE = 2
EXIT_LOCKED = 3
EXIT_UNCOMMITTED = 4
EXIT_PARTIAL = 5
EXIT_ONBOARDING = 10


class WorkbenchError(Exception):
    """A rule refused the action or the input is invalid."""

    def __init__(self, message: str, code: int = EXIT_FAIL, details: object = None):
        super().__init__(message)
        self.code = code
        self.details = details


# ---------------------------------------------------------------------------
# Project layout (design §6.1)
# ---------------------------------------------------------------------------

FOLDERS = (
    "00-Start-Here",
    "01-Evidence",
    "01-Evidence/snapshots",
    "02-Requirements",
    "03-Options",
    "04-Diagrams",
    "04-Diagrams/src",
    "04-Diagrams/rendered",
    "04-Diagrams/icons",
    "05-Decisions",
    "06-Questions-Assumptions-Risks",
    "07-Technical-Spikes",
    "08-Reviews",
    "09-Meeting-Packs",
    "10-Demonstrations",
    "11-Cycle-History",
)
# A transfer can lose folders that `init` leaves empty; lint doesn't require them.
EMPTY_FOLDERS = ("01-Evidence/snapshots", "04-Diagrams/src", "04-Diagrams/rendered", "09-Meeting-Packs")

MANIFEST = "00-Start-Here/project-manifest.json"
START_HERE = "00-Start-Here/START-HERE.md"
CURRENT_STATUS = "00-Start-Here/current-status.md"
BRIEF = "00-Start-Here/architecture-brief.md"
RACI = "00-Start-Here/raci.md"
CONTEXT_SUMMARY = "01-Evidence/context-summary.md"
QAS_MD = "02-Requirements/quality-scenarios.md"
BACKLOG = "06-Questions-Assumptions-Risks/verification-backlog.md"
ICON_VERSION = "04-Diagrams/icons/VERSION.txt"
SOURCE_FILES = "01-Evidence/sources"
# A slash stands only between the parts: inside them, too, the time would double with each slash.
PROJECT_PATH_RE = re.compile(r"^(?![A-Za-z][A-Za-z0-9+.-]*:)(?![\\/])[^\s:*?\"<>|\\/]+(?:[\\/]+[^:*?\"<>|\\/]+)+"
                             r"\.[A-Za-z0-9]{1,8}$")
CYCLE_LOG = "11-Cycle-History/cycle-log.json"
TRACEABILITY = "02-Requirements/traceability.json"
FINDINGS = "08-Reviews/findings.json"
REVIEWS_DIR = "08-Reviews"

# Register file -> {ID prefix: (schema name, $defs name or None)}. "*" means
# items without an ID (traceability links).
REGISTERS: dict[str, dict[str, tuple[str, str | None]]] = {
    "01-Evidence/sources.json": {"SRC": ("evidence", "source")},
    "01-Evidence/evidence.json": {"EVD": ("evidence", None)},
    "01-Evidence/conflicts.json": {"CFL": ("evidence", "conflict")},
    "02-Requirements/drivers.json": {"DRV": ("driver", None)},
    "02-Requirements/quality-scenarios.json": {"QAS": ("quality-scenario", None)},
    "02-Requirements/topic-depth-map.json": {"TOP": ("question", "topicDepth")},
    "02-Requirements/traceability.json": {"*": ("driver", "traceLink")},
    "03-Options/options.json": {"DP": ("option", "decisionPoint"), "OPT": ("option", None)},
    "04-Diagrams/diagrams.json": {"DIA": ("diagram", None)},
    "04-Diagrams/components.json": {"COMP": ("diagram", "component")},
    "04-Diagrams/flows.json": {"FLW": ("diagram", "flow")},
    "05-Decisions/decisions.json": {"ADR": ("decision", None)},
    "06-Questions-Assumptions-Risks/questions.json": {"Q": ("question", None)},
    "06-Questions-Assumptions-Risks/assumptions.json": {"ASM": ("assumption", None)},
    "06-Questions-Assumptions-Risks/risks.json": {"RSK": ("assumption", "risk")},
    "07-Technical-Spikes/spikes.json": {"SPK": ("spike", None)},
    "08-Reviews/findings.json": {"F": ("finding", None)},
    "10-Demonstrations/demos.json": {"DEM": ("demo", None)},
    "11-Cycle-History/cycle-log.json": {"C": ("cycle", "cycleLogEntry")},
}
PREFIX_REGISTER = {prefix: path for path, prefixes in REGISTERS.items() for prefix in prefixes if prefix != "*"}
NUMBERED_PREFIXES = ("SRC", "EVD", "CFL", "DRV", "QAS", "Q", "ASM", "RSK", "ACT", "DP", "OPT", "ADR",
                     "DIA", "COMP", "FLW", "SPK", "F", "DEM")
FULL_ID_RE = re.compile(
    r"^(?:(?:SRC|EVD|CFL|DRV|QAS|Q|ASM|RSK|ACT|DP|OPT|ADR|DIA|COMP|FLW|SPK|F|DEM)-\d{3,}"
    r"|TOP-[a-z][a-z0-9-]*|C\d{3,})$")
CYCLE_RE = re.compile(r"^C(\d{3,})$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

# Topic taxonomy (§12.1). Core topics (§9.3): business context, users and
# channels, scope boundaries, identity and access, data, integration, AI and
# agent behavior (if applicable), and non-functional expectations, which map
# to reliability and performance.
TOPICS: tuple[tuple[str, str, bool], ...] = (
    ("TOP-business", "Business context & goals", True),
    ("TOP-users", "Users, personas, channels", True),
    ("TOP-scope", "Scope boundaries", True),
    ("TOP-identity", "Identity & access", True),
    ("TOP-data", "Data", True),
    ("TOP-integration", "Integration", True),
    ("TOP-ai", "AI & agents", True),
    ("TOP-reliability", "Reliability", True),
    ("TOP-performance", "Performance & scale", True),
    ("TOP-security", "Security & compliance", False),
    ("TOP-operations", "Operations", False),
    ("TOP-cost", "Cost", False),
    ("TOP-delivery", "Delivery constraints", False),
    ("TOP-platform", "Platform & landing zone", False),
)
TOPIC_NAMES = {topic: name for topic, name, _ in TOPICS}
M1_TOPICS = ("TOP-business", "TOP-users", "TOP-scope")
# Reserved topic for checkpoint questions only the project team answers (CP1 source
# inclusion, CP5 acceptance, CP6 disposition, the demo request). It has no depth
# level and never counts for the mode, maturity, verification backlog, or question
# sheet (design v3, gap 33).
PROCESS_TOPIC = "TOP-process"
TOPIC_NAMES[PROCESS_TOPIC] = "Process checkpoint"
PROPOSAL_SOURCES = ("delegated", "scripted")
RESPONSE_SOURCES = ("human", *PROPOSAL_SOURCES)
TEST_AGENT = "Test agent"
PERSON_KEYS = ("by", "owner", "acceptedBy", "recordedBy", "requestedBy", "dispositionBy", "cleanupBy", "startedBy",
               "lockHolder", "heldBy", "primaryOwner", "secondaryOwner", "deciders", "reviewers", "speakerOrAuthor")
CONTENT_CHOICES = (2, 3, 4, 6)
OPTIONAL_WORK = {"spike": "experiments", "demo": "demos"}
PROCESS_VARIANTS = ("source-inclusion", "finding-disposition", "demo")
PROCESS_ROLE = "Project owner"

MODES = ("discovery", "candidate-design", "decision-review", "validation", "review", "follow-up")
MATURITY = ("M0", "M1", "M2", "M3", "M4")

# The six-choice contract (§13.1). Positions 1, 5, and 6 are fixed.
UNKNOWN_LABEL = "I don't know yet – mark for verification"
EXPLAIN_LABEL = "Explain this question in more detail before I answer"
FREETEXT_LABEL = "Other – free-text answer"
UNKNOWN_CONFIRMATION = ("Good call – it's better to verify than to assume. "
                        "I've added this to the verification list for the {role}.")
UNASSIGNED_ROLE = "Unassigned (needs an owner)"

# Special variants (§13.6): positions 2–4 have fixed codes and labels.
VARIANTS: dict[str, tuple[tuple[str, str], ...]] = {
    "spike": (("proceed-without-spike", "Proceed without spike, document uncertainty"),
              ("run-spike", "Run a short technical spike"),
              ("already-known", "I already know the answer and will provide details")),
    "demo": (("diagram-walkthrough", "Diagram walkthrough"),
             ("simulated-prototype", "Clickable prototype and video"),
             ("working-demo", "Working technical demo")),
    "conflict": (("source-a", "Source A is correct"),
                 ("source-b", "Source B is correct"),
                 ("both-partially", "Both partially – needs reformulation")),
    "finding-disposition": (("fix-now", "Fix now (route back)"),
                            ("accept-risk", "Accept as documented risk"),
                            ("defer", "Defer to next cycle with owner")),
    "source-inclusion": (("include-all", "Include all proposed"),
                         ("include-selected", "Include selected only"),
                         ("exclude-all", "Exclude all and continue with what I provide")),
}
# One CP1 approval can cover the maker's own documentation. The question forum there is written by users.
OFFICIAL_DOCS = "official-docs"
OFFICIAL_HOSTS = ("learn.microsoft.com", "support.microsoft.com", "azure.microsoft.com")
OFFICIAL_CHOICES = (
    ("The official documentation, for the whole project", f"Read pages on {', '.join(OFFICIAL_HOSTS)} without asking again. "
     "You can withdraw this at any time; every page used is listed."),
    ("Only these pages", "Ask again for every other page."),
    ("None of them", "Go on without the documentation; what it would confirm stays open."))
FREE_TEXT_CLASSES = ("direct", "partial", "new-information", "assumption", "out-of-scope")
CONSEQUENCES = {
    "source-inclusion": ("Use every listed source.", "Use only the sources you name.", "Leave all new sources out."),
    "demo": ("Explain the design without building it.",
             "Approve the scenes, try the prototype, then get a video of it. You can stop before the video.",
             "Plan a demo with running code for approval."),
    "spike": ("Keep feasibility open as a risk.", "Draft a timeboxed plan for approval.", "Record your evidence."),
    "finding-disposition": ("Route the fix and re-review.", "Record the risk and mitigation under your name.",
                            "Keep an owner and due date for follow-up."),
    "conflict": ("Use the first account.", "Use the second account.", "Keep both accounts and clarify the difference."),
}

# The answers for a blocking finding that the last review no longer raises: code, label and consequence.
RESOLVED_ANSWERS = (("resolved", "Yes, it's resolved", "Close it under your name."),
                    ("fix-now", "No, fix it now", "Route the fix and re-review."),
                    ("defer", "Defer to next cycle with owner", "Keep an owner and due date for follow-up."))
RESOLVED_WORDS_RE = re.compile(r"yes|(?:yes[,.!]?\s+)?(?:(?:it|this|that|F-\d{3,})(?:['’]s|\s+is|\s+has been)\s+)?resolved|"
                               r"confirm resolved F-\d{3,}", re.I)

# Finding type -> route targets (§18.4). "sequence" runs the targets in order;
# "either" lets the reviewer's suggestedRoute pick one.
ROUTES: dict[str, tuple[str, ...]] = {
    "MISSING_EVIDENCE": ("arch-context",),
    "AMBIGUOUS_REQUIREMENT": ("arch-clarify",),
    "CONFLICT": ("arch-clarify",),
    "INSUFFICIENT_DEPTH": ("arch-discovery", "arch-clarify"),
    "WEAK_OPTIONS": ("arch-options",),
    "UNSUPPORTED_RECOMMENDATION": ("arch-options",),
    "DIAGRAM_NARRATIVE_MISMATCH": ("arch-visualize",),
    "DIAGRAM_ADR_MISMATCH": ("arch-visualize",),
    "STALE_DECISION": ("arch-adr",),
    "UNVERIFIED_FEASIBILITY": ("arch-research",),
    "COVERAGE_GAP": ("arch-options", "arch-visualize"),
    "UNNECESSARY_COMPONENT": ("arch-visualize", "arch-adr"),
    "MEETING_PACK_GAP": ("arch-meeting",),
    "RECORD_INCOMPLETE": ("orchestrator-commit",),
    "QUESTION_QUALITY": ("arch-clarify",),
}
ROUTE_KIND = {"INSUFFICIENT_DEPTH": "sequence", "COVERAGE_GAP": "either", "UNNECESSARY_COMPONENT": "either"}
ROUTE_VARIANT = {"CONFLICT": "conflict"}
# Stage order of the orchestrator (§9.2); a route back starts at the earliest stage.
STAGE_ORDER = ("arch-context", "arch-discovery", "arch-research", "arch-clarify", "arch-options", "spike-gate",
               "arch-visualize", "arch-adr", "arch-meeting", "orchestrator-commit")
ROUTABLE_SEVERITIES = ("blocking", "major")
OPEN_DISPOSITIONS = ("open",)

CHECKPOINTS = ("CP1", "CP2", "CP3", "CP4", "CP5", "CP6", "CP7a", "CP7b", "CP8")

SKILLS = ("arch-orchestrator", "arch-onboarding", "arch-context", "arch-discovery", "arch-research", "arch-clarify",
          "arch-options", "arch-visualize", "arch-adr", "arch-spike", "arch-review", "arch-demo",
          "arch-meeting")
MANIFEST_WRITERS = ("arch-orchestrator", "arch-onboarding")
AUTO_RESOLVER = "arch-orchestrator (re-review)"
WORKBENCH = "workbench"
NOT_A_DECIDER = re.compile(r"^((?:the )?workbench|ai|agent|copilot|cowork|assistant|model|arch-[a-z-]+(\s*\(.*\))?|system|bot|unknown|tbd|n/?a)$",
                           re.IGNORECASE)

# The candidates of technology-decisions.md with their short names, and questions about whether to use AI.
TECHNOLOGY_RE = re.compile(
    r"\b(?:(?:Microsoft 365|M365) Copilot|declarative agents?|Copilot Studio|(?-i:Foundry)|(?:Microsoft|AI) Foundry|"
    r"Power Automate|Logic Apps?|Azure Functions?|Function Apps?|Container Apps?|SharePoint lists?|Microsoft Lists|"
    r"Dataverse|Azure SQL|SQL Database|Service Bus|Event Grid|API Management|APIM|model hosting on Azure|"
    r"(?:use|uses|using|no|without)\s+(?:generative\s+)?AI)\b", re.IGNORECASE)

# The fixed parts of the decision block in technology-decisions.md. Their content is for people to judge.
DECISION_PARTS = ("Why", "This would change it", "Check before acceptance")
GENERATED_PARTS = ("Decision", "Provisional", "Deciding facts?", "Missing")
OBJECTION_NOTE = "You can object at any time."

# Other platform products that make a decision point a technology decision.
PLATFORM_RE = re.compile(r"\b(?:Azure|SharePoint|Copilot|Power (?:Apps|BI|Pages|Platform)|"
                         r"Microsoft (?:365|Entra|Fabric|Purview))\b", re.IGNORECASE)

DEMO_DISCLOSURES = (
    "Simulated vs implemented",
    "Synthetic vs real data",
    "Verified vs illustrative integrations",
    "Known limitations",
    "Not a commitment",
    "Date, cycle and design version",
)

SOURCE_TYPES = ("sharepoint", "teams", "outlook", "meeting", "transcript", "recording", "workspace",
                "web-public", "external-mcp", "user")


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def now_utc() -> _dt.datetime:
    """The current time, or WORKBENCH_NOW (ISO 8601) for reproducible tests."""
    raw = os.environ.get("WORKBENCH_NOW", "").strip()
    if raw:
        return parse_ts(raw)
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0)


def parse_ts(value: str) -> _dt.datetime:
    text = value.strip().replace("Z", "+00:00")
    ts = _dt.datetime.fromisoformat(text)
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=_dt.timezone.utc)
    return ts


def iso(ts: _dt.datetime) -> str:
    return ts.astimezone(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def today() -> str:
    return now_utc().date().isoformat()


def dump_json(data: object) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def read_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise WorkbenchError(f"{path.as_posix()}: invalid JSON ({exc})", EXIT_USAGE) from exc


def _past_short_lock(rename) -> None:
    """Repeat a rename that failed because Windows or OneDrive briefly held the file or folder open."""
    for wait in LOCK_WAITS if os.name == "nt" else ():
        try:
            rename()
            return
        except PermissionError:
            time.sleep(wait)
    rename()


def _replace_file(tmp: Path, target: Path) -> None:
    """Put a finished temporary file in place. If that fails, nothing of it stays."""
    try:
        _past_short_lock(lambda: os.replace(tmp, target))
    except OSError:
        with suppress(OSError):
            tmp.unlink(missing_ok=True)
        raise


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp-workbench")
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    _replace_file(tmp, path)


def write_json(path: Path, data: object) -> None:
    write_text(path, dump_json(data))


def prefix_of(identifier: str) -> str:
    if identifier.startswith("TOP-"):
        return "TOP"
    if CYCLE_RE.match(identifier):
        return "C"
    return identifier.split("-", 1)[0]


def id_number(identifier: str) -> int:
    match = re.search(r"(\d+)$", identifier)
    return int(match.group(1)) if match else 0


def cycle_number(cycle: str | None) -> int:
    match = CYCLE_RE.match(cycle or "")
    return int(match.group(1)) if match else -1


def cycle_id(number: int) -> str:
    return f"C{number:03d}"


def level_num(level: str | None) -> int:
    if not level:
        return -1
    match = re.fullmatch(r"L([0-4])", level)
    return int(match.group(1)) if match else -1


def level_str(number: int) -> str | None:
    return f"L{number}" if 0 <= number <= 4 else None


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return re.sub(r"-{2,}", "-", slug)


def is_named_person(name: str | None) -> bool:
    if not isinstance(name, str):
        return False
    name = " ".join(name.split())
    return bool(name and any(c.isalpha() for c in name) and not NOT_A_DECIDER.match(name)
                and not re.fullmatch(r"<.*>|\[.*\]|(?:your|full|first last|user) name|name|first last|"
                                     r"placeholder|user|owner|reviewer|microsoft copilot|github copilot", name, re.I))


def _is_test_agent(name: str | None) -> bool:
    return isinstance(name, str) and bool(re.match(r"test agent\b", " ".join(name.split()), re.I))


def _test_agents(value: object, key: str = "") -> list[str]:
    """The test agents that a record names as a person, and scripted answers. Other text may use the words."""
    if isinstance(value, dict):
        return ["scripted"] * (value.get("responseSource") == "scripted") + [
            name for k, v in value.items()
            for name in _test_agents(v, "by" if (key, k) == ("customerStakeholders", "name") else k)]
    if isinstance(value, list):
        return [name for v in value for name in _test_agents(v, key)]
    return [value] if key in PERSON_KEYS and _is_test_agent(value) else []


def names_technology(*texts: str | None) -> bool:
    return any(TECHNOLOGY_RE.search(text) for text in texts if isinstance(text, str))


def is_project_path(value: str | None) -> bool:
    """A relative file path inside the project (`01-Evidence/sources/x.md`), as
    opposed to a URL, an absolute path, or a free-text location ("Teams: #arch")."""
    return bool(value) and bool(PROJECT_PATH_RE.match(value.strip())) and ".." not in value.replace("\\", "/").split("/")


def emit(payload: object, fmt: str = "json") -> None:
    if fmt == "json" or not isinstance(payload, str):
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(payload)


# ---------------------------------------------------------------------------
# JSON Schema (the 2020-12 subset the workbench schemas use)
# ---------------------------------------------------------------------------

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _type_ok(value: object, kind: str) -> bool:
    if kind == "null":
        return value is None
    if kind == "boolean":
        return isinstance(value, bool)
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == "string":
        return isinstance(value, str)
    if kind == "array":
        return isinstance(value, list)
    if kind == "object":
        return isinstance(value, dict)
    return False


def _same(left: object, right: object) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    return left == right


def _format_ok(value: str, fmt: str) -> bool:
    try:
        if fmt == "date":
            return bool(DATE_RE.match(value)) and _dt.date.fromisoformat(value) is not None
        if fmt == "date-time":
            return "T" in value and parse_ts(value) is not None
    except ValueError:
        return False
    return True


def _schema_dirs() -> list[Path]:
    here = Path(__file__).resolve().parent
    return [here / "schemas", here.parent / "schemas"]


class Schemas:
    """Loads the workbench schemas from schemas/ (source repository and installed
    skills) or from schemas.bundle.json (packaged skills, to stay under Cowork's
    companion-file limit) and validates instances against them."""

    def __init__(self, directory: Path | None = None):
        self.docs: dict[str, dict] = {}
        candidates = [directory] if directory else _schema_dirs()
        for folder in candidates:
            if folder and folder.is_dir() and list(folder.glob("*.schema.json")):
                for path in sorted(folder.glob("*.schema.json")):
                    self.docs[path.name] = json.loads(path.read_text(encoding="utf-8"))
                break
        if not self.docs:
            bundle = Path(__file__).resolve().parent / "schemas.bundle.json"
            if bundle.exists():
                self.docs = json.loads(bundle.read_text(encoding="utf-8"))
        if not self.docs:
            raise WorkbenchError("schemas not found: expected schemas/ or schemas.bundle.json next to workbench.py",
                                 EXIT_USAGE)

    def _resolve(self, ref: str, base: str) -> tuple[object, str]:
        file_part, _, fragment = ref.partition("#")
        doc_name = file_part or base
        if doc_name not in self.docs:
            raise WorkbenchError(f"unknown schema reference {ref!r} from {base}", EXIT_USAGE)
        node: object = self.docs[doc_name]
        for part in [p for p in fragment.split("/") if p]:
            node = node[part.replace("~1", "/").replace("~0", "~")]  # type: ignore[index]
        return node, doc_name

    def validate(self, instance: object, schema: str, definition: str | None = None) -> list[str]:
        name = schema if schema.endswith(".schema.json") else f"{schema}.schema.json"
        node, base = self._resolve(f"{name}#/$defs/{definition}" if definition else f"{name}#", name)
        errors: list[str] = []
        self._check(instance, node, base, "$", errors)
        return errors

    def _check(self, value: object, schema: object, base: str, path: str, errors: list[str]) -> None:
        if schema is True or schema is None:
            return
        if schema is False:
            errors.append(f"{path}: no value is allowed here")
            return
        assert isinstance(schema, dict)
        if "$ref" in schema:
            target, target_base = self._resolve(schema["$ref"], base)
            self._check(value, target, target_base, path, errors)
        kinds = schema.get("type")
        if kinds is not None:
            kinds = [kinds] if isinstance(kinds, str) else kinds
            if not any(_type_ok(value, k) for k in kinds):
                errors.append(f"{path}: expected {' or '.join(kinds)}, got {type(value).__name__}")
                return
        if "const" in schema and not _same(value, schema["const"]):
            errors.append(f"{path}: must be {json.dumps(schema['const'], ensure_ascii=False)}")
        if "enum" in schema and not any(_same(value, option) for option in schema["enum"]):
            allowed = ", ".join(json.dumps(o, ensure_ascii=False) for o in schema["enum"])
            errors.append(f"{path}: {json.dumps(value, ensure_ascii=False)} is not one of {allowed}")
        if isinstance(value, str):
            if len(value) < schema.get("minLength", 0):
                errors.append(f"{path}: must not be empty" if schema.get("minLength") == 1
                              else f"{path}: shorter than {schema['minLength']}")
            if "pattern" in schema and not re.search(schema["pattern"], value):
                errors.append(f"{path}: {value!r} doesn't match {schema['pattern']}")
            if "format" in schema and not _format_ok(value, schema["format"]):
                errors.append(f"{path}: {value!r} isn't a valid {schema['format']}")
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if "minimum" in schema and value < schema["minimum"]:
                errors.append(f"{path}: {value} is below {schema['minimum']}")
            if "maximum" in schema and value > schema["maximum"]:
                errors.append(f"{path}: {value} is above {schema['maximum']}")
        if isinstance(value, list):
            self._check_array(value, schema, base, path, errors)
        if isinstance(value, dict):
            self._check_object(value, schema, base, path, errors)
        for sub in schema.get("allOf", []):
            self._check(value, sub, base, path, errors)
        if "anyOf" in schema:
            branches = []
            for sub in schema["anyOf"]:
                found: list[str] = []
                self._check(value, sub, base, path, found)
                if not found:
                    break
                branches.append(found)
            else:
                detail = "; ".join(b[0] for b in branches if b)
                errors.append(f"{path}: matches none of the allowed forms ({detail})")
        if "oneOf" in schema:
            matches = 0
            for sub in schema["oneOf"]:
                found = []
                self._check(value, sub, base, path, found)
                matches += not found
            if matches != 1:
                errors.append(f"{path}: must match exactly one allowed form (matched {matches})")
        if "if" in schema:
            probe: list[str] = []
            self._check(value, schema["if"], base, path, probe)
            branch = schema.get("then") if not probe else schema.get("else")
            if branch is not None:
                self._check(value, branch, base, path, errors)
        if "not" in schema:
            probe = []
            self._check(value, schema["not"], base, path, probe)
            if not probe:
                errors.append(f"{path}: matches a form that isn't allowed")

    def _check_array(self, value: list, schema: dict, base: str, path: str, errors: list[str]) -> None:
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: needs at least {schema['minItems']} item(s), has {len(value)}")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{path}: allows at most {schema['maxItems']} item(s), has {len(value)}")
        if schema.get("uniqueItems"):
            seen: list[str] = []
            for item in value:
                key = json.dumps(item, sort_keys=True)
                if key in seen:
                    errors.append(f"{path}: duplicate item {item!r}")
                seen.append(key)
        prefix = schema.get("prefixItems", [])
        for index, item in enumerate(value):
            if index < len(prefix):
                self._check(item, prefix[index], base, f"{path}[{index}]", errors)
            elif "items" in schema:
                self._check(item, schema["items"], base, f"{path}[{index}]", errors)

    def _check_object(self, value: dict, schema: dict, base: str, path: str, errors: list[str]) -> None:
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}: missing required field `{key}`")
        properties = schema.get("properties", {})
        for key, item in value.items():
            if key in properties:
                self._check(item, properties[key], base, f"{path}.{key}", errors)
            elif "additionalProperties" in schema:
                extra = schema["additionalProperties"]
                if extra is False:
                    errors.append(f"{path}: unknown field `{key}`")
                elif isinstance(extra, dict):
                    self._check(item, extra, base, f"{path}.{key}", errors)


_SCHEMAS: Schemas | None = None


def schemas() -> Schemas:
    global _SCHEMAS
    if _SCHEMAS is None:
        _SCHEMAS = Schemas()
    return _SCHEMAS


def validate_item(item: dict, register_path: str | None = None) -> list[str]:
    """Validate one register item by its ID prefix."""
    identifier = item.get("id") if isinstance(item, dict) else None
    if register_path and "*" in REGISTERS.get(register_path, {}):
        schema, definition = REGISTERS[register_path]["*"]
        return schemas().validate(item, schema, definition)
    if not isinstance(identifier, str):
        return ["$: missing `id`"]
    prefix = prefix_of(identifier)
    if register_path:
        mapping = REGISTERS[register_path]
        if prefix not in mapping:
            return [f"$.id: {identifier} doesn't belong in {register_path} (expects {', '.join(mapping)})"]
        schema, definition = mapping[prefix]
    else:
        target = PREFIX_REGISTER.get(prefix)
        if not target:
            return [f"$.id: no register holds {prefix}-### items"]
        schema, definition = REGISTERS[target][prefix]
    return schemas().validate(item, schema, definition)


# ---------------------------------------------------------------------------
# Project state
# ---------------------------------------------------------------------------

class Project:
    """One Architecture tree (the record or a working copy)."""

    def __init__(self, root: str | Path, mapping_evidence: Path | None = None):
        self.root = Path(root)
        self.mapping_evidence = mapping_evidence
        self._registers: dict[str, dict] = {}

    def path(self, rel: str) -> Path:
        return self.root / rel

    def exists(self, rel: str) -> bool:
        return self.path(rel).exists()

    # Manifest -------------------------------------------------------------
    def manifest(self) -> dict | None:
        path = self.path(MANIFEST)
        if not path.exists():
            return None
        data = read_json(path)
        return data if isinstance(data, dict) else None

    def require_manifest(self) -> dict:
        data = self.manifest()
        if data is None:
            raise WorkbenchError(f"no project manifest at {self.path(MANIFEST).as_posix()}: run onboarding first",
                                 EXIT_ONBOARDING)
        errors = schemas().validate(data, "project-manifest")
        if errors:
            raise WorkbenchError("project manifest is invalid: run onboarding or fix it", EXIT_ONBOARDING, errors)
        return data

    def save_manifest(self, data: dict, *, onboarding: bool = False) -> None:
        _guard_record(self, writing=True, onboarding=onboarding)
        write_json(self.path(MANIFEST), data)

    # Registers ------------------------------------------------------------
    def register(self, rel: str) -> dict:
        if rel not in self._registers:
            path = self.path(rel)
            if path.exists():
                data = read_json(path)
                if isinstance(data, list):
                    data = {"schemaVersion": SCHEMA_VERSION, "items": data}
                if not isinstance(data, dict) or not isinstance(data.get("items"), list):
                    raise WorkbenchError(f"{rel}: a register needs an `items` array", EXIT_USAGE)
            else:
                data = empty_register(rel)
            self._registers[rel] = data
        return self._registers[rel]

    def save_register(self, rel: str) -> None:
        _guard_record(self, writing=True)
        write_json(self.path(rel), self.register(rel))

    def items(self, prefix: str) -> list[dict]:
        rel = PREFIX_REGISTER[prefix]
        return [i for i in self.register(rel)["items"]
                if isinstance(i, dict) and prefix_of(str(i.get("id", ""))) == prefix]

    def item(self, identifier: str) -> dict | None:
        prefix = prefix_of(identifier)
        if prefix not in PREFIX_REGISTER:
            return None
        return next((i for i in self.items(prefix) if i.get("id") == identifier), None)

    def all_ids(self) -> set[str]:
        ids: set[str] = set()
        for rel in REGISTERS:
            for item in self.register(rel)["items"]:
                if isinstance(item, dict) and isinstance(item.get("id"), str):
                    ids.add(item["id"])
        return ids

    # Cycles ---------------------------------------------------------------
    # `strict` fails instead of leaving out a cycle whose folder or file can't be read.
    def cycle_dirs(self, strict: bool = False) -> list[str]:
        history = self.path("11-Cycle-History")
        if not strict:
            if not history.is_dir():
                return []
            return sorted((d.name for d in history.iterdir() if d.is_dir() and CYCLE_RE.match(d.name)),
                          key=cycle_number)
        if not stat.S_ISDIR(_checked_mode(history)):
            return []
        try:
            entries = list(history.iterdir())
        except OSError as exc:
            raise _unreadable(history, exc) from exc
        return sorted((d.name for d in entries if CYCLE_RE.match(d.name) and stat.S_ISDIR(_checked_mode(d))),
                      key=cycle_number)

    def cycle_record(self, cycle: str, strict: bool = False) -> dict | None:
        path = self.path(f"11-Cycle-History/{cycle}/cycle.json")
        if not (_checked_mode(path) if strict else path.exists()):
            return None
        try:
            data = read_json(path)
        except OSError as exc:
            if strict:
                raise _unreadable(path, exc) from exc
            raise
        return data if isinstance(data, dict) else None

    def save_cycle_record(self, record: dict) -> None:
        _guard_record(self, writing=True)
        write_json(self.path(f"11-Cycle-History/{record['id']}/cycle.json"), record)

    def open_cycle(self, strict: bool = False) -> str | None:
        """The cycle in progress in this tree: its commit is pending, partial, or
        failed. A cycle older than the manifest's current cycle was abandoned
        (the record moved on past it) and doesn't count."""
        manifest = self.manifest() or {}
        floor = cycle_number(manifest.get("state", {}).get("currentCycle"))
        for cycle in reversed(self.cycle_dirs(strict)):
            if cycle_number(cycle) < floor:
                break
            record = self.cycle_record(cycle, strict)
            if record and record.get("commit", {}).get("status") in ("pending", "partial", "failed"):
                return cycle
        return None

    def current_cycle(self) -> str:
        open_cycle = self.open_cycle()
        if open_cycle:
            return open_cycle
        manifest = self.manifest() or {}
        return manifest.get("state", {}).get("currentCycle", "C000")

    # Topics ---------------------------------------------------------------
    def depth_map(self) -> dict[str, dict]:
        items = {i["id"]: i for i in self.items("TOP")}
        for topic, name, core in TOPICS:
            items.setdefault(topic, {"id": topic, "name": name, "level": None, "applies": None, "core": core,
                                     "basis": []})
        return items


def empty_register(rel: str) -> dict:
    return {"schemaVersion": SCHEMA_VERSION, "register": Path(rel).stem, "items": []}


def history_entry(cycle: str, change: str, by: str = "workbench") -> dict:
    return {"cycle": cycle, "change": change, "by": by, "at": iso(now_utc())}


def touch(item: dict, cycle: str) -> None:
    item["updatedCycle"] = cycle
    item["updatedAt"] = iso(now_utc())


# ---------------------------------------------------------------------------
# Topics, maturity, and mode (§8.12, §9.3, §12)
# ---------------------------------------------------------------------------

def applicable_core(project: Project) -> list[dict]:
    return [t for t in project.depth_map().values() if t.get("core") and t.get("applies") is not False]


def core_coverage(project: Project, minimum: int) -> float:
    core = applicable_core(project)
    if not core:
        return 0.0
    return sum(level_num(t.get("level")) >= minimum for t in core) / len(core)


def evidence_per_core_topic(project: Project) -> dict[str, int]:
    counts = {t["id"]: 0 for t in applicable_core(project)}
    for item in project.items("EVD"):
        if _replaced(item) or item.get("sourceType") == "web-public":
            continue
        for topic in item.get("topics", []):
            if topic in counts:
                counts[topic] += 1
    return counts


def open_findings(project: Project, severities: tuple[str, ...] | None = None) -> list[dict]:
    return [f for f in project.items("F") if f.get("disposition") in OPEN_DISPOSITIONS
            and (severities is None or f.get("severity") in severities)]


def _question_chain(project: Project, question_id: str) -> list[str]:
    seen = set()
    chain = []
    while True:
        if question_id in seen:
            raise WorkbenchError(f"{question_id}: circular question dependency")
        seen.add(question_id)
        chain.append(question_id)
        question = project.item(question_id) or {}
        if question.get("supersededBy") and not checkpoint_card(question):
            question_id = question["supersededBy"]
            continue
        answer = question.get("answer") or {}
        if answer.get("classification") != "partial" or not answer.get("followUp"):
            return chain
        follow = project.item(answer["followUp"])
        if (not follow or checkpoint_card(follow) or follow.get("topic") != question.get("topic")
                or follow.get("depthLevel") != question.get("depthLevel")):
            raise WorkbenchError(f"{question_id}: use a same-topic, same-level information follow-up")
        question_id = follow["id"]


def _leaf(project: Project, question_id: str) -> str:
    return _question_chain(project, question_id)[-1]


def answered(project: Project, question_id: str) -> bool:
    """The one rule for facts: a person said it, answered a card, or wrote it in a file that still holds."""
    question_id = _leaf(project, question_id)
    question = project.item(question_id)
    if not question or prefix_of(question_id) != "Q":
        return False
    events = question.get("answerEvents") or []
    answer, event, cycle = question.get("answer") or {}, _matching_answer(question), project.open_cycle()
    if not event and (events or cycle and cycle in (question.get("askedInCycle"), question.get("createdCycle"))):
        return False
    source = (event or {}).get("responseSource")
    if source == "file":
        given = not _statement_problem(project, _latest_statement(project, event.get("evidence")), question)
    else:
        given = is_named_person(answer.get("by")) and source != "delegated" and (
            source != "scripted" or _is_test_project(project))
    return given and answer.get("pos") in CONTENT_CHOICES and (question.get("status") == "obsolete" or (
        question.get("status") == "answered" and answer.get("classification") not in ("partial", "assumption")))


def _is_test_project(project: Project) -> bool:
    return bool(project.require_manifest()["project"].get("testRecord"))


def _conflict_sides(conflict: dict) -> list[list[str]]:
    return conflict.get("sides") or [[ref] for ref in conflict.get("evidence", [])]


def _replaced(evidence: dict) -> bool:
    """Whether a newer statement took its place, or a person said that its old source isn't right any more. Age alone takes
    nothing away: an old source is a check (#701)."""
    return evidence.get("freshness") == "superseded" or bool(evidence.get("supersededBy"))


def _current_sides(project: Project, conflict: dict) -> list[list[str]]:
    """The sides of a contradiction without the statements that a newer one replaced. Two are left as long as it's real."""
    return [[ref for ref in side if (item := project.item(ref)) and not _replaced(item)] for side in _conflict_sides(conflict)]


def _conflict_problem(project: Project, conflict: dict) -> str | None:
    """Why nobody can be asked which side is right, and what to do about it."""
    sides, current = _conflict_sides(conflict), _current_sides(project, conflict)
    if len(sides) != 2 or sorted(ref for side in sides for ref in side) != sorted(conflict["evidence"]):
        return (f"{conflict['id']}: name in `sides` which statements stand together, two lists with all of its `evidence`, for "
                "example [[\"EVD-001\", \"EVD-002\"], [\"EVD-003\"]]")
    if all(current):
        return None
    return (f"{conflict['id']}: {', '.join(ref for side, left in zip(sides, current) if not left for ref in side)} was replaced. "
            "If the newer statement agrees with the other side, answer the question of the contradiction with it (`question "
            "answer --evidence`), which settles it. Otherwise put the newer one in its place in `evidence` and `sides`")


def _left_to_us(question: dict) -> bool:
    """Whether a person asked the Workbench to find the answer, in their own words: choice 2 to 4 would be a proposal."""
    return any(event.get("responseSource") == "delegated" and event.get("pos") == 6 for event in question.get("answerEvents") or [])


def _passed_on(project: Project, question_id: str) -> bool:
    """A question that was left to the Workbench and now waits for somebody who can know. It holds up no acceptance: it's an
    open check of the decision."""
    last = _leaf(project, question_id)
    if ((project.item(last) or {}).get("answer") or {}).get("evidence"):
        return False  # Somebody answered: an answer that no longer holds is a missing fact.
    return not answered(project, last) and any(
        q.get("supersededBy") and _left_to_us(q) and _leaf(project, q["id"]) == last for q in project.items("Q"))


def _source_question(project: Project, source: str) -> dict | None:
    """The question whether an old source is still right."""
    return next((q for q in reversed(project.items("Q")) if q.get("ref") == source and not checkpoint_card(q)), None)


def _old_sources(project: Project, dp: dict) -> list[str]:
    """What somebody has to confirm before the acceptance of a choice: for each old source of its facts the question about
    it, or a statement as long as nobody asked."""
    if not dp.get("pendingSelection") and (not dp.get("selection") or dp["status"] == "decided"):
        return []
    found = []
    for ref in dp.get("facts", []):
        answer = (project.item(_leaf(project, ref)) or {}).get("answer") or {} if prefix_of(ref) == "Q" else {"evidence": ref}
        item = project.item(_latest_statement(project, answer.get("evidence") or "")) or {}
        if item.get("freshness") == "possibly-stale" and not item.get("research"):
            question = _source_question(project, item["sourceId"])
            if not question or not answered(project, question["id"]):
                found.append((question or item)["id"])
    return list(dict.fromkeys(found))


def _ask_about_sources(project: Project, dp: dict) -> None:
    """One question for each old source, not for each of its facts."""
    while old := next((project.item(ref) for ref in _old_sources(project, dp) if prefix_of(ref) == "EVD"), None):
        source = project.item(old["sourceId"])
        day = _dt.date.fromisoformat(source.get("date") or old["sourceDate"])
        add_item_with_rules(project, "Q", {
            "ref": source["id"], "topic": old["topics"][0], "depthLevel": "L0", "audience": "customer",
            "title": f"Is '{source['title']}' of {day.day} {day:%B %Y} still right?",
            "whyItMatters": f"The decision '{dp['title']}' relies on it, and it's older than 90 days.",
            "forward": [{"label": "Yes, it's still right"}, {"label": "Only partly: something changed"}, {"label": "No, it's outdated"}],
            "verifyWith": {"stakeholderRole": old.get("speakerOrAuthor") or UNASSIGNED_ROLE, "targetMeeting": "TBD"}})


def _statement_problem(project: Project, ref: str | None, question: dict | None = None) -> str | None:
    """Why a statement from a file can't answer a question, or None. An inference can, if a person left the question to the
    Workbench."""
    evidence = project.item(ref or "") if prefix_of(ref or "") == "EVD" else None
    if not evidence:
        return "unknown evidence"
    source = project.item(evidence.get("sourceId") or "") or {}
    if source.get("status") != "included":
        return "its source isn't included"
    if "web-public" in (source.get("type"), evidence.get("sourceType")):
        return "public documentation says nothing about this project"
    if (evidence.get("inferred") or evidence.get("statementType") in ("opinion", "question")) and not (
            evidence.get("inferred") and question and _left_to_us(question)):
        return "nobody stated it as a fact"
    if _replaced(evidence):
        return "it's outdated"
    if evidence.get("freshness") != "current" and question and prefix_of(question.get("ref") or "") == "SRC":
        return "an old statement can't confirm a source"
    for conflict in project.items("CFL"):
        side = next((n for n, refs in enumerate(_conflict_sides(conflict)) if ref in refs), None)
        outcome = (conflict.get("resolution") or {}).get("outcome")
        if side is not None and (conflict.get("status") == "open" or conflict.get("status") == "resolved"
                                 and outcome != ("source-a", "source-b", "other")[min(side, 2)]):
            return f"{conflict['id']} contradicts it"
    return None


def _fact_problem(project: Project, ref: str) -> str | None:
    """Why something can't decide a technology, or None. Product documentation counts here, but answers no question."""
    item, kind = project.item(ref) or {}, prefix_of(ref)
    if kind == "Q":
        return None if answered(project, ref) and not checkpoint_card(item) else "isn't answered"
    if kind == "EVD" and item.get("sourceType") == "web-public":
        settled = ((item.get("research") or {}).get("conclusion") in ("supported", "contradicted")
                   and item.get("freshness") == "current" and not item.get("supersededBy")
                   and (project.item(item.get("sourceId") or "") or {}).get("status") == "included")
        return None if settled else "isn't confirmed by the documentation"
    if kind == "EVD":
        return _statement_problem(project, ref)
    if kind == "DRV":
        return None if item.get("status") == "confirmed" else "isn't a confirmed requirement"
    return "isn't a question, a statement or a requirement"


def _lapsed(project: Project, question: dict) -> bool:
    """Answered from a file whose statement no longer holds, or what decides a technology was only guessed in the request.
    The question may be asked again."""
    answer = question.get("answer") or {}
    guessed = (question.get("status") == "unknown-verify" and question.get("decides")
               and question.get("askedBecause") == FROM_REQUEST and answer.get("pos") != 1)
    return bool(guessed) or (question.get("status") == "answered" and bool(answer.get("evidence"))
                             and not answered(project, question["id"]))


def _shown_status(project: Project, question: dict) -> str:
    return "unknown-verify" if _lapsed(project, question) else question["status"]


def checkpoint_card(q: dict) -> bool:
    return (q.get("topic") == PROCESS_TOPIC or q.get("purpose") == "CP3"
            or q.get("variant") in (*PROCESS_VARIANTS, "spike"))


def proposal(question: dict) -> dict | None:
    """The delegated response an open question carries until a person confirms it. Earlier builds also kept a
    scripted response this way, without a confidence."""
    event = (question.get("answerEvents") or [{}])[-1]
    if (checkpoint_card(question) or question.get("status") in ("answered", "obsolete")
            or event.get("responseSource") not in PROPOSAL_SOURCES or event.get("pos") not in CONTENT_CHOICES
            or event.get("confidence")):
        return None
    return event


def _settled_text(project: Project, question: dict, text: str) -> str:
    """An answer as it holds today. "Source A" means nothing outside the card, so the statement of that source stands there.
    If a newer statement replaced the one behind the answer, the answer is the newer one."""
    def told(side: dict) -> str:
        source = side.get("sourceTitle") or (project.item(side.get("sourceId") or "") or {}).get("title")
        origin = filter(None, (side.get("speakerOrAuthor") or source, side.get("sourceDate"), side["id"]))
        return f"{' '.join(side['statement'].split())} ({', '.join(origin)})"

    sides = _conflict_sides(project.item(question.get("ref") or "") or {}) if question.get("variant") == "conflict" else []
    for (_, label), side in zip(VARIANTS["conflict"][:2], sides):
        latest = dict.fromkeys(_latest_statement(project, ref) for ref in side)
        text = text.replace(label, "; ".join(told(item) for ref in latest if (item := project.item(ref))) or label)
    evidence = (question.get("answer") or {}).get("evidence")
    if evidence and (latest := _latest_statement(project, evidence)) != evidence and told(project.item(latest)) not in text:
        text = f"{told(project.item(latest))}, before: {text}"
    return text


def _attribution(project: Project, question: dict, response: dict, status: str) -> dict:
    """One answer or proposal, as the brief and the round summary both show it."""
    events = question.get("answerEvents") or []
    # The confirming event of a proposal has no card, but the question was still asked.
    asked = question.get("askedBecause") != FROM_REQUEST or any(e.get("cardDigest") for e in events)
    source = "transferred" if response.get("transfer") else "asked" if asked else "volunteered"
    entry = {"id": question["id"], "question": question["title"],
             "answer": _settled_text(project, question, response["text"]), "by": response["by"],
             "at": response.get("respondedAt") or response["at"], "source": source,
             "responseSource": response.get("responseSource") or "unknown", "status": status}
    if response.get("evidence"):
        entry.update(source="file", evidence=_latest_statement(project, response["evidence"]))
        if entry["evidence"] != response["evidence"]:
            entry["by"] = project.item(entry["evidence"]).get("speakerOrAuthor") or entry["by"]
    return entry


def _by_topic(question: dict) -> tuple[int, int]:
    order = list(TOPIC_NAMES)
    topic = question.get("topic")
    return (order.index(topic) if topic in order else len(order), id_number(question["id"]))


def current_answers(project: Project) -> list[dict]:
    """Every current technical answer, in taxonomy and ID order. Approvals and
    skipped, deferred, replaced or out-of-scope questions are not answers."""
    entries = []
    for question in sorted(project.items("Q"), key=_by_topic):
        answer = question.get("answer") or {}
        if (checkpoint_card(question) or question.get("supersededBy") or question.get("status") != "answered"
                or answer.get("pos") not in CONTENT_CHOICES):
            continue
        event = next((e for e in reversed(question.get("answerEvents") or [])
                      if e.get("pos") in CONTENT_CHOICES), {})
        status = "partial" if answer.get("classification") == "partial" else "complete"
        if status == "complete" and not answered(project, question["id"]):
            continue
        entries.append({**_attribution(project, question, {**event, **answer}, status), "topic": question["topic"]})
    return entries


def current_proposals(project: Project) -> list[dict]:
    """Proposals for an answer. "You decide" in somebody's own words isn't one."""
    return [_attribution(project, q, event, "open") for q in sorted(project.items("Q"), key=_by_topic)
            if (event := proposal(q)) and not q.get("supersededBy") and not _left_to_us({"answerEvents": [event]})]


def _open_information(project: Project) -> list[dict]:
    """Questions that somebody still has to answer. Nobody is asked about a side that was taken back; `lint` names it."""
    return [q for q in project.items("Q") if not checkpoint_card(q) and _leaf(project, q["id"]) == q["id"]
            and not answered(project, q["id"]) and not (q.get("variant") == "conflict" and not all(
                _current_sides(project, project.item(q.get("ref") or "") or {})))]


def _pending_gates(project: Project) -> list[dict]:
    return [q for q in project.items("Q") if checkpoint_card(q) and not q.get("supersededBy")
            and q["status"] in ("open", "asked", "explained", "unknown-verify", "deferred")]


def _checkpoint_name(question: dict) -> str:
    variant = question.get("variant")
    if variant == "source-inclusion":
        return "CP1"
    if variant == "finding-disposition":
        return f"CP6 ({question.get('ref')})"
    return question.get("purpose") or "checkpoint"


def _fingerprint(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def is_technology_decision(project: Project, dp: dict) -> bool:
    """The Workbench decides these; every other decision point needs a person at CP3. A stated kind wins,
    because a rule can mention a product too ("Data stays in SharePoint")."""
    if dp.get("kind"):
        return dp["kind"] == "technology"
    names = [(project.item(ref) or {}).get("name", "") for ref in dp.get("options", [])]
    return any(names_technology(n) or PLATFORM_RE.search(n) for n in names)


def _unused_prescriptions(project: Project, dp: dict) -> list[str]:
    """Fixed requirements that name another option than the recommended one but rule nothing out."""
    if dp.get("status") == "decided" or not is_technology_decision(project, dp):
        return []
    options = [project.item(ref) or {} for ref in dp.get("options", [])]
    used = {ref for option in options for ref in option.get("ruledOutBy") or []}
    found = []
    for driver in project.items("DRV"):
        if (driver["type"], driver["priority"]) != ("constraint", "must") or driver.get("status") == "obsolete":
            continue
        text = driver["statement"].casefold()
        named = [o for o in options if any(m[0].casefold() in text for m in TECHNOLOGY_RE.finditer(o.get("name", "")))]
        if named and driver["id"] not in used and (dp.get("recommendation") or {}).get("option") not in [o["id"] for o in named]:
            found.append(f"{dp['id']}: {driver['id']} names {named[0]['name']}, but another option is recommended. If it's "
                         f"prescribed, give the other options `ruledOutBy` {driver['id']}")
    return found


def is_provisional(project: Project, dp: dict, *, pending: bool = False) -> bool:
    """A decision of the Workbench that still waits for facts or needs re-selection. Never stored."""
    selection = dp.get("pendingSelection" if pending else "selection") or {}
    if selection.get("by") != WORKBENCH or (dp.get("status") == "decided" and not pending):
        return False
    return bool((selection.get("recommendationAtSelection") or {}).get("conditional") or missing_facts(project, dp)
                or _selection_facts_changed(project, dp, selection))


def _latest_statement(project: Project, ref: str) -> str:
    """The statement that replaced this one, or the reference itself."""
    seen = set()
    while (successor := (project.item(ref) or {}).get("supersededBy")) and ref not in seen and prefix_of(ref) == "EVD":
        seen.add(ref)
        ref = successor
    return ref


def _open_product_fact(project: Project, ref: str) -> bool | None:
    """Whether research still couldn't confirm a product fact. None: the reference is no such research."""
    if ((project.item(ref) or {}).get("research") or {}).get("conclusion") != "unresolved":
        return None
    return _fact_problem(project, _latest_statement(project, ref)) is not None


def _conditions(dp: dict) -> list[str]:
    """The conditions of the recommendation. "Q-017 resolves to <= 4h" is that question."""
    named = (dp.get("recommendation") or {}).get("conditions", [])
    return [match[0] if (match := re.match(r"Q-\d{3,}\b", text)) else text for text in named]


def _linked_conditions(project: Project, dp: dict) -> list[str]:
    """The questions a decision waits for, with those that its conditions name."""
    linked = list(dp.get("blockedBy", []))
    for ref in _conditions(dp):
        if ref in dp.get("facts", []) and _fact_problem(project, ref):
            continue
        if prefix_of(ref) == "Q" and not checkpoint_card(project.item(ref) or {"topic": PROCESS_TOPIC}):
            linked.append(ref)
        elif FULL_ID_RE.match(ref) and _open_product_fact(project, ref) is None:
            raise WorkbenchError(f"{ref} is no open fact: a condition is a question, or research that couldn't confirm "
                                 "a product fact")
    return list(dict.fromkeys(linked))


def missing_facts(project: Project, dp: dict) -> list[str]:
    """What can still change a technology decision or its proposed replacement, as IDs, or words without a page. A question
    that is only linked is checked before the acceptance; earlier builds stored no facts and didn't tell the two apart."""
    missing = [] if "facts" in dp else unresolved(project, dp)
    missing += [_leaf(project, ref) if prefix_of(ref) == "Q" else ref
                for ref in dp.get("facts", []) if _fact_problem(project, ref)]
    for ref in _conditions(dp):
        if prefix_of(ref) == "Q":
            missing += [] if answered(project, ref) else [_leaf(project, ref)]
        elif FULL_ID_RE.match(ref):
            missing += [ref] if _open_product_fact(project, ref) else []
        elif "facts" in dp or not prerequisites(project, dp):
            # Earlier builds repeated a linked question here in other words.
            missing.append(ref)
    return [ref for ref in dict.fromkeys(missing) if prefix_of(ref) != "Q" or not _passed_on(project, ref)]


def _decide_again(project: Project) -> list[str]:
    """Provisional decisions of the Workbench that miss nothing any more."""
    return [dp["id"] for dp in project.items("DP") if is_technology_decision(project, dp)
            and is_provisional(project, dp, pending=bool(dp.get("pendingSelection"))) and not missing_facts(project, dp)]


def _was_asked(project: Project, ref: str, cycle: str) -> bool:
    """Whether this question was asked in the cycle or handed to somebody else after an earlier card."""
    question = project.item(ref) or {}
    return (question.get("askedInCycle") == cycle and question.get("askedBecause") != FROM_REQUEST) or any(
        q.get("supersededBy") and q.get("askedInCycle") and q["status"] in ("unknown-verify", "deferred")
        and ref in _question_chain(project, q["id"]) for q in project.items("Q"))


def _still_asking(project: Project, entry: dict) -> bool:
    """Only the person's Stop, or the used-up limit of a first conversation, ends the search for deciding facts."""
    return bool(entry.get("id")) and project.open_cycle() == entry["id"] and (
        (entry.get("clarification") or {}).get("stopReason") not in ("person-stopped", "cap-reached"))


def _facts_without_question(project: Project, entry: dict) -> list[str]:
    if not _still_asking(project, entry):
        return []
    states = _fact_states(project, entry, unaccepted=True)
    later = _not_yet(states)
    return list(dict.fromkeys(f"{code} ({DECIDING_FACTS[technology][code][0]})" for technology, facts in states.items()
                              for code, fact in facts.items() if fact["state"] == "no question" and code not in later))


def _deciding_questions(project: Project, entry: dict) -> list[str]:
    """Questions about deciding facts of the round, or that a provisional decision waits for, and that can still be asked
    in this cycle."""
    cycle = entry.get("id")
    if not _still_asking(project, entry):
        return []
    found = [ref for dp in project.items("DP") if is_technology_decision(project, dp)
             and is_provisional(project, dp, pending=bool(dp.get("pendingSelection")))
             for ref in missing_facts(project, dp) if prefix_of(ref) == "Q"]
    states = _fact_states(project, entry, unaccepted=True)
    later = _not_yet(states)
    found += [ref for facts in states.values() for fact in facts.values() for ref in fact["questions"]]
    return [ref for ref in dict.fromkeys(found) if (q := project.item(ref)) and not checkpoint_card(q)
            and q.get("decides") not in later and _unasked(project, q, cycle)]


# The facts that can rule out a technology or that its acceptance needs, by their code in the question bank, with the role
# that likely knows them. technology-decisions.md has the candidates; a test keeps both the same.
_MAINTAINER = ("who maintains the solution, and with which skills", "Operations lead")
_FOUNDATION = ("whether an Azure foundation exists", "Platform / infrastructure owner")
_LICENCES = ("which licences people already have", "Platform / infrastructure owner")
BEFORE_ACCEPTANCE = ("QB-CST-03", "QB-OPS-01", "QB-DAT-06")  # They rule nothing out, so they don't hold up a decision.
DECIDING_FACTS: dict[str, dict[str, tuple[str, str]]] = {
    "AI platform": {
        "QB-AI-01": ("whether fixed rules are enough, and whether it only answers or also acts", "Product owner"),
        "QB-USR-01": ("who uses it", "Product owner"),
        "QB-USR-03": ("where people work when they need it", "End-user representative"),
        "QB-AI-12": ("how predictable the steps are", "Product owner"),
        "QB-AI-04": ("which AI model, region and network are approved", "Security / compliance officer"),
        "QB-DLV-06": _MAINTAINER},
    "Runtime": {
        "QB-INT-11": ("how much happens between the start and the result", "Product owner"),
        "QB-DLV-13": ("whether the network must be closed", "Security / compliance officer"),
        "QB-DLV-10": _FOUNDATION, "QB-DLV-06": _MAINTAINER, "QB-CST-03": _LICENCES,
        "QB-OPS-01": ("who runs it, and who takes over if that person leaves", "Service owner")},
    "Data store": {
        "QB-DAT-01": ("whether the solution keeps data of its own", "Product owner"),
        "QB-DAT-11": ("how that data is connected, and who looks after it", "Business owner"),
        "QB-DLV-06": _MAINTAINER, "QB-DLV-10": _FOUNDATION, "QB-CST-03": _LICENCES,
        "QB-DAT-06": ("how long it keeps data about people", "Data protection officer")},
    "Integration": {
        "QB-INT-04": ("which interfaces the systems outside Microsoft offer", "Integration owner"),
        "QB-INT-08": ("who else uses the same connections", "Integration owner"),
        "QB-INT-03": ("when the other system must have the information", "Integration owner"),
        "QB-DLV-10": _FOUNDATION, "QB-DLV-06": _MAINTAINER, "QB-CST-03": _LICENCES}}
# What is asked only after another fact is known or somebody was asked about it.
_ASK_AFTER = {"QB-DLV-13": "QB-DLV-10", "QB-DAT-06": "QB-DAT-01"}


def _deciding_round(project: Project) -> dict:
    """The newest cycle whose round is about a technology."""
    return next((e for c in reversed(project.cycle_dirs()) if (e := project.cycle_record(c))
                 and (e.get("technicalRounds") or {}).get("decisions")), {})


def _not_yet(states: dict[str, dict[str, dict]]) -> set[str]:
    """Facts whose turn hasn't come: the one that they depend on has no answer, and nobody was asked about it."""
    return {code for facts in states.values() for code, basis in _ASK_AFTER.items()
            if code in facts and facts.get(basis, {}).get("state") in ("open", "no question")}


def _withdraw_known(project: Project, facts: dict[str, str], cycle: str) -> None:
    """Close the questions that nobody saw about facts that the round now has."""
    unseen = {leaf["id"]: facts[q["decides"]] for q in project.items("Q") if q.get("decides") in facts
              and (leaf := project.item(_leaf(project, q["id"])) or q)["status"] == "open" and not leaf.get("askedInCycle")}
    for ref, source in unseen.items():
        question = project.item(ref)
        question["status"] = "obsolete"
        question.setdefault("history", []).append(history_entry(cycle, f"not needed: {source}"))
        touch(question, cycle)
    if unseen:
        project.save_register(PREFIX_REGISTER["Q"])


def _add_known(project: Project, known: list[str]) -> None:
    """Facts of the round that a source or an answer gives or makes pointless after its start."""
    entry = project.cycle_record(project.open_cycle() or "") or {}
    if not (entry.get("technicalRounds") or {}).get("decisions"):
        raise WorkbenchError("--known needs a round about a technology", EXIT_USAGE)
    rounds = entry["technicalRounds"]
    facts = _round_scope(project, rounds["decisions"], known)["known"]
    rounds["known"] = {**(rounds.get("known") or {}), **facts}
    _withdraw_known(project, facts, entry["id"])
    project.save_cycle_record(entry)


def _round_scope(project: Project, decisions: list[str], known: list[str]) -> dict:
    """What a round is about, and which of its deciding facts are already known."""
    if unknown := [name for name in decisions if name not in DECIDING_FACTS and name != "none"]:
        raise WorkbenchError(f"{', '.join(unknown)} is none of {', '.join(DECIDING_FACTS)}, or none", EXIT_USAGE)
    if "none" in decisions and len(decisions) > 1:
        raise WorkbenchError("--decision none can't stand next to a technology", EXIT_USAGE)
    codes, facts = {code for group in DECIDING_FACTS.values() for code in group}, {}
    for pair in known:
        code, _, ref = pair.partition("=")
        if not ref:
            raise WorkbenchError(f"--known {pair}: write CODE=ID, for example QB-USR-01=EVD-004", EXIT_USAGE)
        if code not in codes:
            raise WorkbenchError(f"{code} is no deciding fact of technology-decisions.md", EXIT_USAGE)
        problem = "is product documentation" if (project.item(ref) or {}).get("research") else _fact_problem(project, ref)
        if problem:
            raise WorkbenchError(f"{code} isn't known: {ref} {problem}")
        facts[code] = ref
    return {"decisions": [name for name in DECIDING_FACTS if name in decisions], "known": facts}


def _settled(project: Project, technology: str, accepted: bool = False) -> bool:
    """A final decision needs no more facts, and a project without AI needs no AI platform."""
    if technology == "AI platform" and (project.depth_map().get("TOP-ai") or {}).get("applies") is False:
        return True
    return any(dp.get("technology") == technology and dp.get("selection") and not is_provisional(project, dp)
               and (dp["status"] == "decided" or not accepted) for dp in project.items("DP"))


def _unasked(project: Project, question: dict, cycle: str) -> bool:
    if _lapsed(project, question):
        return question.get("askedInCycle") != cycle or question.get("askedBecause") == FROM_REQUEST
    return question["status"] == "open" and not _was_asked(project, question["id"], cycle)


def _fact_states(project: Project, entry: dict, unaccepted: bool = False) -> dict[str, dict[str, dict]]:
    """Per technology of the round, the state of each deciding fact and the questions about it. With `unaccepted`, also what
    the acceptance of a final decision still needs."""
    scope, result = entry.get("technicalRounds") or {}, {}
    questions: dict[str, list[dict]] = {}
    for q in project.items("Q"):
        if q.get("decides"):
            leaf = project.item(_leaf(project, q["id"])) or q
            unused = leaf["status"] == "obsolete" and not leaf.get("askedInCycle")
            if leaf not in questions.setdefault(q["decides"], []) and not unused:
                questions[q["decides"]].append(leaf)
    for technology in scope.get("decisions") or []:
        settled = _settled(project, technology)
        if settled and not (unaccepted and not _settled(project, technology, accepted=True)):
            continue
        result[technology] = {}
        for code in DECIDING_FACTS[technology]:
            if settled and code not in BEFORE_ACCEPTANCE:
                continue
            about, ref = questions.get(code, []), (scope.get("known") or {}).get(code)
            if any(_unasked(project, q, entry["id"]) for q in about):
                state = "open"
            elif not about:
                state = "known" if ref and not _fact_problem(project, ref) else "no question"
            else:
                state = "known" if all(answered(project, q["id"]) for q in about) else "asked"
            result[technology][code] = {"state": state, "questions": [q["id"] for q in about]}
    return result


def _fact_texts(project: Project, dp: dict, *, saved: bool = False) -> list[dict]:
    """The deciding facts of today; `saved` as builds before #614 stored them."""
    texts = []
    for ref in dp.get("facts", []):
        item = project.item(_leaf(project, ref) if prefix_of(ref) == "Q" else ref) or {}
        answer = str((item.get("answer") or {}).get("text"))
        settled = answer if saved else _settled_text(project, item, answer)
        text = item.get("statement") or (settled if settled != answer else f"{item.get('title')} {answer}")
        texts.append({"ref": ref, "text": " ".join(text.split())})
    return texts


def _selection_facts_changed(project: Project, dp: dict, selection: dict) -> bool:
    return "facts" in selection and selection["facts"] not in (
        _fact_texts(project, dp), _fact_texts(project, dp, saved=True))


def _reason_parts(reason: str) -> dict[str, str]:
    split = re.split(rf"(?:^|(?<=\s))({'|'.join((*DECISION_PARTS, *GENERATED_PARTS))}):\s*", reason.strip())
    parts = {"Why": split[0].strip()} if split[0].strip() else {}
    for name, text in zip(split[1::2], split[2::2]):
        name = "Deciding facts" if name == "Deciding fact" else name
        parts[name] = f"{parts[name]} {text.strip()}" if name in parts else text.strip()
    # Earlier builds stored the whole block. Its last sentence comes at the end again.
    return {name: text.replace(OBJECTION_NOTE, "").strip() for name, text in parts.items()}


def _word_condition(ref: str) -> re.Match[str] | None:
    return re.fullmatch(r"(.+?)\s+\(([^()\r\n]+) can know it\)", ref)


def _mentions_condition(text: str, refs: set[str]) -> bool:
    ids = set(re.findall(ITEM_ID, text))
    for ref in refs:
        if FULL_ID_RE.match(ref):
            if ref in ids:
                return True
        else:
            fact = match[1] if (match := _word_condition(ref)) else ref
            words = " ".join(fact.split()).rstrip(".?!").casefold()
            if words and re.search(rf"(?<!\w){re.escape(words)}(?!\w)", " ".join(text.split()).casefold()):
                return True
    return False


def _check_conditions(project: Project, dp: dict, missing: list[str], reason: str) -> None:
    """What is open is a condition that leads to another option, or a check before the acceptance. Only the skill can tell
    which, so the helper asks for it instead of guessing."""
    advice, parts = dp.get("recommendation") or {}, _reason_parts(reason)
    elsewhere = [r["when"] for r in advice.get("routes", []) if r["option"] != advice.get("option")]
    for ref in _conditions(dp):
        named = FULL_ID_RE.match(ref)
        names = {ref, _leaf(project, ref)} if named else {ref}
        if not names.intersection(missing):
            continue
        if not any(_mentions_condition(when, names) for when in elsewhere):
            raise WorkbenchError(f"{ref} leads to no other option: name in the route to another option which answer leads "
                                 "there. If none does, take it out of the conditions and name it after "
                                 "`Check before acceptance:`")
        if not named and (not (words := _word_condition(ref)) or not words[2].strip()):
            raise WorkbenchError(f"{ref}: say who can verify the fact: write `<fact> (<role> can know it)` in the condition")
        if _mentions_condition(reason, names):
            raise WorkbenchError(f"the helper writes what is missing: leave {ref} out of the reason")
    checks = re.findall(ITEM_ID, parts.get("Check before acceptance", ""))
    if linked := [ref for ref in unresolved(project, dp) if ref not in missing and ref not in checks]:
        raise WorkbenchError(f"{', '.join(linked)} is open: make it a condition if an answer leads to another option, "
                             "otherwise name it after `Check before acceptance:`")


OLD = "is older than 90 days, and nobody has confirmed its source"


def _missing_text(project: Project, ref: str, refs: bool = True) -> str:
    item = project.item(ref) if FULL_ID_RE.match(ref) else None
    if not item:
        return ref
    if prefix_of(ref) == "Q":
        who = _knows(item)
        note = "; ".join([*([f"{who} can know it"] if who != UNASSIGNED_ROLE else []), *([ref] if refs else [])])
        return item["title"] + (f" ({note})" if note else "")
    if item.get("research"):
        found_in = f"in {item['sourceTitle']}, " if item.get("sourceTitle") else ""
        return (f"{item['statement']} Looked for: {item['research']['scope']}, {found_in}"
                f"{item['research']['consulted']} ({ref})")
    return f"{item['statement']} ({ref}: {_fact_problem(project, ref) or OLD})"


def _fact_line(project: Project, fact: dict) -> str:
    """A stored fact without the question in front of its answer, if the answer says enough alone."""
    question = (project.item(_leaf(project, fact["ref"])) or {}) if prefix_of(fact["ref"]) == "Q" else {}
    text = _settled_text(project, question, fact["text"])
    for ref in _question_chain(project, fact["ref"]) if prefix_of(fact["ref"]) == "Q" else ():
        title = " ".join((project.item(ref) or {}).get("title", "").split())
        if title and text.startswith(f"{title} ") and len(text[len(title):].split()) >= 4:
            text = text[len(title):].strip()
    inferred = (project.item((question.get("answer") or {}).get("evidence") or "") or {}).get("inferred")
    return f"{text} ({'inferred from the sources, ' if inferred else ''}{fact['ref']})"


def _short_missing(project: Project, ref: str, title: bool = False) -> str:
    """The same in a few words, for a page that only names the decision."""
    item = project.item(ref) if FULL_ID_RE.match(ref) else None
    if not item or title and prefix_of(ref) == "Q":
        return _missing_text(project, ref)
    if prefix_of(ref) == "Q":
        return f"{ref} ({_knows(item)})"
    return f"{ref} ({textwrap.shorten(item['statement'], 90, placeholder=' …')} {_fact_problem(project, ref) or OLD})"


def _otherwise(project: Project, advice: dict, ref: str) -> str:
    """Which other option wins depending on a missing fact, in the words of the comparison."""
    names = {ref}
    if FULL_ID_RE.match(ref):
        names.add(_leaf(project, ref))
        names.update(c for c in _conditions({"recommendation": advice}) if FULL_ID_RE.match(c) and _leaf(project, c) == ref)
    return "".join(
        f" {project.item(route['option'])['name']} wins if: "
        + re.sub(rf"\s*\({ITEM_ID}(?:, {ITEM_ID})*\)", "", route["when"]).strip().rstrip(".") + "."
        for route in advice.get("routes", [])
        if route["option"] != advice.get("option") and _mentions_condition(route["when"], names))


def _is_done(project: Project, check: str) -> bool:
    """A check on a line of its own is done once every question that it names is answered."""
    refs = re.findall(ITEM_ID, check)
    return "\n" not in check and bool(refs) and all(prefix_of(ref) == "Q" and answered(project, ref) for ref in refs)


def _record_checks(project: Project, adr: dict) -> list[str]:
    """What the text of a decision record itself wants checked before the acceptance, wherever the words stand."""
    path = project.path(adr["file"])
    text = _authored_text(path.read_text(encoding="utf-8")) if path.is_file() else ""
    found, listed = [], False
    for block in _wrapped_blocks(text.replace("**", "")):
        checks = re.split(r"(?i)\bchecks? before (?:the )?acceptance:", block)[1:]
        if not checks and listed and re.match(r"[-+*] ", block):
            checks = [block[2:]]
        else:
            listed = bool(checks) and not checks[-1].strip()
        found += [check.strip(" |") for check in checks if check.strip(" |") and not check.lstrip().startswith("{")]
    return found


def _listed_part(name: str, entries: list[str]) -> str:
    return "\n".join([f"{name}:", *(f"- {' '.join(entry.split())}" for entry in entries)])


def _open_records(project: Project, dp: dict, selection: dict) -> list[dict]:
    """The records whose checks belong to a choice: the accepted one of the choice in force, otherwise the proposed ones."""
    records = [adr for adr in project.items("ADR") if adr.get("decisionPoint") == dp["id"]
               and adr.get("chosenOption") == selection["option"]]
    accepted = [adr for adr in records if adr["status"] == "accepted" and selection == dp.get("selection")]
    return accepted or [adr for adr in records if adr["status"] == "proposed"]


NO_CHECK = re.compile(r"(?i)\W*(?:none|nothing|n/a|not applicable)?\W*")


def _checks(project: Project, dp: dict, selection: dict) -> list[tuple[str, bool, str]]:
    """The checks that somebody wrote for a decision or in its record, and whether each is settled. Only IDs count, never
    the words. A question of this decision about all evidence of a check replaces it: once it's answered, or while it's
    open, because then it stands in the list itself. The last value is the check without its brackets, in which the reason
    and the record can differ, unless one list has it twice."""
    records = _open_records(project, dp, selection)
    linked = {ref for subject in (dp, *records) for ref in prerequisites(project, subject, historical=True)}
    replacing = [project.item(ref) for subject in (dp, *records) for ref in unresolved(project, subject)]
    for q in project.items("Q"):
        full = answered(project, q["id"])
        answer = (project.item(_leaf(project, q["id"])) if full else q).get("answer") or {}
        if (q["id"] in linked and not checkpoint_card(q) and answer.get("at") and parse_ts(answer["at"]) > parse_ts(selection["at"])
                and (full or answer.get("classification") == "partial" and is_named_person(answer.get("by")))):
            replacing.append(q)
    words = _reason_parts(selection.get("reason") or "").get("Check before acceptance", "")
    # Running text can hold several checks, so it stays until the next decision.
    listed = re.match(r"[-*] ", words)
    entries = map(str.strip, re.split(r"(?m)^[ \t]*[-*] ", words) if listed else [words])
    found, twice, result = {}, set(), []
    for part, separate in ((entries, bool(listed)), *((_record_checks(project, adr), True) for adr in records)):
        topics = []
        for check in dict.fromkeys(part):
            if not NO_CHECK.fullmatch(check):
                topics.append(check.split(" (")[0].casefold())
                found.setdefault(check, (separate, topics[-1]))
        twice.update(topic for topic in topics if topics.count(topic) > 1)
    for check, (alone, topic) in found.items():
        refs = set(re.findall(ITEM_ID, check))
        settled = alone and (_is_done(project, check) or bool(refs) and "\n" not in check and any(
            q and refs <= set(q.get("currentEvidence", [])) for q in replacing))
        result.append((check, settled, check if topic in twice else topic))
    return result + [(_missing_text(project, ref), False, ref)
                     for ref in sorted({i for subject in (dp, *records) for i in prerequisites(project, subject)})
                     if _passed_on(project, ref)]


def _open_checks(project: Project, dp: dict, selection: dict, waits: Iterable[str]) -> list[str]:
    """The open checks that no listed question covers, each one once."""
    checks = {topic: check for check, settled, topic in reversed(_checks(project, dp, selection))
              if not settled and not (set(re.findall(ITEM_ID, check)) or {""}) <= set(waits)} if selection else {}
    return list(reversed(checks.values()))


def _correction(project: Project, dp: dict, facts: list[dict] | None = None) -> str | None:
    """What was corrected since a person accepted the decision, or would be with these facts. The record keeps the words
    that the person accepted."""
    selection, record = dp.get("selection") or {}, project.item(dp.get("adr") or "") or {}
    accepted = (record.get("acceptedBy") or {}).get("at")
    before = next((choice.get("facts") for choice in reversed([*dp.get("selectionHistory", []), selection])
                   if accepted and choice and parse_ts(choice["at"]) <= parse_ts(accepted)), None)
    if dp["status"] != "decided" or not before:
        return None
    now, then = ({fact["ref"]: _fact_line(project, fact) for fact in part}
                 for part in (facts or selection.get("facts", []), before))
    new = [line for line in now.values() if line not in then.values()]
    old = {ref: line for ref, line in then.items() if line not in now.values()}
    latest = dict.fromkeys(_latest_statement(project, ref) for ref in old)
    if not new and latest.keys() <= now.keys():
        new = [now[ref] for ref in latest]  # The corrected fact was already in the list.
    return (f"Corrected on {selection['at'][:10]}: {'; '.join(new)}, before: {'; '.join(old.values())}. The choice stays."
            if new and old else None)


def _still_to_check(project: Project, dp: dict, selection: dict, missing: Sequence[str] = ()) -> list[str]:
    """Every open check and question of a choice, before and after its acceptance."""
    checks = _open_checks(project, dp, selection, missing)
    old = [] if dp["status"] == "decided" and selection == dp.get("selection") else _old_sources(project, dp)
    shown = {*missing, *(ref for check in checks for ref in re.findall(ITEM_ID, check))}
    return checks + [_missing_text(project, ref) for ref in dict.fromkeys([*old, *(
        ref for subject in (dp, *_open_records(project, dp, selection)) for ref in unresolved(project, subject))]) if ref not in shown]


def decision_text(project: Project, dp: dict, *, pending: bool = False) -> str:
    """The one text of a technology decision, for the conversation and every page."""
    selection = dp["pendingSelection" if pending else "selection"]
    waiting = dp.get("status") != "decided" or pending
    missing = missing_facts(project, dp) if waiting else []
    parts = _reason_parts(selection["reason"])
    if "facts" in selection:
        # Until the acceptance the text shows the facts of today; a changed one makes the decision provisional.
        shown = _fact_texts(project, dp) if waiting else selection["facts"]
        facts = [_fact_line(project, fact) for fact in shown if not {fact["ref"], _leaf(project, fact["ref"])} & set(missing)]
    else:
        facts = [parts["Deciding facts"]] if parts.get("Deciding facts") else []
    checks = _still_to_check(project, dp, selection, missing)
    correction = None if waiting else _correction(project, dp)
    replaced = [] if waiting else _replaced_sources(project, dp, correction or "")
    advice = selection.get("recommendationAtSelection") or {}
    first = "Provisional" if is_provisional(project, dp, pending=pending) else "Decision"
    return "\n\n".join(filter(None, [
        f"{first}: {project.item(selection['option'])['name']}",
        parts.get("Why") and f"Why: {' '.join(parts['Why'].split())}",
        facts and _listed_part("Deciding facts", facts),
        correction,
        replaced and _listed_part("Changed since", replaced),
        missing and _listed_part("Missing", [_missing_text(project, ref) + _otherwise(project, advice, ref)
                                             for ref in missing]),
        parts.get("This would change it") and f"This would change it: {' '.join(parts['This would change it'].split())}",
        checks and _listed_part("Check before acceptance" if waiting else "Still to check", checks), OBJECTION_NOTE]))


def _replaced_sources(project: Project, dp: dict, shown: str) -> list[str]:
    """Statements that the accepted record cites, although a newer one replaced them. `shown` names the corrected facts."""
    record = project.item(dp.get("adr") or "") or {}
    path = project.path(record.get("file") or "")
    words = path.read_text(encoding="utf-8") if path.is_file() else ""
    found = []
    for ref in dict.fromkeys([*record.get("sourceRefs", []), *re.findall(r"\bEVD-\d+\b", words)]):
        old, new = project.item(ref), project.item(_latest_statement(project, ref))
        if old and new and new["statement"] != old["statement"] and ref not in shown:
            found.append(f"{new['statement']} ({new['id']}), before: {old['statement']} ({ref})")
    return found


def _decision_digest(project: Project, dp: dict, facts: list | None = None) -> str:
    options = []
    for identifier in dp["options"]:
        option = project.item(identifier)
        if not option or option.get("decisionPoint") != dp["id"]:
            raise WorkbenchError(f"{identifier}: not an option of {dp['id']}")
        options.append({k: v for k, v in option.items() if k not in ("updatedAt", "updatedCycle", "history", "status")})
    return _fingerprint([dp["id"], dp["title"], dp["criteria"], dp.get("recommendation"), options, *([facts] if facts else [])])


def _choice(project: Project, identifier: str) -> dict:
    item = project.item(identifier)
    if not item or prefix_of(identifier) != "OPT":
        raise WorkbenchError(f"{identifier}: missing CP3 option")
    return {"optionId": identifier, "label": f"{identifier} – {item['name']}",
            "pros": item.get("advantages", [])[:1], "cons": item.get("disadvantages", [])[:1],
            "consequence": item.get("fitsWhen") or item.get("summary") or f"Reversibility: {item['reversibility']}."}


def _check_choices(project: Project, card: dict) -> None:
    if card.get("purpose") != "CP3":
        return
    dp = project.item(card.get("ref") or "")
    rows = card["options"][1:4]
    if not dp or prefix_of(dp["id"]) != "DP" or {o.get("optionId") for o in rows} != set(dp["options"]):
        raise WorkbenchError("CP3 needs three distinct registered option IDs")
    for pos, row in enumerate(rows, 2):
        expected = _choice(project, row["optionId"])
        if row["pos"] != pos or any(row.get(k) != v for k, v in expected.items()):
            raise WorkbenchError(f"{card['id']}: CP3 choice does not match the registered option")
    presented = dp
    for selection in (dp.get("selection"), dp.get("pendingSelection")):
        if selection and selection.get("question") == card["id"] and "recommendationAtSelection" in selection:
            presented = {**dp, "recommendation": selection["recommendationAtSelection"]}
    if card.get("decisionDigest") != _decision_digest(project, presented):
        raise WorkbenchError(f"{card['id']}: CP3 content changed; request a fresh decision")
    if dp.get("recommendation") or dp.get("file"):
        _recommendation_section(project, dp)


def _weighted_scores(project: Project, dp: dict) -> tuple[dict[str, int], dict[str, int]]:
    criteria = dp["criteria"]
    options = [project.item(ref) for ref in dp["options"]]
    if not all(options):
        raise WorkbenchError(f"{dp['id']}: missing scored option")
    if not any(isinstance(c, dict) for c in criteria) and not any(o.get("scores") for o in options):
        return {}, {}
    weights = {c["name"]: c["weight"] for c in criteria if isinstance(c, dict)}
    if len(weights) != len(criteria) or len({key.casefold().strip() for key in weights}) != len(weights):
        raise WorkbenchError(f"{dp['id']}: use distinct weighted criteria for every score")
    totals = {}
    for option in options:
        scores = option.get("scores", {})
        if set(scores) != set(weights) or any(type(n) is not int or n not in (1, 2, 3) for n in scores.values()):
            raise WorkbenchError(f"{option['id']}: score every weighted criterion once from 1 to 3")
        total = sum(scores[k] * w for k, w in weights.items())
        if option.get("weightedTotal", total) != total:
            raise WorkbenchError(f"{option['id']}: weighted total must be {total}")
        totals[option["id"]] = total
    return weights, totals


def _eligible(project: Project, dp: dict, totals: dict[str, int]) -> dict[str, int]:
    return {ref: score for ref, score in totals.items() if not (project.item(ref) or {}).get("ruledOutBy")}


def _check_successor_eligibility(project: Project, dp: dict, advice: dict) -> None:
    """The accepted comparison is frozen, so an answer that has changed since can't be removed from it: the person who
    accepts the replacement judges that. A requirement binds until it is retired."""
    for ref in dict.fromkeys([advice.get("option"), *(r["option"] for r in advice.get("routes", []))]):
        active = [fact for fact in (project.item(ref or "") or {}).get("ruledOutBy", [])
                  if prefix_of(fact) == "DRV" and (project.item(fact) or {}).get("status") != "obsolete"]
        if active:
            raise WorkbenchError(f"{dp['id']}: {ref} is still ruled out by {', '.join(active)}; "
                                 "it can't be recommended as a replacement")


def recommendation_text(project: Project, dp: dict) -> str:
    rec = dp.get("recommendation") or {}
    _, totals = _weighted_scores(project, dp)
    open_choice = dp.get("status") != "decided"
    if open_choice and (project.item(rec.get("option") or "") or {}).get("ruledOutBy"):
        raise WorkbenchError(f"{dp['id']}: {rec['option']} is ruled out and can't be recommended")
    if totals and rec.get("option") and not rec.get("conditional"):
        totals = _eligible(project, dp, totals) if open_choice else totals
        leaders = [ref for ref, score in totals.items() if score == max(totals.values())]
        # Options are listed from simple to complex, so between equal technologies the earlier one wins.
        if len(leaders) > 1 and not (rec["option"] in leaders and is_technology_decision(project, dp)):
            raise WorkbenchError(f"{dp['id']}: score tie; recommend none or specify distinct conditional routes")
        if rec["option"] not in leaders and open_choice:
            raise WorkbenchError(f"{dp['id']}: recommendation contradicts the weighted leader {leaders[0]}")
        if open_choice and rec["option"] != leaders[0]:
            raise WorkbenchError(f"{dp['id']}: score tie; the earlier one wins: {leaders[0]}")
    if not rec.get("conditional"):
        if ((rec.get("option") and rec["option"] not in dp["options"]) or rec.get("conditions")
                or rec.get("routes") or rec.get("otherwise")):
            raise WorkbenchError(f"{dp['id']}: invalid unconditional recommendation")
        return f"Recommended: {rec['option']}." if rec.get("option") else "No recommendation."
    routes = rec.get("routes", [])
    possible = set(_eligible(project, dp, dict.fromkeys(dp["options"], 0)))
    routed = {r["option"] for r in routes}
    # An accepted comparison is frozen, so a later fact may bring back an option that was ruled out then.
    if (not routes or not rec.get("conditions") or any(not r["when"].strip() for r in routes)
            or not (possible == routed if open_choice else possible <= routed <= set(dp["options"]))
            or len({" ".join(r["when"].casefold().split()) for r in routes}) != len(routes)
            or rec.get("option") != routes[0]["option"] or rec.get("otherwise") not in (None, routes[-1]["option"])):
        raise WorkbenchError(f"{dp['id']}: conditional recommendation needs a distinct route for every option "
                             "that isn't ruled out, and none for the others")
    return "\n".join(["Depends on: " + ", ".join(rec["conditions"]), "First matching route wins, in order:"] + [
        f"- {r['when'].strip()}: {_choice(project, r['option'])['label']}" for r in routes])


def _recommendation_digest(project: Project, dp: dict) -> str:
    path = project.path(dp.get("file") or "")
    return _fingerprint([dp.get("recommendation"), dp.get("file"), _digest(path) if path.is_file() else None])


def _legacy_recommendations(record: Project) -> dict:
    """Carry forward only unchanged historical prose; never generate conditions for a person."""
    manifest = record.require_manifest()
    previous = record.cycle_record(manifest["state"]["currentCycle"]) or {}
    old = not manifest.get("buildId") and manifest.get("skillVersions", {}).get("arch-options") == "1.2.0"
    saved = previous.get("legacyRecommendations", {})
    return {dp["id"]: _recommendation_digest(record, dp) for dp in record.items("DP")
            if dp.get("recommendation") and (old or saved.get(dp["id"]) == _recommendation_digest(record, dp))}


def _plain_advice(project: Project, dp: dict) -> str:
    return "\n".join(map(_plain, recommendation_text(project, dp).split("\n")))


def _recommendation_section(project: Project, dp: dict, write: bool = False) -> str:
    text = recommendation_text(project, dp)
    if not dp.get("file"):
        return text
    path = project.path(dp["file"])
    if not path.is_file():
        raise WorkbenchError(f"{dp['id']}: missing recommendation file")
    body = path.read_text(encoding="utf-8")
    sections = list(re.finditer(r"^## Conditional recommendation[ \t]*\n(.*?)(?=^## |\Z)", body, re.M | re.S))
    if not sections:
        return text  # Only the generated part has it. Earlier pages repeat it in their own section.
    if len(sections) != 1:
        raise WorkbenchError(f"{dp['id']}: need at most one conditional recommendation section")
    section = sections[0]
    if write:
        write_text(path, body[:section.start(1)] + _plain_advice(project, dp) + "\n\n" + body[section.end(1):])
    elif section[1].strip() not in (text, _plain_advice(project, dp)):
        raise WorkbenchError(f"{dp['id']}: recommendation differs from structured routes")
    return text


def prerequisites(project: Project, subject: dict, *, historical: bool = False) -> set[str]:
    ids = set(subject.get("blockedBy", []))
    if prefix_of(subject["id"]) == "ADR":
        ids.update(ref for ref in subject.get("conditions", []) if prefix_of(ref) == "Q")
    ids.update(q["id"] for q in project.items("Q") if subject["id"] in q.get("blocks", []))
    result = set()
    for identifier in ids:
        question = project.item(identifier) or {}
        if question.get("purpose") == "CP3" and question.get("ref") == subject["id"]:
            continue
        chain = _question_chain(project, identifier)
        result.update(chain if historical else chain[-1:])
    return result


def unresolved(project: Project, subject: dict, *, accepted: bool = False) -> list[str]:
    """Linked questions without an answer that counts; an approval is no fact. An accepted record, and with `accepted` the decision
    point behind it, keeps the file answers it was accepted with."""
    adr = project.item(subject.get("adr") or "") if accepted else subject
    at = (adr.get("acceptedBy") or {}).get("at") if adr and adr.get("status") == "accepted" else None
    kept = {_leaf(project, i) for i in (prerequisites(project, subject, historical=True) if at else ())
            for e in (project.item(i) or {}).get("answerEvents", [])
            if e.get("responseSource") == "file" and parse_ts(e["at"]) <= parse_ts(at)}
    return sorted(i for i in prerequisites(project, subject)
                  if checkpoint_card(project.item(i) or {}) or i not in kept and not answered(project, i)
                  and not _passed_on(project, i))


def _ready_for_decision(project: Project, dp: dict) -> bool:
    successor = dp.get("pendingSelection") or {}
    if (dp.get("status") not in ("open", "proposed") and successor.get("by") != WORKBENCH) or _waits_for(project, dp):
        return False
    return not any(adr.get("decisionPoint") == dp["id"] and adr["status"] == "proposed"
                   and adr.get("chosenOption") == (successor or dp.get("selection") or {}).get("option")
                   and unresolved(project, adr) for adr in project.items("ADR"))


def _own_decision(project: Project, dp: dict) -> bool:
    choice = dp.get("pendingSelection") or dp.get("selection") or {"by": WORKBENCH}
    return choice["by"] == WORKBENCH and is_technology_decision(project, dp)


def _waits_for(project: Project, dp: dict) -> list[str]:
    """What has to be settled before the acceptance. A choice that a person made waits for its linked questions only."""
    linked = unresolved(project, dp)
    return list(dict.fromkeys(linked + missing_facts(project, dp) + _old_sources(project, dp))) if _own_decision(
        project, dp) else linked


def _matching_answer(card: dict) -> dict | None:
    events = card.get("answerEvents") or []
    answer = card.get("answer") or {}
    if not events or not answer:
        return None
    event = events[-1]
    if not event.get("id") or any(event.get(k) != answer.get(k) for k in
                                  ("by", "at", "pos", "text", "optionId", "classification", "evidence")):
        return None
    return event


def _cp6_proposal(card: dict) -> dict | None:
    """Earlier builds: a scripted CP6 response that the card only holds; it never fills `answer`."""
    events = card.get("answerEvents") or []
    if (card.get("variant") != "finding-disposition" or (card.get("answer") or {}).get("pos") or not events
            or events[-1].get("responseSource") != "scripted" or events[-1].get("pos") not in CONTENT_CHOICES):
        return None
    return events[-1]


def _preserve_dependencies(record: Project, work: Project, subject: dict) -> None:
    previous = record.item(subject["id"])
    if not previous:
        return
    missing = prerequisites(record, previous) - prerequisites(work, subject, historical=True)
    if missing:
        raise WorkbenchError(f"{subject['id']}: preserve linked prerequisites {', '.join(sorted(missing))}")


def _selection_valid(project: Project, dp: dict, option: str | None, by: str | None, card: dict | None = None) -> bool:
    options = dp.get("options", [])
    accepted = dp.get("status") == "decided" and option == (dp.get("selection") or {}).get("option")
    if (not is_named_person(by) or unresolved(project, dp, accepted=accepted) or len(set(options)) != 3 or option not in options
            or any((project.item(i) or {}).get("decisionPoint") != dp["id"] for i in options)):
        return False
    if card is None:
        card = next((q for q in reversed(project.items("Q")) if q.get("purpose") == "CP3"
                     and q.get("ref") == dp["id"] and not q.get("supersededBy")), None)
    if not card or card.get("purpose") != "CP3" or card.get("ref") != dp["id"] or card.get("supersededBy"):
        return False
    try:
        _check_choices(project, card)
    except WorkbenchError:
        return False
    answer = card.get("answer") or {}
    visible = next((o for o in card["options"][1:4] if o["pos"] == answer.get("pos")), None)
    return (card["status"] == "answered" and answered(project, card["id"]) and answer.get("by") == by
            and bool(card.get("askedInCycle")) and (_matching_answer(card) or {}).get("cycle") == card["askedInCycle"]
            and visible is not None and visible["optionId"] == answer.get("optionId") == option
            and answer["text"] == visible["label"] and card.get("pendingCard") == _card_digest(card)
            and card.get("askedBecause") == "checkpoint (CP3)")


def _own_decision_valid(project: Project, dp: dict, selection: dict, *, accepted: bool) -> bool:
    advice = selection.get("recommendationAtSelection") or {}
    try:
        digest = _decision_digest(project, {**dp, "recommendation": advice}, selection.get("facts"))
        if not accepted and dp.get("status") == "decided":
            _check_successor_eligibility(project, dp, advice)
    except WorkbenchError:
        return False
    return (is_technology_decision(project, dp) and bool(str(selection.get("reason") or "").strip())
            and "question" not in selection and selection.get("option") in dp.get("options", [])
            and advice.get("option") == selection["option"] and selection.get("decisionDigest") == digest
            and (accepted or dp.get("recommendation") == advice and not _selection_facts_changed(project, dp, selection)))


def _bound_selection(project: Project, dp: dict, *, pending: bool = False) -> bool:
    selection = dp.get("pendingSelection" if pending else "selection") or {}
    if selection.get("by") == WORKBENCH:
        return _own_decision_valid(project, dp, selection, accepted=dp.get("status") == "decided" and not pending)
    entries = approvals_for(project, "CP3", dp["id"])
    if not entries or not is_named_person(selection.get("by")):
        return False
    # A new proposal never replaces the approval backing the currently effective ADR.
    match = next((a for a in reversed(entries) if a.get("by") == selection["by"]
                  and a.get("basis", "asked") == "asked" and a["decision"] == f"selected {selection.get('option')}"
                  and selection.get("option") in a["refs"] and a.get("subjectDigest") == selection.get("decisionDigest")
                  and (not selection.get("cycle") or a["cycle"] == selection["cycle"])
                  and (not a.get("selectionQuestion") or a["selectionQuestion"] == selection.get("question"))), None)
    if not match or ((pending or dp["status"] != "decided") and match != entries[-1]):
        return False
    if not selection.get("decisionDigest"):
        # Legacy approvals describe history, never a new choice or new acceptance.
        return (not pending and not unresolved(project, dp) and match["cycle"] != project.open_cycle()
                and selection.get("option") in dp["options"])
    card = project.item(selection.get("question") or "")
    return bool(card and card.get("askedInCycle") == match["cycle"] == selection.get("cycle")
                and card.get("decisionDigest") == selection["decisionDigest"]
                and _selection_valid(project, dp, selection["option"], selection["by"], card))


def _decision_matches(project: Project, dp: dict, adr: dict) -> bool:
    selection = dp.get("selection") or {}
    option = selection.get("option")
    return (adr.get("decisionPoint") == dp["id"] and adr.get("chosenOption") == option
            and _bound_selection(project, dp) and not unresolved(project, adr)
            and [i for i in dp["options"] if (project.item(i) or {}).get("status") == "selected"] == [option])


def latest_review(project: Project) -> dict | None:
    for cycle in reversed(project.cycle_dirs()):
        path = project.path(f"{REVIEWS_DIR}/{cycle}/review.json")
        if path.exists():
            data = read_json(path)
            if isinstance(data, dict):
                return data
    return None


def compute_maturity(project: Project) -> dict:
    """The highest maturity level whose entry criteria (§8.12) hold, plus what's
    missing for each level above it. Computed from the registers; the manifest's
    stored maturity changes only when a cycle commits."""
    manifest = project.manifest()
    depth = project.depth_map()
    dps = project.items("DP")
    options = {o["id"]: o for o in project.items("OPT")}
    adrs = {a["id"]: a for a in project.items("ADR")}
    missing: dict[str, list[str]] = {level: [] for level in MATURITY}
    readiness = (manifest or {}).get("state", {}).get("readiness")
    if not manifest:
        missing["M0"].append("no project manifest")
    elif readiness not in ("ready", "ready-with-exceptions"):
        missing["M0"].append(f"readiness is {readiness}")
    for topic in M1_TOPICS:
        entry = depth.get(topic, {})
        if entry.get("applies") is not False and level_num(entry.get("level")) < 1:
            missing["M1"].append(f"{topic} below L1")
    if not any(d.get("priority") == "must" for d in project.items("DRV")):
        missing["M2"].append("no `must` driver")
    if not project.items("QAS"):
        missing["M2"].append("no quality scenario")
    if not dps:
        missing["M2"].append("no decision point")
    elif not _full_design(project):
        missing["M2"].append("no full design yet, only early technology decisions")
    for dp in dps:
        opts = {o for o in dp.get("options", []) if o in options and options[o].get("decisionPoint") == dp["id"]}
        if len(opts) != 3:
            missing["M2"].append(f"{dp['id']} has {len(opts)} option(s), needs 3")
    for dp in dps:
        adr = adrs.get(dp.get("adr") or "")
        if (dp.get("status") != "decided" or not adr or adr.get("status") != "accepted"
                or not _decision_matches(project, dp, adr)
                or not _approved(project, "CP5", adr["id"], (adr.get("acceptedBy") or {}).get("by"),
                                 f"accepted {adr['id']}", (adr.get("acceptedBy") or {}).get("cycle"))):
            missing["M3"].append(f"{dp['id']} has no accepted ADR")
    blocking = open_findings(project, ("blocking",))
    if blocking:
        missing["M3"].append(f"{len(blocking)} open blocking finding(s)")
    for assumption in project.items("ASM"):
        if assumption.get("impactIfWrong") == "high" and assumption.get("status") != "validated":
            missing["M4"].append(f"{assumption['id']} (high impact) not validated")
    for spike in project.items("SPK"):
        if spike.get("status") in ("approved", "running"):
            missing["M4"].append(f"{spike['id']} not closed")
    for qas in project.items("QAS"):
        if not qas.get("validation"):
            missing["M4"].append(f"{qas['id']} has no validation approach")
    review = latest_review(project)
    if not review or review.get("outcome") != "ready-to-proceed-with-conditions":
        missing["M4"].append("latest review isn't `ready-to-proceed-with-conditions`")
    level = None
    for name in MATURITY:
        if missing[name]:
            break
        level = name
    return {"maturity": level or "M0", "entered": level is not None,
            "missing": {k: v for k, v in missing.items() if v}}


def _full_design(project: Project) -> bool:
    """A technology decided early doesn't start the full design. Another decision point does, and so does an
    assessment `candidate-design` that was saved after a decision point."""
    points = project.items("DP")
    if not points or any(not dp.get("early") for dp in points):
        return bool(points)
    first = min(parse_ts(dp["createdAt"]) for dp in points)
    return any(entry.get("handoff") and entry.get("mode") == "candidate-design" and parse_ts(entry["handoffAt"]) >= first
               for entry in map(project.cycle_record, project.cycle_dirs()) if entry)


def select_mode(project: Project) -> dict:
    """Mode selection (§9.3), evaluated in order. Uses the computed maturity so a
    project with rich context can leave discovery in its first cycle."""
    manifest = project.manifest()
    if manifest is None:
        return {"mode": "onboarding", "rule": 1, "reason": "no project manifest"}
    maturity = compute_maturity(project)["maturity"]
    coverage = core_coverage(project, 1)
    counts = evidence_per_core_topic(project)
    average = (sum(counts.values()) / len(counts)) if counts else 0.0
    sparse = maturity == "M0" or average < SPARSE_EVIDENCE_PER_TOPIC
    base = {"maturity": maturity, "storedMaturity": manifest.get("state", {}).get("maturity"),
            "coreCoverageL1": round(coverage, 2), "coreCoverageL2": round(core_coverage(project, 2), 2),
            "evidencePerCoreTopic": counts, "sparse": sparse}
    blocking = open_findings(project, ("blocking",))
    if blocking:
        return {**base, "mode": "review", "rule": 3,
                "reason": f"open blocking findings: {', '.join(f['id'] for f in blocking)}"}
    if sparse or coverage < 0.5:
        return {**base, "mode": "discovery", "rule": 2,
                "reason": "sparse current evidence or maturity M0" if sparse else "fewer than 50% of core topics at L1"}
    design_due = core_coverage(project, 2) == 1.0 and not _full_design(project)
    ready = [dp["id"] for dp in project.items("DP") if _ready_for_decision(project, dp)]
    if ready and not design_due:
        return {**base, "mode": "decision-review", "rule": 4,
                "reason": f"decision points with all blocking questions answered: {', '.join(ready)}"}
    pending = [s["id"] for s in project.items("SPK") if s.get("status") == "approved"
               and spike_gate(project, s["id"])["allowed"]]
    if pending:
        return {**base, "mode": "validation", "rule": 5, "reason": f"approved spike pending: {', '.join(pending)}"}
    if design_due:
        return {**base, "mode": "candidate-design", "rule": 6,
                "reason": "all core topics at L2 or deeper and no full design yet"}
    return {**base, "mode": "follow-up", "rule": 7, "reason": "otherwise: meeting preparation and backlog"}


# ---------------------------------------------------------------------------
# Questions: the six-choice contract (§13)
# ---------------------------------------------------------------------------

def allowed_level(project: Project, topic: str, sparse: bool) -> int | None:
    """Deepest level a question may have for this topic: current level + 1
    (§28.2), at most L1 in sparse mode (§12.3). None when the topic is closed.
    Process checkpoints are always L0."""
    if topic == PROCESS_TOPIC:
        return 0
    entry = project.depth_map().get(topic)
    if entry is None:
        return 1 if sparse else 0
    if entry.get("applies") is False:
        return None
    allowed = min(4, level_num(entry.get("level")) + 1)
    return min(allowed, 1) if sparse else allowed


def depth_check(project: Project, question: dict, sparse: bool, maturity: str | None = None) -> str | None:
    """Why the question may not be asked yet, or None (§12.2, CT-07). On top of
    the topic's level + 1: an L3 question must block a decision point, and an L4
    question needs maturity M3 or above."""
    allowed = allowed_level(project, question.get("topic", ""), sparse)
    level = level_num(question.get("depthLevel"))
    if allowed is None:
        return f"{question.get('topic')} is closed as not applicable"
    if level > allowed:
        return f"{question.get('depthLevel')} is deeper than the allowed {level_str(allowed)} for {question.get('topic')}"
    if level == 3:
        blocked = [subject["id"] for subject in project.items("DP") + project.items("ADR")
                   if question.get("id") in prerequisites(project, subject)]
        if not [d for d in question.get("blocks", []) if prefix_of(d) in ("DP", "ADR") and project.item(d)] and not blocked:
            return "an L3 question must block a decision point (§12.2): add it to `blocks`"
    if level == 4:
        maturity = maturity or compute_maturity(project)["maturity"]
        if MATURITY.index(maturity) < 3:
            return f"an L4 verification question needs maturity M3 or above (now {maturity}) (§12.2)"
    return None


def blocking_reason(project: Project, question: dict, mode: str | None = None) -> str | None:
    """Why a customer question blocks the next step of this cycle, or None
    (execution first, design v3.1). Only blocking questions are asked live;
    the others go to the meeting's question sheet and the backlog."""
    if checkpoint_card(question):
        return None
    dps = [subject["id"] for subject in project.items("DP") + project.items("ADR")
           if subject.get("status") in ("open", "proposed") and question.get("id") in prerequisites(project, subject)]
    if dps:
        return f"blocks {', '.join(sorted(dps, key=id_number))}"
    for root in project.items("Q"):
        if root.get("raisedBy") and _leaf(project, root["id"]) == question["id"]:
            finding = project.item(root["raisedBy"])
            if finding and finding.get("disposition") == "open" and finding.get("severity") == "blocking":
                return f"needed to resolve blocking finding {finding['id']}"
    return None


def _no_round_deciding(budget: dict, ref: str) -> bool:
    return ("round" not in budget and bool(budget["asked"]) and ref in budget["deciding"]
            and ref in budget["liveBlockers"])


def _lead_question(question: dict) -> bool:
    return question.get("audience") == "technical-lead" and not checkpoint_card(question)


def technical_round(project: Project, action: str, by: str, size: int | None, scope: dict | None = None) -> dict:
    cycle = project.open_cycle()
    if not cycle:
        raise WorkbenchError("technical rounds require an open cycle")
    entry = project.cycle_record(cycle)
    budget = question_budget(project, cycle, entry=entry)
    if budget["stopReason"] or any(q["status"] in ("asked", "explained") for q in project.items("Q")):
        raise WorkbenchError("clarification stopped or a card is pending; do not start another round")
    if action == "start":
        if "technicalRounds" in entry or budget["asked"]:
            raise WorkbenchError("start technical rounds once, before asking any live information questions")
        if size is not None and not 5 <= size <= 10:
            raise WorkbenchError("round size must be between 5 and 10", EXIT_USAGE)
        entry["technicalRounds"] = {"limit": size or 5, **(scope or {"decisions": [], "known": {}}), "boundaries": []}
    else:
        if size is not None or budget.get("roundState") != "decision" or not is_named_person(by):
            raise WorkbenchError("continue only at a round boundary with a named lead's explicit decision")
        entry["technicalRounds"]["boundaries"].append({"after": budget["asked"], "by": by, "at": iso(now_utc())})
    _reopen_clarification(entry)
    entry["questions"] = _question_counts(project, cycle, entry=entry)
    project.save_cycle_record(entry)
    return question_budget(project, cycle, entry=entry)


NAMED_GAPS = 5
PRIVATE_ONLY = "{} saved in the work folder, but not yet in the project record."


def _knows(question: dict) -> str:
    """Who can answer: the person it was deferred to, otherwise the role."""
    return ((question.get("deferral") or {}).get("owner") or (question.get("verifyWith") or {}).get("stakeholderRole")
            or UNASSIGNED_ROLE)


def _open_conflicts(project: Project) -> list[dict]:
    """Contradictions between sources: both statements, their open questions and who can settle them."""
    found = []
    open_questions = _open_information(project)
    for conflict in project.items("CFL"):
        if conflict["status"] != "open":
            continue
        if sum(bool(project.item(ref)) for ref in conflict["evidence"]) < 2:
            raise WorkbenchError(f"{conflict['id']}: retain both source statements")
        roots = [q["id"] for q in project.items("Q") if q.get("variant") == "conflict" and q.get("ref") == conflict["id"]]
        if conflict.get("question"):
            roots.append(conflict["question"])
        leaves = {_leaf(project, ref) for ref in roots}
        questions = [q for q in open_questions if q["id"] in leaves]
        sides = [_side(project, side) for side in _current_sides(project, conflict) if side]
        found.append({"id": conflict["id"], "sides": sides, "questions": [q["id"] for q in questions],
                      "subject": questions[0]["title"] if questions else conflict["description"],
                      "owner": ", ".join(dict.fromkeys(map(_knows, questions))) or UNASSIGNED_ROLE})
    return found


def _agreed(dp: dict) -> dict | None:
    """Who already said yes to a choice that isn't accepted yet."""
    return (dp.get("pendingSelection") or ({} if dp.get("status") == "decided" else dp.get("selection")) or {}).get("agreedBy")


def _decision_state(project: Project, dp: dict, *, brief: bool = False, ref: str = "", waits: bool = False) -> str:
    """The state of a decision in one line. `brief` shortens long names; `waits` says what an early yes waits for."""
    shown = _brief if brief else str
    choice, replacement = dp.get("selection"), dp.get("pendingSelection")
    if not choice:
        state = "not decided yet" if is_technology_decision(project, dp) else "waits for a person's choice"
        return f"{shown(dp['title'])}: {state}" + (f" ({ref})" if ref else "")
    state = ("provisional" if is_provisional(project, dp) else "in force" if dp["status"] == "decided"
             else "not accepted yet")
    if dp["status"] == "decided" and (checks := len(_still_to_check(project, dp, choice))):
        state += f", {checks} check{'s' * (checks > 1)} open"
    if agreed := _agreed(dp):
        state += f"; {agreed['by']} agreed on {agreed['on']}"
        refs = dict.fromkeys(ref for subject in (dp, *_open_records(project, dp, replacement or choice))
                             for ref in (_waits_for(project, dp) if subject is dp else unresolved(project, subject))) if waits else ()
        if refs:
            state += f", waits for: {', '.join((project.item(r) or {}).get('title') or _short_missing(project, r) for r in refs)}"
    if replacement:
        label = "provisional replacement" if brief and is_provisional(project, dp, pending=True) else "proposed instead"
        state += f"; {label}: {shown(project.item(replacement['option'])['name'])}"
    return f"{shown(dp['title'])}: {shown(project.item(choice['option'])['name'])} ({'; '.join(filter(None, [state, ref]))})"


CARD_NAMES, CARD_NAME_LENGTH = 3, 40
CARD_LENGTH = 350  # About five lines in Cowork.


def _brief(name: str) -> str:
    name = " ".join(name.split())
    return name if len(name) <= CARD_NAME_LENGTH else f"{name[:CARD_NAME_LENGTH - 1].rstrip()}…"


def _joined(names: list[str]) -> str:
    return " and ".join(filter(None, [", ".join(names[:-1]), *names[-1:]]))


def _names(names: list[str]) -> str:
    more = len(names) - CARD_NAMES
    return _joined([*map(_brief, names[:CARD_NAMES]), *([f"{more} more"] if more > 0 else [])])


def _brought(project: Project) -> tuple[list[str], list[dict], bool]:
    """What the current cycle brings: the numbers, the decisions, and whether it settled that no AI is used."""
    cycle = project.current_cycle()
    approved = {ref for approval in (project.cycle_record(cycle) or {}).get("approvals", [])
                if approval["decision"].lower() in OPTIONAL_DECISIONS.get(approval["checkpoint"], ())
                for ref in approval.get("refs") or []}

    def tried(prefix: str) -> list[dict]:
        return [item for item in project.items(prefix) if item["status"] not in ("cancelled", "rejected")
                and (item["id"] in approved or item.get("createdCycle") == cycle)]

    def changed(item: dict) -> bool:
        return any(entry.get("cycle") == cycle for entry in item.get("history", []))

    answers = [q for q in project.items("Q") if not checkpoint_card(q) and not q.get("supersededBy")
               and (q.get("answerEvents") or [{}])[-1].get("cycle") == cycle and answered(project, q["id"])]
    sources = [s for s in project.items("SRC") if s["status"] == "included"
               and (s.get("includedBy") or {}).get("cycle") == cycle]
    counts = [_count(items, one, more) for items, one, more in (
        (answers, "answer", "answers"), (sources, "source", "sources"), (tried("SPK"), "experiment", "experiments"),
        (tried("DEM"), "demo", "demos")) if items]
    records = {adr.get("decisionPoint") for adr in project.items("ADR") if changed(adr)}
    decisions = [dp for dp in project.items("DP")
                 if dp.get("selection") and (changed(dp) or dp["id"] in records)]
    topic = project.depth_map().get("TOP-ai") or {}
    return counts, decisions, topic.get("applies") is False and topic.get("updatedCycle") == cycle


def _new_line(project: Project) -> str:
    """What the current cycle brings, with the names of the decisions."""
    counts, decided, no_ai = _brought(project)
    decisions = [_decision_state(project, dp, brief=True, waits=True) for dp in decided]
    enabled = [OPTIONAL_WORK[name] for name in _enabled(project.cycle_record(project.current_cycle()) or {})]
    parts = [f"{_names(enabled)} are switched on for this project" if enabled else "", ", ".join(counts),
             "The solution uses no AI" if no_ai else "",
             "; ".join(decisions[:CARD_NAMES]) + (f"; and {len(decisions) - CARD_NAMES} more"
                                                  if len(decisions) > CARD_NAMES else "")]
    return f"{'. '.join(filter(None, parts)) or 'no answer, source or decision'}."


def _new_numbers(project: Project) -> str:
    """The same for the question of a card: only numbers, so that it stays short."""
    counts, decided, no_ai = _brought(project)
    final = [dp for dp in decided if dp["status"] == "decided" and not dp.get("pendingSelection")]
    proposed = [dp for dp in decided if dp not in final]
    return _joined([*counts, *([_count(final, "decision", "decisions")] if final else []),
                    *([_count(proposed, "proposed decision", "proposed decisions")] if proposed else []),
                    *(["the choice to use no AI"] if no_ai else [])]) or "no answer, source or decision"


def _record_of(project: Project) -> Project | None:
    """The project that a private working copy came from, if it can be read here."""
    source = read_json(project.path(WORK_MARKER)).get("record") if project.exists(WORK_MARKER) else None
    record = Project(source) if source else None
    return record if record and record.exists(MANIFEST) else None


def _with_results(project: Project, question: str) -> str:
    """The question of a card, after what the experiments that ended in this cycle showed. Otherwise a person could
    decide about the design without knowing that an experiment changed it."""
    cycle, record = project.current_cycle(), _record_of(project)

    def is_new(spike: dict) -> bool:
        if record:
            return (record.item(spike["id"]) or {}).get("status") != "closed"
        return cycle in (spike.get("createdCycle"), (spike.get("approval") or {}).get("cycle"))

    ended = [spike for spike in project.items("SPK") if spike["status"] == "closed" and is_new(spike)]
    if not ended:
        return question
    label = "Result of the experiment: " if len(ended) == 1 else f"Results of {len(ended)} experiments: "
    texts = [" ".join((spike.get("implication") or "").split()).rstrip(".") for spike in ended]
    outcomes = [(spike.get("outcome") or "closed").replace("-", " ") for spike in ended]
    space = CARD_LENGTH - len(label) - 2 - sum(len(outcome) + 5 for outcome in outcomes)
    if sum(map(len, texts)) + len(question) > space:
        question = question.partition("? ")[0] + "?"  # The numbers after it also stand directly above the card.
    room = max(20, (space - len(question)) // len(ended))
    shown = [f"{textwrap.shorten(text, room, placeholder='…')} ({outcome})" if text else outcome
             for text, outcome in zip(texts, outcomes)]
    return f"{label}{'; '.join(shown)}. {question}"


def _open_state(project: Project) -> tuple[list[dict], list[str], list[str], list[str], list[dict]]:
    """What is open: contradictions, undecided and provisional technologies, rules, and the questions that none of them has."""
    conflicts = _open_conflicts(project)
    settling = {ref for conflict in conflicts for ref in conflict["questions"]}
    undecided, provisional, rules, covered = [], [], [], set()
    no_ai, families = (project.depth_map().get("TOP-ai") or {}).get("applies") is False, [dp.get("technology") for dp in project.items("DP")]
    for dp in project.items("DP"):
        technology, name = is_technology_decision(project, dp), dp.get("technology")
        if no_ai and name == "AI platform" or dp.get("selection") and not (technology and is_provisional(project, dp)):
            continue
        covered.add(name)
        name = name if name in DECIDING_FACTS and families.count(name) == 1 else dp["title"]
        (provisional if dp.get("selection") else undecided if technology else rules).append(name)
    undecided += [entry["technology"] for entry in _undecided(project) if entry["technology"] not in covered]
    unasked = [{"id": line, "title": line} for line in _unasked_before_acceptance(project)]
    return conflicts, undecided, provisional, rules, [*(q for q in _open_information(project) if q["id"] not in settling), *unasked]


def _growing(project: Project) -> list[dict]:
    """The dangers that grow before the meeting. The Workbench only proposes what stops them."""
    return [risk for risk in project.items("RSK") if risk["status"] == "open" and _stop(risk)]


def _stop(risk: dict) -> str:
    now = risk.get("now")
    if not isinstance(now, dict) or not {"action", "owner", "due"} <= now.keys():
        return ""  # The schema reports it.
    return f"{now['action'].rstrip('.')} ({now['owner']}, by {now['due']})"


def _date_problem(project: Project, item: dict, day: str) -> str:
    """What is wrong on a day with the dates of a growing danger or of a rule that waits for a notice period, or nothing."""
    meeting, now, earliest = _meeting(project)["date"], item.get("now"), item.get("earliest")
    for name, entry, key in (("now", now, "due"), ("earliest", earliest, "date")):
        if entry is None:
            continue
        try:
            date = entry[key]
            _dt.date.fromisoformat(date)
        except (KeyError, TypeError, ValueError):
            return f"`{name}` needs a date in `{key}`, written as yyyy-mm-dd"
        if date < day:
            return f"{date} has passed. Calculate it again from today, or remove it if it no longer applies"
    if now:
        if NO_PERSON.search(now.get("owner") or "nobody"):
            return "name the person who can stop it in `now.owner`"
        if day < meeting != "TBD" and now["due"] >= meeting:  # On the day of the meeting, only today is left.
            return f"`now.due` must be before the meeting on {meeting}"
    for option in filter(None, map(project.item, (item.get("options") or []) if earliest else [])):
        if not option.get("start"):
            return f"say in `start` on which date {option['name']} counts first"
        if option["start"] < earliest["date"] and not option.get("ruledOutBy"):
            return (f"{option['name']} counts on {option['start']}, but nothing can start before {earliest['date']}. "
                    "Give it a possible date and rate it again")
    return ""


def _open_numbers(project: Project, waiting: list[str] | None = None) -> str:
    """The same for the question of a card. With `waiting`, what the lead can be asked next, without those questions."""
    *others, questions = _open_state(project)
    questions = [q for q in questions if q["id"] not in (waiting or [])]
    word = "other question" if waiting else "question"
    return _joined([_count(items, one, more) for items, one, more in zip(
        (_growing(project), *others, questions), ("danger to stop now", "contradiction", "undecided technology", "provisional decision", "undecided rule", word),
        ("dangers to stop now", "contradictions", "undecided technologies", "provisional decisions", "undecided rules", f"{word}s")) if items])


def _open_line(project: Project, waiting: list[str] | None = None) -> str:
    """What is open, without a question or a statement. With `waiting`, what the lead can be asked next, the questions
    for the lead and for others are counted apart."""
    conflicts, undecided, provisional, rules, questions = _open_state(project)
    settling = {ref for conflict in conflicts for ref in conflict["questions"]}
    parts = [f"stop now: {'; '.join(map(_stop, growing))}"] if (growing := _growing(project)) else []
    if conflicts:
        parts.append(f"your sources disagree on {_count(conflicts, 'point', 'points')}")
    if undecided:
        parts.append(f"{_names(undecided)} {'isn' if len(undecided) == 1 else 'aren'}'t decided yet")
    if provisional:
        parts.append(f"{_names(provisional)} {'is' if len(provisional) == 1 else 'are'} provisional")
    if rules:
        parts.append(_count(rules, "rule waits", "rules wait") + " for a person")
    if waiting is None:
        numbers = [_count(questions, "question", "questions")] if questions else []
    else:
        mine = set(waiting) - settling | {q["id"] for q in questions if _lead_question(q)}
        others = [q for q in questions if q["id"] not in mine]
        numbers = [_count(mine, "question", "questions") + " for you" + (f", {len(others)} for others" if others else "") if mine
                   else _count(others, "question", "questions") + " for others"] if mine or others else []
    parts += numbers
    return f"{'; '.join(parts) or 'nothing'}."


def short_summary(project: Project) -> str:
    """The two lines that the message above a card and the terminal have in common. They read only stored data, never
    the clock or a path, so the same state gives the same words in Cowork and on the PC."""
    return _labelled(("New", _new_line(project)), ("Open", _open_line(project)))


def open_points(project: Project) -> str:
    """Everything a person may want to know before an upload or a save, one point per line."""
    conflicts, (undecided, deciding) = _open_conflicts(project), _undecided_points(project)
    settling = deciding | {ref for conflict in conflicts for ref in conflict["questions"]}
    blocking = {ref for subject in project.items("DP") + project.items("ADR") for ref in prerequisites(project, subject)}
    questions = sorted((q for q in _open_information(project) if q["id"] not in settling),
                       key=lambda q: (q["id"] not in blocking, id_number(q["id"])))
    required = [d for d in project.items("DRV") if d["priority"] == "must" and d.get("status") != "obsolete"]
    meeting, no_ai = _meeting(project), _no_ai(project, refs=False)

    def who(q: dict) -> str:
        role, owner = (q.get("verifyWith") or {}).get("stakeholderRole"), (q.get("deferral") or {}).get("owner")
        return f"{role}, assigned to {owner}" if role and owner and role != owner else _knows(q)

    following = (f"{meeting['title']}, {meeting['date']}." if meeting["date"] != "TBD"
                 else "the date of the next meeting isn't known yet.")
    enabled = [OPTIONAL_WORK[name] for name in _enabled(project.cycle_record(project.current_cycle()) or {})]
    lists = (("Switched on for this project", enabled),
             ("Stop now", [_stop(risk) for risk in _growing(project)]),
             ("Your sources disagree", [f"{' / '.join(c['sides'])} ({c['owner']} can settle it)" for c in conflicts]),
             ("Not decided yet", undecided),
             ("Still open", [*(f"{q['title']} ({who(q)})" for q in questions), *_unasked_before_acceptance(project)]),
             ("Decisions", [_decision_state(project, dp, waits=True) for dp in project.items("DP")]),
             ("Tried and shown", [f"{what.rstrip('.')} ({kind.lower()}; {state})"
                                  for kind, what, state, _ in _shown_work(project)]),
             ("Required", [d["statement"].rstrip(".") for d in required]))
    return "\n\n".join([*(_listed_part(name, entries) for name, entries in lists if entries),
                        *([f"No AI: {no_ai}"] if no_ai else []), f"Next: {following}"])


def _folder_name(folder: str) -> str:
    """The project folder of an upload target, without its address."""
    parts = [part for part in re.split(r"[\\/]+", unquote(folder.strip())) if part] or [folder]
    inner = next((parts.index(name, 1) for name in (DRAFTS_DIR, "Architecture") if name in parts[1:]), len(parts))
    return _brief(parts[inner - 1])


def upload_card(project: Project, folder: str) -> dict:
    """The one question directly before the files of a cycle are uploaded."""
    cycle = project.open_cycle()
    if not cycle:
        raise WorkbenchError("the card before the upload needs an open cycle")
    if not folder.strip():
        raise WorkbenchError("--upload-to needs the full target folder", EXIT_USAGE)
    count = 0
    if project.exists(WORK_MARKER):
        count = read_json(project.path(WORK_MARKER)).get("uploadFiles", 0)
    elif project.exists(TRANSFER_LIST):
        count = len(read_json(project.path(TRANSFER_LIST))["files"]) + 1
    steps = f" {count} files need {_upload_steps(count)} approvals, one after the other." if count > UPLOAD_MAX else ""
    note = ("Cowork's own prompt shows only file names. If nothing happens for two minutes after you approved, press Stop "
            "and write: upload the missing files.")
    waits = _open_numbers(project)
    return {"details": open_points(project),
            "card": {"question": _with_results(
                         project, f'Should Cowork upload cycle {cycle} to the folder "{_folder_name(folder)}"? '
                                  f"It brings {_new_numbers(project)}; {f'still open: {waits}' if waits else 'nothing is open'}."),
                     "header": f"Should Cowork upload the files of cycle {cycle}?",
                     "message": "\n\n".join([short_summary(project), _labelled(("Target", folder), ("Good to know", note))]),
                     "options": ["Upload", "Not now"],
                     "descriptions": {"Upload": "Cowork uploads the files to this folder. That doesn't save anything in "
                                                f"the project record yet.{steps}",
                                      "Not now": "The files stay here. You get every open point and say what should change."}}}


def round_summary(project: Project, access: str) -> dict:
    cycle = project.open_cycle()
    if not cycle:
        raise WorkbenchError("round summary requires an open cycle")
    budget = question_budget(project, cycle)
    if "round" not in budget:
        raise WorkbenchError("no technical rounds in this cycle")
    manifest = project.require_manifest()
    destination = ("Test record: not a system of record" if manifest["project"].get("testRecord")
                   else _folder_url(manifest["locations"]["sharepointRoot"]))
    asked = {q["id"] for q in project.items("Q") if q.get("askedInCycle") == cycle and q.get("technicalRound") == budget["round"]}
    findings = [a for a in current_answers(project) if a["id"] in asked]
    proposals = [p for p in current_proposals(project) if p["id"] in asked]
    # In a longer list, questions nobody has answered yet come first.
    lead, customers, touched = [], [], set()
    for q in _open_information(project):
        gaps = lead if _lead_question(q) else customers
        role = (q.get("verifyWith") or {}).get("stakeholderRole")
        gaps.append({"id": q["id"], "question": q["title"], "status": _shown_status(project, q),
                     "owner": (q.get("deferral") or {}).get("owner") or role})
        if q["status"] in ("unknown-verify", "deferred") or proposal(q):
            touched.add(q["id"])
    for gaps in (lead, customers):
        if len(gaps) > NAMED_GAPS:
            gaps.sort(key=lambda gap: gap["id"] in touched)
    decision = None
    saved = PRIVATE_ONLY.format("Your answers are")
    if budget["roundState"] == "decision":
        waiting, limit = _waiting_questions(project, budget), budget["cap"]
        number = (f"the next {limit} of {len(waiting)} questions" if len(waiting) > limit
                  else _count(waiting, "more question", "more questions"))
        others = _open_numbers(project, waiting)
        if manifest["project"].get("testRecord"):
            root = manifest["locations"]["sharepointRoot"] or ""
            target = f"test record, {root if root.startswith('https://') else manifest['locations'].get('localPath') or root}"
        else:
            target = destination
        decision = {"question": _with_results(project,
                        f"Stop here, or continue with {number} for you? "
                        + (f"Also open: {others}." if others else "Nothing else is open.") if waiting else
                        f"Stop here or continue? No more questions can come in this cycle; still open: {others or 'nothing'}."),
                    "details": open_points(project), "header": "Stop here or continue with another technical round?",
                    "message": _labelled(("Open", _open_line(project, waiting)), ("Target", target), ("Saved", saved)),
                    "options": ["Stop", "Continue"],
                    "descriptions": {"Stop": "The review comes next. Nothing is uploaded or saved without asking you.",
                                     "Continue": "Your answers can lead to more questions." if waiting
                                     else "No question can come in this cycle."}}
    return {"destination": destination, "access": access, "cycle": cycle, "round": budget["round"],
            "roundState": budget["roundState"], "statement": budget["statement"], "findings": findings,
            "proposals": proposals, "leadGaps": lead, "customerGaps": customers,
            "undecided": undecided_text(project, own_block=False), "decision": decision,
            "saveStatus": f"pending: {saved}"}


def _last_review_done(project: Project) -> bool:
    return bool(project.open_cycle() and (reviews := review_iterations(project)) and reviews >= review_limit(project))


def next_batch(project: Project, limit: int = 1, include_non_blocking: bool = False) -> dict:
    """Return one eligible lead card, or use legacy blocking rules for unmarked
    interviews. Deciding questions can be asked even if it's too late to start a round."""
    cycle = project.current_cycle()
    mode = select_mode(project)
    sparse = bool(mode.get("sparse"))
    maturity = compute_maturity(project)["maturity"]
    budget = question_budget(project)
    if limit < 1:
        raise WorkbenchError("question limit must be positive", EXIT_USAGE)
    cap = min(limit, MAX_BATCH)
    if budget["cap"] is not None:
        cap = min(cap, budget["remaining"])
    ranked, filtered = [], []
    for question in project.items("Q"):
        if (question.get("status") not in ("open", "asked", "explained") and not _lapsed(project, question)
                or checkpoint_card(question) or question.get("supersededBy")):
            continue
        reason = depth_check(project, question, sparse, maturity)
        # A pending card stays in the list, so that it can be shown again.
        if reason and question["id"] not in budget["deciding"] and question["status"] not in ("asked", "explained"):
            allowed = allowed_level(project, question.get("topic", ""), sparse)
            filtered.append({"id": question["id"], "depthLevel": question.get("depthLevel"),
                             "allowed": level_str(allowed) if allowed is not None else "topic closed",
                             "reason": reason})
            continue
        ranked.append((priority(project, question, cycle, sparse), question))
    ranked.sort(key=lambda pair: (pair[1]["id"] not in budget["deciding"], -pair[0]["score"], id_number(pair[1]["id"])))
    entries = []
    for score, question in ranked:
        why = (DECIDING_QUESTION if _no_round_deciding(budget, question["id"])
               else blocking_reason(project, question, mode["mode"]))
        entries.append({"id": question["id"], "title": question.get("title"), "topic": question.get("topic"),
                        "depthLevel": question.get("depthLevel"), "priority": score, "blocking": bool(why),
                        "blockingReason": why,
                        "role": (question.get("verifyWith") or {}).get("stakeholderRole")})
    round_state = budget.get("roundState")
    if round_state:
        live = [e for e in entries if e["id"] in budget["eligibleLead"]]
        if round_state != "active":
            cap = 0
    else:
        live = [e for e in entries if _no_round_deciding(budget, e["id"])
                or not project.item(e["id"]).get("audience")
                and (e["id"] in budget["liveBlockers"] or include_non_blocking)]
    blockers = budget["unresolvedBlockers"]
    reviewed = _last_review_done(project)
    if reviewed:
        cap = 0
    pending = [q["id"] for q in project.items("Q") if q.get("status") in ("asked", "explained")]
    partial = [q["id"] for q in _open_information(project) if (q.get("answer") or {}).get("classification") == "partial"
               and not proposal(q)]
    if len(pending) > 1:
        raise WorkbenchError("multiple pending cards: reconcile the working copy before asking")
    ask = [e for e in entries if e["id"] in pending] if pending else live[:1] if cap else []
    return {"cycle": cycle, "sparse": sparse, "askedThisCycle": budget["asked"], "cap": cap,
            "roundState": round_state,
            "remaining": budget["remaining"], "ask": ask, "blockers": blockers, "pending": pending,
            "needsFollowUp": partial, "deciding": budget["deciding"], "factsWithoutQuestion": budget["factsWithoutQuestion"],
            "forMeeting": [e for e in entries if e["id"] not in (*budget["liveBlockers"], *budget.get("eligibleLead", []))
                           and not _lead_question(project.item(e["id"]))],
            "batch": (live if round_state else entries)[:cap],
            "filteredDeeperThanAllowed": filtered,
            "next": ("Wait for the pending card; re-ask only that card." if pending else
                     "This cycle had its last review: don't offer a question. It belongs to the next cycle. "
                     "This one is saved as it is, never discarded for it." if reviewed else
                     f"These facts have no question: {', '.join(budget['factsWithoutQuestion'])}. If a source or an answer "
                     "gives one or makes it pointless, pass its ID with `question next --known CODE=ID`. Add a question with "
                     "`decides` from the question bank for each other one. Then run this again."
                     if budget["factsWithoutQuestion"] and not budget["deciding"] and round_state == "active" else
                     "Summarize the round and wait for Stop or Continue." if round_state == "decision" else
                     "Keep remaining gaps in the backlog; do not ask again." if round_state == "stopped" else
                     "No eligible lead questions remain. Finish without filler." if round_state == "complete" else
                     "Link a follow-up for the missing part; don't repeat the original question." if partial else
                     "Ask the first question in `ask`, one at a time." if ask else
                     "Live cap reached; carry remaining gaps to the meeting." if budget["remaining"] == 0 else
                     START_ROUND if _needs_round(project, budget) else
                     "Prerequisites remain; defer the decision and carry the gaps to the meeting." if blockers else
                     "Nothing blocks the next step: don't ask; carry `forMeeting` to the question sheet and "
                     "backlog, and record the stop with `question stop --reason no-blocking-questions`.")}


def _lead_questions_left(project: Project, cycle: str, sparse: bool) -> list[str]:
    """The questions for the lead that nobody was asked in this cycle and that are allowed now."""
    return [q["id"] for q in _open_information(project) if q.get("audience") != "customer"
            and (q["status"] == "open" or _lapsed(project, q))
            and (q.get("askedInCycle") != cycle or q.get("askedBecause") == FROM_REQUEST)
            and not depth_check(project, q, sparse)]


START_ROUND = ("Questions for the lead are open. Start the round with `question start --decision`, with each undecided technology or "
               "`none`, then run `question next`.")


def _needs_round(project: Project, budget: dict) -> bool:
    """Whether the lead could be asked something, but nobody has started to. Then nothing says that there is no question."""
    return "round" not in budget and not budget["asked"] and not _last_review_done(project) and bool(
        _lead_questions_left(project, budget["cycle"], budget["sparse"]))


def _waiting_questions(project: Project, budget: dict) -> list[str]:
    """What the lead can still be asked in this cycle, each question or missing fact once."""
    return [] if _last_review_done(project) else list(dict.fromkeys([
        *budget["deciding"], *budget["factsWithoutQuestion"], *_lead_questions_left(project, budget["cycle"], budget["sparse"])]))


def question_budget(project: Project, cycle: str | None = None, *, entry: dict | None = None) -> dict:
    """What was actually asked live this cycle, as opposed to generated (design
    v3.1): customer questions asked in Cowork, their outcome, explanation
    repeats, checkpoint prompts (counted apart), the sparse cap, the slots left,
    and the recorded stop reason, with one sentence every artifact reuses."""
    cycle = cycle or project.current_cycle()
    if entry is None:
        entry = project.cycle_record(cycle) or {}
    sparse = entry["sparse"] if "sparse" in entry else bool(select_mode(project).get("sparse"))
    questions = project.items("Q")
    customer = [q for q in questions if not checkpoint_card(q)]
    asked = [q for q in customer if q.get("askedInCycle") == cycle and q.get("askedBecause") != FROM_REQUEST]
    from_request = [q for q in questions if q.get("askedInCycle") == cycle and q.get("askedBecause") == FROM_REQUEST]
    repeats = [sum(h.get("cycle") == cycle and h.get("change", "").startswith("explained (")
                   for h in q.get("history", [])) for q in asked]
    outstanding = _open_information(project)
    deciding, unasked = _deciding_questions(project, entry), _facts_without_question(project, entry)
    stop = {} if deciding or unasked else entry.get("clarification") or {}
    # A stop at the sparse limit stays true when the answers end the sparse context.
    cap = SPARSE_MAX_QUESTIONS if sparse or stop.get("stopReason") == "cap-reached" else None
    remaining = max(0, cap - len(asked)) if cap is not None else None
    blockers = [q for q in outstanding if q["status"] not in ("unknown-verify", "deferred")
                and blocking_reason(project, q)]
    rounds = entry.get("technicalRounds")
    queued = [q for q in blockers if (q["status"] == "open" or _lapsed(project, q)) and not q.get("audience")
              and not depth_check(project, q, sparse)]
    queued.sort(key=lambda q: (-priority(project, q, cycle, sparse)["score"], id_number(q["id"])))
    live = [q["id"] for q in blockers if q["status"] in ("asked", "explained")]
    extra = {}
    if rounds:
        cap = rounds["limit"]
        number = len(rounds["boundaries"]) + 1
        count = len(asked) - (number - 1) * cap
        remaining = max(0, cap - count)
        # As long as something that decides is open, nothing else uses up a question.
        eligible = deciding or ([] if unasked else _lead_questions_left(project, cycle, sparse))
        state = ("stopped" if stop else "pending" if any(q["status"] in ("asked", "explained") for q in questions)
                 else "complete" if not (eligible or unasked) else "decision" if not remaining else "active")
        extra = {"round": number, "roundAsked": count, "roundState": state, "eligibleLead": eligible}
    elif stop.get("stopReason") != "person-stopped":
        # Once a live card was asked, it's too late to start a round. Use the remaining legacy slots instead.
        ready = deciding if asked else []
        live.extend(list(dict.fromkeys([*ready, *(q["id"] for q in queued)]))[:remaining])
    meeting = [q for q in outstanding if q["id"] not in live and not _lead_question(q)]
    not_asked = [q for q in meeting if q.get("status") == "open" and not q.get("askedInCycle")]
    checkpoints = [q for q in questions if checkpoint_card(q) and q.get("askedInCycle") == cycle
                   and q not in from_request]
    budget = {
        "cycle": cycle, "sparse": sparse, "cap": cap, "asked": len(asked), "remaining": remaining, **extra,
        "deciding": deciding, "factsWithoutQuestion": unasked,
        "meetingItems": len(meeting), "openInformation": len(outstanding), "liveBlockers": live,
        "unresolvedBlockers": list(dict.fromkeys([*deciding, *(q["id"] for q in blockers)])),
        "pendingGates": [q["id"] for q in _pending_gates(project)],
        "answered": sum(q.get("status") == "answered" and answered(project, q["id"]) for q in asked),
        "unknown": sum(q.get("status") in ("unknown-verify", "deferred") for q in asked),
        "stillOpen": sum(q.get("status") in ("asked", "explained") for q in asked),
        "explained": sum(n > 0 for n in repeats), "explainRepeats": sum(repeats),
        "answeredFromRequest": len(from_request), "checkpointPrompts": len(checkpoints),
        "skipped": sum((q.get("answerEvents") or [{}])[-1].get("action") == "skip" for q in asked if q in outstanding),
        "notAskedForMeeting": len(not_asked), "stopReason": stop.get("stopReason"), "stoppedBy": stop.get("by")}
    budget["statement"] = budget_statement(budget)
    return budget


def budget_statement(budget: dict) -> str:
    """The one sentence the cycle summary, the agenda, and envelopes use, so no
    artifact claims a limit that wasn't reached."""
    asked, cap, left = budget["asked"], budget["cap"], budget["remaining"]
    first = (f"{asked} of {cap} first-call questions asked live" if cap is not None
             else f"{asked} question{'s' if asked != 1 else ''} asked live")
    if "round" in budget:
        first = f"Technical round {budget['round']}: {budget['roundAsked']} of {cap} asked; {asked} live in total"
    reason = {
        "cap-reached": f"the first-call limit of {cap} live questions was reached",
        "person-stopped": f"{budget.get('stoppedBy') or 'the person'} chose to stop"
                          + (f" with {left} slot{'s' if left != 1 else ''} left" if left else ""),
        "no-blocking-questions": ("no further question could be asked now" if "round" in budget
                                  else "nothing else blocks the next step")}.get(budget.get("stopReason") or "")
    text = first + (f"; {reason}" if reason else "") + "."
    if skipped := budget.get("skipped", 0):
        text += f" {skipped} skipped question{'s stay' if skipped != 1 else ' stays'} open."
    repeats = budget.get("explainRepeats", 0)
    if repeats:
        text += f" {repeats} explanation repeat{'s' if repeats != 1 else ''}, not additional questions."
    if budget.get("liveBlockers") or budget.get("pendingGates") or budget.get("unknown"):
        open_count = budget["openInformation"]
        blockers, gates = len(budget["liveBlockers"]), len(budget["pendingGates"])
        return (f"{text} {open_count} open information question{'s' if open_count != 1 else ''}: "
                f"{budget['meetingItems']} for the meeting, {blockers} live blocker{'s' if blockers != 1 else ''}. "
                f"{gates} pending gate{'s' if gates != 1 else ''}.")
    if budget["notAskedForMeeting"]:
        count = budget["notAskedForMeeting"]
        text += f" {count} more question{'s go' if count != 1 else ' goes'} to the meeting's question sheet."
    return text


def stop_clarification(project: Project, reason: str, by: str, note: str | None = None) -> dict:
    """Record why clarification stopped in this cycle, checked against the facts:
    `cap-reached` only when no slot is left, `no-blocking-questions` only when
    nothing blocking is left to ask, `person-stopped` only with a named person."""
    if reason not in STOP_REASONS:
        raise WorkbenchError(f"stop reason must be one of {', '.join(STOP_REASONS)}", EXIT_USAGE)
    cycle = project.open_cycle()
    if not cycle:
        raise WorkbenchError("no open cycle in this tree")
    budget = question_budget(project, cycle)
    if any(q["status"] in ("asked", "explained") for q in project.items("Q")):
        raise WorkbenchError("a card is pending: wait for a response or Skip before stopping")
    if "round" in budget:
        if budget["roundState"] == "stopped" or reason == "cap-reached":
            raise WorkbenchError("do not reset a stop or treat a round boundary as a decision")
        if reason == "no-blocking-questions" and budget["factsWithoutQuestion"]:
            raise WorkbenchError("these facts decide a technology, and nobody was asked: "
                                 f"{', '.join(budget['factsWithoutQuestion'])}. Add a question with `decides` for each, or pass "
                                 "what the record already gives with `question next --known`")
        if reason == "no-blocking-questions" and budget["roundState"] != "complete":
            raise WorkbenchError("eligible technical questions remain: wait for the lead to stop or continue")
    elif reason == "cap-reached" and (budget["cap"] is None or budget["remaining"] > 0):
        raise WorkbenchError(f"the cap wasn't reached: {budget['statement']} Use person-stopped or "
                             "no-blocking-questions.")
    if "round" not in budget and reason == "no-blocking-questions" and next_batch(project)["blockers"]:
        raise WorkbenchError("blocking questions are still open: ask them, or record person-stopped")
    if reason == "no-blocking-questions" and _needs_round(project, budget):
        raise WorkbenchError(START_ROUND)
    if reason == "person-stopped" and not is_named_person(by):
        raise WorkbenchError("person-stopped needs the name of the person who stopped", EXIT_USAGE)
    entry = project.cycle_record(cycle) or {}
    entry["clarification"] = {"stopReason": reason, "by": by if is_named_person(by) else None, "at": iso(now_utc()),
                              "askedAtStop": budget["asked"], "remainingAtStop": budget["remaining"],
                              "note": note}
    entry["questions"] = _question_counts(project, cycle, entry=entry)
    project.save_cycle_record(entry)
    return question_budget(project, cycle)


def _reopen_clarification(entry: dict) -> None:
    if entry.get("clarification"):
        entry.setdefault("clarificationHistory", []).append(entry.pop("clarification"))


def _save_interaction(project: Project, question: dict, *, asking: bool = False) -> None:
    project.save_register(PREFIX_REGISTER["Q"])
    cycle = project.open_cycle()
    if not cycle:
        return
    entry = project.cycle_record(cycle)
    if asking and not checkpoint_card(question):
        _reopen_clarification(entry)
    entry["questions"] = _question_counts(project, cycle, entry=entry)
    project.save_cycle_record(entry)
    if not asking and not checkpoint_card(question):
        write_text(project.path(BACKLOG), render_backlog(project))


def _refuse_technology_card(project: Project, dp: dict) -> None:
    if is_technology_decision(project, dp):
        raise WorkbenchError(f"{dp['id']} is a technology decision: don't ask a person to select. Decide it with "
                             "`option select --reason` and show the reason; a person can object. If it's a rule or a "
                             "risk that only mentions a product, set `kind: rule` on the decision point")


def mark_asked(project: Project, question_id: str, person_requested: bool = False) -> dict:
    """Mark a question as asked live in Cowork, with the reason (`askedBecause`).
    Execution first: a customer question is asked live only when it blocks the
    next step, or when the person asked to go through the open questions; the
    sparse cap counts these live questions. Checkpoint questions are gates,
    asked by the skill that owns the checkpoint, and never count."""
    question = project.item(question_id)
    if question is None or prefix_of(question_id) != "Q":
        raise WorkbenchError(f"unknown question {question_id}", EXIT_USAGE)
    _check_choices(project, question)
    if question.get("variant") == "finding-disposition":
        context = _cp6_context(project, question.get("ref"))
        if question["status"] == "open":
            question.update(context)
        elif any(question.get(k) != v for k, v in context.items()):
            raise WorkbenchError("CP6 review changed; do not reuse this card")
    if question.get("supersededBy"):
        raise WorkbenchError("this gate has been superseded")
    if any(q["id"] != question_id and q.get("status") in ("asked", "explained") for q in project.items("Q")):
        raise WorkbenchError("another card is pending: wait for its answer or Skip before asking another")
    if question.get("status") in ("asked", "explained") and question.get("pendingCard") != _card_digest(question):
        raise WorkbenchError("pending card changed; restore the original question and choices before re-asking")
    if question.get("status") == "unknown-verify" and _cp6_proposal(question):
        if question.get("pendingCard") != _card_digest(question):
            raise WorkbenchError("pending card changed; restore the original question and choices before re-asking")
        cycle = project.current_cycle()
        native = render_card(project, question, "native")
        question.update(status="asked", presentationDigest=_fingerprint(native))
        question.setdefault("history", []).append(history_entry(cycle, "shown again with a scripted proposal"))
        touch(question, cycle)
        _save_interaction(project, question, asking=True)
        return {"question": question_id, "status": "asked", "askedBecause": question.get("askedBecause")}
    if question.get("status") != "open" and not _lapsed(project, question):
        if question.get("status") not in ("asked", "explained"):
            raise WorkbenchError("only a pending card can be re-asked; reopen it explicitly first")
        render_card(project, question, "native")
        return {"question": question_id, "status": question.get("status"), "askedBecause": question.get("askedBecause")}
    cycle = project.current_cycle()
    if checkpoint_card(question):
        if question.get("purpose") == "CP3":
            dp = project.item(question.get("ref") or "")
            if (not dp or prefix_of(dp["id"]) != "DP"
                    or unresolved(project, dp) or select_mode(project)["sparse"]):
                raise WorkbenchError("CP3 requires a decision point with resolved prerequisites and current evidence")
            _refuse_technology_card(project, dp)
        why = f"checkpoint ({question.get('purpose') or question.get('variant', 'process')})"
    else:
        entry = project.cycle_record(cycle) or {}
        if (entry.get("clarification") or {}).get("stopReason") == "person-stopped" and not person_requested:
            raise WorkbenchError("the person stopped clarification; do not ask another question")
        budget = question_budget(project, cycle)
        if "round" in budget:
            if budget["roundState"] != "active" or question_id not in budget["eligibleLead"]:
                raise WorkbenchError("not an eligible technical question or round stopped; wait for Stop or Continue")
            why = TECHNICAL_ROUND
            question["technicalRound"] = budget["round"]
        elif _no_round_deciding(budget, question_id):
            why = DECIDING_QUESTION
        elif _lead_question(question):
            raise WorkbenchError("start technical rounds before asking the lead")
        elif question.get("audience") == "customer":
            raise WorkbenchError("customer requirements belong on the meeting sheet, not in the lead interview")
        else:
            why = blocking_reason(project, question)
        if not why and not person_requested:
            raise WorkbenchError(f"{question_id} doesn't block the next step: don't ask it live. It goes to the "
                                 "meeting's question sheet and the backlog (or pass --person-requested if the "
                                 "person asked to go through open questions).")
        if budget["cap"] is not None and budget["remaining"] == 0:
            raise WorkbenchError(f"the first-call limit of {budget['cap']} live questions is reached: carry "
                                 f"{question_id} to the meeting and record `question stop --reason cap-reached`")
        why = why or PERSON_REQUESTED
        if not ((question.get("verifyWith") or {}).get("stakeholderRole") or "").strip():
            raise WorkbenchError(f"{question_id}: assign a stakeholder role for verification before asking")
    native = render_card(project, question, "native")
    question.update(status="asked", askedInCycle=cycle, askedBecause=why, pendingCard=_card_digest(question))
    question["presentationDigest"] = _fingerprint(native)
    question.setdefault("history", []).append(history_entry(cycle, f"asked ({why})"))
    touch(question, cycle)
    _save_interaction(project, question, asking=True)
    return {"question": question_id, "status": "asked", "askedBecause": why}


def _card_digest(question: dict) -> str:
    fields = ("id", "purpose", "variant", "topic", "title", "ref", "options", "whatWeKnow", "whyItMatters",
              "decisionDigest")
    if "technicalRound" in question:
        fields += ("audience", "technicalRound")
    if question.get("variant") == "finding-disposition":
        fields += ("reviewDigest", "reviewIteration", "findingDigest")
    return hashlib.sha256(json.dumps([question.get(k) for k in fields], sort_keys=True).encode()).hexdigest()


CAP_CLAIM_RE = re.compile(r"\b(limit|cap)\b", re.IGNORECASE)
CAP_REACHED_RE = re.compile(r"\b(reached|used|exhausted|hit|full|blocked by|maxed)\b", re.IGNORECASE)
NEGATION_RE = re.compile(r"\b(not|never|no|wasn't|isn't|hasn't|without)\b|n't\b", re.IGNORECASE)


def false_cap_claims(project: Project, cycle: str) -> list[str]:
    """Sentences in the cycle's summary, envelopes, and latest meeting pack that
    say the question limit was reached while live slots remain (C001 finding)."""
    budget = question_budget(project, cycle)
    if budget["cap"] is not None and budget["remaining"] == 0:
        return []
    texts: list[tuple[str, str]] = []
    summary = f"11-Cycle-History/{cycle}/cycle-summary.md"
    if project.exists(summary):
        texts.append((summary, project.path(summary).read_text(encoding="utf-8")))
    for envelope in sorted(project.path(f"11-Cycle-History/{cycle}/envelopes").glob("*.json")):
        data = read_json(envelope)
        if isinstance(data, dict):
            texts.append((envelope.relative_to(project.root).as_posix(), str(data.get("summary", ""))))
    pack = latest_meeting_pack(project)
    if pack:
        for page in sorted(pack.glob("*.md")):
            texts.append((page.relative_to(project.root).as_posix(), page.read_text(encoding="utf-8")))
    claims = []
    for rel, text in texts:
        for sentence in re.split(r"(?<=[.;!?])\s+|\n", text):
            cap_word, reach_word = CAP_CLAIM_RE.search(sentence), CAP_REACHED_RE.search(sentence)
            if "question" not in sentence.lower() or not cap_word or not reach_word:
                continue
            start, end = min(cap_word.start(), reach_word.start()), max(cap_word.end(), reach_word.end())
            if not NEGATION_RE.search(sentence[max(0, start - 25):end]):
                claims.append(f"{rel}: \"{sentence.strip()[:140]}\"")
    return claims


def _check_presentable(options: list[dict]) -> None:
    if ([(o.get("pos"), o.get("kind")) for o in options] != list(enumerate(
            ("unknown", "option", "option", "option", "explain", "freetext"), 1))
            or [o["pos"] for o in options if o.get("default")] != [1]
            or options[0].get("label") != UNKNOWN_LABEL
            or any(not isinstance(o.get("label"), str) for o in options)):
        raise WorkbenchError("present exactly unknown, three answers, Explain, then native free text")
    labels = [" ".join(o["label"].casefold().split()) for o in options]
    if (len(set(labels)) != 6 or any(not label or re.fullmatch(
            r"(?:other(?:\s*[-–:]\s*.*)?|describe another option|free[- ]?text|skip|explain|"
            r"i don['’]t know(?: yet)?|unknown|not decided(?: yet)?|undecided|tbd)[.!]?", label)
            for label in labels[1:4])):
        raise WorkbenchError("use three distinct forward answers; do not duplicate unknown, Explain or free text")


def normalize_question(raw: dict) -> dict:
    """Fill the fixed positions of the six-choice contract and check the three
    forward options. Accepts either `options` (six) or `forward` (three)."""
    question = dict(raw)
    variant = question.get("variant") or "standard"
    question["variant"] = variant
    if variant in PROCESS_VARIANTS:
        question.setdefault("topic", PROCESS_TOPIC)
        question.setdefault("depthLevel", "L0")
        question.setdefault("customerAnswerable", False)
        question.setdefault("verifyWith", {"stakeholderRole": PROCESS_ROLE, "targetMeeting": None})
    forward = question.pop("forward", None)
    if forward is None:
        options = question.get("options")
        if not isinstance(options, list) or not options:
            if variant in VARIANTS:
                forward = [{"code": code, "label": label} for code, label in VARIANTS[variant]]
            else:
                raise WorkbenchError("a question needs exactly three forward options (`forward` or `options`)",
                                     EXIT_USAGE)
        else:
            kinds = [o.get("kind") for o in options if isinstance(o, dict)]
            if kinds != ["unknown", "option", "option", "option", "explain", "freetext"]:
                raise WorkbenchError(
                    "the six choices must be, in order: unknown, option, option, option, explain, freetext "
                    f"(got {kinds})", EXIT_USAGE)
            forward = options[1:4]
    if not isinstance(forward, list) or len(forward) != 3:
        count = len(forward) if isinstance(forward, list) else 0
        raise WorkbenchError(f"exactly three forward options are required, got {count} (never two, never four)",
                             EXIT_USAGE)
    if variant in VARIANTS:
        codes = [code for code, _ in VARIANTS[variant]]
        given = [o.get("code") or code for o, code in zip(forward, codes)]
        if given != codes:
            raise WorkbenchError(f"variant {variant} needs positions 2-4 to be {codes}, got {given}", EXIT_USAGE)
    explain_label = EXPLAIN_LABEL
    if isinstance(question.get("options"), list) and len(question["options"]) == 6:
        explain_label = question["options"][4].get("label") or EXPLAIN_LABEL
    built = [{"pos": 1, "kind": "unknown", "label": UNKNOWN_LABEL, "default": True}]
    for pos, option in enumerate(forward, start=2):
        if not isinstance(option, dict) or not option.get("label"):
            raise WorkbenchError(f"forward option {pos} needs a label", EXIT_USAGE)
        entry = {k: v for k, v in option.items() if k not in ("pos", "kind", "default")}
        if variant in VARIANTS:
            entry["code"] = VARIANTS[variant][pos - 2][0]
            if variant != "conflict" and not entry.get("consequence"):
                entry["consequence"] = CONSEQUENCES[variant][pos - 2]
        built.append({"pos": pos, "kind": "option", **entry})
    built.append({"pos": 5, "kind": "explain", "label": explain_label})
    built.append({"pos": 6, "kind": "freetext", "label": FREETEXT_LABEL})
    if sum(1 for o in built if o.get("suggested")) > 1:
        raise WorkbenchError("at most one option may be marked suggested", EXIT_USAGE)
    _check_presentable(built)
    question["options"] = built
    question.setdefault("status", "open")
    question.setdefault("answer", {"pos": None, "text": None, "by": None, "at": None, "confidence": None})
    question.setdefault("explainCount", 0)
    question.setdefault("currentEvidence", [])
    question.setdefault("blocks", [])
    question.setdefault("askedInCycle", None)
    question.setdefault("verifyWith", {"stakeholderRole": None, "targetMeeting": None})
    return question


def priority(project: Project, question: dict, cycle: str, sparse: bool) -> dict:
    """§13.4: 3×blocksDecision + 2×dependentTopics + 2×reviewerRaised
    + 1×customerAnswerable + 1×ageInCycles − 2×depthAboveAllowed."""
    blocks = min(3, len(question.get("blocks", [])))
    dependent = min(3, len(question.get("dependentTopics", [])))
    reviewer = 1 if question.get("raisedBy") else 0
    answerable = 0 if question.get("customerAnswerable") is False else 1
    created = question.get("createdCycle") or question.get("askedInCycle") or cycle
    age = max(0, min(3, cycle_number(cycle) - cycle_number(created)))
    allowed = allowed_level(project, question.get("topic", ""), sparse)
    deeper = 1 if allowed is None or level_num(question.get("depthLevel")) > allowed else 0
    score = 3 * blocks + 2 * dependent + 2 * reviewer + answerable + age - 2 * deeper
    return {"score": score, "blocksDecision": blocks, "dependentTopics": dependent, "reviewerRaised": reviewer,
            "customerAnswerable": answerable, "ageInCycles": age, "depthAboveAllowed": deeper}


def _attributed(evidence: dict) -> str:
    who = evidence.get("speakerOrAuthor") or evidence.get("sourceTitle") or evidence.get("sourceId") or "a source"
    when = evidence.get("sourceDate")
    return f"{who}{', ' + when if when else ''}: \"{evidence.get('statement', '')}\""


def _side(project: Project, side: list[str]) -> str:
    return "; ".join(_attributed(project.item(ref)) for ref in side)


def card_context(project: Project, question: dict) -> tuple[str, dict[str, str]]:
    """What a card shows as known, and descriptions for a conflict's sides: the
    question's `whatWeKnow`, otherwise both sides of the conflict with all their
    statements, otherwise its current evidence. Every
    card format uses it, so the person always sees what each choice stands for."""
    sides: dict[str, str] = {}
    conflict = project.item(question.get("ref") or "") if question.get("variant") == "conflict" else None
    if conflict and conflict.get("id", "").startswith("CFL-"):
        if problem := _conflict_problem(project, conflict):
            raise WorkbenchError(problem)
        first, second = (_side(project, side) for side in _current_sides(project, conflict))
        sides = {"source-a": first, "source-b": second,
                 "both-partially": "Each is partly right; the question is reformulated and asked again."}
    known = question.get("whatWeKnow") or ""
    if question.get("variant") == "conflict":
        if not sides:
            raise WorkbenchError("a conflict card requires both original statements and their sources")
        known = f"Source A ({sides['source-a']}) · Source B ({sides['source-b']})"
    if not known or question.get("technicalRound"):
        evidence = (project.item(ref) for ref in question.get("currentEvidence", []))
        # A prepared context paragraph predates facts volunteered on this card.
        extra = [_attributed(e) for e in evidence if e and (not known or e.get("answerQuestion") == question["id"])]
        known = "; ".join(filter(None, [known, *extra]))
    return known, sides


def _unescaped(text: str) -> str:
    """Percent-decoded until nothing is left to decode, so nesting can't hide a parameter."""
    while (plain := unquote(text)) != text:
        text = plain
    return text


def _source_reference(source: dict, evidence: dict | None = None) -> dict:
    """A public source as a card shows it, or why it is withheld. The reason never repeats the address."""
    title = " ".join(str(source.get("title") or "").split()).translate(str.maketrans("[]<>`\\", "()()'/"))
    reason = None
    if not title or re.search(r"://|\bwww\.", title, re.I):
        reason = "it has no title of its own"
    else:
        try:
            address = urlsplit(_public_reference(source))
            if re.search(r"[?;=\\]", _unescaped(address.path)) or re.search(r"[?;=:&]", _unescaped(address.fragment)):
                reason = "its address carries parameters; use the page address without them"
            elif address.hostname.endswith((".home", ".home.arpa", ".intranet", ".intra", ".private", ".localdomain")):
                reason = "its address belongs to a private network"
        except WorkbenchError:
            reason = "it has no safe public address"
    if reason:
        return {"sourceId": source["id"], "reason": reason}
    research = (evidence or {}).get("research") or {}
    publisher = " ".join(str(research.get("publisher") or "").split()).translate(str.maketrans("[]<>`\\", "()()'/"))
    return {"sourceId": source["id"], "title": title, "url": source["location"],
            **({"publisher": publisher, "consulted": research.get("consulted")} if publisher else {})}


def card_sources(project: Project, question: dict) -> dict:
    """The public sources a card asks to include or relies on, and the same
    details as text the assistant can post before the card. Empty without one."""
    gate = question.get("variant") == "source-inclusion"
    if gate:
        proposed = [s for s in project.items("SRC") if s.get("status") == "proposed"]
        public = {s["id"]: _source_reference(s) for s in proposed if s.get("type") == "web-public"}
    else:
        public = {}
        conflict = project.item(question.get("ref") or "") if question.get("variant") == "conflict" else None
        for ref in [*question.get("currentEvidence", []), *(conflict or {}).get("evidence", [])]:
            evidence = project.item(ref) or {}
            source = project.item(evidence.get("sourceId") or "") or {}
            if source.get("type") == "web-public":
                shown = _source_reference(source, evidence)
                earlier = public.get(source["id"])
                if not earlier or (shown.get("consulted") or "") > (earlier.get("consulted") or ""):
                    public[source["id"]] = shown
    if not public:
        return {}
    sources = list(public.values())
    if gate and len(public) == len(proposed) and all("reason" in s for s in sources):
        raise WorkbenchError("no proposed source can be offered for approval; correct or exclude "
                             + "; ".join(f"{s['sourceId']}: {s['reason']}" for s in sources))
    lines = ["Public sources:"]
    for s in sources:
        if "reason" in s:
            lines.append(f"- {s['sourceId']}: withheld{' and not offered for approval' if gate else ''}; {s['reason']}")
        else:
            lines.append(f"- {s['sourceId']}: {s['title']} - {s['url']}" + (
                f" ({s['publisher']}, consulted {s['consulted']})" if s.get("publisher") else ""))
    return {"sources": sources, "sourceText": "\n".join(lines)}


def _source_names(sources: list[dict]) -> str:
    """The sources of a card by title and site. The message above the card has the full addresses."""
    names = [f"{s['title']} ({urlsplit(s['url']).hostname})" for s in sources if "reason" not in s]
    withheld = len(sources) - len(names)
    return "; ".join([*names, *([f"{withheld} withheld"] if withheld else [])])


def _labelled(*points: tuple[str, object]) -> str:
    lines = [(label, " ".join(str(value or "").split())) for label, value in points]
    return "\n\n".join(f"{label}: {value}" for label, value in lines if value)


def _dialog_text(title: str, *points: tuple[str, object]) -> str:
    """The question field, the only free text that Cowork's dialog shows: the title, then one line per point."""
    return "\n\n".join(filter(None, [title, _labelled(*points)]))


def render_card(project: Project, question: dict, fmt: str = "markdown") -> str | dict:
    """The question card (§13.3). Positions never vary, and an approval has no default; `text` is the
    numbered fallback when Cowork can't show a choice list (A5)."""
    _check_choices(project, question)
    topic = TOPIC_NAMES.get(question.get("topic", ""), question.get("topic", ""))
    role = (question.get("verifyWith") or {}).get("stakeholderRole") or "right stakeholder"
    options = question["options"]
    _check_presentable(options)
    known, sides = card_context(project, question)
    shown = card_sources(project, question)
    explanation, checkpoint = question.get("explanation"), checkpoint_card(question)
    default = "" if checkpoint else " (default)"
    if fmt == "json":
        return {"question": question["id"], "title": question["title"], "topic": question.get("topic"),
                "depthLevel": question.get("depthLevel"), "default": None if checkpoint else 1,
                "prompt": question["title"], "why": question.get("whyItMatters", ""),
                **({"explanation": explanation} if explanation else {}),
                "allowFreeText": True, "explainCount": int(question.get("explainCount", 0)),
                "choices": [{"pos": o["pos"], "kind": o["kind"], "label": o["label"],
                             "hint": (o.get("consequence") or sides.get(o.get("code", ""), "")) if o["kind"] == "option" else
                             (f"Nothing is assumed; it goes to the {role}." if o["kind"] == "unknown" else ""),
                             "suggested": bool(o.get("suggested")), "default": o["pos"] == 1 and not checkpoint} for o in options], **shown}
    if fmt == "native":
        named = []
        for option in options:
            if option["kind"] == "freetext":
                continue
            label = option["label"]
            if option["kind"] == "unknown":
                label += default
                description = ("Nothing changes until someone decides; this stays pending." if checkpoint else
                               "Keep this open in your technical backlog; nothing is assumed." if _lead_question(question) else
                               f"Nothing is assumed; it goes to the verification list for the {role}.")
            elif option["kind"] == "explain":
                description = "You get a plain-language explanation, then this same question again."
            else:
                if option.get("suggested"):
                    label += " (suggested)"
                description = sides.get(option.get("code", "")) or option.get("consequence") or " · ".join(
                    part for part in ("; ".join(option.get("pros", [])), "; ".join(option.get("cons", []))) if part) \
                    or CONSEQUENCES.get(
                        question.get("variant"), ("", "", ""))[option["pos"] - 2]
            named.append({"pos": option["pos"], "label": label, "description": description})
        instruction = ("Choose one option; nothing is approved until you do." if checkpoint else
                       "Choose the option that fits best, or describe another option in your own words.")
        text = _dialog_text(question["title"], ("Explanation", explanation),
                            ("Why it matters", question.get("whyItMatters")), ("What we know", known))
        native = {"tool": "ask_user", "questionId": question["id"],
                  "question": text + (f"\n\nPublic sources: {_source_names(shown['sources'])}" if shown else ""),
                  "header": question["title"],
                  "message": " ".join(p for p in (instruction, question.get("whyItMatters", ""),
                                                  f"What we know: {known}" if known else "") if p)
                             + (f"\n\n{shown['sourceText']}" if shown else ""),
                  "options": named, "allowFreeformInput": True,
                  "choiceMap": {**{str(i + 1): o["pos"] for i, o in enumerate(named)}, "freeform": 6},
                  "skip": ("no decision: the checkpoint stays pending" if checkpoint else
                           "no answer: choice 1, marked for verification"), **shown}
        # Earlier builds marked a default on approvals and put the addresses into the question.
        earlier = {**native, "question": text + (f"\n\n{shown['sourceText']}" if shown else ""),
                   "options": [{**o, "label": f"{o['label']} (default)"} if checkpoint and o["pos"] == 1 else o for o in named]}
        if (question.get("status") in ("asked", "explained") and question.get("presentationDigest")
                and question["presentationDigest"] not in (_fingerprint(native), _fingerprint(earlier))):
            raise WorkbenchError("pending presentation changed; restore the original evidence and choices")
        return native
    if fmt == "text":
        lines = [f"{question['title']} ({question['id']}, {topic})",
                 *([f"Explanation: {explanation}"] if explanation else []),
                 f"Why it matters: {question.get('whyItMatters', '')}", ""]
        if sides:
            lines.append(known)
        if shown:
            lines += [shown["sourceText"], ""]
        for option in options:
            label = option["label"] if option["kind"] != "freetext" else "Other – type your own answer"
            if option["kind"] == "option" and option.get("suggested"):
                label += " (suggested)"
            if option["pos"] == 1:
                label += default
            lines.append(f"{option['pos']}. {label}")
        lines += ["", f"Reply with a number from 1 to 6. Skip {'approves nothing' if checkpoint else 'means 1'}. "
                      "Without a reply this stays pending."]
        return "\n".join(lines)
    lines = [f"**{question['id']} · {topic} · Level {question.get('depthLevel')}**",
             f"### {question['title']}", "",
             *([f"**Explanation:** {explanation}"] if explanation else []),
             f"**Why this matters:** {question.get('whyItMatters', '')}"]
    lines.append(f"**What we know:** {known or 'Nothing recorded yet.'}")
    blocks = []
    for dp_id in question.get("blocks", []):
        dp = project.item(dp_id)
        blocks.append(f"{dp_id} {dp['title']}" if dp else dp_id)
    if blocks:
        lines.append(f"**Blocks:** {', '.join(blocks)}")
    if shown:
        lines += ["", shown["sourceText"]]
    lines.append("")
    for option in options:
        mark = "◉" if option["pos"] == 1 and default else "○"
        if option["kind"] == "unknown":
            lines.append(f"{option['pos']}. {mark} **{option['label']}**" + (" *(default)*" if default else ""))
            lines.append("   Nothing is approved; this stays pending." if checkpoint else
                         f"   No assumption will be made. Added to the list for the {role}.")
        elif option["kind"] == "option":
            label = option["label"] + (" (suggested)" if option.get("suggested") else "")
            detail = []
            if option.get("pros"):
                detail.append("➕ " + "; ".join(option["pros"]))
            if option.get("cons"):
                detail.append("➖ " + "; ".join(option["cons"]))
            if not detail and sides.get(option.get("code", "")):
                detail.append(sides[option["code"]])
            lines.append(f"{option['pos']}. {mark} **{label}**" + (" – " + " · ".join(detail) if detail else ""))
        elif option["kind"] == "explain":
            lines.append(f"{option['pos']}. {mark} **{option['label']}**")
        else:
            lines.append(f"{option['pos']}. {mark} **Other – type your own answer**")
    return "\n".join(lines)


def _depth_raise(project: Project, topic: str, level: str | None, basis: str, cycle: str) -> dict | None:
    if topic == PROCESS_TOPIC:
        return None
    rel = PREFIX_REGISTER["TOP"]
    register = project.register(rel)
    entry = next((i for i in register["items"] if i.get("id") == topic), None)
    if entry is None:
        entry = dict(project.depth_map().get(topic) or {"id": topic, "name": topic, "level": None,
                                                         "applies": None, "core": False, "basis": []})
        register["items"].append(entry)
    old = entry.get("level")
    if level_num(level) <= level_num(old):
        return None
    entry["level"] = level
    if entry.get("applies") is None:
        entry["applies"] = True
    entry["basis"] = sorted(set(entry.get("basis", [])) | {basis}, key=lambda x: (prefix_of(x), id_number(x)))
    entry["updatedCycle"] = cycle
    project.save_register(rel)
    return {"topic": topic, "from": old, "to": level}


def apply_answer(project: Project, question_id: str, choice: int | None, text: str | None, by: str,
                 classification: str | None = None, record_assumption: bool = False,
                 impact: str = "medium", role: str | None = None, meeting: str | None = None,
                 deferral: tuple[str, str] | None = None, from_request: bool = False,
                 response_source: str | None = None, transferred: dict | None = None,
                 evidence: str | None = None) -> dict:
    """Apply a person's answer (§13.1, §13.5). Submitting without a choice means
    position 1. Position 1 never creates an assumption. `from_request`: the
    person gave the answer in their own request, unprompted; it isn't counted
    as a question asked live. `transferred`: the original `respondedAt` time and
    the `transfer` ID of an answer given in another chat. `evidence`: a statement
    in a file answers it, so author and words come from there."""
    question = project.item(question_id)
    if question is None:
        raise WorkbenchError(f"unknown question {question_id}", EXIT_USAGE)
    _check_choices(project, question)
    if evidence:
        if checkpoint_card(question):
            raise WorkbenchError("a person answers approvals and decisions, never a file")
        if question.get("status") in ("asked", "explained"):
            raise WorkbenchError("the card is pending; wait for its answer or Skip")
        if choice not in CONTENT_CHOICES:
            raise WorkbenchError("choose what the statement says: 2, 3 or 4, or 6 for its own words", EXIT_USAGE)
        problem = _statement_problem(project, evidence, question)
        if problem:
            raise WorkbenchError(f"{evidence} can't answer {question_id}: {problem}")
        statement = project.item(evidence)
        by = statement.get("speakerOrAuthor") or statement.get("sourceTitle") or statement["sourceId"]
        text, classification = (statement["statement"], "direct") if choice == 6 else (None, None)
        response_source, from_request = "file", True
    if question.get("status") in ("asked", "explained"):
        render_card(project, question, "native")
    if response_source == "scripted":
        if not _is_test_project(project):
            raise WorkbenchError("scripted responses are only for test records")
        by = TEST_AGENT
    if question.get("status") == "unknown-verify" and _cp6_proposal(question):
        raise WorkbenchError("show the card again with `question ask` before a person answers it")
    if checkpoint_card(question) and question.get("status") in ("unknown-verify", "deferred"):
        raise WorkbenchError("reopen a skipped gate before answering; keep the original response")
    if question.get("supersededBy") or (question.get("status") in ("answered", "obsolete")
                                        and not _lapsed(project, question)):
        raise WorkbenchError(f"{question_id} is already {question['status']}; reopen it before answering again")
    if not evidence and not is_named_person(by) and choice not in (None, 1, 5):
        raise WorkbenchError("a named person answers the question")
    quote = None
    if (from_request and question.get("variant") in OPTIONAL_WORK and question.get("purpose") != "CP3"
            and choice in CONTENT_CHOICES and choice != 6 and not transferred
            and question.get("status") not in ("asked", "explained")):
        # Who clearly asks for an experiment or a demo has said whether there is one. Its plan or storyboard needs a card.
        quote, text = (text or "").strip(), None
        if not quote:
            raise WorkbenchError("a request needs the person's own words (--text)", EXIT_USAGE)
    if checkpoint_card(question) and from_request and not quote:
        raise WorkbenchError("gates need a prompted answer; use CP1 approval for explicit source authorization")
    if question.get("variant") == "finding-disposition":
        if response_source not in ("human", "scripted"):
            raise WorkbenchError("CP6 requires explicit --response-source human or scripted")
        if choice not in (None, 1, 5) and by.strip().casefold() == PROCESS_ROLE.casefold():
            raise WorkbenchError("CP6 requires the respondent's name, not a role")
        if (question["status"] != "asked" or not question.get("pendingCard")
                or any(question.get(k) != v for k, v in _cp6_context(project, question.get("ref")).items())):
            raise WorkbenchError("CP6 needs a current prompted card for this finding and review")
    else:
        if response_source is None and choice in CONTENT_CHOICES:
            response_source = "human"
        if not evidence and response_source not in (None, *RESPONSE_SOURCES):
            raise WorkbenchError(f"unknown response source: use one of {', '.join(RESPONSE_SOURCES)}", EXIT_USAGE)
        if checkpoint_card(question) and response_source == "delegated":
            raise WorkbenchError("approvals and decisions need a human response")
    if question.get("pendingCard") and question["pendingCard"] != _card_digest(question):
        raise WorkbenchError("the pending card changed before the answer")
    if not from_request and any(q["id"] != question_id and q.get("status") in ("asked", "explained")
                                for q in project.items("Q")):
        raise WorkbenchError("another card is pending")
    cycle = project.current_cycle()
    if not checkpoint_card(question) and (question.get("audience") or
                                          (project.cycle_record(cycle) or {}).get("technicalRounds")):
        pending = question.get("status") in ("asked", "explained")
        if (not from_request and not pending) or (from_request and (pending or choice in (None, 5))):
            raise WorkbenchError("answer the pending card or record only an unprompted fact with --from-request")
    pos = 1 if choice is None else choice
    if pos not in range(1, 7):
        raise WorkbenchError("choose a position from 1 to 6", EXIT_USAGE)
    if pos == 5 and not (text or "").strip():
        raise WorkbenchError(f"{question_id}: Explain needs the explanation. Repeat this command with --text "
                             "\"<what the question means, an example, what each option leads to>\". Nothing was "
                             "recorded and the card is still pending; don't ask the person again.", EXIT_USAGE)
    if pos != 6 and ((text is not None and pos != 5) or classification or record_assumption):
        raise WorkbenchError("use choice 6 for free text; Skip cannot carry an answer or create an assumption")
    stamp = iso(now_utc())
    event_id = uuid.uuid4().hex
    option = question["options"][pos - 1]
    verify = question.get("verifyWith") or {}
    if role and _lead_question(question) and role != "Technical lead":
        raise WorkbenchError("keep technical guidance with the current lead; create a separate customer requirement")
    if role:
        verify["stakeholderRole"] = role
    if meeting:
        verify["targetMeeting"] = meeting
    question["verifyWith"] = verify
    if from_request and question.get("askedInCycle") != cycle:
        question["askedBecause"] = FROM_REQUEST
    question["askedInCycle"] = cycle
    result: dict = {"question": question_id, "choice": pos, "kind": option["kind"], "created": [],
                    "depth": None, "unblocked": []}
    if deferral and pos != 1:
        raise WorkbenchError("only an unknown (choice 1) can be deferred with an owner and date", EXIT_USAGE)
    if option["kind"] == "freetext":
        if not text or not text.strip():
            raise WorkbenchError("choice 6 needs the person's own words (--text)", EXIT_USAGE)
        if classification not in FREE_TEXT_CLASSES:
            raise WorkbenchError(f"classify the free-text answer: one of {', '.join(FREE_TEXT_CLASSES)}",
                                 EXIT_USAGE)

    if option["kind"] == "unknown":
        if not checkpoint_card(question) and not verify.get("targetMeeting"):
            verify["targetMeeting"] = "TBD"
        question["status"] = "deferred" if deferral else "unknown-verify"
        question["answer"] = {"pos": 1, "text": None, "by": by if is_named_person(by) else None,
                              "at": stamp, "confidence": None,
                              "classification": None}
        if deferral:
            question["deferral"] = {"owner": deferral[0], "until": deferral[1]}
        role_name = verify.get("stakeholderRole") or "right stakeholder"
        if checkpoint_card(question):
            result["message"] = ("Nothing changes until you decide; this checkpoint stays pending in "
                                 "current-status.md.")
        else:
            result["message"] = ("Kept in your technical backlog for verification; nothing assumed."
                                 if _lead_question(question) else UNKNOWN_CONFIRMATION.format(role=role_name))
        change = "unknown-verify" if not deferral else f"deferred to {deferral[1]} ({deferral[0]})"
        if choice is None:
            change = f"Skip: {change}"
    elif pos in CONTENT_CHOICES and response_source == "delegated":
        question["status"] = "unknown-verify"
        question["answer"] = {"pos": pos, "text": text if pos == 6 else option["label"], "by": by, "at": stamp,
                              "confidence": None, "classification": classification}
        result["proposal"] = pos != 6
        result["message"] = (
            "Kept as a delegated proposal; the question stays open until a person confirms it." if pos != 6 else
            "Nobody answered yet. Look in the sources: if a statement answers it, also an old one, record it with `question answer --evidence`. "
            "If you can infer it, add an inferred statement with its sources and the reason, and answer with that. "
            "Otherwise pass it on to whoever can know: `question add` with the same title, `audience: customer` and their role. "
            "Until one of these, a decision waits for it.")
        change = f"delegated proposal with choice {pos}"
    elif option["kind"] == "option":
        question["status"] = "answered"
        question["answer"] = {"pos": pos, "text": option["label"], "by": by, "at": stamp,
                              "confidence": "user-stated", "classification": None}
        if question.get("purpose") == "CP3":
            question["answer"]["optionId"] = option["optionId"]
        if not checkpoint_card(question):
            result["depth"] = _depth_raise(project, question["topic"], question["depthLevel"], question_id, cycle)
        conflict = project.item(question.get("ref") or "") if question.get("variant") == "conflict" else None
        if conflict and conflict["status"] == "open" and option.get("code") in ("source-a", "source-b"):
            conflict.update(status="resolved", resolution={"by": by, "at": stamp, "outcome": option["code"],
                                                           **({"note": f"settled by {evidence}"} if evidence else {})})
            touch(conflict, cycle)
            project.save_register(PREFIX_REGISTER["CFL"])
        result["message"] = f"Recorded: {option['label']}."
        if option.get("consequence"):
            result["consequence"] = option["consequence"]
        change = f"answered with choice {pos}"
    elif option["kind"] == "explain":
        # §8.11: asked → explained → asked. The explanation is followed by the same
        # card, so the question is `asked` again; explainCount keeps the history.
        question["explainCount"] = int(question.get("explainCount", 0)) + 1
        question.setdefault("history", []).append(history_entry(cycle, f"explained ({question['explainCount']})",
                                                              by if is_named_person(by) else "workbench"))
        question["explanation"] = text.strip()
        question.pop("presentationDigest", None)
        result["card"] = render_card(project, question, "native")
        question.update(status="asked", presentationDigest=_fingerprint(result["card"]))
        result["message"] = "Show the returned card: it has the explanation and the same six choices."
        if question["explainCount"] >= SUGGEST_UNKNOWN_AFTER_EXPLAINS:
            result["suggestUnknown"] = True
            result["message"] += (" It has been explained twice: suggest choice 1, which marks it for "
                                  "verification without assuming anything.")
        change = "same card re-presented"
    else:
        answer = {"pos": 6, "text": text, "by": by, "at": stamp, "confidence": "user-stated",
                  "classification": classification}
        if classification in ("direct", "partial"):
            question["status"] = "answered"
            if not checkpoint_card(question):
                result["depth"] = _depth_raise(project, question["topic"], question["depthLevel"], question_id, cycle)
            if classification == "partial":
                result["followUpNeeded"] = (f"Add a follow-up question at {question['depthLevel']} for the part "
                                            "that's still open, and link it in answer.followUp.")
        elif classification == "new-information":
            question["status"] = "open"
            source = _user_source(project, by, cycle)
            created = _add_item(project, "EVD", {
                "answerEvent": event_id, "answerQuestion": question_id,
                "sourceId": source, "sourceType": "user", "sourceTitle": f"Statement by {by} in Cowork",
                "sourceDate": transferred["respondedAt"][:10] if transferred else today(), "speakerOrAuthor": by, "statement": text, "statementType": "fact",
                "topics": [question["topic"]], "confidence": "medium", "freshness": "current",
                "supersededBy": None, "conflictsWith": []}, cycle)
            question.setdefault("currentEvidence", []).append(created)
            result["created"].append(created)
            if (question.get("technicalRound") and not from_request
                    and (project.cycle_record(cycle) or {}).get("technicalRounds")):
                # The same lead card stays pending, now showing the new fact, so the
                # original question can still be answered without using another slot.
                question.pop("presentationDigest", None)
                result["card"] = render_card(project, question, "native")
                question.update(status="asked", presentationDigest=_fingerprint(result["card"]))
                result["message"] = ("Recorded the new information; the same card stays pending. "
                                     "Show it again for an answer, Skip or Explain.")
        elif classification == "assumption":
            question["status"] = "unknown-verify"
            if record_assumption:
                assumption = _add_item(project, "ASM", {
                    "statement": text, "origin": "user-free-text", "recordedBy": by,
                    "validationQuestion": question_id, "impactIfWrong": impact, "status": "unvalidated"}, cycle)
                result["created"].append(assumption)
                result["message"] = f"Recorded as assumption {assumption}; the question stays open for verification."
            else:
                result["message"] = "Kept as unknown; nothing assumed. Ask whether to record it as an assumption."
        else:
            question["status"] = "obsolete"
            question["rationale"] = f"Out of scope: {text}"
        question["answer"] = answer
        change = f"free-text answer ({classification})"
    if evidence:
        question["answer"]["evidence"] = evidence
        change, by = f"answered from {evidence}", "workbench"
    if pos != 5:
        event = {"id": event_id, "cycle": cycle, **question["answer"],
                 "action": "skip" if choice is None else "freeform" if pos == 6 else "choice"}
        if question.get("pendingCard") and not from_request:
            event["cardDigest"] = question["pendingCard"]
        if response_source:
            event["responseSource"] = response_source
        if quote:
            event["quote"] = quote
        event.update(transferred or {})
        if question.get("variant") == "finding-disposition":
            event.update(cardDigest=question["pendingCard"], reviewDigest=question["reviewDigest"],
                         findingDigest=question["findingDigest"])
        question.setdefault("answerEvents", []).append(event)
    question.setdefault("history", []).append(history_entry(cycle, change, by if is_named_person(by) else "workbench"))
    touch(question, cycle)
    _save_interaction(project, question)
    if question["status"] == "answered":
        if (source := question.get("ref") or "").startswith("SRC-") and answered(project, question_id):
            for item in project.items("EVD"):
                if item["sourceId"] == source and item["freshness"] == "possibly-stale":
                    item["freshness"] = "current" if pos == 2 else "superseded"
                    touch(item, cycle)
            project.save_register(PREFIX_REGISTER["EVD"])
            if pos != 2:
                result["message"] += (f" The old statements of {source} no longer count. Record what is right today as new "
                                      "statements with this answer as their source, and decide again.")
        for subject in project.items("DP") + project.items("ADR"):
            if question_id in prerequisites(project, subject) and not unresolved(project, subject):
                result["unblocked"].append(subject["id"])
        again = _decide_again(project)
        if again:
            result["decideAgain"] = again
    result["status"] = question["status"]
    result.setdefault("message", "")
    return result


def _hand_over(project: Project, question: dict, successor: dict) -> dict:
    """Replace an unanswered question. Its status, answers and round stay as they were."""
    question["supersededBy"] = successor["id"]
    try:
        _leaf(project, question["id"])
    except WorkbenchError:
        del question["supersededBy"]
        raise
    cycle = project.current_cycle()
    question.setdefault("history", []).append(history_entry(cycle, f"replaced by {successor['id']}"))
    touch(question, cycle)
    _save_interaction(project, question)
    return {"question": question["id"], "replacedBy": successor["id"]}


def link_follow_up(project: Project, parent: str, child: str) -> dict:
    question = project.item(parent) or {}
    answer = question.get("answer") or {}
    successor = project.item(child) or {}
    if successor and question.get("supersededBy") == child:
        return {"question": parent, "replacedBy": child}
    if (prefix_of(parent) == "Q" == prefix_of(child) and question and successor
            and answer.get("classification") != "partial" and question["status"] in ("open", "unknown-verify", "deferred")
            and not question.get("supersededBy") and not checkpoint_card(question) and not checkpoint_card(successor)):
        return _hand_over(project, question, successor)
    if (answer.get("classification") != "partial" or proposal(question) or answer.get("followUp")
            or not project.item(child)
            or prefix_of(child) != "Q"):
        raise WorkbenchError("link one outstanding partial answer, or one unanswered question, to an information "
                             "question")
    answer["followUp"] = child
    try:
        _leaf(project, parent)
    except WorkbenchError:
        del answer["followUp"]
        raise
    question.setdefault("history", []).append(history_entry(project.current_cycle(), f"follow-up {child}"))
    _save_interaction(project, question)
    return {"question": parent, "followUp": child}


def reopen_gate(project: Project, identifier: str) -> dict:
    q = project.item(identifier)
    if not q or q not in _pending_gates(project) or q["status"] not in ("unknown-verify", "deferred"):
        raise WorkbenchError("only a skipped or deferred active gate can be reopened")
    return add_item_with_rules(project, "Q", {k: q[k] for k in (
        "title", "topic", "variant", "purpose", "depthLevel", "whyItMatters", "ref", "options", "blocks",
        "verifyWith", "whatWeKnow") if k in q and (k != "options" or q.get("variant") != "finding-disposition")}
        | {"supersedes": identifier})


def defer_question(project: Project, question_id: str, owner: str, until: str, by: str) -> dict:
    """§8.11: unknown-verify → deferred once an owner and a date are set. Deferral
    is a follow-up to "I don't know yet", never a seventh choice (design v3, gap 22)."""
    question = project.item(question_id)
    if question is None or prefix_of(question_id) != "Q":
        raise WorkbenchError(f"unknown question {question_id}", EXIT_USAGE)
    if question.get("status") != "unknown-verify":
        raise WorkbenchError(f"{question_id} is {question.get('status')}: only an unknown-verify question can be "
                             "deferred (answer it with choice 1 first)")
    if not (is_named_person(owner) and until.strip()):
        raise WorkbenchError("deferring needs a named owner and a date or target cycle", EXIT_USAGE)
    cycle = project.current_cycle()
    question["status"] = "deferred"
    question["deferral"] = {"owner": owner, "until": until}
    question.setdefault("history", []).append(history_entry(cycle, f"deferred to {until} ({owner})", by))
    touch(question, cycle)
    _save_interaction(project, question)
    return {"question": question_id, "status": "deferred", "owner": owner, "until": until}


def _user_source(project: Project, by: str, cycle: str) -> str:
    title = f"Cowork session statements by {by}"
    for source in project.items("SRC"):
        if source.get("type") == "user" and source.get("title") == title:
            return source["id"]
    return _add_item(project, "SRC", {"type": "user", "title": title, "status": "included",
                                      "addedCycle": cycle, "date": today()}, cycle)


# ---------------------------------------------------------------------------
# IDs and register items
# ---------------------------------------------------------------------------

def _reserved_ids(project: Project) -> set[str]:
    reserved = set()
    for cycle in project.cycle_dirs():
        entry = project.cycle_record(cycle) or {}
        if entry.get("commit", {}).get("status") != "committed":
            continue
        reserved.update(entry.get("reservedIds", []))
        reserved.update(i for i in entry.get("artifactsChanged", []) if FULL_ID_RE.fullmatch(i))
        delta = project.path(f"11-Cycle-History/{cycle}/delta.md")
        if delta.is_file():
            reserved.update(re.findall(r"^- (?:Added|Updated|Removed) ([A-Z]+-\d{3,})\b",
                                       delta.read_text(encoding="utf-8"), re.M))
    return reserved


def next_id(project: Project, prefix: str) -> str:
    """The next free ID. IDs are never reused: registers never delete items, and
    file and folder names (ADR-005-x.md, SPK-002-x/) count too. IDs merely
    mentioned in text don't reserve anything, so a skill can write a file that
    names its new ID before it registers the item."""
    if prefix == "C":
        numbers = [cycle_number(c) for c in project.cycle_dirs()]
        numbers += [cycle_number(i.get("id")) for i in project.items("C")]
        return cycle_id(max(numbers, default=-1) + 1)
    if prefix not in NUMBERED_PREFIXES:
        raise WorkbenchError(f"{prefix} has no numbered IDs (topics use TOP-<slug>)", EXIT_USAGE)
    highest = max((id_number(i) for i in _reserved_ids(project) if prefix_of(i) == prefix), default=0)
    for rel in REGISTERS:
        for item in project.register(rel)["items"]:
            if isinstance(item, dict) and prefix_of(str(item.get("id", ""))) == prefix:
                highest = max(highest, id_number(item["id"]))
    if project.root.is_dir():
        for path in project.root.rglob("*"):
            match = re.match(rf"^{prefix}-(\d{{3,}})(?![0-9])", path.name)
            if match:
                highest = max(highest, int(match.group(1)))
    return f"{prefix}-{highest + 1:03d}"


def _add_item(project: Project, prefix: str, item: dict, cycle: str | None = None) -> str:
    """Append a validated item to its register and return its ID."""
    cycle = cycle or project.current_cycle()
    item = dict(item)
    if not item.get("id"):
        item["id"] = next_id(project, prefix)
    elif prefix_of(item["id"]) != prefix:
        raise WorkbenchError(f"{item['id']} isn't a {prefix}-### ID", EXIT_USAGE)
    elif project.item(item["id"]) is not None or item["id"] in _reserved_ids(project):
        raise WorkbenchError(f"{item['id']} already exists; IDs are never reused", EXIT_USAGE)
    if prefix not in ("TOP", "C"):
        item.update(createdCycle=cycle, createdAt=iso(now_utc()))
        touch(item, cycle)
    rel = PREFIX_REGISTER[prefix]
    errors = validate_item(item, rel)
    if errors:
        raise WorkbenchError(f"{item['id']} doesn't match its schema", EXIT_USAGE, errors)
    project.register(rel)["items"].append(item)
    project.save_register(rel)
    return item["id"]


def _public_reference(source: dict) -> str:
    location = source.get("location")
    if (not isinstance(location, str) or not re.fullmatch(
            r"https://(?:[a-z0-9-]+\.)+[a-z]{2,}/[^\s\\?<>()[\]]*", location, re.I)):
        raise WorkbenchError("research needs a canonical public HTTPS page without credentials or query parameters")
    host = urlsplit(location).hostname
    if (host.endswith((".local", ".internal", ".localhost", ".corp", ".lan"))
            or "sharepoint" in host.split(".") or host in ("1drv.ms", "onedrive.live.com")):
        raise WorkbenchError("research cannot cite private or shared project locations")
    return location


def _check_research(item: dict, source: dict) -> None:
    if source["type"] != "web-public":
        if "research" in item or item.get("sourceType") == "web-public":
            raise WorkbenchError("research must reference a public source")
        return
    _public_reference(source)
    details = item.get("research")
    if (item.get("sourceType") != "web-public" or not isinstance(details, dict)
            or any(not isinstance(details.get(k), str) or not details[k].strip()
                   for k in ("publisher", "consulted", "scope", "conclusion", "limitations"))
            or details["consulted"] > today() or item.get("sourceDate", "") > details["consulted"]
            or item.get("confidence") == "confirmed"
            or item.get("statementType") not in ("fact", "opinion")):
        raise WorkbenchError("public research needs publisher, consultation date, scope, conclusion and limitations; "
                             "it cannot confirm customer requirements or deployment")
    if item.get("conflictsWith") and details["conclusion"] != "unresolved":
        raise WorkbenchError("conflicting public references keep the claim unresolved until a person decides")


def _decides_early(project: Project, item: dict) -> bool:
    """Check a new decision point. A technology needs only its own facts, so it may come before the full design."""
    if "early" in item:
        raise WorkbenchError("only the helper marks a decision as early")
    if item.get("kind") == "technology":
        problems = [f"{ref} {problem}" for ref in item.get("facts") or [] if (problem := _fact_problem(project, ref))]
        if problems or not item.get("facts"):
            raise WorkbenchError("name the facts that decide this technology in `facts`"
                                 + (f": {'; '.join(problems)}. Link an open question in `blockedBy`" if problems else ""))
    try:
        _require_decision_handoff(project)
    except WorkbenchError as refused:
        if item.get("kind") != "technology":
            raise
        if select_mode(project)["sparse"]:
            missing = unresolved(project, item)
            if missing or (item.get("recommendation") or {}).get("conditional"):
                raise WorkbenchError("so early only a final decision can be recorded: first settle "
                                     + (", ".join(missing) or "its conditions")) from refused
        return True
    return False


@contextmanager
def _saved_together(project: Project, rel: str):
    """Write a register once, after every item was added. A wrong one leaves nothing behind."""
    register = project.register(rel)
    before = list(register["items"])
    project.save_register = lambda other: None if other == rel else Project.save_register(project, other)
    try:
        yield
    except Exception:
        register["items"][:] = before
        raise
    finally:
        del project.save_register
    project.save_register(rel)


def _add_with_options(project: Project, item: dict) -> dict:
    """Record a decision point together with its three options, or nothing. Its recommendation may name them."""
    item = {**item, "id": item.get("id") or next_id(project, "DP")}
    ids: dict[str, str] = {}

    def known(option: str | None) -> str | None:
        if option is not None and option not in ids:
            raise WorkbenchError(f"{option} isn't one of the three options")
        return ids.get(option)

    with _saved_together(project, PREFIX_REGISTER["DP"]):
        for option in item["options"]:
            if not isinstance(option, dict) or option.get("decisionPoint", item["id"]) != item["id"]:
                raise WorkbenchError("give all three options as objects, or add them first and give their IDs")
            unknown = [ref for ref in option.get("ruledOutBy") or [] if not project.item(ref)]
            if unknown:
                raise WorkbenchError(f"ruledOutBy names unknown {', '.join(unknown)}; record the fact first")
            ids[option.get("name", "")] = _add_item(project, "OPT", {
                "status": "candidate", **option, "decisionPoint": item["id"]})
        if len(ids) != 3 or len(item["options"]) != 3:
            raise WorkbenchError("a decision needs three different options")
        advice = item.get("recommendation")
        if advice:
            advice = {**advice, **{key: known(advice[key]) for key in ("option", "otherwise") if key in advice}}
            if "routes" in advice:
                advice["routes"] = [{**route, "option": known(route.get("option"))} for route in advice["routes"]]
        result = add_item_with_rules(project, "DP", {**item, "options": list(ids.values()), "recommendation": advice})
    return {**result, "options": list(ids.values())}


def _same_statement(old: dict, new: dict) -> bool:
    """An outdated statement isn't the same one: somebody confirmed it again."""
    return (not old.get("supersededBy") and old.get("freshness") in ("current", new.get("freshness"))
            and str(old["statement"]).split() == str(new.get("statement")).split()
            and bool(old.get("inferred")) == bool(new.get("inferred"))
            and all(old.get(key) == new.get(key) for key in ("sourceId", "speakerOrAuthor", "research")))


def _related_statements(project: Project, question: dict) -> list[dict]:
    """The statements of the same topic that share the most words with a question. Only a hint: somebody has to read them."""
    def words(text: str) -> set[str]:
        return {word[:5] for word in re.findall(r"\w{4,}", text.casefold())}

    asked = words(question["title"])
    shared = [(len(asked & words(item["statement"])), item) for item in project.items("EVD")
              if question["topic"] in item["topics"] and not _replaced(item) and not item.get("research")]
    return [{"id": item["id"], "statement": item["statement"]}
            for count, item in sorted(shared, key=lambda pair: -pair[0])[:3] if count > 1]


def add_item_with_rules(project: Project, prefix: str, item: dict) -> dict:
    """`add`: the rules that apply when a skill creates an entity."""
    cycle = project.current_cycle()
    warnings: list[str] = []
    handed = None
    if _is_test_project(project):
        item = {**item, **{key: {**item[key], "by": TEST_AGENT} for key in ("includedBy", "approval")
                           if isinstance(item.get(key), dict)}}
        if prefix == "DEM" and isinstance(request := item.get("requestedBy"), dict):
            question = project.item(request.get("question") or "") or {}
            if (question.get("answer") or {}).get("by") == TEST_AGENT:
                item["requestedBy"] = {**request, "by": TEST_AGENT}
        # What somebody types in the chat comes from the test agent. People in stored notes keep their names.
        source = project.item(item.get("sourceId") or "") or {}
        if (prefix == "EVD" and item.get("speakerOrAuthor") and "user" in (item.get("sourceType"), source.get("type"))
                and not is_project_path(source.get("location"))):
            item["speakerOrAuthor"] = TEST_AGENT
    if prefix == "SRC" and item.get("type") == "web-public":
        _public_reference(item)
        item = dict(item)
        _include_official(project, item)
    if prefix == "Q":
        if "technicalRound" in item or (checkpoint_card(item) and item.get("audience")):
            raise WorkbenchError("only the helper assigns round membership; gates have no information audience")
        if item.get("purpose") == "CP3":
            dp = project.item(item.get("ref") or "")
            if not dp or prefix_of(dp["id"]) != "DP":
                raise WorkbenchError("CP3 needs the referenced decision point")
            _refuse_technology_card(project, dp)
            item = {**item, "forward": [_choice(project, i) for i in dp["options"]],
                    "decisionDigest": _decision_digest(project, dp)}
        proposed = [s for s in project.items("SRC") if s.get("status") == "proposed"]
        if (item.get("variant") == "source-inclusion" and "forward" not in item and not item.get("options") and proposed
                and all(map(_official_page, proposed)) and not _documentation_approval(project)):
            item = {**item, "forward": [{"label": label, "consequence": effect} for label, effect in OFFICIAL_CHOICES]}
        item = normalize_question(item)
        if (code := item.get("decides")) and not any(code in facts for facts in DECIDING_FACTS.values()):
            raise WorkbenchError(f"decides: {code} is no deciding fact of technology-decisions.md", EXIT_USAGE)
        if item.get("decides") and checkpoint_card(item):
            raise WorkbenchError("a checkpoint card asks for a permission: put `decides` on a question about the fact",
                                 EXIT_USAGE)
        if item.get("audience") and isinstance(item.get("title"), str):
            title = " ".join(item["title"].casefold().split())
            for old in project.items("Q"):
                if (not checkpoint_card(old) and old["status"] != "obsolete" and not old.get("supersededBy")
                        and old["topic"] == item.get("topic")
                        and " ".join(old["title"].casefold().split()) == title):
                    if (old.get("audience") != "customer" and old["status"] in ("unknown-verify", "deferred")
                            and item["audience"] == "customer"):
                        handed = old
                        continue
                    raise WorkbenchError(f"use the existing question {old['id']} and its recorded context" + (
                        "; to say what it decides, add it in other words with `decides` and link both with "
                        "`question follow-up`" if item.get("decides") and not old.get("decides") else ""))
        if not checkpoint_card(item) and names_technology(
                item.get("title"), *(option.get("label") for option in item["options"][1:4])):
            warnings.append("this question names a technology: ask for the fact that decides it "
                            "(technology-decisions.md). Keep the name only to ask what people already have or what "
                            "is prescribed")
        if _lead_question(item):
            item["customerAnswerable"] = False
            item["verifyWith"] = {"stakeholderRole": "Technical lead", "targetMeeting": "TBD"}
        if item.get("supersedes"):
            prior = project.item(item["supersedes"])
            if (not prior or prior not in _pending_gates(project) or prior["status"] not in ("unknown-verify", "deferred")
                    or any(prior.get(k) != item.get(k) for k in ("purpose", "variant", "ref"))):
                raise WorkbenchError("reopen only the same skipped gate and subject")
        elif checkpoint_card(item) and item.get("ref"):
            for prior in _pending_gates(project):
                if all(prior.get(k) == item.get(k) for k in ("purpose", "variant", "ref")):
                    if prior["status"] not in ("unknown-verify", "deferred"):
                        raise WorkbenchError("reuse the existing gate for this subject")
                    item["supersedes"] = prior["id"]
        mode = select_mode(project)
        allowed = allowed_level(project, item.get("topic", ""), bool(mode.get("sparse")))
        # A fact that decides is asked although its topic is closed or not deep enough yet.
        entry = project.cycle_record(project.open_cycle() or "") or {}
        needed = any(item.get("decides") in facts for facts in _fact_states(project, entry, unaccepted=True).values())
        if allowed is None and not needed:
            raise WorkbenchError(f"{item.get('topic')} is closed as not applicable; don't ask about it")
        if item.get("topic") == PROCESS_TOPIC and item.get("depthLevel") != "L0":
            raise WorkbenchError(f"{PROCESS_TOPIC} questions are checkpoints and always L0", EXIT_USAGE)
        reason = depth_check(project, item, bool(mode.get("sparse")))
        if reason and not needed:
            warnings.append(f"{reason}: stored, but it won't be asked until that changes")
    if prefix == "CFL" and isinstance(item.get("evidence"), list) and (len(item["evidence"]) > 2 or item.get("sides")):
        if problem := _conflict_problem(project, {**item, "id": "contradiction"}):
            raise WorkbenchError(problem)
    if prefix == "ASM":
        question = project.item(item.get("validationQuestion") or "")
        if question and (question.get("answer") or {}).get("pos") == 1:
            raise WorkbenchError(f"{question['id']} was answered 'I don't know yet'; that never creates an "
                                 "assumption (contract rule, CT-06)")
        if question and proposal(question):
            raise WorkbenchError(f"{question['id']} has only a {proposal(question)['responseSource']} response; "
                                 "a person must confirm it first")
        if item.get("origin") not in ("user-free-text", "user-option", "reviewer-accepted"):
            raise WorkbenchError("an assumption needs an origin a person chose: user-free-text, user-option, "
                                 "or reviewer-accepted")
    if prefix == "ADR":
        if item.get("status", "proposed") != "proposed":
            raise WorkbenchError("a new ADR is always `proposed`; a named decider accepts it with "
                                 "`adr accept` (CP5)")
        item["status"] = "proposed"
        item.setdefault("aiGenerated", True)
        item.setdefault("deciders", [])
        item.setdefault("acceptedBy", None)
        item.setdefault("cycle", cycle)
        replaced = _replaced_proposals(project, item)
    if prefix == "OPT":
        unknown = [ref for ref in item.get("ruledOutBy") or [] if not project.item(ref)]
        if unknown:
            raise WorkbenchError(f"ruledOutBy names unknown {', '.join(unknown)}; record the fact first")
        if not project.item(item.get("decisionPoint") or ""):
            _require_decision_handoff(project)
    if prefix == "DP":
        if any(isinstance(option, dict) for option in item.get("options") or []):
            return _add_with_options(project, item)
        if is_technology_decision(project, item):
            item = {**item, "kind": "technology", "id": item.get("id") or next_id(project, "DP"),
                    "blockedBy": _linked_conditions(project, item)}
        if item.get("kind") == "technology" and _deciding_round(project) and not item.get("technology"):
            raise WorkbenchError(f"say in `technology` which one this decides: {', '.join(DECIDING_FACTS)} or other")
        if _decides_early(project, item):
            item["early"] = True
        for option_id in item.get("options") or []:
            option = project.item(option_id)
            if option is None:
                raise WorkbenchError(f"{option_id} doesn't exist; add the three options first")
            if option.get("decisionPoint") != item.get("id") and item.get("id"):
                raise WorkbenchError(f"{option_id} belongs to {option.get('decisionPoint')}, not {item.get('id')}")
        if not item.get("criteria"):
            raise WorkbenchError("state the evaluation criteria before evaluating options (§14.1)")
        if "earliest" not in item and not is_technology_decision(project, item):
            raise WorkbenchError("say in `earliest` from when the options can start: {\"date\", \"why\"} if a notice period "
                                 "or a check must come first, calculated from today, otherwise null")
    if prefix == "SPK":
        manifest = project.require_manifest()
        if item.get("dataPolicy") == "customer-data-approved" and not manifest["governance"]["customerDataInSpikes"]:
            raise WorkbenchError("the manifest doesn't allow customer data in spikes")
        item.setdefault("status", "proposed")
        if item["status"] != "proposed":
            raise WorkbenchError("a new spike starts as `proposed`; CP4 approval comes later")
    if prefix == "DEM":
        gate = demo_gate(project, item, "request")
        if not gate["allowed"]:
            raise WorkbenchError("demo not allowed", EXIT_FAIL, gate["reasons"])
    if prefix == "F":
        item["origin"] = "judgement"
        item.setdefault("disposition", "open")
        if item["disposition"] != "open":
            raise WorkbenchError("the reviewer never sets a disposition; a person decides it (CP6)")
        item.setdefault("firstSeen", cycle)
        item.setdefault("lastSeen", cycle)
        item.setdefault("cycle", cycle)
        allowed_routes = ROUTES.get(item.get("type", ""), ())
        if item.get("suggestedRoute") and item["suggestedRoute"] not in allowed_routes:
            raise WorkbenchError(f"{item.get('type')} routes to {' or '.join(allowed_routes)}, not "
                                 f"{item['suggestedRoute']} (§18.4)")
        if allowed_routes:
            item.setdefault("suggestedRoute", allowed_routes[0])
    if prefix == "EVD":
        manifest = project.manifest() or {}
        excluded = set(manifest.get("governance", {}).get("excludedSources", []))
        source = project.item(item.get("sourceId", ""))
        if item.get("sourceId") in excluded or (source and source.get("status") == "excluded"):
            raise WorkbenchError(f"{item.get('sourceId')} is excluded; skip it and log the skip (§11.4)")
        if not source or source.get("status") != "included":
            raise WorkbenchError("evidence needs an included source (CP1)")
        _check_research(item, source)
        if source["type"] == "web-public" and not project.exists(WORK_MARKER):
            raise WorkbenchError("record public research in a working copy with verifiable CP1")
        if project.exists(WORK_MARKER):
            base = Project(read_json(project.root / WORK_MARKER)["record"])
            _source_permission(base, project, source, cycle)
        if same := next((old for old in project.items("EVD") if _same_statement(old, item)), None):
            return {"id": same["id"], "register": PREFIX_REGISTER[prefix],
                    "warnings": [f"{same['id']} already has this statement from this source; nothing was added"]}
        if not _quote_matches(project, item):
            raise WorkbenchError("the quote isn't in the stored original; transcribe it verbatim")
        if item.get("inferred") and item.get("confidence") != "confirmed":
            item["statementType"] = "opinion"
            item["confidence"] = "low"
        elif not item.get("inferred"):
            added = _unsupported_terms(item.get("statement", ""), _evidence_source_text(project, item))
            if added and _evidence_source_text(project, item):
                warnings.append(f"the statement says {', '.join(added)}, which the source doesn't: keep the source's "
                                "own words and attribution, or record it as an inferred item (low confidence)")
    if prefix == "RSK" and "now" not in item:
        raise WorkbenchError("say in `now` if this danger grows already, before the meeting: {\"action\", \"owner\", \"due\"} "
                             "with what stops it, the person who can stop it and a date before the meeting, otherwise null")
    if prefix in ("RSK", "DP") and (problem := _date_problem(project, item, today())):
        raise WorkbenchError(problem)
    identifier = _add_item(project, prefix, item, cycle)
    if prefix == "ADR":
        for old, document in replaced:
            _close_proposal(project, old, document, identifier, cycle)
            warnings.append(f"{old['id']} was only proposed, so {identifier} replaces it now. Carry over its open checks")
        project.save_register(PREFIX_REGISTER["ADR"])
    if prefix == "DP" and (project.cycle_record(cycle) or {}).get("provisionalEvidence") and project.open_cycle():
        entry = project.cycle_record(cycle)
        del entry["provisionalEvidence"]
        project.save_cycle_record(entry)
    if prefix == "Q":
        if handed:
            _hand_over(project, handed, project.item(identifier))
            warnings.append(f"{identifier} replaces {handed['id']}, which the lead couldn't answer")
            if _passed_on(project, identifier) and (again := _decide_again(project)):
                warnings.append(f"no decision waits for it any more: decide {', '.join(again)} again. It stays an open check")
        if item.get("supersedes"):
            prior = project.item(item["supersedes"])
            prior["supersededBy"] = identifier
            prior.setdefault("history", []).append(history_entry(cycle, f"superseded by {identifier}"))
            project.save_register(PREFIX_REGISTER["Q"])
        if project.open_cycle():
            entry = project.cycle_record(cycle)
            entry["questions"] = _question_counts(project, cycle, entry=entry)
            project.save_cycle_record(entry)
    related = _related_statements(project, item) if prefix == "Q" and not checkpoint_card(item) else []
    return {"id": identifier, "register": PREFIX_REGISTER[prefix], "warnings": warnings,
            **({"related": related} if related else {})}


def _check_depth_basis(project: Project, basis: list[str]) -> None:
    for ref in basis:
        item = project.item(ref) or {}
        if "web-public" in (item.get("sourceType"), item.get("type")):
            raise WorkbenchError("product documentation cannot establish customer topic depth")


def set_depth(project: Project, topic: str, level: str | None, applies: bool | None, basis: list[str],
              note: str | None) -> dict:
    if not re.fullmatch(r"TOP-[a-z][a-z0-9-]*", topic):
        raise WorkbenchError(f"{topic} isn't a topic ID", EXIT_USAGE)
    if topic == PROCESS_TOPIC:
        raise WorkbenchError(f"{PROCESS_TOPIC} is reserved for checkpoint questions and has no depth level",
                             EXIT_USAGE)
    if topic == "TOP-ai" and applies is False and not ((note or "").strip() and basis):
        raise WorkbenchError("say with --note why the solution uses no AI, and with --basis who or what says so: the brief "
                             "and the cards show it", EXIT_USAGE)
    _check_depth_basis(project, basis)
    cycle = project.current_cycle()
    rel = PREFIX_REGISTER["TOP"]
    register = project.register(rel)
    entry = next((i for i in register["items"] if i.get("id") == topic), None)
    if entry is None:
        entry = dict(project.depth_map().get(topic) or {"id": topic, "name": topic, "level": None,
                                                         "applies": None, "core": False, "basis": []})
        register["items"].append(entry)
    before = {"level": entry.get("level"), "applies": entry.get("applies")}
    if applies is not None:
        entry["applies"] = applies
        if applies is False:
            entry["level"] = "L0"
    if level is not None:
        if level_num(level) < 0:
            raise WorkbenchError("level must be L0 to L4", EXIT_USAGE)
        entry["level"] = level
        if entry.get("applies") is None:
            entry["applies"] = True
    # That a topic doesn't apply has its own basis; what supported its depth before says nothing about that.
    earlier = [] if applies is False and basis else entry.get("basis", [])
    entry["basis"] = sorted({*earlier, *basis}, key=lambda x: (prefix_of(x), id_number(x)))
    if note:
        entry["note"] = note
    entry["updatedCycle"] = cycle
    errors = validate_item(entry, rel)
    if errors:
        raise WorkbenchError(f"{topic} doesn't match its schema", EXIT_USAGE, errors)
    project.save_register(rel)
    return {"topic": topic, "before": before, "after": {"level": entry["level"], "applies": entry["applies"]}}


APPROVAL_BASES = ("asked", "explicit-request", "prior-decision")
REUSABLE_CHECKPOINTS = ("CP1",)


def _includes(decision: str) -> bool:
    return bool(re.fullmatch(r"include(?:d(?: as requested)?| all| all proposed| selected(?: only)?)?",
                             decision.strip(), re.I))


def _official_page(source: dict) -> bool:
    """A page of the maker's documentation, by exact host. Its forum and unsafe addresses aren't."""
    if source.get("type") != "web-public" or "reason" in _source_reference({"id": "", **source}):
        return False
    address = urlsplit(source["location"])
    folders = [part.casefold() for part in posixpath.normpath(_unescaped(address.path)).split("/") if part]
    return address.hostname in OFFICIAL_HOSTS and "answers" not in folders[:2]


def _documentation_approval(project: Project, at: str | None = None) -> dict | None:
    """The approval of the official documentation that applies now, or applied `at` a time."""
    entries = [a for cycle in project.cycle_dirs() for a in (project.cycle_record(cycle) or {}).get("approvals", [])
               if a.get("scope") == OFFICIAL_DOCS and (at is None or parse_ts(a["at"]) <= parse_ts(at))]
    return entries[-1] if entries and _includes(entries[-1]["decision"]) else None


def _include_official(project: Project, source: dict) -> None:
    approval, cycle = _documentation_approval(project), project.open_cycle()
    governance = project.require_manifest()["governance"]
    excluded = {_address(s) for s in project.items("SRC")
                if s.get("status") == "excluded" or s["id"] in governance["excludedSources"]}
    if (approval and cycle and source.get("status") == "proposed" and _official_page(source)
            and "web-public" in governance["allowedSourceTypes"] and _address(source) not in excluded):
        source.update(status="included", includedBy={"by": approval["by"], "at": iso(now_utc()), "cycle": cycle})


def _validate_approval(project: Project, base: Project, entry: dict) -> None:
    checkpoint, by = entry["checkpoint"], entry["by"]
    basis, quote, refs = entry.get("basis", "asked"), entry.get("quote"), entry.get("refs", [])
    if checkpoint not in CHECKPOINTS:
        raise WorkbenchError(f"unknown checkpoint {checkpoint} (one of {', '.join(CHECKPOINTS)})", EXIT_USAGE)
    if not is_named_person(by):
        raise WorkbenchError("a checkpoint needs a named person, not an agent or a placeholder")
    if basis not in APPROVAL_BASES:
        raise WorkbenchError(f"basis must be one of {', '.join(APPROVAL_BASES)}", EXIT_USAGE)
    if basis != "asked" and checkpoint not in REUSABLE_CHECKPOINTS:
        raise WorkbenchError(f"{checkpoint} is a commitment the person makes when asked; it can't be taken from "
                             "a request or an earlier decision (relaxing this is the owner's decision)")
    if basis == "explicit-request" and not (quote and quote.strip()):
        raise WorkbenchError("explicit-request needs the person's own words (--quote)", EXIT_USAGE)
    if checkpoint == "CP8":
        raise WorkbenchError("CP8 is recorded only by cycle commit, after the person sees the summary")
    if entry.get("scope") == OFFICIAL_DOCS:
        if checkpoint != "CP1" or refs or basis == "prior-decision":
            raise WorkbenchError("--official-docs is an approval at CP1 without --ref, asked or in the person's own words")
        if not _includes(entry["decision"]) and not re.fullmatch(r"excluded?", entry["decision"].strip(), re.I):
            raise WorkbenchError("the decision about the official documentation is include or exclude", EXIT_USAGE)
        if "web-public" not in base.require_manifest()["governance"]["allowedSourceTypes"]:
            raise WorkbenchError("public research is disabled for this project")
        return
    if not entry["decision"].strip() or not refs or any(not project.item(r) for r in refs):
        raise WorkbenchError(f"{checkpoint} needs a decision and valid register references")
    required = {"CP1": "SRC", "CP2": "Q", "CP3": "DP", "CP4": "SPK", "CP5": "ADR",
                "CP6": "F", "CP7a": "DEM", "CP7b": "DEM"}
    if not any(prefix_of(r) == required[checkpoint] for r in refs):
        raise WorkbenchError(f"{checkpoint} requires a {required[checkpoint]} reference")
    if checkpoint in OPTIONAL_DECISIONS and len(refs) != 1:
        raise WorkbenchError(f"{checkpoint} applies to exactly one item")
    if checkpoint == "CP3":
        for dp in (project.item(r) for r in refs if prefix_of(r) == "DP"):
            made = [s for s in (dp.get("selection"), dp.get("pendingSelection"), *dp.get("selectionHistory", [])) if s]
            if any(s["by"] == WORKBENCH for s in made) and not any(s["by"] == entry["by"] for s in made):
                raise WorkbenchError(f"{dp['id']}: the Workbench decided this; don't record it as a person's CP3 choice")
    if checkpoint == "CP1" and any(prefix_of(r) != "SRC" for r in refs):
        raise WorkbenchError("CP1 references only sources")
    if checkpoint == "CP1" and _includes(entry["decision"]):
        for source in map(project.item, refs):
            withheld = source.get("type") == "web-public" and _source_reference(source).get("reason")
            if withheld:
                raise WorkbenchError(f"{source['id']} can't be included: {withheld}; correct it or exclude it")
    if basis == "prior-decision":
        for ref in refs:
            source = project.item(ref)
            if not _previously_included(base, project, source):
                raise WorkbenchError(f"prior-decision covers only earlier included sources; ask CP1 for {ref}")


def _previously_included(base: Project, project: Project, source: dict) -> bool:
    previous = base.item(source["id"]) or {}
    if (previous.get("status") != "included" or source.get("status") != "included"
            or not is_named_person((previous.get("includedBy") or {}).get("by"))
            or any(previous.get(k) != source.get(k) for k in ("location", "type", "title", "includedBy"))):
        return False
    path = previous.get("location")
    return not is_project_path(path) or (base.exists(path) and project.exists(path)
                                        and _shared_digest(base.path(path)) == _shared_digest(project.path(path)))


def _source_permission(base: Project, project: Project, source: dict, cycle: str) -> None:
    governance = base.require_manifest()["governance"]
    identifier = source["id"]
    if (source["status"] != "included" or identifier in governance["excludedSources"]
            or source["type"] not in governance["allowedSourceTypes"]):
        raise WorkbenchError(f"{identifier} is not permitted for evidence")
    entries = [a for a in approvals_for(project, "CP1", identifier) if a["cycle"] == cycle]
    if _previously_included(base, project, source) and (not entries or entries[-1].get("basis") == "prior-decision"):
        return
    if source["type"] == "user" and not source.get("location"):
        statements = [e for e in project.items("EVD") if e["sourceId"] == identifier]
        if statements and all(_attributed_statement(project, e) for e in statements):
            return
    by = (source.get("includedBy") or {}).get("by")
    if entries:
        last = entries[-1]
        _validate_approval(project, base, last)
        if last["by"] == by and last.get("basis") != "prior-decision" and _includes(last["decision"]):
            included = source["includedBy"]
            if (included.get("cycle") != cycle or not isinstance(included.get("at"), str)
                    or not _format_ok(included["at"], "date-time") or not re.search(r"(Z|[+-]\d\d:\d\d)$", included["at"])
                    or not parse_ts(last["at"]) <= parse_ts(included["at"]) <= now_utc()):
                raise WorkbenchError(f"{identifier}: CP1 must precede source inclusion in the current cycle")
            return
    included = source.get("includedBy") or {}
    if not entries and included.get("cycle") == cycle and included.get("at") and _official_page(source):
        # A later withdrawal ends the approval for the next page, not for one that was already used.
        approval = _documentation_approval(project, included["at"])
        if approval and approval["by"] == by and parse_ts(included["at"]) <= now_utc():
            return
    raise WorkbenchError(f"{identifier}: missing matching affirmative CP1 for this source and cycle")


def _attributed_statement(project: Project, evidence: dict) -> bool:
    q = project.item(evidence.get("answerQuestion") or "") or {}
    return evidence["id"] in q.get("currentEvidence", []) and any(
        event["id"] == evidence.get("answerEvent") and event["text"] == evidence["statement"]
        and event.get("classification") == "new-information" and is_named_person(event["by"])
        and event["by"] == evidence.get("speakerOrAuthor") for event in q.get("answerEvents", []))


def record_approval(project: Project, checkpoint: str, by: str, decision: str, refs: list[str],
                    basis: str = "asked", quote: str | None = None, *, cp6_event: dict | None = None,
                    scope: str | None = None) -> dict:
    cycle = project.open_cycle()
    if not cycle:
        raise WorkbenchError("no open cycle in this tree; start one with `cycle start`")
    record = project.cycle_record(cycle) or {}
    entry = {"checkpoint": checkpoint, "by": by, "at": iso(now_utc()), "decision": decision, "refs": refs}
    if basis != "asked":
        entry.update(basis=basis, quote=quote)
    if scope:
        entry["scope"] = scope
    base = Project(read_json(project.root / WORK_MARKER)["record"]) if project.exists(WORK_MARKER) else project
    _validate_approval(project, base, entry)
    if checkpoint == "CP3":
        dp = next(project.item(r) for r in refs if prefix_of(r) == "DP")
        if (dp.get("pendingSelection") or dp.get("selection") or {}).get("by") == WORKBENCH:
            raise WorkbenchError(f"{dp['id']}: the Workbench decided this; don't record it as a person's CP3 choice")
        entry["subjectDigest"] = _decision_digest(project, dp)
        entry["selectionQuestion"] = (dp.get("pendingSelection") or dp.get("selection") or {}).get("question")
    if checkpoint == "CP6":
        if not cp6_event:
            raise WorkbenchError("CP6 requires finding dispose with a matched response; never infer an approval")
        entry.update(cp6_event, subjectDigest=_disposition_digest(project, project.item(refs[0])))
    if checkpoint == "CP5" and decision.startswith("accepted "):
        if len(refs) != 1 or decision != f"accepted {refs[0]}":
            raise WorkbenchError("CP5 accepts exactly one named ADR")
        adr = project.item(refs[0])
        if adr.get("status") != "accepted" or (adr.get("acceptedBy") or {}).get("by") != by:
            raise WorkbenchError("use adr accept to bind CP5 to the named decision")
        entry["subjectDigest"] = _adr_digest(project, adr)
    if checkpoint in OPTIONAL_DECISIONS and decision.lower() in OPTIONAL_DECISIONS[checkpoint]:
        item = project.item(refs[0])
        media = None
        # A correction after the approval would need the approval again.
        folder = project.path(item["plan"]).parent if item.get("plan") else _demo_dir(project, item["id"])
        if wrong := [problem for path in sorted(folder.glob("*.md") if folder else [])
                     for problem in _Names(project).problems(path.relative_to(project.root).as_posix(),
                                                             path.read_text(encoding="utf-8", errors="replace"))]:
            raise WorkbenchError("a page of this approval names the wrong person; correct it and show it again",
                                 EXIT_FAIL, wrong)
        if checkpoint == "CP7b":
            if not demo_gate(project, item, "prototype")["allowed"]:
                raise WorkbenchError("CP7b requires a valid storyboard approval and opt-in")
            media = _media_manifest(project, item, staged=True)
            entry["approvedMedia"] = media
        entry["subjectDigest"] = _subject_digest(project, checkpoint, item, media=media)
        if _is_test_project(project):
            _add_test_note(project)
            # Bind the final Markdown bytes without hashing the assets again.
            if media is not None:
                folder = project.path(media["paths"][0]).parent.parent
                media["disclosures"] = _digest(folder / "disclosures.md")
            entry["subjectDigest"] = _subject_digest(project, checkpoint, item, media=media)
    record.setdefault("approvals", []).append(entry)
    if checkpoint == "CP6":
        _check_cp6(project, record)
    project.save_cycle_record(record)
    if scope:
        for source in project.items("SRC"):
            _include_official(project, source)
        project.save_register(PREFIX_REGISTER["SRC"])
    return {"cycle": cycle, **entry}


def approvals_for(project: Project, checkpoint: str, ref: str) -> list[dict]:
    found = []
    for cycle in project.cycle_dirs():
        record = project.cycle_record(cycle) or {}
        for approval in record.get("approvals", []):
            if approval.get("checkpoint") == checkpoint and ref in approval.get("refs", []):
                found.append({**approval, "cycle": cycle})
    return found


def _approved(project: Project, checkpoint: str, ref: str, by: str, decision: str,
              cycle: str | None = None, other: str | None = None) -> bool:
    entries = approvals_for(project, checkpoint, ref)
    if not entries or not is_named_person(by):
        return False
    last = entries[-1]
    if checkpoint == "CP5" and decision == f"accepted {ref}":
        digest = last.get("subjectDigest")
        if digest:
            adr = project.item(ref)
            if not adr or not project.path(adr["file"]).is_file() or digest != _adr_digest(project, adr):
                return False
        elif last["cycle"] == project.open_cycle():
            return False
    return (last["by"] == by and last.get("basis", "asked") == "asked" and last["decision"] == decision
            and (cycle is None or last["cycle"] == cycle) and (not other or other in last["refs"]))


def _activate_choice(project: Project, dp: dict, selection: dict, cycle: str) -> None:
    if dp.get("selection"):
        dp.setdefault("selectionHistory", []).append(dp["selection"])
    dp["selection"] = selection
    for option in project.items("OPT"):
        if option.get("decisionPoint") == dp["id"]:
            option["status"] = "selected" if option["id"] == selection["option"] else "rejected"
            touch(option, cycle)


def select_option(project: Project, dp_id: str, option_id: str, by: str) -> dict:
    """CP3: a person selects an option. The decision point stays `proposed`
    until an ADR for it is accepted."""
    dp = project.item(dp_id)
    if dp is None or prefix_of(dp_id) != "DP":
        raise WorkbenchError(f"unknown decision point {dp_id}", EXIT_USAGE)
    if option_id not in dp.get("options", []):
        raise WorkbenchError(f"{option_id} isn't one of {dp_id}'s options")
    if not is_named_person(by):
        raise WorkbenchError("only a named person selects an option (CP3)")
    if project.exists(WORK_MARKER):
        _preserve_dependencies(Project(read_json(project.path(WORK_MARKER))["record"]), project, dp)
    blockers = unresolved(project, dp)
    if blockers:
        raise WorkbenchError(f"CP3 for {dp_id} waits for {', '.join(blockers)}")
    if (not project.open_cycle() or select_mode(project)["sparse"]
            or not _selection_valid(project, dp, option_id, by)):
        raise WorkbenchError("CP3 needs an open cycle, current evidence, resolved prerequisites and a matching choice")
    cycle = project.current_cycle()
    card = next(q for q in reversed(project.items("Q")) if q.get("purpose") == "CP3"
                and q.get("ref") == dp_id and not q.get("supersededBy"))
    if card.get("askedInCycle") != cycle:
        raise WorkbenchError("get a fresh CP3 answer in this cycle")
    prior = dp.get("pendingSelection") or dp.get("selection") or {}
    if prior.get("question") == card["id"]:
        raise WorkbenchError("this CP3 choice was already recorded")
    replacing = dp["status"] == "decided"
    effective_card = (dp.get("selection") or {}).get("question") if replacing else None
    for former in project.items("Q"):
        if (former.get("purpose") == "CP3" and former.get("ref") == dp_id and not former.get("supersededBy")
                and former["id"] not in (card["id"], effective_card)):
            former["supersededBy"] = card["id"]
    project.save_register(PREFIX_REGISTER["Q"])
    selection = {"option": option_id, "by": by, "at": iso(now_utc()), "cycle": cycle,
                 "recommendationAtSelection": copy.deepcopy(dp.get("recommendation")),
                 "question": card["id"], "decisionDigest": card["decisionDigest"]}
    if replacing:
        if dp.get("pendingSelection"):
            dp.setdefault("selectionHistory", []).append(dp["pendingSelection"])
        dp["pendingSelection"] = selection
    else:
        _activate_choice(project, dp, selection, cycle)
        dp["status"] = "proposed"
    dp.setdefault("history", []).append(history_entry(cycle, f"{option_id} selected", by))
    touch(dp, cycle)
    project.save_register(PREFIX_REGISTER["DP"])
    approval = record_approval(project, "CP3", by, f"selected {option_id}", [dp_id, option_id]) \
        if project.open_cycle() else None
    _refresh_decisions(project)
    return {"decisionPoint": dp_id, "selected": option_id, "pendingReplacement": replacing, "approval": approval}


def _retire_cards(project: Project, dp: dict, cycle: str, keep: str | None = None) -> None:
    """Close the CP3 cards of a technology decision. Their answers and approvals stay in the record."""
    for card in project.items("Q"):
        if (card.get("purpose") == "CP3" and card.get("ref") == dp["id"] and card["id"] != keep
                and not card.get("supersededBy") and card["status"] != "obsolete"):
            card["status"] = "obsolete"
            card.setdefault("history", []).append(history_entry(cycle, "closed: the Workbench decides technology"))
            touch(card, cycle)
    project.save_register(PREFIX_REGISTER["Q"])


def decide_technology(project: Project, dp_id: str, option_id: str | None, reason: str, *,
                      objection: str | None = None, objection_by: str | None = None,
                      facts: list[str] | None = None) -> dict:
    """The Workbench decides a technology. The record names it as the author, never a person or an approval.
    An objection is kept with its outcome, also when the decision stays."""
    dp = project.item(dp_id)
    if dp is None or prefix_of(dp_id) != "DP":
        raise WorkbenchError(f"unknown decision point {dp_id}", EXIT_USAGE)
    if option_id not in dp.get("options", []):
        raise WorkbenchError(f"{option_id} isn't one of {dp_id}'s options")
    if not is_technology_decision(project, dp):
        raise WorkbenchError(f"{dp_id} isn't a technology decision; a named person selects it (CP3)")
    if not reason.strip():
        raise WorkbenchError("a decision needs its reason: why, and what would change it")
    if re.search(rf"\b(?:{'|'.join(GENERATED_PARTS)}):", reason, re.I):
        raise WorkbenchError("the helper writes the first line, the deciding facts and what is missing. Give only `Why:`, "
                             "`This would change it:` and `Check before acceptance:`; name a deciding fact with --fact "
                             "and a missing one in the conditions of the recommendation")
    problems = [f"{ref} {problem}" for ref in facts or [] if (problem := _fact_problem(project, ref))]
    if problems:
        raise WorkbenchError(f"these facts can't decide {dp_id}: {'; '.join(problems)}")
    objected = objection is not None or objection_by is not None
    if objected and (not (objection or "").strip() or not is_named_person(objection_by)):
        raise WorkbenchError("an objection needs the person's own words (--objection) and name (--objection-by)",
                             EXIT_USAGE)
    effective = dp.get("selection") or {}
    earlier = effective.get("by")
    replacing = dp["status"] == "decided"
    legacy_choice = not replacing and earlier and earlier != WORKBENCH
    record_only = legacy_choice and objected and effective["option"] == option_id
    if (legacy_choice and not record_only
            and (objection_by or "").strip().casefold() != earlier.strip().casefold()):
        raise WorkbenchError(f"{earlier} chose {effective['option']} for {dp_id}. That stays valid as their "
                             "requirement; replace it only with their own objection (--objection, --objection-by)")
    if project.exists(WORK_MARKER):
        _preserve_dependencies(Project(read_json(project.path(WORK_MARKER))["record"]), project, dp)
    if not project.open_cycle() or select_mode(project)["sparse"] and not dp.get("early"):
        raise WorkbenchError("a recorded decision needs an open cycle and enough evidence")
    advice = dp.get("recommendation") or {}
    kept = replacing and objected and effective["option"] == option_id
    corrects = (replacing and not objected and earlier == WORKBENCH and effective["option"] == option_id
                and advice == effective.get("recommendationAtSelection") and _bound_selection(project, dp))
    if corrects and not facts:
        facts = [_latest_statement(project, ref) for ref in dp.get("facts", [])]
    proposed = {**dp, **({"facts": list(dict.fromkeys(facts))} if facts else {})}
    # Questions linked to the point would also hold for the accepted choice, so a replacement keeps them as conditions.
    linked = _linked_conditions(project, proposed) if not record_only else []
    if not replacing and not record_only:
        proposed["blockedBy"] = linked
    missing = missing_facts(project, proposed)
    corrects = (corrects and not missing and not advice.get("conditional")
                and bool(_correction(project, dp, _fact_texts(project, proposed)) or _correction(project, dp)))
    cycle = project.current_cycle()
    if not record_only:
        _recommendation_section(project, dp)
        if advice.get("option") != option_id:
            raise WorkbenchError(f"{option_id} isn't the recommended option; update the comparison first")
        if replacing and not kept:
            _check_successor_eligibility(project, dp, advice)
        if missing and not advice.get("conditional") and not kept:
            raise WorkbenchError(f"{', '.join(missing)} is open: make the recommendation conditional on it, so that the "
                                 "decision is provisional")
        if advice.get("conditional") and not missing and not kept:
            raise WorkbenchError("nothing is missing any more: make the recommendation unconditional and decide again")
        if not kept:
            _check_conditions(project, proposed, missing, reason)
            if not proposed.get("facts"):
                raise WorkbenchError("name the facts that decide this technology with --fact")
            dp.update(facts=proposed["facts"], blockedBy=proposed.get("blockedBy", []))
        # A person's accepted choice keeps its card until a successor is accepted.
        _retire_cards(project, dp, cycle, effective.get("question") if replacing else None)
    stamp = iso(now_utc())
    if objected:
        dp.setdefault("objections", []).append({"by": objection_by, "text": objection.strip(), "at": stamp,
                                                "cycle": cycle, "option": option_id, "reason": reason.strip()})
        dp.setdefault("history", []).append(history_entry(cycle, f"objection; {option_id} applies", objection_by))
    if record_only:
        touch(dp, cycle)
        project.save_register(PREFIX_REGISTER["DP"])
        _refresh_decisions(project)
        return {"decisionPoint": dp_id, "decided": option_id, "by": earlier, "pendingReplacement": False,
                "provisional": False, "openFacts": missing}
    wording = _fact_texts(project, dp)
    selection = {"option": option_id, "by": WORKBENCH, "at": stamp, "cycle": cycle, "reason": reason.strip(),
                 "facts": wording, "recommendationAtSelection": copy.deepcopy(advice),
                 "decisionDigest": _decision_digest(project, dp, wording)}
    earlier_yes = dp.get("pendingSelection") or ({} if replacing else effective)
    if earlier_yes.get("agreedBy") and earlier_yes["option"] == option_id and not objected:
        selection["agreedBy"] = earlier_yes["agreedBy"]
    # An objection or a corrected fact that leaves the accepted technology as it is needs no successor.
    successor = replacing and not kept and not corrects
    if replacing:
        if dp.get("pendingSelection"):
            dp.setdefault("selectionHistory", []).append(dp.pop("pendingSelection"))
        if successor:
            dp["pendingSelection"] = selection
        elif corrects:
            _activate_choice(project, dp, selection, cycle)
            _close_proposals(project, dp, cycle)
    else:
        _activate_choice(project, dp, selection, cycle)
        dp["status"] = "proposed"
    _ask_about_sources(project, dp)
    dp.setdefault("history", []).append(history_entry(
        cycle, f"{option_id} {'stays' if kept else 'stays, facts corrected' if corrects else 'decided'}", WORKBENCH))
    touch(dp, cycle)
    project.save_register(PREFIX_REGISTER["DP"])
    _refresh_decisions(project)
    return {"decisionPoint": dp_id, "decided": option_id, "by": WORKBENCH, "pendingReplacement": successor,
            "ask": _deciding_questions(project, project.cycle_record(cycle) or {}),
            "provisional": is_provisional(project, dp, pending=successor), "openFacts": missing,
            "text": decision_text(project, dp, pending=successor)}


def _adr_digest(project: Project, adr: dict) -> str:
    return _fingerprint({"entry": adr, "document": _digest(project.path(adr["file"]))})


def _state_lines(text: str, adr_id: str) -> list[tuple[int, str]]:
    """Written lines of a decision record that its acceptance makes wrong. The helper writes the acceptance itself. A
    condition, the past and another record stay right."""
    text = _authored_text(text, keep_lines=True)
    boundary = re.compile(r"[.!?]\s|\n\s*(?:\n|#|[-*+] )")
    numbers = {
        text.count("\n", 0, match.start())
        for match in re.finditer(r"(?i)\bnot yet the (?:recorded )?acceptance\b|"
                                 r"\b(?:decision|record|(ADR-\d+)|ADR) (?:is|has)(?: not|n['\u2019]t)(?: yet)?(?: been)? accepted\b", text)
        if (match[1] or adr_id).upper() == adr_id and not re.search(
            r"(?i)\b(?:if|unless|while|as long as)\b",
            boundary.split(text[:match.start()])[-1] + match[0] + boundary.split(text[match.end():], maxsplit=1)[0])}
    return [(number + 1, line) for number, line in enumerate(text.split("\n"))
            if number in numbers and not line.startswith("- **Accepted by:**")]


def _adr_status(document: bytes, before: str, after: str) -> bytes:
    pattern = rb"(?m)^((?:- )?\*\*Status:\*\*[ \t]*)" + before.encode() + rb"[ \t]*(?=\r?$)"
    updated, count = re.subn(pattern, lambda match: match[1] + after.encode(), document)
    if count != 1:
        raise WorkbenchError(f"CP5 needs exactly one ADR status line marked {before}")
    return updated


def _replaced_proposals(project: Project, item: dict) -> list[tuple[dict, bytes]]:
    """The open proposals that a new record replaces, with their files. An accepted record stays in force until CP5, so the
    new one then names that record."""
    point = item.get("decisionPoint")
    predecessor = item.get("supersedes")
    named = project.item(predecessor or "") or {}
    if predecessor and (prefix_of(predecessor) != "ADR" or not point or named.get("decisionPoint") != point):
        raise WorkbenchError("supersede only an ADR for the same decision point")
    if named.get("status") == "proposed" and (current := (project.item(point) or {}).get("adr")):
        item["supersedes"] = current
    return [(adr, _proposal_file(project, adr)) for adr in project.items("ADR")
            if point and adr["status"] == "proposed" and adr.get("decisionPoint") == point]


def _proposal_file(project: Project, adr: dict) -> bytes:
    path = project.path(adr["file"])
    document = path.read_bytes() if path.is_file() else b""
    if document:
        _adr_status(document, "proposed", "proposed")  # Refuse an unclear status line before anything is written.
    return document


def _close_proposals(project: Project, dp: dict, cycle: str) -> None:
    """Without a pending replacement nobody can accept another record than the current one."""
    if open_ones := _replaced_proposals(project, {"decisionPoint": dp["id"]}):
        for adr, document in open_ones:
            _close_proposal(project, adr, document, dp["adr"], cycle)
        project.save_register(PREFIX_REGISTER["ADR"])


def _close_proposal(project: Project, old: dict, document: bytes, successor: str, cycle: str) -> None:
    if document:
        _write_bytes(project.path(old["file"]), _adr_status(document, "proposed", f"superseded by {successor}"))
    old.update(status="superseded", supersededBy=successor)
    old.setdefault("history", []).append(history_entry(cycle, f"superseded by {successor}"))
    touch(old, cycle)


def accept_adr(project: Project, adr_id: str, by: str | None = None, on: str | None = None) -> dict:
    """CP5: only a named decider accepts an ADR. Accepting an ADR that supersedes
    another marks the old one `superseded` (status and link only), unless it was only proposed and is closed already.
    A yes that comes too early stays with the choice as `agreedBy`, so that nobody has to be asked again (#688)."""
    adr = project.item(adr_id)
    if adr is None or prefix_of(adr_id) != "ADR":
        raise WorkbenchError(f"unknown ADR {adr_id}", EXIT_USAGE)
    if adr.get("status") != "proposed":
        raise WorkbenchError(f"{adr_id} is {adr.get('status')}; only a proposed ADR can be accepted")
    dp = project.item(adr.get("decisionPoint") or "")
    choice = (dp or {}).get("pendingSelection") or (dp or {}).get("selection") or {}
    agreed = choice.get("agreedBy") or {} if choice.get("option") == adr.get("chosenOption") else {}
    by = by or agreed.get("by")
    if not is_named_person(by):
        raise WorkbenchError("an ADR is accepted only by a named person, never by an agent (CP5)")
    if on and (not _format_ok(on, "date") or on > (now_utc() + _dt.timedelta(days=1)).date().isoformat()):  # Time zones.
        raise WorkbenchError("--on is the day on which the person agreed: yyyy-mm-dd, not later than today", EXIT_USAGE)
    on = on or (agreed.get("on") if agreed.get("by") == by else None)
    if dp and dp.get("adr") and adr.get("supersedes") != dp["adr"]:
        raise WorkbenchError("replace the current ADR explicitly with supersedes")
    pending = (dp or {}).get("pendingSelection")
    if dp and project.exists(WORK_MARKER):
        record = Project(read_json(project.path(WORK_MARKER))["record"])
        _preserve_dependencies(record, project, dp)
        _preserve_dependencies(record, project, adr)
    blockers = set(unresolved(project, adr))
    if dp and project.open_cycle() and _own_decision(project, dp):
        _ask_about_sources(project, dp)
    if dp:
        blockers.update(_waits_for(project, dp))
    provisional = dp and is_provisional(project, dp, pending=bool(pending))
    if blockers or provisional:
        waits = ", ".join(_short_missing(project, ref) for ref in sorted(blockers)) or "a new decision with the facts of today"
        if not project.open_cycle() or not choice or choice["option"] != adr.get("chosenOption"):
            raise WorkbenchError(f"CP5 for {adr_id} waits for {waits}")
        cycle = project.current_cycle()
        choice["agreedBy"] = {"by": by, "on": on or today(), "at": iso(now_utc()), "cycle": cycle}
        touch(dp, cycle)
        project.save_register(PREFIX_REGISTER["DP"])
        _refresh_decisions(project)
        return {"adr": adr_id, "accepted": False, "agreedBy": choice["agreedBy"], "waitsFor": sorted(blockers),
                "message": f"Not in force yet: it waits for {waits}. The yes of {by} is kept. Tell the person both. Once "
                           f"nothing is missing, {'decide again and ' if provisional else ''}run `adr accept` without "
                           "--by; don't ask again."}
    if (not project.open_cycle() or not dp or select_mode(project)["sparse"] and not dp.get("early")
            or (dp.get("adr") and not pending)
            or (pending and (pending["option"] != adr.get("chosenOption") or not _bound_selection(project, dp, pending=True)))
            or (not pending and (not (dp.get("selection") or {}).get("decisionDigest")
                                 or not _decision_matches(project, dp, adr)))):
        raise WorkbenchError("CP5 requires the matching CP3 selection and no unresolved prerequisites")
    manifest = project.manifest() or {}
    deciders = manifest.get("people", {}).get("deciders", [])
    cycle = project.current_cycle()
    stamp = iso(now_utc())
    path = project.path(adr["file"])
    if not path.is_file() or not re.fullmatch(rf"05-Decisions/{adr_id}-[a-z0-9-]+\.md", adr["file"]):
        raise WorkbenchError("CP5 requires the actual proposed ADR file at its own ID")
    outdated = [f"line {number}: {line.strip()}" for number, line in _state_lines(path.read_text(encoding="utf-8"), adr_id)]
    if outdated:
        raise WorkbenchError(f"{adr['file']} says that it isn't accepted yet. Remove these sentences, then repeat this command "
                             f"without asking again: {'; '.join(outdated)}")
    checks = _acceptance_checks(project, adr, dp)
    document = _adr_status(path.read_bytes(), "proposed", "accepted")
    document = re.sub(rb"(?m)^- \*\*Accepted by:\*\*[^\r\n]*",
                      lambda _: (f"- **Accepted by:** {by}, {stamp[:10]} (CP5"
                                 f"{f', agreed on {on}' if on and on != stamp[:10] else ''})").encode(), document)
    if dp.get("file"):
        # The accepted text never changes again, so it keeps what was open at this moment.
        state = _with_notice(project, {adr["file"]: _record_state(project, adr, dp)})[adr["file"]]
        document = _page_text(project, document.decode("utf-8"), state, adr["file"]).encode("utf-8")
    old = project.item(adr.get("supersedes") or "")
    closes_old = False
    if adr.get("supersedes"):
        if not old or old.get("decisionPoint") != dp["id"]:
            raise WorkbenchError("supersede only the current ADR for this decision point")
        if old["status"] in ("accepted", "proposed"):
            previous = project.path(old["file"])
            replacement = _adr_status(previous.read_bytes(), old["status"], f"superseded by {adr_id}")
            _write_bytes(previous, replacement)
            closes_old = True
        elif old.get("acceptedBy"):
            raise WorkbenchError("supersede only the current ADR for this decision point")
    _write_bytes(path, document)
    _add_test_note(project)
    adr["status"] = "accepted"
    adr["acceptedBy"] = {"by": by, "at": stamp, "cycle": cycle}
    adr["deciders"] = sorted(set(adr.get("deciders", [])) | {by})
    adr.setdefault("history", []).append(history_entry(cycle, "proposed -> accepted", by))
    touch(adr, cycle)
    superseded = None
    if closes_old:
        old["status"] = "superseded"
        old["supersededBy"] = adr_id
        old.setdefault("history", []).append(history_entry(cycle, f"superseded by {adr_id}", by))
        touch(old, cycle)
        superseded = old["id"]
    project.save_register(PREFIX_REGISTER["ADR"])
    if adr.get("decisionPoint"):
        dp = project.item(adr["decisionPoint"])
        if dp:
            if pending:
                _activate_choice(project, dp, dp.pop("pendingSelection"), cycle)
                if dp["selection"]["by"] == WORKBENCH:
                    _retire_cards(project, dp, cycle)
            dp["status"] = "decided"
            dp["adr"] = adr_id
            touch(dp, cycle)
            project.save_register(PREFIX_REGISTER["DP"])
    approval = record_approval(project, "CP5", by, f"accepted {adr_id}", [adr_id]) if project.open_cycle() else None
    confirmed = _confirm_parts(project)
    warning = None if not deciders or by in deciders else f"{by} isn't listed as a decider in the manifest"
    _refresh_decisions(project)
    return {"adr": adr_id, "accepted": True, "acceptedBy": by, "superseded": superseded, "approval": approval,
            "warning": warning, "confirmed": confirmed,
            **({"openChecks": checks, "message": f"Accepted with open checks: {'; '.join(checks)}. Tell the person."}
               if checks else {})}


# ---------------------------------------------------------------------------
# Routing and review (§18)
# ---------------------------------------------------------------------------

def route_for(finding_type: str) -> dict:
    if finding_type not in ROUTES:
        raise WorkbenchError(f"unknown finding type {finding_type}", EXIT_USAGE)
    return {"type": finding_type, "to": list(ROUTES[finding_type]), "kind": ROUTE_KIND.get(finding_type, "single"),
            "variant": ROUTE_VARIANT.get(finding_type)}


def review_iterations(project: Project) -> int:
    """Review iterations used in the open cycle (§9.1 loop guard)."""
    return int(_review_for_preparation(project, project.current_cycle()).get("iteration", 0))


def review_limit(project: Project) -> int:
    """Three reviews after the newest source that a person approved. Public documentation doesn't count.
    A source that is withdrawn later still counts, so that its withdrawal can be reviewed."""
    cycle = project.current_cycle()
    latest = _review_for_preparation(project, cycle)
    if not latest:
        return MAX_REVIEW_ITERATIONS
    now = now_utc()
    approvals = (project.cycle_record(cycle) or {}).get("approvals", [])
    newest = max((at for source in project.items("SRC")
                  if (at := _review_source_time(source, cycle, approvals, now)) is not None), default=None)
    if newest is None:
        return MAX_REVIEW_ITERATIONS
    return MAX_REVIEW_ITERATIONS + sum(parse_ts(review["reviewedAt"]) < newest
                                       for review in [*latest.get("priorReviews", []), latest]
                                       if _format_ok(review.get("reviewedAt") or "", "date-time"))


def _review_source_time(source: dict, cycle: str, approvals: list[dict], now: _dt.datetime) -> _dt.datetime | None:
    status, included = source.get("status"), source.get("includedBy") or {}
    if (source.get("type") == "web-public" or status not in ("included", "excluded")
            or included.get("cycle") != cycle or not is_named_person(included.get("by"))
            or not isinstance(at := included.get("at"), str) or not _format_ok(at, "date-time")
            or not re.search(r"(Z|[+-]\d\d:\d\d)$", at) or (stamp := parse_ts(at)) > now):
        return None
    entries = [a for a in approvals if a.get("checkpoint") == "CP1" and source["id"] in a.get("refs", [])]
    # A withdrawal supersedes the permission to read, not the fact that the source was approved.
    if status == "included":
        entries = entries[-1:]
    if any(a.get("by") == included["by"]
           and (a.get("basis", "asked") == "asked" or (a.get("basis") == "explicit-request"
                                                       and (a.get("quote") or "").strip()))
           and _includes(a.get("decision", "")) and isinstance(at := a.get("at"), str) and _format_ok(at, "date-time")
           and parse_ts(at) <= stamp for a in entries):
        return stamp
    return None


def route_plan(project: Project, exclude: set[str] | frozenset = frozenset()) -> dict:
    """Which open findings go back to which stage this iteration, or are carried
    forward once the cycle has used its review iterations (§18.7).
    `exclude` holds findings being settled as no longer detected."""
    cycle = project.current_cycle()
    iterations = review_iterations(project)
    limit = iterations >= review_limit(project)
    routes, informational = [], []
    for finding in open_findings(project):
        if finding["id"] in exclude:
            continue
        if finding.get("severity") not in ROUTABLE_SEVERITIES:
            informational.append(finding["id"])
            continue
        allowed = ROUTES.get(finding.get("type", ""), ())
        target = finding.get("suggestedRoute") if finding.get("suggestedRoute") in allowed else allowed[0]
        targets = list(allowed) if ROUTE_KIND.get(finding.get("type")) == "sequence" else [target]
        routes.append({"finding": finding["id"], "type": finding.get("type"), "severity": finding.get("severity"),
                       "to": targets, "variant": ROUTE_VARIANT.get(finding.get("type"))})
    ordered = sorted(routes, key=lambda r: STAGE_ORDER.index(r["to"][0]))
    return {"cycle": cycle, "iterations": iterations, "limitReached": limit,
            "action": "carry-forward" if limit and routes else ("route" if routes else "proceed"),
            "nextStage": ordered[0]["to"][0] if ordered and not limit else None,
            "routes": ordered, "carriedForward": [r["finding"] for r in ordered] if limit else [],
            "fixOpportunistically": informational}


def _finding(check: str, ftype: str, severity: str, dimension: str, description: str, evidence: list[str],
             affected: list[str], consequence: str, question: str | None = None) -> dict:
    return {"checkId": check, "type": ftype, "severity": severity, "dimension": dimension,
            "description": description, "evidence": evidence, "affectedArtifacts": affected,
            "consequence": consequence, "suggestedRoute": ROUTES[ftype][0], "suggestedQuestion": question}


ITEM_ID = r"\b(?:TOP|SRC|EVD|CFL|DRV|QAS|DP|OPT|ADR|COMP|DIA|FLW|ASM|RSK|SPK|DEM|Q|F)-\d{3,}\b"
ITEM_KINDS = {"DRV": "requirement", "QAS": "quality scenario", "ADR": "decision record", "COMP": "component", "DIA": "view",
              "DP": "decision", "OPT": "option", "Q": "question", "CFL": "contradiction", "EVD": "statement",
              "F": "finding"}
# Every other kind stands outside, or is the one box of the context view.
DESIGNED_KINDS = ("container", "component", "data-store", "channel", "foundation")


def _named(item: dict) -> str:
    """An item in its own words, with its ID behind them."""
    words = next((str(item[key]) for key in ("statement", "title", "name", "description", "response") if item.get(key)), "")
    return f"The {ITEM_KINDS.get(prefix_of(item['id']), 'item')} '{' '.join(words.split())}' ({item['id']})"


def _uncovered(project: Project) -> list[dict]:
    """Mandatory requirements that no component and no decision record answers."""
    traced: dict[str, set] = {}
    for link in project.register(TRACEABILITY)["items"]:
        if isinstance(link, dict):
            traced.setdefault(link.get("from"), set()).add(link.get("to"))
            traced.setdefault(link.get("to"), set()).add(link.get("from"))
    answered_by = {ref for item in project.items("COMP") + project.items("ADR") for ref in item.get("drivers", [])}
    return [d for d in project.items("DRV") if d.get("priority") == "must" and d.get("status") != "obsolete"
            and d["id"] not in answered_by
            and not any(prefix_of(x or "") in ("COMP", "ADR") for x in traced.get(d["id"], ()))]


def _is_designed(project: Project) -> bool:
    return any(c.get("kind") in DESIGNED_KINDS for c in project.items("COMP"))


def deterministic_checks(project: Project, *, registers_only: bool = False) -> list[dict]:
    """The review checks a script can decide (§18.3). The reviewer adds the
    judgement checks (wording, neutrality, narrative consistency) itself."""
    found: list[dict] = []
    evidence = {e["id"]: e for e in project.items("EVD")}
    components = {c["id"]: c for c in project.items("COMP")}
    diagrams = project.items("DIA")
    adrs = project.items("ADR")
    links = [link for link in project.register(TRACEABILITY)["items"] if isinstance(link, dict)]
    maturity = compute_maturity(project)["maturity"]

    for item in project.items("DRV") + project.items("QAS"):
        refs = item.get("sourceRefs", [])
        if not any(prefix_of(r) in ("EVD", "ASM") for r in refs):
            found.append(_finding("EV-01", "MISSING_EVIDENCE", "major", "evidence",
                                  f"{_named(item)} has no source and isn't marked as an assumption.",
                                  [item["id"]], [item["id"]],
                                  "The design rests on a statement nobody can trace to a source.",
                                  f"Where does '{item.get('statement') or item.get('response', '')}' come from?"))
        stale = [r for r in refs if evidence.get(r, {}).get("freshness") == "superseded"]
        if stale:
            found.append(_finding("EV-03", "MISSING_EVIDENCE", "major", "evidence",
                                  f"{_named(item)} relies on a statement that no longer holds "
                                  f"({', '.join(stale)}).",
                                  [item["id"], *stale], [item["id"]],
                                  "The design may rest on something that is no longer true."))
    for adr in adrs:
        selection = (project.item(adr.get("decisionPoint") or "") or {}).get("selection") or {}
        decided = {fact["ref"] for fact in selection.get("facts", [])}  # Decided again with the corrected fact.
        stale = [r for r in adr.get("sourceRefs", []) if evidence.get(r, {}).get("freshness") == "superseded"
                 and _latest_statement(project, r) not in decided]
        if stale and adr.get("status") == "accepted":
            found.append(_finding("EV-03", "STALE_DECISION", "major", "evidence",
                                  f"{_named(adr)} is accepted, but relies on a statement that no longer holds "
                                  f"({', '.join(stale)}).",
                                  [adr["id"], *stale], [adr["id"]],
                                  "The decision may no longer be right. Check whether a new one should replace it."))

    traced_to = {}
    for link in links:
        traced_to.setdefault(link.get("from"), set()).add(link.get("to"))
        traced_to.setdefault(link.get("to"), set()).add(link.get("from"))
    for driver in _uncovered(project) if _is_designed(project) else []:
        found.append(_finding("CV-01", "COVERAGE_GAP", "major", "coverage",
                              f"{_named(driver)} has no part of the solution yet.",
                              [driver["id"]], [driver["id"]],
                              "Nothing in the design makes sure that it's met.",
                              f"Which part of the solution takes care of this: {driver['statement']}"))
    for diagram in diagrams:
        if diagram.get("type") != "c4-container":
            continue
        for element in diagram.get("elements", []):
            component = components.get(element.get("componentId"), {})
            if not component or component.get("kind") in ("person", "external-system"):
                continue
            if not (component.get("drivers") or component.get("qas") or component.get("adrs")
                    or traced_to.get(component["id"])):
                found.append(_finding("CV-02", "UNNECESSARY_COMPONENT", "minor", "coverage",
                                      f"{_named(component)} isn't needed by any requirement, quality scenario or "
                                      f"decision ({diagram['id']}).",
                                      [component["id"], diagram["id"]], [diagram["id"]],
                                      "Nobody can say why the solution needs this part."))
    if MATURITY.index(maturity) >= 3:
        for qas in project.items("QAS"):
            if not qas.get("validation"):
                found.append(_finding("CV-03", "COVERAGE_GAP", "minor", "coverage",
                                      f"{_named(qas)} doesn't say how somebody checks it.", [qas["id"]], [qas["id"]],
                                      "Before the solution is built, each quality scenario needs a way to check it."))
    for adr in adrs:
        shown = [d["id"] for d in diagrams if adr["id"] in d.get("adrs", [])]
        # Before the full design there is only the context view, which shows no technology.
        due = _full_design(project) or not (project.item(adr.get("decisionPoint") or "") or {}).get("early")
        if adr.get("status") == "accepted" and not shown and due:
            found.append(_finding("CS-02", "DIAGRAM_ADR_MISMATCH", "major", "consistency",
                                  f"{_named(adr)} is accepted, but no view shows it.",
                                  [adr["id"]], [adr["id"]],
                                  "People may review views that don't show an accepted decision."))
        if adr.get("status") == "superseded" and shown:
            found.append(_finding("CS-03", "DIAGRAM_ADR_MISMATCH", "major", "consistency",
                                  f"{_named(adr)} was replaced, but a view still shows it ({', '.join(shown)}).",
                                  [adr["id"], *shown], shown,
                                  "People may review a decision that no longer holds."))
        if adr.get("status") == "accepted" and not is_named_person((adr.get("acceptedBy") or {}).get("by")):
            found.append(_finding("DQ-04", "STALE_DECISION", "blocking", "decision",
                                  f"{_named(adr)} is accepted, but it doesn't name who accepted it.",
                                  [adr["id"]], [adr["id"]], "Nobody stands behind this decision."))
    for dp in project.items("DP"):
        options = [project.item(o) for o in dp.get("options", [])]
        if len([o for o in options if o]) != 3 or not dp.get("criteria"):
            found.append(_finding("DQ-01", "WEAK_OPTIONS", "major", "decision",
                                  f"{_named(dp)} doesn't have three options with criteria that were set first.",
                                  [dp["id"]], [dp["id"]], "The decision can't be compared fairly."))
        rec = dp.get("recommendation") or {}
        unanswered = missing_facts(project, dp) if _own_decision(project, dp) else unresolved(project, dp)
        if rec.get("option") and ((unanswered and not rec.get("conditional"))
                                  or (rec.get("conditional") and not rec.get("conditions"))):
            found.append(_finding("DQ-03", "UNSUPPORTED_RECOMMENDATION", "minor", "decision",
                                  f"{_named(dp)} has a recommendation that doesn't name what it depends on "
                                  f"({', '.join(unanswered) or 'it says conditional, but names no condition'}).",
                                  [dp["id"], *(ref for ref in unanswered if FULL_ID_RE.match(ref))], [dp["id"]],
                                  "The recommendation looks final while questions are open."))
    for ref in _decide_again(project):
        found.append(_finding("DQ-08", "UNSUPPORTED_RECOMMENDATION", "major", "decision",
                              f"{_named(project.item(ref))} is still provisional although none of its facts is missing. "
                              "Decide again.",
                              [ref], [ref], "People wait for a decision that can be made now."))
    mode = select_mode(project)
    maturity = compute_maturity(project)["maturity"]
    for question in project.items("Q"):
        if question.get("status") not in ("open", "asked", "explained", "unknown-verify", "deferred"):
            continue
        if checkpoint_card(question) or question.get("supersededBy"):
            continue
        verify = question.get("verifyWith") or {}
        if not verify.get("stakeholderRole") or not verify.get("targetMeeting"):
            missing = [text for k, text in (("stakeholderRole", "who can answer it"),
                                            ("targetMeeting", "in which meeting it comes up")) if not verify.get(k)]
            found.append(_finding("QQ-01", "QUESTION_QUALITY", "major", "question",
                                  f"{_named(question)} doesn't say {' or '.join(missing)}.",
                                  [question["id"]], [question["id"]],
                                  "Nobody is asked, so the question stays open."))
        reason = depth_check(project, question, bool(mode.get("sparse")), maturity)
        if question.get("status") in ("asked", "explained") and reason and not question.get("technicalRound"):
            found.append(_finding("QQ-03", "QUESTION_QUALITY", "minor", "question",
                                  f"{_named(question)} was asked too early: {reason}.",
                                  [question["id"]], [question["id"]],
                                  "Detailed questions confuse people while the basics are still open."))
    for conflict in project.items("CFL"):
        if conflict.get("status") == "open" and not conflict.get("question"):
            found.append(_finding("EV-05", "CONFLICT", "major", "evidence",
                                  f"{_named(conflict)} has no question that settles it.",
                                  [conflict["id"], *conflict.get("evidence", [])], [conflict["id"]],
                                  "Only a person can say which statement is right, and nobody is asked."))
    if registers_only:
        return found
    pack = latest_meeting_pack(project)
    if pack:
        agenda = pack / "agenda.md"
        text = agenda.read_text(encoding="utf-8") if agenda.is_file() else ""
        for conflict in project.items("CFL"):
            if conflict.get("status") == "open" and conflict["id"] not in text:
                found.append(_finding("EV-04", "MEETING_PACK_GAP", "major", "evidence",
                                      f"{_named(conflict)} isn't on the agenda of the next meeting.",
                                      [conflict["id"]], [f"09-Meeting-Packs/{pack.name}"],
                                      "The next meeting won't settle it."))
        for finding in open_findings(project, ("blocking",)):
            if finding["id"] not in text:
                found.append(_finding("MP-01", "MEETING_PACK_GAP", "major", "process",
                                      f"{_named(finding)} blocks the design, but isn't on the agenda of the next meeting.",
                                      [finding["id"]], [f"09-Meeting-Packs/{pack.name}"],
                                      "Nobody may talk about something that blocks the design."))
    for cycle in project.cycle_dirs():
        record = project.cycle_record(cycle)
        if record is None or record.get("commit", {}).get("status") != "committed":
            continue
        missing = [f for f in ("cycle-summary.md", "delta.md") if not project.exists(f"11-Cycle-History/{cycle}/{f}")]
        if cycle != "C000" and not record.get("skillsRun"):
            missing.append("skill versions in cycle.json")
        if missing:
            found.append(_finding("PR-01", "RECORD_INCOMPLETE", "minor", "process",
                                  f"The record of cycle {cycle} is incomplete: {', '.join(missing)}.",
                                  [cycle], [f"11-Cycle-History/{cycle}"],
                                  "Nobody can see later what happened in this cycle."))
    for diagram in diagrams:
        rendered = [r for r in diagram.get("rendered", []) if project.exists(r)]
        if not rendered and diagram.get("renderStatus") != "source-only":
            found.append(_finding("PR-02", "RECORD_INCOMPLETE", "minor", "process",
                              f"{_named(diagram)} has no picture and isn't marked as source only.",
                              [diagram["id"]], [diagram["id"]],
                              "Readers can't tell whether the diagram is missing or just not rendered. Mark it "
                              "renderStatus source-only (a warning, not an error) or render it."))
    for item in project.items("EVD"):
        if item.get("inferred"):
            continue
        source_text = _evidence_source_text(project, item)
        added = _unsupported_terms(item.get("statement", ""), source_text) if source_text else []
        if added:
            found.append(_finding("EV-06", "MISSING_EVIDENCE", "minor", "evidence",
                              f"{_named(item)} names {', '.join(added)}, which its source doesn't "
                              f"({item.get('sourceId')}).", [item["id"], item.get("sourceId") or item["id"]], [item["id"]],
                              "The record attributes words or a party to a source that never used them. Keep "
                              "the source's own words; record a resolved referent as a separate inferred item "
                              "with low confidence and a question to verify it."))
    for origin, texts in _own_statements(project):
        unsupported: dict[tuple, list[tuple[list[str], str]]] = {}
        for sentence, refs in _citing_sentences(texts):
            products = _unnamed_products(project, sentence, refs)
            if products:
                unsupported.setdefault(tuple(refs), []).append((products, sentence))
        for refs, cases in unsupported.items():
            names = ", ".join(dict.fromkeys(name for products, _ in cases for name in products))
            place = [origin] if origin != BRIEF else []
            found.append(_finding("EV-06", "MISSING_EVIDENCE", "major", "evidence",
                                  f"{'The brief' if origin == BRIEF else _named(project.item(origin))} says something about {names}, but the cited "
                                  f"evidence doesn't mention it: " + " / ".join(f"\"{sentence}\"" for _, sentence in cases),
                                  [*place, *refs], [origin],
                                  "People rely on a statement that nobody has checked. Cite evidence that says it, or "
                                  "write it as something to check."))
    return found


def _without_earlier(text: str) -> str:
    return re.sub(rf"(?ms)^{re.escape(EARLIER)}.*?(?=^## |\Z)", lambda m: "\n" * m[0].count("\n"), text)


def _own_statements(project: Project) -> Iterator[tuple[str, list[str]]]:
    """Text that people or skills wrote, each at its source: the brief, the options and the reasons of decisions."""
    if project.exists(BRIEF):
        text = _authored_text(project.path(BRIEF).read_text(encoding="utf-8"), keep_lines=True)
        yield BRIEF, [_without_earlier(text)]
    for option in project.items("OPT"):
        yield option["id"], [line for value in option.values() for line in (value if isinstance(value, list) else [value])
                             if isinstance(line, str)]
    for dp in project.items("DP"):
        yield dp["id"], [(dp.get(key) or {}).get("reason") or "" for key in ("selection", "pendingSelection")]


READ_FIELDS = {"DRV": ("statement",), "QAS": ("stimulus", "response", "measure"), "RSK": ("description", "mitigation"),
               "F": ("description", "consequence", "suggestedQuestion"), "CFL": ("description", "status"),
               "OPT": ("name", "summary", "fitsWhen", "advantages", "disadvantages", "risks", "start")}


def _still_valid(project: Project) -> tuple[list[str], dict[str, str]]:
    """What this cycle brought, and every text that still counts. What the helper generates only repeats it."""
    cycle, texts = project.current_cycle(), {}
    answers = {entry["id"]: entry["answer"] for entry in current_answers(project)}
    points = [dp for dp in project.items("DP") if dp["status"] != "decided" or dp.get("pendingSelection")]
    pages = {dp["file"] for dp in points if dp.get("file") and project.exists(dp["file"])}
    manual_pages = {rel for rel in pages if OPTION_PAGE not in project.path(rel).read_text(encoding="utf-8")}
    options = {ref for dp in points if dp.get("file") not in manual_pages for ref in dp["options"]}
    new = [f"{e['id']}: {e['statement']}" for e in project.items("EVD")
           if e.get("createdCycle") == cycle and not e.get("supersededBy")]
    for prefix, fields in READ_FIELDS.items():
        for item in project.items(prefix):
            if (item.get("status") in ("obsolete", "closed") or prefix == "OPT" and item["id"] not in options
                    or prefix == "F" and (item["origin"] == "deterministic" or item["firstSeen"] == cycle
                                          or item["disposition"] not in OPEN_DISPOSITIONS)):
                continue
            values = [v for field in fields for v in (item[field] if isinstance(item.get(field), list) else [item.get(field)])]
            if prefix == "CFL" and item["status"] == "open":  # Who said what and when: the later one can settle it (#702).
                sides = [list(dict.fromkeys(_latest_statement(project, ref) for ref in side)) for side in _conflict_sides(item)]
                values += [_side(project, side) for side in _current_sides(project, {"sides": sides})]
            texts[item["id"]] = " | ".join(filter(None, [*values, (item.get("resolution") or {}).get("note"),
                                                         _stop(item) and f"Before the meeting: {_stop(item)}"]))
    for q in project.items("Q"):
        if not (checkpoint_card(q) or q.get("supersededBy") or q["status"] == "obsolete"):
            answer = answers.get(q["id"])
            texts[q["id"]] = f"{q['title']} " + (f"Answer: {answer}" if answer else f"Open. {q.get('whatWeKnow') or ''}")
            new += [f"{q['id']}: {texts[q['id']]}"] if (
                answer and (q.get("answerEvents") or [{}])[-1].get("cycle") == cycle) else []
    for dp in project.items("DP"):
        selection = dp.get("pendingSelection") or dp.get("selection")
        if selection:
            choice = f"{dp['title']}: {project.item(selection['option'])['name']}"
            texts[dp["id"]] = f"{choice} | {selection.get('reason') or ''}"
            yes = next((s for s in reversed([*dp.get("selectionHistory", []), selection]) if s.get("agreedBy")), None)
            if yes and dp in points:  # Also to an option that was replaced since.
                texts[dp["id"]] += (f" | {yes['agreedBy']['by']} agreed on {yes['agreedBy']['on']}: "
                                    f"{project.item(yes['option'])['name']}")
            new += [f"{dp['id']}: {choice}"] if selection.get("cycle") == cycle else []
    records, pack = {adr["file"]: adr["status"] for adr in project.items("ADR")}, latest_meeting_pack(project)
    meeting = [path.relative_to(project.root).as_posix() for path in sorted(pack.glob("*.md"))] if pack else []
    pages |= {BRIEF, *meeting, *(rel for rel, status in records.items() if status == "proposed")}
    settled = {c["id"] for c in project.items("CFL") if c["status"] == "resolved"} | set(answers)
    for rel in [*sorted(_design_files(project.root)), *meeting]:
        if (Path(rel).suffix not in (".md", ".mmd", ".drawio") or rel.startswith((SOURCE_FILES + "/", "01-Evidence/snapshots/"))
                or records.get(rel, "proposed") != "proposed"):
            continue
        text, key, heading, empty = project.path(rel).read_text(encoding="utf-8"), None, "", {}
        if rel.endswith(".md"):
            text = _authored_text(text, keep_lines=True)
        for number, line in enumerate((_without_earlier(text) if rel == BRIEF else text).splitlines(), 1):
            if rel not in pages:  # Elsewhere only a line that names something settled can be overtaken.
                if named := [m for m in re.finditer(ITEM_ID, line) if m[0] in settled]:
                    texts[f"{rel}:{number}"] = line[max(0, named[0].start() - 150):named[0].end() + 150].strip()
            elif not line.strip() or line.startswith(("#", ">")):
                key, heading = None, line.strip("# ") if line.startswith("#") else heading
            elif line.strip() == NOT_KNOWN:
                empty[f"{rel}:{number}"] = heading
            elif key and len(f"{texts[key]} {line}".split()) <= 60:
                texts[key] += f" / {line.strip()}"
            else:
                key = f"{rel}:{number}"
                texts[key] = line.strip()
        if empty:  # One entry for all empty sections.
            texts[next(iter(empty))] = f"Not yet known: {'; '.join(empty.values())}"
    return new, {key: text for key, text in texts.items() if text.strip()}


def reading(project: Project, results: dict | None = None) -> dict:
    """What the reviewer still has to read against what is new, and what still has to be corrected (#684). A result
    counts for one entry, its wording and the facts known then: a corrected text and a later fact come back."""
    new, texts = _still_valid(project)
    path = project.path(f"{REVIEWS_DIR}/{project.current_cycle()}/reading.json")
    saved = read_json(path) if path.is_file() else {"facts": [], "read": {}}
    facts = list(dict.fromkeys([*saved["facts"], *map(_fingerprint, new)]))
    entries = {key: _fingerprint((key.split(":")[0], text)) for key, text in texts.items()}  # A line may move.
    if results is not None:
        kinds = {"right": list, "changed": dict, "closed": dict}
        if not isinstance(results, dict) or not all(isinstance(value, kinds.get(key, ())) for key, value in results.items()):
            raise WorkbenchError('results have the form {"right": ["ID"], "changed": {"ID": "reason"}, "closed": {"ID": "reason"}}',
                                 EXIT_USAGE)
        given = {str(key): ("right", None) for key in results.get("right", [])}
        given |= {key: (kind, why) for kind in ("changed", "closed") for key, why in results.get(kind, {}).items()}
        if wrong := [f"{key}: not in the list" for key in given if key not in texts] + [
            f"{key}: say what is new and where it stands" for key, (kind, why) in given.items()
            if kind != "right" and not re.search(ITEM_ID, str(why))]:
            raise WorkbenchError("nothing was recorded", EXIT_USAGE, wrong)
        saved["read"] |= {entries[key]: {"key": key, "result": kind, "facts": len(facts)}
                          | ({"reason": why} if why else {}) for key, (kind, why) in given.items()}
        write_json(path, {"facts": facts, "read": saved["read"]})
    known = {key: saved["read"].get(entry, {"facts": 0}) for key, entry in entries.items()} if new else {}
    unread = [key for key, entry in known.items() if entry["facts"] < len(facts) and entry.get("result", "right") == "right"]
    since = facts[min((known[key]["facts"] for key in unread), default=len(facts)):]
    return {"new": [text for text in new if _fingerprint(text) in since], "read": {key: texts[key] for key in unread},
            "correct": {key: f"{e['result']}: {e['reason']}" for key, e in known.items() if e.get("reason")}}


def _wrapped_blocks(text: str) -> Iterator[str]:
    lines: list[str] = []
    quote_depth = 0
    for raw in text.splitlines():
        line = raw.strip()
        quote = re.match(r"(?:>\s*)+", line)
        depth = quote[0].count(">") if quote else 0
        if quote:
            line = line[quote.end():]
        standalone = re.match(r"(?:#{1,6}(?:\s|$)|\||<!--|`{3,}|~{3,}|[-=]+$|"
                              r"(?:-\s*){3,}$|(?:\*\s*){3,}$|(?:_\s*){3,}$)", line)
        if not line or standalone or depth != quote_depth or re.match(r"(?:[-+*]|\d{1,9}[.)])\s+", line):
            if lines:
                yield " ".join(lines)
                lines.clear()
        quote_depth = depth
        if standalone:
            yield line
        elif line:
            lines.append(line)
    if lines:
        yield " ".join(lines)


def _citing_sentences(texts: list[str]) -> Iterator[tuple[str, list[str]]]:
    for text in texts:
        for block in _wrapped_blocks(text):
            # A citation in brackets after the full stop belongs to the sentence before it.
            for sentence in re.split(r"(?<=[.!?])\s+(?![(\[]EVD-)", block):
                refs = sorted(set(re.findall(r"\bEVD-\d{3,}\b", sentence)), key=id_number)
                if refs:
                    yield sentence.strip(" -*|>"), refs


PRODUCT_NAMES = (("apim", "api management"), ("function app", "function"), ("microsoft list", "sharepoint list"))


def _unnamed_products(project: Project, sentence: str, refs: list[str]) -> list[str]:
    """Products in a sentence that none of its evidence names, also not by a shorter or plural name."""
    cited = [item for ref in refs if (item := project.item(ref))]
    said = " ".join(f"{e['statement']} {e.get('sourceTitle') or ''} {e.get('quote') or ''} "
                    f"{_evidence_source_text(project, e)}" for e in cited)
    said = said.casefold()
    products = list(TECHNOLOGY_RE.finditer(sentence))
    # "Azure" in "Azure Logic Apps" is a part of that name.
    products += [m for m in PLATFORM_RE.finditer(sentence)
                 if not any(m.start() < p.end() and p.start() <= m.end() + 1 for p in products)]

    def mentioned(name: str) -> bool:
        short = re.sub(r"^(?:microsoft|m365|azure|ai)\s+(?!lists?\b)(?:365\s+(?=\w))?", "", name.casefold()).removesuffix("s")
        return any(other in said for other in next((group for group in PRODUCT_NAMES if short in group), (short,)))

    return sorted({m[0] for m in products if cited and not m[0].casefold().endswith(" ai") and not mentioned(m[0])})


COMMON_CAPITALIZED = {
    "A", "An", "And", "As", "At", "But", "By", "For", "From", "He", "Her", "His", "I", "If", "In", "It", "Its", "No",
    "Not", "Of", "On", "Or", "Our", "She", "So", "That", "The", "Their", "There", "These", "They", "This", "To",
    "Today", "We", "What", "When", "Where", "Which", "Who", "With", "Yes", "You", "Your", "January", "February",
    "March", "April", "May", "June", "July", "August", "September", "October", "November", "December", "Monday",
    "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"}
NAMED_TERM_RE = re.compile(r"\b[A-Z][A-Za-z0-9&]*(?:[-'][A-Za-z0-9&]+)*\b")


def _original_text(project: Project, item: dict) -> str | None:
    source = project.item(item.get("sourceId") or "") or {}
    for rel in (source.get("location"), item.get("snapshot")):
        if is_project_path(rel) and project.path(rel).is_file() and Path(rel).suffix.lower() in (
                ".md", ".txt", ".csv", ".json", ".vtt", ".html"):
            return project.path(rel).read_text(encoding="utf-8-sig")
    return None


def _quote_matches(project: Project, item: dict) -> bool:
    quote = item.get("quote")
    original = _original_text(project, item)
    return not quote or original is None or " ".join(quote.split()) in " ".join(original.split())


def _evidence_source_text(project: Project, item: dict) -> str:
    original = _original_text(project, item)
    return original if original is not None else item.get("quote") or ""


def _unsupported_terms(statement: str, source_text: str) -> list[str]:
    """Lexical warning only; a named party may be the first word of a sentence."""
    haystack = source_text.lower()
    found: list[str] = []
    for sentence in re.split(r"(?<=[.!?:;])\s+", statement):
        for match in NAMED_TERM_RE.finditer(sentence):
            term = match.group(0)
            if term in COMMON_CAPITALIZED or FULL_ID_RE.match(term) \
                    or re.match(r"^(TOP|[A-Z]{1,4})-\d", term) or len(term) < 2:
                continue
            stem = term[:-2] if term.endswith("'s") else term
            if stem.lower() not in haystack and stem not in found:
                found.append(stem)
    return found


def _meeting(project: Project) -> dict:
    return _display_meeting(project.require_manifest()["state"].get("nextMeeting") or {})


def _display_meeting(meeting: dict) -> dict:
    return {"date": meeting.get("date") or "TBD", "title": meeting.get("title") or "Next meeting",
            **({"details": meeting["details"]} if meeting.get("details") else {})}


def set_meeting(project: Project, date: str | None, title: str | None, details: str | None = None) -> dict:
    """Move the next meeting in the open cycle. An existing pack keeps its pages; its folder gets the new name."""
    with _local_writer(project):
        meeting = _set_meeting(project, date, title, details)
        _name_pack(project)
        return meeting


def _name_pack(project: Project) -> None:
    """Name the meeting folder after its date and title. The record changes between the copy and the clean-up,
    so repeating the command finishes what a locked file stopped."""
    folder = latest_meeting_pack(project)
    if not folder:
        return
    cycle = project.open_cycle()
    entry = project.cycle_record(cycle)
    rel = _pack_rel(read_json(folder / "meeting.json"), cycle, entry["meetingInstance"])
    target = project.path(rel)
    retry = "the date and title are saved, but the meeting folder keeps {}; run the same command again"
    if entry["nextMeetingPack"] != rel:
        try:
            if target.exists():
                _remove_tree(target)
            shutil.copytree(folder, target)
            project.save_cycle_record({**entry, "nextMeetingPack": rel})
        except OSError as exc:
            _discard_folder(target)
            raise WorkbenchError(retry.format("its old name") + f" ({exc.strerror or exc})", EXIT_PARTIAL) from exc
    for old in target.parent.glob(f"*-{cycle}-{entry['meetingInstance'][:12]}"):
        if old != target and (reason := _discard_folder(old)):
            raise WorkbenchError(retry.format(f"a copy with the old name, {old.name}") + f" ({reason})", EXIT_PARTIAL)


def _pack_rel(meeting: dict, cycle: str, instance: str) -> str:
    title = slugify(meeting["title"] or "")[:48] or "meeting"
    return f"09-Meeting-Packs/{meeting['date']}-{title}-{cycle}-{instance[:12]}"


def _pack_ref(ref: str) -> str:
    """The same page of a meeting pack, whatever date and title its folder had when somebody named it."""
    return re.sub(r"^09-Meeting-Packs/[^/]*-(C\d{3,}-[0-9a-f]{12})(?=/|$)", r"09-Meeting-Packs/\1", ref)


def _set_meeting(project: Project, date: str | None, title: str | None, details: str | None) -> dict:
    if not project.open_cycle():
        raise WorkbenchError("set the meeting date, title or details only in an open cycle")
    if project.exists(WORK_MARKER) and read_json(project.path(WORK_MARKER)).get("expectedPublication"):
        raise WorkbenchError("saving this cycle has already begun: finish that save with the same confirmed "
                             "summary, then set the meeting in the next cycle", EXIT_LOCKED)
    manifest = project.require_manifest()
    stored = manifest["state"].get("nextMeeting") or {}
    changes = {}
    if date is not None:
        changes["date"] = date
    if title is not None:
        changes["title"] = " ".join(title.split())
    current = _display_meeting(stored)
    if details is not None or "details" in current and date not in (None, current["date"]):  # Another day, another place.
        changes["details"] = " ".join((details or "").split())
    pack_meeting = {**current, **changes}
    _check_meeting(pack_meeting, current)
    folder = _bound_pack(project)
    meeting = {**stored, **changes}
    manifest["state"]["nextMeeting"] = meeting
    if not folder:
        project.save_manifest(manifest)
        return meeting

    metadata = folder / "meeting.json"
    previous_manifest = project.path(MANIFEST).read_bytes()
    with tempfile.TemporaryDirectory(dir=folder, suffix=".tmp-workbench") as staging:
        staged = Path(staging) / "meeting.json.tmp-workbench"
        write_json(staged, {**read_json(metadata), **pack_meeting})
        project.save_manifest(manifest)
        try:
            os.replace(staged, metadata)
        except OSError as exc:
            try:
                _write_bytes(project.path(MANIFEST), previous_manifest)
            except OSError as restore_error:
                raise WorkbenchError("could not restore the manifest after a meeting pack write failed; "
                                     "retry setting the meeting before continuing", EXIT_PARTIAL) from restore_error
            raise WorkbenchError("could not update the meeting pack; the manifest was restored. "
                                 "Retry the meeting update") from exc
    return meeting


def _check_meeting(meeting: dict, current: dict) -> None:
    """A title that the record already has stays valid, also with unusual spaces."""
    date, title = meeting.get("date"), meeting.get("title")
    if not isinstance(date, str) or (date != "TBD" and not _format_ok(date, "date")):
        raise WorkbenchError("meeting date must be yyyy-mm-dd or TBD")
    if title != current["title"] and (not isinstance(title, str) or not title or title != " ".join(title.split())):
        raise WorkbenchError("meeting title must be one line of text")
    details = meeting.get("details")
    if details is not None and (not isinstance(details, str) or details != " ".join(details.split())):
        raise WorkbenchError("meeting details must be one line of text")


def _take_over_meeting(work: Project, manifest: dict) -> None:
    """The manifest isn't part of a draft, so a date set there arrives only in its `meeting.json`."""
    folder = _bound_pack(work)
    if not folder:
        return
    saved = read_json(folder / "meeting.json")
    meeting = {key: saved.get(key) for key in ("date", "title", "details")}
    stored = manifest["state"].get("nextMeeting") or {}
    current = _display_meeting(stored)
    try:
        _check_meeting(meeting, current)
    except WorkbenchError as exc:
        raise WorkbenchError(f"{folder.name}/meeting.json: {exc}; correct the draft") from exc
    changes = {key: value for key, value in meeting.items() if (value or None) != current.get(key)}
    if not changes:
        return
    manifest["state"]["nextMeeting"] = {**stored, **changes}
    work.save_manifest(manifest)


def meeting_pack(project: Project) -> Path:
    with _local_writer(project):
        return _meeting_pack(project)


def _meeting_pack(project: Project) -> Path:
    cycle = project.open_cycle()
    if not cycle:
        raise WorkbenchError("prepare a meeting pack only in an open cycle")
    current = latest_meeting_pack(project)
    if current:
        return current
    if _bound_pack(project):
        raise WorkbenchError("the bound meeting pack does not match the manifest; retry setting the meeting "
                             "before continuing")
    meeting = _meeting(project)
    if meeting["date"] != "TBD" and not _format_ok(meeting["date"], "date"):
        raise WorkbenchError("meeting date must be yyyy-mm-dd or TBD")
    instance = uuid.uuid4().hex
    rel = _pack_rel(meeting, cycle, instance)
    folder = project.path(rel)
    folder.mkdir(parents=True, exist_ok=False)
    write_json(folder / "meeting.json", {**meeting, "instance": instance, "cycle": cycle})
    outcome = ["# Answers", "", *_banner(project.require_manifest()), "# Decisions", "", "# Actions", ""]
    write_text(folder / "meeting-outcome.md", "\n".join(outcome))
    entry = project.cycle_record(cycle)
    entry.update(nextMeetingPack=rel, meetingInstance=instance, phase="meeting")
    project.save_cycle_record(entry)
    return folder


def latest_meeting_pack(project: Project) -> Path | None:
    folder = _bound_pack(project)
    if folder and project.open_cycle():
        meeting = read_json(folder / "meeting.json")
        if any(meeting.get(k) != v for k, v in _meeting(project).items()):
            return None
    return folder


def _bound_pack(project: Project) -> Path | None:
    """Resolve this cycle's meeting by identity, never newest filename."""
    cycle = project.current_cycle()
    entry = project.cycle_record(cycle) or {}
    rel, instance = entry.get("nextMeetingPack"), entry.get("meetingInstance")
    if not rel or not instance:
        return None
    if not re.fullmatch(rf"09-Meeting-Packs/[\w-]+-{cycle}-{re.escape(instance[:12])}", rel):
        raise WorkbenchError(f"{cycle}: invalid meeting path")
    folder = project.path(rel)
    meta = folder / "meeting.json"
    if not meta.is_file():
        raise WorkbenchError(f"{cycle}: missing meeting identity; recover the pack")
    meeting = read_json(meta)
    if not isinstance(meeting, dict) or meeting.get("cycle") != cycle or meeting.get("instance") != instance:
        raise WorkbenchError(f"{cycle}: meeting instance mismatch")
    return folder


def _finding_key(finding: dict) -> tuple:
    return (finding.get("checkId"), tuple(sorted(map(_pack_ref, finding.get("affectedArtifacts", [])))),
            tuple(sorted(map(_pack_ref, finding.get("evidence", [])))))


DETERMINISTIC_CHECKS = frozenset("EV-01 EV-03 EV-04 EV-05 EV-06 CV-01 CV-02 CV-03 CS-02 CS-03 "
                                 "DQ-01 DQ-03 DQ-04 DQ-08 QQ-01 QQ-03 MP-01 PR-01 PR-02".split())


def _candidate_id(candidate: dict) -> str:
    return candidate["checkId"] + ":" + ",".join(candidate["evidence"])


def _baseline_checks(base: Project) -> dict[str, dict]:
    """Check committed registers before discovery can repair them, without reading source documents."""
    if base.require_manifest()["state"]["currentCycle"] == "C000":
        return {}
    disposed = {_finding_key(f) for f in base.items("F") if f.get("origin") == "deterministic"
                and f["disposition"] not in ("open", "resolved")}
    return {_candidate_id(f): f for f in deterministic_checks(base, registers_only=True)
            if f["severity"] in ROUTABLE_SEVERITIES and _finding_key(f) not in disposed}


def _check_baseline(base: Project, work: Project, first: dict, *, final: bool = False) -> None:
    required = _baseline_checks(base)
    if not required:
        return
    detected = {key: fid for fid, key in first.get("detected", {}).items() if fid in first["findings"]}
    current = {_finding_key(f) for f in deterministic_checks(work, registers_only=True)}
    settled = {s["id"] for s in auto_resolutions(work, first["cycle"])} if final else set()
    for key, candidate in required.items():
        if first.get("exclusions", {}).get(key, "").strip():
            continue
        fid = detected.get(key)
        finding = work.item(fid) if fid else None
        if (not finding or finding.get("origin") != "deterministic"
                or _finding_key(finding) != _finding_key(candidate)
                or any(finding[k] != candidate[k] for k in ("type", "severity", "suggestedRoute"))):
            raise WorkbenchError(f"baseline finding {key} missing from round one; review the original "
                                 "registers before repairs, never backfill a reviewed round")
        if candidate["checkId"] == "QQ-01":
            ref = candidate["evidence"][0]
            if first.get("items", {}).get(ref) != _item_digest(base, ref):
                raise WorkbenchError(f"baseline question {key} changed before the first review")
        if (final and candidate["severity"] != "blocking" and _finding_key(candidate) not in current
                and finding["disposition"] in ("open", "resolved") and fid not in settled):
            raise WorkbenchError(f"baseline finding {key} needs re-review and settlement after repair")


def record_checks(project: Project, found: list[dict], exclude: list[str] | None = None) -> dict:
    """Merge deterministic findings into findings.json with stable IDs: a known
    finding gets a new lastSeen, a resolved one is reopened with history, a new
    one gets the next F-###. Dispositions are never changed here."""
    cycle = project.current_cycle()
    rel = PREFIX_REGISTER["F"]
    existing = {_finding_key(f): f for f in project.items("F") if f.get("origin") == "deterministic"}
    exclusions = {}
    candidates = {_candidate_id(f): f for f in found}
    for value in exclude or []:
        key, _, reason = value.partition("=")
        if key not in candidates or not reason.strip() or _finding_key(candidates[key]) in existing:
            raise WorkbenchError("exclude only a new candidate with CHECK:REF[,REF]=reason", EXIT_USAGE)
        exclusions[key] = reason.strip()
    exclusion_path = project.path(f"{REVIEWS_DIR}/{cycle}/exclusions.json")
    if exclusions or exclusion_path.exists():
        write_json(exclusion_path, exclusions)
    created, reopened, seen = [], [], []
    for candidate in found:
        if _candidate_id(candidate) in exclusions:
            continue
        key = _finding_key(candidate)
        match = existing.get(key)
        if match:
            match["lastSeen"] = cycle
            if match.get("disposition") in (*OPEN_DISPOSITIONS, "resolved"):
                # A person's decision is bound to the words it was made on.
                match.update({key: candidate[key] for key in ("description", "consequence", "suggestedQuestion")})
            if match.get("disposition") == "resolved":
                match["disposition"] = "open"
                match.setdefault("history", []).append(history_entry(cycle, "reopened: detected again",
                                                                     "arch-review"))
                reopened.append(match["id"])
            touch(match, cycle)
            seen.append(match["id"])
            continue
        item = {**candidate, "origin": "deterministic", "cycle": cycle, "disposition": "open",
                "dispositionBy": None, "dispositionNote": None,
                "firstSeen": cycle, "lastSeen": cycle}
        identifier = _add_item(project, "F", item, cycle)
        existing[key] = project.item(identifier) or item
        created.append(identifier)
        seen.append(identifier)
    project.save_register(rel)
    return {"cycle": cycle, "created": created, "reopened": reopened, "stillOpen": sorted(set(seen) - set(created)),
            "noLongerDetected": undetected_findings(project), "excluded": exclusions}


def undetected_findings(project: Project) -> list[str]:
    """Open findings from deterministic checks that the checks no longer raise."""
    current = {_finding_key(f) for f in deterministic_checks(project)}
    return [f["id"] for f in open_findings(project) if f.get("origin") == "deterministic"
            and _finding_key(f) not in current]


def _current_page(project: Project, ref: str) -> bool:
    name = ref.rpartition("/")[2]
    if not ref.startswith("09-Meeting-Packs/") or name not in ("agenda.md", "question-sheet.md"):
        return False
    pack = latest_meeting_pack(project)
    return bool(pack and _pack_ref(ref) == _pack_ref((pack / name).relative_to(project.root).as_posix()))


def _resolution_content(project: Project, identifier: str) -> dict:
    if _current_page(project, identifier):
        path = latest_meeting_pack(project) / identifier.rpartition("/")[2]
        if not path.is_file() or path.resolve() != project.root.resolve() / path.relative_to(project.root):
            raise WorkbenchError("missing or redirected resolving question sheet or agenda")
        # Generated counts and prompts are checked separately; they cannot prove a prose fix.
        authored = _authored_text(path.read_text(encoding="utf-8"))
        rows = {}
        for line in authored.splitlines():
            question = re.search(r"\bQ-\d+\b", line)
            rows.setdefault(question[0] if question else "other", []).append(line)
        return rows
    if identifier == BRIEF:
        if not project.path(BRIEF).is_file():
            raise WorkbenchError("missing resolving architecture brief")
        text = project.path(BRIEF).read_text(encoding="utf-8")
        return {str(n): section for n, section in enumerate(re.split(r"(?m)(?=^## )", text))}
    item = project.item(identifier)
    if not item:
        raise WorkbenchError(f"unknown resolving ID {identifier}")
    content = {k: v for k, v in item.items() if k not in ("updatedAt", "updatedCycle", "history")}
    path = item.get("file") or item.get("source")
    if is_project_path(path) and project.path(path).is_file():
        content["fileDigest"] = _shared_digest(project.path(path))
    return content


def _item_digest(project: Project, identifier: str) -> str:
    return _fingerprint(_resolution_content(project, identifier))


def _finding_inputs(project: Project, finding: dict) -> set[str]:
    sources = {diagram["source"]: diagram["id"] for diagram in project.items("DIA")}
    return {sources.get(ref, ref) for ref in finding["affectedArtifacts"] + finding["evidence"]
            if ref in sources or ref == BRIEF or _current_page(project, ref) or project.item(ref)}


def _rechecks(project: Project, history: list[dict]) -> dict[str, list[str]]:
    required = {}
    floor = read_json(project.path(WORK_MARKER)).get("reviewFloor", 0) if project.exists(WORK_MARKER) else 0
    latest = history[-1].get("items", {}) if history else {}
    for revision in history:
        for fid, refs in revision.get("resolutionRefs", {}).items():
            if fid not in revision.get("noLongerDetected", []):
                continue
            finding = project.item(fid) or {}
            if finding.get("dispositionBy") != AUTO_RESOLVER:
                continue
            tracked = set(refs) | _finding_inputs(project, finding)
            staged = revision["iteration"] <= floor and not any(fid in r.get("rechecked", []) for r in history[floor:])
            changed = sorted(ref for ref in tracked if staged or _item_digest(project, ref) != latest.get(ref))
            if changed:
                required[fid] = changed
    return required


def _check_resolution(project: Project, review: dict, finding_id: str, hits: set,
                      later: tuple[dict, ...] = ()) -> None:
    finding = project.item(finding_id)
    if not finding or _finding_key(finding) in hits:
        raise WorkbenchError(f"{finding_id}: unknown or still detected; fix it before re-review")
    history = review.get("priorReviews", [])
    prior = next((r for r in reversed(history) if finding_id in r["findings"]), None)
    # An earlier cycle's judgement is read again: what settled it can be older than this cycle's reviews (#684).
    earlier = finding.get("origin") != "deterministic" and finding["firstSeen"] != review["cycle"]
    if not earlier and not prior or prior and not 0 < prior["iteration"] < review["iteration"]:
        raise WorkbenchError(f"{finding_id}: re-review requires an earlier review that raised it")
    if finding.get("origin") == "deterministic":
        # The saved record shows an earlier cycle's finding. `_check_baseline` covers what the first review left out.
        if (finding.get("checkId") not in DETERMINISTIC_CHECKS
                or finding.get("firstSeen") == review["cycle"]
                and prior.get("detected", {}).get(finding_id) != _candidate_id(finding)):
            raise WorkbenchError(f"{finding_id}: no matching deterministic detection in the earlier review")
        return
    refs = review.get("resolutionRefs", {}).get(finding_id) or []
    if not refs:
        raise WorkbenchError(f"{finding_id}: a judgement finding needs resolving IDs")
    inputs, prior = _finding_inputs(project, finding), prior or {}
    for ref in inputs - set(refs):
        digest = review.get("items", {}).get(ref)
        for revision in later:
            current = revision.get("items", {}).get(ref)
            if current != digest and finding_id not in revision.get("rechecked", []):
                raise WorkbenchError(f"{finding_id}: recheck changed finding input {ref}")
            digest = current
        if digest != _item_digest(project, ref):
            raise WorkbenchError(f"{finding_id}: {ref} changed without a matching review")
    items = {ref: project.item(ref) or {} for ref in refs}
    unrelated = [ref for ref, item in items.items() if ref not in inputs and item.get("raisedBy") != finding_id
                 and not set(_refs(item)).intersection(finding["affectedArtifacts"] + finding["evidence"])
                 and not (earlier and review["cycle"] == (item.get("createdCycle") if ref.startswith("EVD-") else
                                                          (item.get("answerEvents") or [{}])[-1].get("cycle")))]
    # A new fact or answer can settle an earlier finding, and the reason may name more than that.
    if unrelated and (not earlier or len(unrelated) == len(items)):
        raise WorkbenchError(f"{finding_id}: unrelated resolving ID {unrelated[0]}")
    for ref, item in items.items():
        digest = review.get("items", {}).get(ref)
        if not digest or not earlier and (ref not in prior.get("items", {}) and item.get("raisedBy") != finding_id
                                          or prior.get("items", {}).get(ref) == digest):
            raise WorkbenchError(f"{finding_id}: {ref} needs a verified change since the earlier review")
        for revision in later:
            current = revision.get("items", {}).get(ref)
            if current != digest:
                if not current or finding_id not in revision.get("rechecked", []):
                    raise WorkbenchError(f"{finding_id}: recheck changed settlement evidence {ref}")
                old = prior.get("fieldDigests", {}).get(ref, {})
                fixed = review.get("fieldDigests", {}).get(ref, {})
                fields = revision.get("fieldDigests", {}).get(ref, {})
                changed = {key for key in old.keys() | fixed.keys() if old.get(key) != fixed.get(key)}
                if not earlier and not changed or changed and all(fields.get(key) == old.get(key) for key in changed):
                    raise WorkbenchError(f"{finding_id}: {ref} reverted the reviewed correction")
                digest = current
        if digest != _item_digest(project, ref):
            raise WorkbenchError(f"{finding_id}: {ref} changed without a matching review")


def settle_findings(project: Project) -> dict:
    """D1 (design v3, gap 8): after a review iteration, the orchestrator (never the
    reviewer) marks the major, minor, and observation findings the re-review no
    longer detects as resolved, with "resolved by re-review". Blocking findings
    still need a person (CP6); they're returned for the disposition question."""
    cycle = project.current_cycle()
    path = project.path(f"{REVIEWS_DIR}/{cycle}/review.json")
    if not path.exists():
        raise WorkbenchError(f"no review in {cycle} yet: run arch-review first")
    review = read_json(path)
    iteration = review.get("iteration") if isinstance(review, dict) else None
    resolution_refs = (review.get("resolutionRefs") or {}) if isinstance(review, dict) else {}
    hits = {_finding_key(f) for f in deterministic_checks(project)}
    for finding_id in review.get("noLongerDetected", []):
        _check_resolution(project, review, finding_id, hits)
    history = _verify_rounds(project, review)
    _check_review_inputs(project, review)
    _check_settlements(project, history, hits)
    resolved, needs_person = [], []
    for finding_id in (review.get("noLongerDetected", []) if isinstance(review, dict) else []):
        finding = project.item(finding_id)
        if not finding or finding.get("disposition") != "open":
            continue
        if finding.get("severity") == "blocking":
            needs_person.append(finding_id)
            continue
        refs = resolution_refs.get(finding_id, [])
        note = f"resolved by re-review {cycle} (iteration {iteration}): no longer detected" + \
            (f"; resolved by {', '.join(refs)}" if refs else "")
        finding["disposition"] = "resolved"
        finding["dispositionBy"] = AUTO_RESOLVER
        finding["dispositionNote"] = note
        if refs and project.item(refs[0]):
            finding["dispositionRef"] = refs[0]
        finding.setdefault("history", []).append({**history_entry(cycle, note, AUTO_RESOLVER),
                                                  "iteration": iteration, "reviewDigest": _digest(path)})
        touch(finding, cycle)
        resolved.append(finding_id)
    if resolved:
        project.save_register(PREFIX_REGISTER["F"])
    return {"cycle": cycle, "iteration": iteration, "autoResolved": resolved, "needsPerson": needs_person,
            "message": ("Ask the finding-disposition question (CP6) for each blocking finding in needsPerson; "
                        "a person confirms it resolved.") if needs_person else "No blocking finding to confirm."}


def auto_resolutions(project: Project, cycle: str) -> list[dict]:
    """Findings the orchestrator resolved by re-review in this cycle (listed at CP8)."""
    found = []
    for finding in project.items("F"):
        for entry in finding.get("history", []):
            if entry.get("cycle") == cycle and entry.get("by") == AUTO_RESOLVER and \
                    entry.get("change", "").startswith("resolved by re-review"):
                found.append({"id": finding["id"], "severity": finding.get("severity"),
                              "description": finding.get("description"), "note": entry["change"]})
                break
    return found


def review_outcome(project: Project, iteration: int | None = None, exclude: set[str] | frozenset = frozenset()) -> dict:
    """The review outcome (§18.6, precedence fixed in design v3): what blocks
    progress first. `iteration` is the review iteration being decided (default:
    the next one); `exclude` holds non-blocking findings the re-review no longer
    detects, which the orchestrator settles."""
    iteration = iteration if iteration is not None else review_iterations(project) + 1
    required = [MANIFEST, PREFIX_REGISTER["Q"], PREFIX_REGISTER["EVD"], PREFIX_REGISTER["TOP"]]
    missing = [rel for rel in required if not project.exists(rel)]
    if missing:
        return {"outcome": "blocked-missing-evidence", "reason": f"missing {', '.join(missing)}"}
    below = [t["id"] for t in applicable_core(project) if level_num(t.get("level")) < 1]
    if below:
        return {"outcome": "discovery-incomplete", "reason": f"core topics below L1: {', '.join(below)}"}
    blocking = open_findings(project, ("blocking",))
    majors = [f for f in open_findings(project, ("major",)) if f["id"] not in exclude]
    if blocking or (majors and iteration < review_limit(project)):
        routes = route_plan(project, exclude)["routes"]
        return {"outcome": "return-to-stage", "reason": "routable blocking or major findings", "routes": routes}
    if MATURITY.index(compute_maturity(project)["maturity"]) >= 3:
        return {"outcome": "ready-to-proceed-with-conditions", "reason": "M3 criteria met"}
    complete = [dp["id"] for dp in project.items("DP") if _ready_for_decision(project, dp)
                and len(dp.get("options", [])) == 3 and dp.get("criteria")]
    if complete:
        return {"outcome": "ready-for-decision-review",
                "reason": f"decision points with complete options and criteria: {', '.join(complete)}"}
    return {"outcome": "ready-for-customer-validation",
            "reason": "no blocking findings" + (f"; {len(majors)} major finding(s) must be on the agenda"
                                                if majors else "")}


def _disposition_digest(project: Project, finding: dict) -> str:
    risk = project.item(finding.get("dispositionRef") or "") if finding["disposition"] == "accepted-risk" else None
    return _fingerprint([finding["id"], finding["disposition"], finding.get("dispositionBy"),
                         finding.get("dispositionNote"), finding.get("dispositionRef"), risk])


def _reviewed_finding(finding: dict) -> dict:
    return {k: v for k, v in finding.items() if k not in (
        "updatedAt", "updatedCycle", "history", "disposition", "dispositionNote", "dispositionRef", "dispositionBy")}


def _finding_answers(review: dict, fid: str) -> tuple[tuple[str, str, str], ...]:
    if fid in review.get("noLongerDetected", []):
        return RESOLVED_ANSWERS
    return tuple((*answer, meaning) for answer, meaning in zip(VARIANTS["finding-disposition"],
                                                               CONSEQUENCES["finding-disposition"]))


def _cp6_context(project: Project, fid: str | None) -> dict:
    """What binds the card to the current review, with the answers that fit it."""
    cycle = project.open_cycle()
    finding = project.item(fid or "") or {}
    review = latest_review(project)
    if (not cycle or not review or review["cycle"] != cycle or fid not in review["findings"]
            or finding.get("severity") != "blocking" or finding.get("disposition") != "open"):
        raise WorkbenchError("CP6 requires an open blocker in the current review")
    _verify_rounds(project, review)
    _check_review_inputs(project, review)
    digest = _fingerprint(_reviewed_finding(finding))
    if digest != review.get("findingDigests", {}).get(fid):
        raise WorkbenchError("CP6 finding changed since review")
    answers = [{"code": code, "label": label, "consequence": meaning}
               for code, label, meaning in _finding_answers(review, fid)]
    return {"options": normalize_question({"forward": answers})["options"],
            "findingDigest": digest, "reviewIteration": review["iteration"],
            "reviewDigest": _digest(project.path(f"{REVIEWS_DIR}/{cycle}/review.json"))}


def _cp6_response(project: Project, card: dict, fid: str, cycle: str) -> tuple[dict, dict]:
    event = _matching_answer(card) or _cp6_proposal(card) or {}
    iteration = card.get("reviewIteration")
    if (not fid or prefix_of(fid) != "F" or card.get("variant") != "finding-disposition" or card.get("ref") != fid
            or card.get("askedBecause") != "checkpoint (finding-disposition)"
            or card.get("askedInCycle") != cycle or event.get("cycle") != cycle
            or event.get("responseSource") not in ("human", "scripted")
            or event.get("cardDigest") != _card_digest(card) or card.get("pendingCard") != event["cardDigest"]
            or not isinstance(event.get("at"), str) or not _format_ok(event["at"], "date-time")
            or type(iteration) is not int or iteration < 1):
        raise WorkbenchError(f"CP6 {fid}: missing or mismatched prompted answer")
    if event["responseSource"] == "scripted" and not _is_test_project(project):
        raise WorkbenchError(f"CP6 {fid}: scripted response outside a test record")
    path = _round_folder(project, cycle, iteration) / "review.json"
    if (not path.is_file() or event.get("reviewDigest") != card.get("reviewDigest")
            or card["reviewDigest"] != _digest(path)):
        raise WorkbenchError(f"CP6 {fid}: missing or mismatched review evidence")
    revision = read_json(path)
    if (schemas().validate(revision, "finding", "review") or revision["cycle"] != cycle
            or revision["iteration"] != iteration or not revision.get("reviewedAt")
            or fid not in revision["findings"] or not event.get("findingDigest")
            or event["findingDigest"] != card.get("findingDigest")
            or event["findingDigest"] != revision.get("findingDigests", {}).get(fid)
            or parse_ts(event["at"]) < parse_ts(revision["reviewedAt"])):
        raise WorkbenchError(f"CP6 {fid}: answer does not match the reviewed subject")
    if event["pos"] in (2, 3, 4):
        row = card["options"][event["pos"] - 1]
        # Earlier builds showed the answers for an unresolved finding on every card.
        offered = {answers[event["pos"] - 2][:2] for answers in (_finding_answers(revision, fid), _finding_answers({}, fid))}
        if ((row.get("code"), row["label"]) not in offered or event["text"] != row["label"]
                or not is_named_person(event.get("by")) or event["by"].strip().casefold() == PROCESS_ROLE.casefold()):
            raise WorkbenchError(f"CP6 {fid}: answer differs from the displayed disposition or lacks an actor")
    return event, revision


def _cp6_answer(card: dict, event: dict, revision: dict) -> str | None:
    """What the person chose, by code. A plain yes in words counts only for a finding that the review no longer raises."""
    if event["pos"] in (2, 3, 4):
        return card["options"][event["pos"] - 1]["code"]
    words = (event.get("text") or "").strip().rstrip(".!")
    if (event["pos"] == 6 and event.get("classification") == "direct" and RESOLVED_WORDS_RE.fullmatch(words)
            and card["ref"] in revision.get("noLongerDetected", [])
            and all(ref == card["ref"] for ref in re.findall(ITEM_ID, words.upper()))):
        return "resolved"
    return None


def _cp6_binding(project: Project, card: dict, fid: str, by: str, decision: str, ref: str | None) -> dict:
    event, revision = _cp6_response(project, card, fid, project.current_cycle())
    if (card["status"] != "answered" or card.get("supersededBy") or event["by"] != by
            or not is_named_person(by) or by.strip().casefold() == PROCESS_ROLE.casefold()):
        raise WorkbenchError(f"CP6 {fid}: the named actor must match the answer")
    expected = {"fix-now": "open", "accept-risk": "accepted-risk", "defer": "deferred",
                "resolved": "resolved"}.get(_cp6_answer(card, event, revision))
    if not expected and event["pos"] == 6 and event.get("classification") == "direct" and ref and project.item(ref):
        if (event.get("text") or "").strip().casefold() == f"convert {fid} to {ref}".casefold():
            expected = {"Q": "converted-question", "SPK": "converted-spike"}.get(prefix_of(ref))
    if expected != decision:
        raise WorkbenchError(f"CP6 {fid}: disposition does not match the prompted answer")
    return {"question": card["id"], "answerEvent": event["id"], "responseSource": event["responseSource"],
            "reviewDigest": event["reviewDigest"], "findingDigest": event["findingDigest"],
            "cardDigest": event["cardDigest"], "reviewIteration": card["reviewIteration"]}


def _check_cp6(project: Project, entry: dict) -> list[str]:
    scripted, used = set(), set()
    cycle, approved = entry["id"], {a.get("question") for a in entry["approvals"]}
    for card in project.items("Q"):
        if (card.get("variant") == "finding-disposition" and card.get("askedInCycle") == cycle
                and (card.get("status") not in ("open", "asked", "explained") or _cp6_proposal(card))):
            event, revision = _cp6_response(project, card, card.get("ref"), cycle)
            # A scripted fix route without an approval lasts until this card is answered or replaced.
            if (event["responseSource"] == "scripted" and _cp6_answer(card, event, revision) == "fix-now"
                    and card["id"] not in approved
                    and (_cp6_proposal(card) or card.get("status") == "answered") and not card.get("supersededBy")):
                scripted.add(card["ref"])
    latest = {}
    for approval in entry["approvals"]:
        if approval["checkpoint"] != "CP6":
            continue
        refs = approval["refs"]
        fid = refs[0]
        latest[fid] = approval
        finding = project.item(fid)
        card = project.item(approval.get("question") or "") or {}
        binding = _cp6_binding(project, card, fid, approval["by"], approval["decision"],
                               refs[1] if len(refs) == 2 else None)
        if (any(approval.get(k) != v for k, v in binding.items()) or binding["answerEvent"] in used
                or parse_ts(approval["at"]) < parse_ts(card["answer"]["at"])):
            raise WorkbenchError(f"CP6 {fid}: missing, reused or mismatched answer binding")
        used.add(binding["answerEvent"])
        if approval["decision"] == "open" and (refs != [fid] or not approval.get("subjectDigest")):
            raise WorkbenchError(f"CP6 {fid}: invalid fix-now route")
    for fid, approval in latest.items():
        finding = project.item(fid)
        if (approval["decision"] != finding.get("disposition")
                or approval["by"] != finding.get("dispositionBy")
                or (approval["decision"] != "open" and approval["findingDigest"] != _fingerprint(_reviewed_finding(finding)))
                or approval["refs"] != [fid] + ([finding["dispositionRef"]] if finding.get("dispositionRef") else [])
                or approval.get("subjectDigest") != _disposition_digest(project, finding)):
            raise WorkbenchError(f"CP6 {fid}: changed disposition or supporting record")
    return sorted(scripted)


def dispose_finding(project: Project, finding_id: str, disposition: str, by: str, note: str | None,
                    ref: str | None, owner: str | None, until: str | None) -> dict:
    """CP6: a person decides a finding's disposition. The reviewer never does."""
    finding = project.item(finding_id)
    if finding is None or prefix_of(finding_id) != "F":
        raise WorkbenchError(f"unknown finding {finding_id}", EXIT_USAGE)
    if not is_named_person(by):
        raise WorkbenchError("a person decides a finding's disposition, never the reviewer (CP6)")
    allowed = ("open", "resolved", "accepted-risk", "deferred", "converted-question", "converted-spike")
    if disposition not in allowed:
        raise WorkbenchError(f"disposition must be one of {', '.join(allowed)}", EXIT_USAGE)
    if disposition == "deferred" and not (owner and owner.strip() and until and CYCLE_RE.fullmatch(until)
                                         and cycle_number(until) > cycle_number(project.current_cycle())):
        raise WorkbenchError("deferring needs an owner and a future cycle (--owner, --until)")
    if ref and disposition not in ("converted-question", "converted-spike"):
        raise WorkbenchError("only a conversion takes an explicit --ref")
    if disposition == "converted-question" and prefix_of(ref or "") != "Q":
        raise WorkbenchError("converting to a question needs --ref Q-###")
    if disposition == "converted-spike" and prefix_of(ref or "") != "SPK":
        raise WorkbenchError("converting to a spike needs --ref SPK-###")
    cycle = project.current_cycle()
    binding = None
    if finding.get("severity") == "blocking":
        context = _cp6_context(project, finding_id)
        card = next((q for q in reversed(project.items("Q")) if q.get("variant") == "finding-disposition"
                     and q.get("ref") == finding_id and q.get("askedInCycle") == cycle), {})
        if any(card.get(k) != v for k, v in context.items()):
            raise WorkbenchError(f"CP6 {finding_id}: ask for this finding and current review first")
        event, revision = _cp6_response(project, card, finding_id, cycle)
        if (_cp6_proposal(card) and disposition == "open" and event["by"] == by
                and _cp6_answer(card, event, revision) == "fix-now"):
            return {"finding": finding_id, "disposition": "open", "scripted": True, "risk": None, "approval": None}
        binding = _cp6_binding(project, card, finding_id, by, disposition, ref)
        if any(a.get("answerEvent") == binding["answerEvent"] for a in approvals_for(project, "CP6", finding_id)):
            raise WorkbenchError("CP6 answer already used")
    created = None
    if disposition == "accepted-risk":
        created = _add_item(project, "RSK", {
            "description": f"Accepted finding {finding_id}: {finding['description']}",
            "likelihood": "medium", "impact": "high" if finding.get("severity") == "blocking" else "medium",
            "mitigation": note, "owner": by, "status": "accepted",
            "acceptedBy": {"by": by, "at": iso(now_utc()), "cycle": cycle}}, cycle)
        ref = created
    before = finding.get("disposition")
    finding["disposition"] = disposition
    finding["dispositionBy"] = by
    finding["dispositionNote"] = note if disposition != "deferred" else f"{owner} by {until}: {note or ''}".strip()
    finding["dispositionRef"] = ref
    finding.setdefault("history", []).append(history_entry(cycle, f"disposition {before} -> {disposition}", by))
    touch(finding, cycle)
    project.save_register(PREFIX_REGISTER["F"])
    approval = None
    if finding.get("severity") == "blocking" and project.open_cycle():
        approval = record_approval(project, "CP6", by, disposition, [finding_id] + ([ref] if ref else []),
                                   cp6_event=binding)
    return {"finding": finding_id, "disposition": disposition, "risk": created, "approval": approval}


# ---------------------------------------------------------------------------
# Opt-in gates (§17, §19) and result envelopes (§8.10, §4.3)
# ---------------------------------------------------------------------------

OPTIONAL_DECISIONS = {"CP4": ("plan and timebox approved", "plan approved"),
                      "CP7a": ("storyboard approved",), "CP7b": ("final media approved", "media approved")}


def _subject_digest(project: Project, checkpoint: str, item: dict, *, media: dict | None = None) -> str:
    if checkpoint == "CP4":
        fields = ("id", "question", "gateQuestion", "timeboxHours", "environment", "dataPolicy", "plan",
                  "decisionPoints", "adrs")
        path = project.path(item.get("plan") or "")
    else:
        fields = ("id", "type", "intent", "audience", "dataPolicy", "requestedBy", "designVersion")
        folder = _demo_dir(project, item["id"])
        path = folder / "storyboard.md" if folder else None
    if not path or not path.is_file():
        raise WorkbenchError(f"{checkpoint} needs the actual plan or storyboard")
    subject = {key: item.get(key) for key in fields}
    subject["content"] = _digest(path)
    if checkpoint == "CP7b":
        subject["prototypeLink"] = item.get("prototypeLink")
        subject["assets"] = media if media is not None else _media_manifest(project, item)
    return hashlib.sha256(json.dumps(subject, sort_keys=True).encode()).hexdigest()


def _media_manifest(project: Project, demo: dict, *, staged: bool = False, published: bool = False) -> dict:
    folder = _demo_dir(project, demo["id"])
    if not folder or not (folder / "disclosures.md").is_file():
        raise WorkbenchError("CP7b requires the reviewed disclosures")
    text = (folder / "disclosures.md").read_text(encoding="utf-8").casefold()
    if any(section.casefold() not in text for section in DEMO_DISCLOSURES):
        raise WorkbenchError("CP7b disclosures are incomplete")
    assets = demo.get("media") or []
    media = folder / "media"
    preview = project.root / ".workbench-preview" / demo["id"]
    names = {Path(rel).name for rel in assets}
    if (not names or len(names) != len(assets)
            or any((media / Path(rel).name).relative_to(project.root).as_posix() != rel for rel in assets)):
        raise WorkbenchError("CP7b needs distinct file paths under this demo's media/ folder")
    hashes = {}
    for directory, required in ((preview, staged), (media, published)):
        if not directory.is_dir() and not required:
            continue
        if not directory.is_dir() or directory.resolve() != project.root.resolve() / directory.relative_to(project.root):
            raise WorkbenchError("missing or redirected CP7b media folder")
        files = list(directory.iterdir())
        if staged and directory == media and files:
            raise WorkbenchError("keep final media private in staging until CP7b")
        if not files and not required:
            continue
        if (any(not p.is_file() or p.is_symlink() or not p.stat().st_size for p in files)
                or {p.name for p in files} != names):
            raise WorkbenchError("CP7b asset list differs from the reviewed file set")
        actual = {p.name: _digest(p) for p in files}
        if hashes and actual != hashes:
            raise WorkbenchError("published bytes differ from the staged media")
        hashes, shared = actual, {p.name: _shared_digest(p) for p in files}
    if not hashes:
        raise WorkbenchError("CP7b requires actual media, not just a list")
    return {"files": shared, "paths": assets, "disclosures": _digest(folder / "disclosures.md")}


def _optional_approved(project: Project, item: dict, checkpoint: str, field: str) -> bool:
    approval = item.get(field) or {}
    entries = approvals_for(project, checkpoint, item["id"])
    if not entries or not approval.get("cycle") or not is_named_person(approval.get("by")):
        return False
    last = entries[-1]
    if (last["decision"].lower() not in OPTIONAL_DECISIONS[checkpoint] or last.get("refs") != [item["id"]]
            or not _approved(project, checkpoint, item["id"], approval.get("by"), last["decision"], approval["cycle"])):
        return False
    try:
        if checkpoint == "CP7b" and last.get("approvedMedia") != _media_manifest(project, item):
            return False
        return last.get("subjectDigest") == _subject_digest(project, checkpoint, item)
    except WorkbenchError:
        return False


def _clearly_requested(question: dict) -> bool:
    """Answered with a person's own request. An import copies the registers, so the gates check the words again."""
    event = (question.get("answerEvents") or [{}])[-1]
    return (question.get("askedBecause") == FROM_REQUEST and bool((event.get("quote") or "").strip())
            and event.get("responseSource") in ("human", "scripted")
            and not event.get("transfer") and not event.get("respondedAt"))


def _opted_in(project: Project, item: dict, question: dict | None, variant: str, positions: tuple[int, ...]) -> bool:
    if (not question or question.get("status") != "answered" or question.get("variant") != variant
            or not answered(project, question["id"])):
        return False
    if (not (question.get("askedBecause") == f"checkpoint ({variant})" or _clearly_requested(question))
            or not question.get("askedInCycle")
            or question["answer"]["pos"] not in positions or question.get("ref") not in (None, item.get("id"))):
        return False
    if variant == "demo":
        request = item["requestedBy"]
        if request.get("by") != question["answer"]["by"] or request.get("cycle") != question["askedInCycle"]:
            return False
        others = [d for d in project.items("DEM") if d["requestedBy"]["question"] == question["id"]]
    else:
        others = [s for s in project.items("SPK") if s.get("gateQuestion") == question["id"]]
    return (question["askedInCycle"] == item.get("createdCycle", project.current_cycle())
            and all(other["id"] == item.get("id") for other in others))


def _switched_off(name: str) -> str:
    return (f"{OPTIONAL_WORK[name]} are off in this project. They can be switched on at the start of the next cycle "
            f"(`cycle start --enable {name}`)")


def _enabled(entry: dict) -> list[str]:
    """What the start of this cycle switched on. A draft can be written by hand, so its entry is checked here."""
    names = entry.get("enabled", [])
    if not isinstance(names, list) or any(names.count(name) != 1 or name not in list(OPTIONAL_WORK) for name in names):
        raise WorkbenchError("`enabled` in cycle.json is a list of spike and demo, each at most once")
    return names


def _switch_on(manifest: dict, names: list[str]) -> None:
    for name in names:
        manifest["capabilities"][name]["enabled"] = True


def spike_gate(project: Project, spike_id: str, *, completed: bool = False) -> dict:
    """CT-08: a spike runs only with spikes enabled, choice 3 of the spike
    question, and an approved plan and timebox (CP4)."""
    manifest = project.require_manifest()
    spike = project.item(spike_id)
    if spike is None or prefix_of(spike_id) != "SPK":
        raise WorkbenchError(f"unknown spike {spike_id}", EXIT_USAGE)
    reasons = []
    capability = manifest["capabilities"]["spike"]
    if not capability.get("enabled"):
        reasons.append(_switched_off("spike"))
    question = project.item(spike.get("gateQuestion") or "")
    if not _opted_in(project, spike, question, "spike", (3,)):
        reasons.append("the person hasn't chosen 'Run a short technical spike' (choice 3 of the spike question)")
    if spike.get("status") not in (("approved", "running", "closed") if completed else ("approved", "running")):
        reasons.append("the spike is not approved to run")
    if not _optional_approved(project, spike, "CP4", "approval"):
        reasons.append("missing named CP4 approval for this exact plan and timebox")
    limit = capability.get("maxTimeboxHours", 16)
    if float(spike.get("timeboxHours", 0)) > float(limit):
        reasons.append(f"timebox {spike.get('timeboxHours')}h exceeds the manifest's {limit}h")
    if spike.get("dataPolicy") == "customer-data-approved" and not manifest["governance"]["customerDataInSpikes"]:
        reasons.append("customer data isn't allowed in spikes (governance.customerDataInSpikes = false)")
    if not spike.get("plan") or not project.exists(spike["plan"]):
        reasons.append("spike-plan.md is missing")
    return {"spike": spike_id, "allowed": not reasons, "reasons": reasons}


def _demo_dir(project: Project, demo_id: str) -> Path | None:
    folder = project.path("10-Demonstrations")
    if not folder.is_dir():
        return None
    matches = [d for d in folder.iterdir() if d.is_dir() and (d.name == demo_id or d.name.startswith(demo_id + "-"))]
    return matches[0] if len(matches) == 1 else None


def demo_gate(project: Project, demo: dict, stage: str) -> dict:
    """CT-09: a demo exists only when a person asked for it and demos are
    enabled; the prototype needs an approved storyboard (CP7a) and publishing
    media needs the final approval (CP7b) and complete disclosures."""
    manifest = project.require_manifest()
    reasons = []
    if not manifest["capabilities"]["demo"].get("enabled"):
        reasons.append(_switched_off("demo"))
    request = demo.get("requestedBy") or {}
    question = project.item(request.get("question", ""))
    if not _opted_in(project, demo, question, "demo", (2, 3, 4)):
        reasons.append("nobody asked for a demo: the demo question needs a person's choice 2, 3, or 4")
    if demo.get("dataPolicy") == "customer-data-approved" and not manifest["governance"]["customerDataInDemos"]:
        reasons.append("customer data isn't allowed in demos (governance.customerDataInDemos = false)")
    if stage in ("prototype", "publish") and (
            demo.get("status") not in ("storyboard-approved", "prototyping", "recorded", "final-approved")
            or not _optional_approved(project, demo, "CP7a", "storyboardApproval")):
        reasons.append("the storyboard isn't approved (CP7a)")
    if stage == "publish":
        if demo.get("status") != "final-approved" or not _optional_approved(project, demo, "CP7b", "finalApproval"):
            reasons.append("the final media isn't approved (CP7b)")
        folder = _demo_dir(project, demo.get("id", ""))
        disclosures = folder / "disclosures.md" if folder else None
        if not disclosures or not disclosures.exists():
            reasons.append("disclosures.md is missing")
        else:
            text = disclosures.read_text(encoding="utf-8").lower()
            absent = [d for d in DEMO_DISCLOSURES if d.lower() not in text]
            if absent:
                reasons.append(f"disclosures.md lacks: {', '.join(absent)}")
    return {"demo": demo.get("id"), "stage": stage, "allowed": not reasons, "reasons": reasons}


def check_envelope(project: Project, envelope: object) -> dict:
    problems = list(schemas().validate(envelope, "result-envelope"))
    warnings: list[str] = []
    if problems or not isinstance(envelope, dict):
        return {"ok": False, "problems": problems, "warnings": warnings}
    skill = envelope.get("skill")
    tops = {f.split("/")[0] for f in FOLDERS}
    for write in envelope.get("writes", []) if isinstance(envelope.get("writes"), list) else []:
        path = str(write.get("path", "")).replace("\\", "/")
        if path.split("/")[0] not in tops:
            problems.append(f"{path}: outside the project tree")
            continue
        if skill == "arch-review" and not path.startswith(f"{REVIEWS_DIR}/"):
            problems.append(f"{path}: the reviewer is read-only and writes only {REVIEWS_DIR}/ (CT-10)")
        if skill == "arch-research" and path not in (PREFIX_REGISTER["EVD"], PREFIX_REGISTER["SRC"]):
            problems.append(f"{path}: research writes only public source and evidence registers")
        if path == MANIFEST and skill not in MANIFEST_WRITERS:
            problems.append(f"{path}: only the orchestrator writes the manifest (onboarding on creation) (§4.3)")
        spike = re.match(r"^07-Technical-Spikes/(SPK-\d{3,})[^/]*/(.+)$", path)
        if spike:
            if skill not in ("arch-spike", "arch-orchestrator"):
                problems.append(f"{path}: only arch-spike writes spike folders")
            elif spike.group(2) != "spike-plan.md" and project.item(spike.group(1)):
                gate = spike_gate(project, spike.group(1), completed=True)
                if not gate["allowed"]:
                    problems.append(f"{path}: spike gate closed (CT-08): {'; '.join(gate['reasons'])}")
            elif spike.group(2) != "spike-plan.md":
                problems.append(f"{path}: {spike.group(1)} isn't registered in spikes.json")
        demo = re.match(r"^10-Demonstrations/(DEM-\d{3,})[^/]*/(.+)$", path)
        if demo:
            item = project.item(demo.group(1))
            if skill not in ("arch-demo", "arch-orchestrator"):
                problems.append(f"{path}: only arch-demo writes demo folders")
            elif item is None:
                problems.append(f"{path}: {demo.group(1)} isn't registered in demos.json (CT-09)")
            else:
                stage = "publish" if demo.group(2).startswith("media/") else (
                    "prototype" if demo.group(2) in ("prototype-link.md", "narration-script.md") else "request")
                gate = demo_gate(project, item, stage)
                if not gate["allowed"]:
                    problems.append(f"{path}: demo gate closed at {stage} (CT-09): {'; '.join(gate['reasons'])}")
    if skill == "arch-review":
        for change in envelope.get("stateChanges", []) or []:
            if prefix_of(str(change.get("entity", ""))) != "F":
                problems.append(f"{change.get('entity')}: the reviewer changes only findings (CT-10)")
    for route in envelope.get("routes", []) or []:
        finding = project.item(str(route.get("finding", "")))
        if finding is None:
            problems.append(f"route for unknown finding {route.get('finding')}")
            continue
        allowed = ROUTES.get(finding.get("type", ""), ())
        if route.get("to") not in allowed:
            problems.append(f"{finding['id']} ({finding.get('type')}) routes to {' or '.join(allowed)}, not "
                            f"{route.get('to')} (CT-11)")
    if envelope.get("status") == "ok" and envelope.get("errors"):
        problems.append("status is ok but errors are listed: report non-fatal conditions (for example "
                        "renderer-unavailable) under warnings, or use status blocked or failed")
    for warning in envelope.get("warnings", []) if isinstance(envelope.get("warnings"), list) else []:
        if isinstance(warning, dict):
            warnings.append(f"{warning.get('code', 'warning')}: {warning.get('message', '')}".rstrip(": "))
    for error in envelope.get("errors", []) if isinstance(envelope.get("errors"), list) else []:
        if isinstance(error, dict) and error.get("code") == "renderer-unavailable":
            problems.append("renderer-unavailable isn't an error: the diagram is stored source-only; report it "
                            "under warnings (design v3.1)")
    return {"ok": not problems, "skill": skill, "problems": problems, "warnings": warnings}


def record_render(project: Project, cycle: str, identifier: str, names: list[str],
                  source_digest: str, *, staged: Path | None = None) -> dict:
    diagram = project.item(identifier)
    if (not diagram or prefix_of(identifier) != "DIA" or not CYCLE_RE.fullmatch(cycle) or not names
            or (staged is not None and names != [staged.name])):
        raise WorkbenchError("register the diagram and provide the successful renderer outputs")
    source = project.path(diagram["source"])
    if source_digest != _digest(source) or cycle_number(cycle) < cycle_number(diagram["cycle"]):
        raise WorkbenchError("diagram source changed during rendering or is newer than the output")
    outputs = {}
    for name in names:
        if name not in (source.stem + ".png", source.stem + ".svg"):
            raise WorkbenchError("output filename must match the registered source")
        rel = f"04-Diagrams/rendered/{cycle}/{name}"
        destination = project.path(rel)
        image = staged if staged is not None else destination
        if not image.is_file() or not image.stat().st_size:
            raise WorkbenchError(f"missing renderer output: {rel}")
        outputs[rel] = {"source": source_digest, "image": _digest(image)}
        if staged is not None:
            staged.replace(destination)
    diagram.setdefault("renderProof", {}).update(outputs)
    project.save_register(PREFIX_REGISTER["DIA"])
    return {"id": identifier, "outputs": outputs}


def _current_renders(project: Project, diagram: dict) -> list[str]:
    source = project.path(diagram["source"])
    if not source.is_file():
        return []
    digest = _digest(source)
    return [r for r in diagram.get("rendered", []) if project.path(r).is_file()
            and cycle_number(Path(r).parent.name) >= cycle_number(diagram["cycle"])
            and Path(r).stem == source.stem and diagram.get("renderProof", {}).get(r) == {
                "source": digest, "image": _digest(project.path(r))}]


def _check_flow_label(flow: dict, step: dict, label: str) -> None:
    normalized = " ".join(label.casefold().split())
    number = re.match(r"(FLW-\d+)\s*[:.]\s*(\d+)\b", label)
    if number and (number[1] != flow["id"] or int(number[2]) != step["n"]):
        raise WorkbenchError(f"{flow['id']} step {step['n']}: wrong flow or step number")
    if " ".join(step["interaction"].casefold().split()) not in normalized:
        raise WorkbenchError(f"{flow['id']} step {step['n']}: interaction label differs from the register")
    if bool(step.get("humanApproval")) != ("human approval" in normalized):
        raise WorkbenchError(f"{flow['id']} step {step['n']}: human approval marker differs from the step")


def _check_mermaid(text: str, diagram: dict, components: dict, flows: list[dict]) -> None:
    mappings = re.findall(r"([\w-]+)\s*=\s*(COMP-\d+)", text)
    aliases = dict(mappings)
    if (len(aliases) != len(mappings) or len(aliases) != len(components)
            or set(aliases.values()) != set(components)):
        raise WorkbenchError("map each view element to one registered component")
    if diagram["type"] == "sequence":
        if (len(flows) != 1 or not re.search(r"(?m)^\s*sequenceDiagram\s*$", text)
                or not re.search(r"(?m)^\s*autonumber\s*$", text) or flows[0]["id"] not in text):
            raise WorkbenchError("use one registered flow per numbered sequenceDiagram")
        for note in re.findall(r"(?im)^[ \t]*note[ \t]+(?:over|left|right)\b[^:\n]*:(.*)$", text):
            # Mermaid treats a literal semicolon as the start of another statement.
            if ";" in re.sub(r"#\w+;", "", note).rstrip().removesuffix(";"):
                raise WorkbenchError("escape semicolons in sequence notes as #59; or use a comma")
        participants = dict(re.findall(r"(?m)^\s*(?:actor|participant)\s+([\w-]+)\s+as\s+(.+)$", text))
        if set(participants) != set(aliases) or any(components[ref]["name"] not in participants[node]
                                                    for node, ref in aliases.items()):
            raise WorkbenchError("sequence participants differ from component map or names")
        messages = re.findall(r"(?m)^\s*([\w-]+?)\s*(--?>>?)\s*([\w-]+)\s*:\s*(.+)$", text)
        flow = flows[0]
        if len(messages) != len(flow["steps"]):
            raise WorkbenchError(f"{flow['id']}: missing or extra sequence messages")
        for step, (sender, arrow, receiver, label) in zip(flow["steps"], messages):
            if (aliases.get(sender), aliases.get(receiver)) != (step["from"], step["to"]):
                raise WorkbenchError(f"{flow['id']} step {step['n']}: sequence endpoints out of order")
            if "sync" in step and step["sync"] == arrow.startswith("--"):
                raise WorkbenchError(f"{flow['id']} step {step['n']}: wrong synchronization style")
            _check_flow_label(flow, step, label)
        return
    if not re.search(r"(?m)^\s*flowchart\s+(?:TD|TB|LR|RL|BT)\b", text):
        raise WorkbenchError("expected a Mermaid flowchart")
    for alias, ref in aliases.items():
        component = components[ref]
        match = re.search(rf"(?m)^\s*{re.escape(alias)}\s*[\[({{](.+)[\])}}]:::(\w+)\s*$", text)
        if not match or component["name"] not in match[1] or component["status"] != match[2]:
            raise WorkbenchError(f"{ref}: node label or status differs from the component")
        if component.get("openQuestion") and component["openQuestion"] not in match[1]:
            raise WorkbenchError(f"{ref}: missing question label")
        if diagram["type"] == "c4-container" and component.get("technology") and component["technology"] not in match[1]:
            raise WorkbenchError(f"{ref}: technology differs from the component")
    relationships = set()
    for line in text.splitlines():
        if line.lstrip().startswith("%%") or ("-->" not in line and ".->" not in line):
            continue
        edge = re.fullmatch(r'\s*([\w-]+?)\s*(?:(?:--|-\.)\s*"([^"]+)"\s*(?:-->|\.->)|'
                            r'(?:-->|-\.->)\s*\|([^|]+)\|)\s*([\w-]+)\s*', line)
        if not edge or not (edge[2] or edge[3]).strip() or edge[1] not in aliases or edge[4] not in aliases:
            raise WorkbenchError("use labeled relationships between mapped nodes")
        relationships.add((aliases[edge[1]], aliases[edge[4]]))
    if {ref for pair in relationships for ref in pair} != set(components):
        raise WorkbenchError("each mapped component needs a labeled relationship")
    if diagram["type"] == "c4-container":
        for flow in flows:
            for step in flow["steps"]:
                if (step["from"], step["to"]) not in relationships:
                    raise WorkbenchError(f"{flow['id']} step {step['n']}: missing directed container relationship")


ARROW_STEP = r"(?:(\d+)\.)?(\d+)(\s+approval)?"


def _check_drawio(text: str, diagram: dict, components: dict, flows: list[dict]) -> tuple[bool, int]:
    """Whether every arrow carries only step numbers and no two boxes have a second arrow (older sources still pass), and
    how many areas the boxes stand in."""
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise WorkbenchError(f"invalid draw.io XML: {exc}") from exc
    cells = root.findall("./diagram/mxGraphModel/root/mxCell")
    ids = {c.get("id") for c in cells}
    if root.tag != "mxfile" or not cells or not all(ids) or len(ids) != len(cells):
        raise WorkbenchError("use editable, uncompressed draw.io cells with unique IDs")
    vertices = {c.get("id"): c for c in cells if c.get("vertex") == "1"}
    boundary_ids = {key for key, cell in vertices.items() if "trust boundary" in cell.get("value", "").casefold()
                    and "dashed=1" in cell.get("style", "").split(";")}
    lanes = {key: c.get("value", "").casefold() for key, c in vertices.items()
             if "swimlane" in c.get("style", "").split(";") and not c.get("value", "").casefold().startswith("legend")}
    if diagram["type"] == "ms-solution":
        names = ("users", "experience", "orchestration", "tools", "applications", "data", "foundation")
        if len(lanes) != len(names) or any(not label.startswith(name) for name, label in zip(names, lanes.values())):
            raise WorkbenchError("Microsoft solution needs the seven named product lanes in order")
    nodes = {}
    for cell in cells:
        if cell.get("parent") and cell.get("parent") not in ids:
            raise WorkbenchError("draw.io cell has an unknown parent")
        if cell.get("vertex") != "1":
            continue
        label = cell.get("value", "")
        match = re.search(r"\bCOMP-\d+\b", label)
        if not match:
            continue
        ref = match[0]
        component = components.get(ref)
        if (not component or ref in nodes.values() or not re.search(rf"\b{component['status']}\b", label, re.I)
                or (component.get("product") or component["name"]) not in label):
            raise WorkbenchError(f"{ref}: draw.io product, status or mapping mismatch")
        if diagram["type"] == "security-dataflow" and cell.get("parent") not in boundary_ids:
            raise WorkbenchError(f"{ref}: identify the parent trust boundary")
        if diagram["type"] == "ms-solution":
            layer = (component.get("layer") or "").partition("-")[0]
            if not layer or not lanes.get(cell.get("parent"), "").startswith(layer):
                raise WorkbenchError(f"{ref}: place the product under its registered Microsoft solution lane")
        if component.get("openQuestion") and component["openQuestion"] not in label:
            raise WorkbenchError(f"{ref}: missing question label")
        nodes[cell.get("id")] = ref
    if set(nodes.values()) != set(components):
        raise WorkbenchError("draw.io shapes differ from registered elements")
    expected = {(int(f["id"][4:]), step["n"]): step for f in flows for step in f["steps"]}
    edges, pairs, readable = [c for c in cells if c.get("edge") == "1"], set(), True
    for edge in edges:
        label = " ".join(re.sub(r"<[^>]*>", " ", html.unescape(edge.get("value", ""))).split())
        if re.fullmatch(rf"{ARROW_STEP}(?:[\s·,]+{ARROW_STEP})*", label, re.I):
            found = re.findall(ARROW_STEP, label, re.I)
        else:
            readable = False
            found = [(flow, n, "human approval" in label.casefold())
                     for flow, n in re.findall(r"^(?:FLW-(\d+)\s*[:.]\s*)?(\d+)\b", label)]
        if not found or len(flows) != 1 and not all(flow for flow, *_ in found):
            raise WorkbenchError(f'write the steps of each draw.io arrow as "1.3 · 4.2" (flow.step), not "{label}"')
        ends, style = (nodes.get(edge.get("source")), nodes.get(edge.get("target"))), edge.get("style", "")
        directions, sync = set(), []
        for flow, n, approval in found:
            key = (int(flow or flows[0]["id"][4:]), int(n))
            name = f"FLW-{key[0]:03d} step {key[1]}"
            if key not in expected:
                raise WorkbenchError(f"unexpected or duplicate flow step: {name}")
            step = expected.pop(key)
            if {step["from"], step["to"]} != set(ends):
                raise WorkbenchError(f"{name}: draw.io endpoint mismatch")
            if bool(step.get("humanApproval")) != bool(approval):
                raise WorkbenchError(f"{name}: human approval marker differs from the step")
            directions.add((step["from"], step["to"]))
            sync += [step["sync"]] if "sync" in step else []
        names = ", ".join(f"{flow or flows[0]['id'][4:]}.{n}" for flow, n, _ in found)
        both = re.search(r"startArrow=(?!none)", style)
        if directions != ({ends, ends[::-1]} if both else {ends}):
            raise WorkbenchError(f"arrow {names}: its heads differ from the directions of its steps (startArrow=block "
                                 "adds the second head)")
        if sync and any(sync) == ("dashed=1" in style):
            raise WorkbenchError(f"arrow {names}: dashed only if every step is asynchronous")
        pairs.add(frozenset(ends))
    if expected:
        raise WorkbenchError("missing draw.io steps: " + ", ".join(f"{flow}.{n}" for flow, n in sorted(expected)))
    return readable and len(pairs) == len(edges), len({vertices[key].get("parent") for key in nodes})


def _provisional_evidence(project: Project, entry: dict) -> dict:
    ref = entry.get("provisionalEvidence")
    item = project.item(ref) if isinstance(ref, str) and prefix_of(ref) == "EVD" else None
    source = project.item(item.get("sourceId", "")) if item else None
    if (not item or not item.get("statement", "").strip() or item.get("inferred")
            or _replaced(item) or not source or source.get("status") != "included"
            or source.get("type") == "web-public" or source.get("type") != item.get("sourceType")):
        raise WorkbenchError("provisional brief needs current, attributed project evidence from an included source")
    if entry.get("sparse") and _handoff_outdated(project, entry):
        raise WorkbenchError(_handoff_outdated_text(project, entry["id"]))
    if (entry.get("mode") != "discovery" or not entry.get("handoff") or not entry.get("sparse")
            or not select_mode(project)["sparse"] or compute_maturity(project)["maturity"] >= "M2"
            or any(project.items(prefix) for prefix in ("DP", "OPT", "ADR", "DIA", "COMP", "FLW", "SPK", "DEM"))):
        raise WorkbenchError("only sparse discovery without a design can use a provisional brief")
    return item


def prepare_provisional(record: Project, work: Project, evidence: str) -> dict:
    _check_work_location(record, work)
    _check_work_belongs(record, work)
    cycle = work.open_cycle()
    if not cycle or lock_status(record)["flag"]:
        raise WorkbenchError("prepare a provisional brief only in an open private cycle before publication")
    entry = work.cycle_record(cycle)
    _compatible_build(entry)
    if entry.get("baseDigest") != _base_digest(record) or review_iterations(work):
        raise WorkbenchError("prepare the provisional brief against the current base before review")
    entry["provisionalEvidence"] = evidence
    item = _provisional_evidence(work, entry)
    _source_permission(record, work, work.item(item["sourceId"]), cycle)
    work.save_cycle_record(entry)
    meeting_pack(work)
    return {"cycle": cycle, "status": "pending", "provisionalEvidence": evidence, **render_handoff(work),
            "next": "Obtain independent review, refresh the handoff and show the summary before confirmation."}


def check_diagrams(project: Project) -> dict:
    """Validate the Workbench source conventions, not renderer availability or visual legibility."""
    maturity = compute_maturity(project)["maturity"]
    diagrams = project.items("DIA")
    kinds = {d["type"] for d in diagrams}
    required = {"c4-context"}
    entry = project.cycle_record(project.current_cycle()) or {}
    if entry.get("provisionalEvidence"):
        try:
            _provisional_evidence(project, entry)
        except WorkbenchError as exc:
            return {"ok": False, "maturity": maturity, "required": sorted(required),
                    "problems": [str(exc)], "warnings": []}
        required.clear()
    if maturity >= "M2":
        required.update(("c4-container", "ms-solution", "security-dataflow", "sequence"))
    if maturity == "M4" or (maturity == "M3" and any(c.get("deployment") for c in project.items("COMP"))):
        required.add("deployment")
    problems = [f"{maturity}: missing {kind} source" for kind in sorted(required - kinds)]
    warnings = []
    coverage = {kind: set() for kind in ("sequence", "ms-solution", "security-dataflow")}
    boundaries = []
    for flow in project.items("FLW"):
        steps = flow["steps"]
        if [s["n"] for s in steps] != list(range(1, len(steps) + 1)):
            problems.append(f"{flow['id']}: flow steps must be consecutive and ordered")
        if flow.get("requiresHumanApproval") and not any(step.get("humanApproval") for step in steps):
            problems.append(f"{flow['id']}: required human approval is missing")
        for step, following in zip(steps, steps[1:]):
            if step.get("humanApproval") and following["from"] != step["to"]:
                problems.append(f"{flow['id']}: missing approval handoff after step {step['n']}")
    for diagram in diagrams:
        ref, kind = diagram["id"], diagram["type"]
        if kind == "storyboard":
            continue
        path = project.path(diagram["source"])
        try:
            if (not path.is_file() or not path.resolve().is_relative_to(project.path("04-Diagrams/src").resolve())
                    or not path.name.startswith(ref + "-")):
                raise WorkbenchError("missing or mismatched editable source")
            text = path.read_text(encoding="utf-8")
            if ref not in text or diagram["cycle"] not in text or "legend" not in text.casefold():
                raise WorkbenchError("include the current diagram ID, cycle and status legend")
            elements = diagram["elements"]
            components = {e["componentId"]: project.item(e["componentId"]) for e in elements}
            if len(components) < 2 or len(components) != len(elements):
                raise WorkbenchError("a view needs distinct connected components, not a placeholder")
            for element in elements:
                component = components[element["componentId"]]
                if not component or component["status"] != element["status"]:
                    raise WorkbenchError(f"{element['componentId']}: component status mismatch")
                if component.get("openQuestion") and element["status"] == "confirmed" and not answered(
                        project, component["openQuestion"]):
                    raise WorkbenchError(f"{element['componentId']}: confirmation is unresolved")
            if kind == "c4-context" and maturity < "M2" and (not diagram.get("provisional") or any(
                    c["kind"] not in ("person", "external-system") and c["status"] not in ("assumed", "unresolved")
                    for c in components.values())):
                raise WorkbenchError("early context must be provisional, with no confirmed target")
            flows = [project.item(f) for f in diagram.get("flows", [])]
            if any(not f for f in flows) or (kind in coverage and not flows):
                raise WorkbenchError("register the flows shown in this view")
            if kind in ("ms-solution", "security-dataflow") or (kind == "deployment" and path.suffix == ".drawio"):
                if path.suffix != ".drawio":
                    raise WorkbenchError("use editable .drawio XML for this view")
                readable, areas = _check_drawio(text, diagram, components, flows)
                if kind == "security-dataflow":
                    boundaries.append(areas)
                if not readable:
                    warnings.append(f"{ref}: use one arrow between two boxes, with step numbers only")
                if kind in coverage and len(flows) > 2:
                    warnings.append(f"{ref}: draw a view of its own for each of its {len(flows)} flows")
            elif path.suffix == ".mmd":
                _check_mermaid(text, diagram, components, flows)
            else:
                raise WorkbenchError("use a Mermaid .mmd source for this view")
            if kind in coverage:
                coverage[kind].update(diagram.get("flows", []))
            current = _current_renders(project, diagram)
            expected_status = "rendered" if current else "source-only"
            if current != diagram.get("currentRenders", []) or diagram.get("renderStatus") != expected_status:
                raise WorkbenchError("render claim does not match the current source and image bytes")
            if not current:
                warnings.append(f"{ref}: source only; no verified render")
        except (WorkbenchError, OSError, UnicodeError) as exc:
            problems.append(f"{ref}: {exc}")
    if boundaries and max(boundaries) < 2:
        problems.append("security-dataflow: at least one view needs labeled trust boundaries on both sides of a flow")
    if maturity >= "M2":
        key = {f["id"] for f in project.items("FLW") if f.get("critical") or
               any(step.get("humanApproval") for step in f["steps"])}
        for kind, refs in coverage.items():
            missing = (key | coverage["sequence"]) - refs
            if missing:
                problems.append(f"{kind}: missing key flows {sorted(missing)}")
    return {"ok": not problems, "maturity": maturity, "required": sorted(required),
            "problems": problems, "warnings": warnings}


DRAWING_SECONDS = 60  # 5 to 10 on a quiet PC.
# `###` in a Mermaid label (Q-###) would start an entity. The size is fixed, so that every picture fits a slide.
DRAWING_PAGE = """<!doctype html><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src file: 'nonce-page'; \
style-src 'unsafe-inline'; img-src data:; font-src data:">
<body style="margin:0;background:#fff"><div id="d" style="width:1920px;height:1080px"></div>
<script src="%s"></script><script nonce="page">
const source = %s, blue = %s, box = document.getElementById("d"), remarks = new Set();
const fit = area => Math.min(1920 / (area.width + 32), 1080 / (area.height + 32));
// The lines as draw.io leads them: does one run through a box of another component, or along another line?
const follow = graph => {
  const states = Object.values(graph.model.cells).map(cell => graph.view.getState(cell)).filter(Boolean);
  const text = state => String(state.cell.value || "").replace(/<[^>]*>/g, " ").replace(/\\s+/g, " ").trim();
  const part = state => (text(state) + " " + state.cell.style).match(/\\bCOMP-\\d+/);
  const boxes = states.filter(state => state.cell.vertex && part(state));
  const lines = states.filter(state => state.cell.edge).map(state => ({state, points: state.absolutePoints.flatMap(
    (to, n, all) => { const from = all[n - 1]; if (!from || !to) return [];
      const steps = Math.ceil(Math.hypot(to.x - from.x, to.y - from.y) / 5) || 1;
      return Array.from({length: steps}, (_, i) => [from.x + (to.x - from.x) * i / steps, from.y + (to.y - from.y) * i / steps]); })}));
  lines.forEach(({state, points}, n) => {
    for (const b of boxes) if (![state.cell.source, state.cell.target].includes(b.cell) && points.some(
        ([x, y]) => x > b.x + 3 && x < b.x + b.width - 3 && y > b.y + 3 && y < b.y + b.height - 3))
      remarks.add(`arrow ${text(state)} runs through ${part(b)[0]}`);
    for (const other of lines.slice(n + 1)) if (points.filter(
        ([x, y]) => other.points.some(p => Math.hypot(p[0] - x, p[1] - y) < 4)).length > 5)
      remarks.add(`arrows ${text(state)} and ${text(other.state)} lie on top of each other`);
  });
};
(async () => {
  let area;
  if (window.mermaid) {
    const sequence = /^\\s*sequenceDiagram/m.test(source);
    let best = 0, drawing;
    // Mermaid breaks the texts at this width. Take the one that leaves the largest text.
    for (const width of sequence ? [150, 180, 210, 250, 300] : [200, 260, 340, 430]) {
      mermaid.initialize({startOnLoad: false, ...(blue ? {theme: "base"} : {}), themeVariables: {
                            ...(sequence ? {} : {fontSize: "24px"}), ...(blue ? {
                              primaryColor: "#F2F2F2", primaryBorderColor: "#8A8A8A", primaryTextColor: "#1A1A1A", lineColor: "#404040",
                              clusterBkg: "#FFFFFF", clusterBorder: "#8A8A8A", noteBkgColor: "#FFFFFF", noteBorderColor: "#8A8A8A"} : {})},
                          flowchart: {wrappingWidth: width, nodeSpacing: 15, rankSpacing: 15, padding: 8}, sequence: {wrap: true, width, actorMargin: 30, messageMargin: 30, mirrorActors: false,
                                                         messageFontSize: 16, actorFontSize: 16, noteFontSize: 16}});
      box.innerHTML = (await mermaid.render("g" + width, source.replaceAll("###", "#35;#35;#35;"))).svg;
      const size = fit(box.querySelector("svg").getBBox());
      if (size > best) [best, drawing] = [size, box.innerHTML];
    }
    box.innerHTML = drawing;
    for (const person of box.querySelectorAll("g.actor-man")) {  // A name of two lines would stand in the legs.
      const [figure, name] = person.children, more = name.querySelectorAll("tspan").length - 1;
      if (more > 0) { figure.setAttribute("transform", `translate(0 ${-17 * more})`); name.setAttribute("transform", `translate(0 ${-8.5 * more})`); }
    }
    for (const name of blue || []) for (const part of box.querySelectorAll(`[data-id="${name}"] rect.actor`))
      Object.assign(part.style, {fill: "#DCEBF9", stroke: "#0F6CBD"});
    for (const label of blue ? box.querySelectorAll(".edgeLabel rect") : [])
      Object.assign(label.style, {fill: "#fff", stroke: "none"});
    area = box.querySelector("svg").getBBox();
    for (const text of box.querySelectorAll(".messageText"))  // No lifeline through a word.
      Object.assign(text.style, {paintOrder: "stroke", stroke: "#fff", strokeWidth: "5px"});
  } else {
    const xml = mxUtils.parseXml(source).documentElement;
    const graph = new GraphViewer(box, xml, {nav: false, toolbar: null, lightbox: false}).graph;
    area = graph.getGraphBounds();
    follow(graph);
  }
  const svg = box.querySelector("svg");
  const sizes = [...svg.querySelectorAll("text:not(.sequenceNumber), foreignObject *")].filter(e => [...e.childNodes].some(
    n => n.nodeType === 3 && n.data.trim()) || e.querySelector("tspan")).map(e => parseFloat(getComputedStyle(e).fontSize));
  const smallest = Math.floor(Math.min(...sizes) * fit(area));
  if (smallest < 12) remarks.add(`its smallest text is ${smallest} pixels high`);
  document.body.dataset.remarks = JSON.stringify([...remarks]);
  svg.setAttribute("viewBox", [area.x - 16, area.y - 16, area.width + 32, area.height + 32].join(" "));
  Object.assign(svg.style, {position: "fixed", inset: 0, width: "1920px", height: "1080px",
                            maxWidth: "none", minWidth: 0, minHeight: 0});
  document.title = "drawn";
})().catch(error => { document.title = "failed: " + error.message; });
</script>"""


DRAWING_SCRIPTS = {".mmd": "mermaid.min.js", ".drawio": "viewer.min.js"}


def _drawing_script(source: Path) -> Path | None:
    here, name = Path(__file__).resolve().parent, DRAWING_SCRIPTS[source.suffix]
    return next((folder / name for folder in (here, here / "vendor", here.parent.parent / "arch-visualize/scripts")
                 if (folder / name).is_file()), None)


def _browser() -> list[str] | None:
    """Cowork's headless shell (its full Chromium hangs there), or Edge or Chrome on a PC."""
    shells = sorted(Path("/opt/docgen-browsers").glob("chromium_headless_shell-*/*/*headless*shell"))
    if shells:
        return [str(shells[-1]), "--no-sandbox"]
    places = [shutil.which(name) for name in ("msedge", "google-chrome", "chromium")]
    places += [f"{os.environ.get(base)}/{program}" for base in ("ProgramFiles(x86)", "ProgramFiles")
               for program in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe")]
    places.append("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    return next(([place, "--headless", "--run-all-compositor-stages-before-draw"]  # Or it can miss the last rows.
                 for place in places if place and Path(place).is_file()), None)


TEAM_ID = rf"(?:{'|'.join(NUMBERED_PREFIXES)})-(?:\d{{3,}}|###)"
TEAM_NOTE = re.compile(r"(?i)\blegend\b|^\s*(?:identity|sign-?in|log-?in|authentication)\s*:|user-delegated|app[- ]identity|\bnot (?:yet )?(?:checked|verified|confirmed)\b")
ELEMENT_TYPE = re.compile(r"(?i)\[(?:person|external|software system|system|container|component|data store|channel|foundation)\b"
                          r"[^\]:]*(?::\s*([^\]]*))?\]")


def _customer_label(text: str) -> str:
    """A label without what only the team needs: IDs, "?" for an open point, the type of an element, the mark of an
    approval, and protocol and sign-in after " | "."""
    text = re.sub(rf"\b{TEAM_ID}(?:[:.]\d+)?", "", ELEMENT_TYPE.sub(lambda kind: kind[1] or "", text.partition(" | ")[0]))
    text = re.sub(r"(?i)^\s*human approval:\s*(\w)", lambda start: start[1].upper(), text)
    text = re.sub(r"[(\[][\s,;?]*[)\]]", "", re.sub(r"\s\?(?=[\s,<)]|$)", "", text))
    lines = [re.sub(r" (?=[.,;:])", "", re.sub(r"^[ ,;·]+|(?: [,;·]+)+$|,$", "", " ".join(line.split())))
             for line in re.split(r"(?i)<br\s*/?>", text)]
    return "<br/>".join(filter(None, lines)) or " "


def _customer_source(project: Project, source: Path) -> tuple[str, list[str]]:
    """The source of a picture for a slide (#700), and which elements of a sequence are blue. Blue is what is built and
    grey what is around it, so the picture needs no legend. The picture in the project keeps the marks of the team."""
    built = {part["id"] for part in project.items("COMP")
             if part["kind"] not in ("person", "external-system") and part["status"] != "external"}
    text = source.read_text(encoding="utf-8-sig")
    if source.suffix == ".drawio":
        root = ET.fromstring(text)
        cells = next(root.iter("root"))
        gone = {cell.get("id") for cell in cells
                if re.search(r"(?i)^legend|\bDIA-\d|\bsolid (?:arrow|line)\s*=", cell.get("value", ""))}
        for cell in list(cells):
            value, style = cell.get("value", ""), cell.get("style", "")
            if gone & {cell.get("id"), cell.get("parent")}:
                cells.remove(cell)
                continue
            if part := re.search(r"\[?\b(COMP-\d+)\b\]?\s*(?:confirmed|proposed|assumed|unresolved|external)?", value, re.I):
                value = value[:part.start()] + value[part.end():]
                fill, line = ("#DCEBF9", "#0F6CBD") if part[1] in built else ("#F2F2F2", "#8A8A8A")
                style = re.sub(r"(?:dashed|dashPattern|fillColor|strokeColor)=[^;]*;?", "", style).rstrip(";")
                style += f";fillColor={fill};strokeColor={line};part={part[1]};"
            elif cell.get("edge") == "1":
                # The texts of these steps are in other pictures, so their numbers say nothing here.
                value = "" if re.fullmatch(rf"\s*(?:{ARROW_STEP}[\s·,]*)+", value, re.I) else value
                style = re.sub(r"(?:dashed|dashPattern)=[^;]*;?", "", style)
            cell.set("value", _customer_label(re.sub(r"(?i)^trust boundary:\s*", "", value)).strip())
            cell.set("style", style)
        return ET.tostring(root, encoding="unicode"), []
    blue = [name for name, ref in re.findall(r"([\w-]+)\s*=\s*(COMP-\d+)", text) if ref in built]
    text = re.sub(r"(?m)^[ \t]*%%.*\n?", "", text)
    if re.search(r"(?m)^\s*sequenceDiagram", text):
        lines = []
        for line in text.splitlines():
            if note := re.match(r"(?i)(\s*note\s+[^:]+:)(.*)", line):
                said = [part for part in re.split(r"(?i)<br\s*/?>", note[2]) if not TEAM_NOTE.search(part)]
                said = _customer_label(" ".join(said)).strip()
                line = f"{note[1]} {said}" if said else ""
            elif message := re.match(r"(\s*[\w-]+?\s*)--?(>>?\s*[\w-]+\s*:)(.*)", line):  # A dashed line says nothing either.
                line = f"{message[1]}-{message[2]} {_customer_label(message[3])}"
            elif part := re.match(r"(\s*(?:(?:actor|participant)\s+\S+\s+as|alt|else|opt|loop|par|and|critical|option|break)\s+)(.+)", line):
                line = part[1] + _customer_label(part[2])
            lines.append(line)
        return "\n".join(lines), blue
    text = re.sub(r"(?m)^[ \t]*classDef .*$", "", text)
    text = re.sub(r"(?ims)^[ \t]*subgraph\s[^\n]*\blegend\b.*?^[ \t]*end[ \t]*$", "", text)
    text = re.sub(r'"([^"\n]*)"', lambda label: f'"{_customer_label(label[1])}"', text)
    text = re.sub(r'(>\s*\|)([^|"\n]+)\|', lambda label: f"{label[1]}{_customer_label(label[2])}|", text)
    text = re.sub(r"(?m)^(\s*([\w-]+)\s*[\[({].*):::\w+", lambda node: f"{node[1]}:::{'built' if node[2] in blue else 'around'}", text)
    text = re.sub(r"-\.->", "-->", re.sub(r"(?m)-\.(\s.*?)\.->", r"--\1-->", text))
    return (f"{text}\n    classDef built fill:#DCEBF9,stroke:#0F6CBD,stroke-width:2px\n"
            "    classDef around fill:#F2F2F2,stroke:#8A8A8A\n"), blue


def _draw(browser: list[str], script: Path, source: Path, picture: Path, blue: list[str] | None = None) -> tuple[str, list[str]]:
    """Draw one source without a network. Returns what went wrong, or nothing, and what makes the picture hard to read.
    With `blue`, it's the version for a customer."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        page, shot, log = (Path(temp, name) for name in ("page.html", "picture.png", "log"))
        text = json.dumps(source.read_text(encoding="utf-8-sig")).replace("</", "<\\/")
        page.write_text(DRAWING_PAGE % (script.as_uri(), text, json.dumps(blue)), encoding="utf-8")
        for seconds in (DRAWING_SECONDS // 3, DRAWING_SECONDS):  # Edge hangs now and then, and a second start helps.
            with log.open("wb") as out:  # A file, because a child of the browser can keep a pipe open.
                try:
                    run = subprocess.Popen(
                        [*browser, "--disable-gpu", "--hide-scrollbars", "--window-size=1920,1080",
                         "--virtual-time-budget=20000", f"--user-data-dir={Path(temp, f'profile{seconds}')}", "--dump-dom",
                         f"--screenshot={shot}", page.as_uri()],
                        stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.DEVNULL, start_new_session=True)
                except OSError as exc:
                    return f"cannot launch browser: {exc.strerror or exc}", []
                try:
                    run.wait(seconds)
                    break
                except subprocess.TimeoutExpired:
                    pass
                finally:
                    with suppress(OSError):
                        os.killpg(run.pid, signal.SIGKILL) if os.name == "posix" else run.kill()
                    run.wait()
        else:
            return f"no picture after {DRAWING_SECONDS} seconds", []
        page_text = log.read_text(encoding="utf-8", errors="replace")
        title = re.search("<title>(.*?)</title>", page_text, re.DOTALL)
        if not title or title[1] != "drawn" or not shot.is_file() or not shot.stat().st_size:
            failed = " ".join(html.unescape(title[1]).split())[8:300] if title and title[1] != "drawn" else ""
            return failed or "the browser wrote no picture", []
        picture.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(shot, picture)
        remarks = re.search('<body[^>]* data-remarks="([^"]*)"', page_text)
    return "", json.loads(html.unescape(remarks[1])) if remarks else []


def _confirm_parts(project: Project) -> list[str]:
    """A building block follows its decisions: once all of them are accepted, it's confirmed in the register and
    in the sources of its pictures. `diagrams draw` draws those again."""
    cycle, records = project.open_cycle(), [adr for adr in project.items("ADR") if adr["status"] in ("proposed", "accepted")]
    parts = {part["id"]: part for part in project.items("COMP") if cycle and part["status"] == "proposed"
             and {adr["status"] for adr in records
                  if part["id"] in adr.get("components", []) or adr["id"] in part.get("adrs", [])} == {"accepted"}
             and (not part.get("openQuestion") or answered(project, part["openQuestion"]))}
    if not parts:
        return []
    named = re.compile(rf"\b(?:{'|'.join(parts)})\b")
    changes = {"#E2F0D9": "#DDEBF7", "#548235": "#1F4E78", "proposed": "confirmed"}
    names = {text for part in parts.values() for name in (part["name"], part.get("product")) if name
             for text in (name, html.escape(name))}
    # A name comes first, so that a part called "Proposed orders" keeps it.
    words = re.compile("|".join([*map(re.escape, sorted(names, key=len, reverse=True)), *changes]))

    def confirm(text: str) -> str:
        return words.sub(lambda word: changes.get(word[0], word[0]), text)

    for part in parts.values():
        part["status"] = "confirmed"
        touch(part, cycle)
    project.save_register(PREFIX_REGISTER["COMP"])
    for diagram in project.items("DIA"):
        path, shown = project.path(diagram["source"]), [e for e in diagram["elements"] if e["componentId"] in parts]
        if not shown or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for alias in [alias for alias, ref in re.findall(r"([\w-]+)\s*=\s*(COMP-\d+)", text) if ref in parts]:
            text = re.sub(rf"(?m)^[ \t]*{re.escape(alias)}\s*[\[({{].*$", lambda node: confirm(node[0]), text)
        text = re.sub(r'<mxCell(?:\s+[\w:-]+="[^"]*")*', lambda cell: confirm(cell[0]) if named.search(cell[0]) else cell[0], text)
        write_text(path, re.sub(rf"\b{diagram['cycle']}\b", cycle, text, count=1))  # The title comes first.
        for element in shown:
            element["status"] = "confirmed"
        diagram["cycle"] = cycle
        diagram["currentRenders"] = _current_renders(project, diagram)
        diagram["renderStatus"] = "rendered" if diagram["currentRenders"] else "source-only"
        touch(diagram, cycle)
    project.save_register(PREFIX_REGISTER["DIA"])
    return list(parts)


def draw_diagrams(project: Project, cycle: str) -> dict:
    """Draw a PNG for every diagram without a current one. The source stays the artifact, so a failure only warns."""
    _confirm_parts(project)
    sync_rendered(project, cycle)
    browser, warnings = _browser(), []
    for diagram in list(project.items("DIA")):
        source = project.path(diagram["source"])
        if source.suffix not in DRAWING_SCRIPTS or diagram["currentRenders"]:
            continue
        script = _drawing_script(source)
        if not browser or not script:
            why = "this package has no drawing scripts. The individual packages have them" if browser else (
                "there is no browser here")
            warnings = [{"code": "renderer-unavailable", "message": f"The diagrams are saved without pictures, because {why}."}]
            break
        digest, picture = _digest(source), f"{source.stem}.png"
        folder = project.path(f"04-Diagrams/rendered/{cycle}")
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            staged = Path(temp, picture)
            problem, remarks = _draw(browser, script, source, staged)
            if not problem:
                try:
                    record_render(project, cycle, diagram["id"], [picture], digest, staged=staged)
                except WorkbenchError as exc:
                    problem = str(exc)
        if problem:
            warnings.append({"code": "render-failed", "message": f"{diagram['id']} has no picture: {problem}"})
        elif remarks:
            warnings.append({"code": "hard-to-read", "message": f"{diagram['id']} is hard to read: {'; '.join(remarks)}"})
    return {**sync_rendered(project, cycle), "warnings": warnings}


def sync_rendered(project: Project, cycle: str) -> dict:
    """Record the pictures of the diagrams (design §15.6, v3.1): a diagram
    with files in 04-Diagrams/rendered/<cycle>/ is `rendered`; one without is
    `source-only`. Missing sources are errors; absence of a verified image
    does not tell us whether the renderer is installed. Keep earlier renders."""
    if not CYCLE_RE.match(cycle or ""):
        raise WorkbenchError("cycle must look like C004", EXIT_USAGE)
    results, warnings = [], []
    registered = {d["source"] for d in project.items("DIA")}
    for rel in registered:
        if not project.path(rel).is_file():
            raise WorkbenchError(f"missing source {rel}; this is not an unavailable renderer")
    for source in project.path("04-Diagrams/src").glob("DIA-*.*"):
        if source.relative_to(project.root).as_posix() not in registered:
            raise WorkbenchError(f"register {source.name} before syncing renders")
    for diagram in project.items("DIA"):
        stem = Path(diagram.get("source", "")).stem
        folder = project.path(f"04-Diagrams/rendered/{cycle}")
        new = sorted(f"04-Diagrams/rendered/{cycle}/{p.name}" for p in folder.glob(f"{stem}.*")
                     if p.suffix in (".svg", ".png")) if folder.is_dir() and stem else []
        existing = [r for r in diagram.get("rendered", []) if project.exists(r)]
        rendered = sorted(set(existing) | set(new))
        diagram["rendered"] = rendered
        current = _current_renders(project, diagram)
        diagram["currentRenders"] = current
        diagram["renderStatus"] = "rendered" if current else "source-only"
        if not current:
            warnings.append({"code": "no-current-render",
                             "message": f"{diagram['id']} has no picture of its current source; run "
                                        "`diagrams draw`"})
        results.append({"id": diagram["id"], "renderStatus": diagram["renderStatus"], "rendered": rendered,
                        "currentRenders": current})
    project.save_register(PREFIX_REGISTER["DIA"])
    return {"cycle": cycle, "diagrams": results, "warnings": warnings}


# ---------------------------------------------------------------------------
# Validation and lint
# ---------------------------------------------------------------------------

def validate_tree(project: Project, extra: list[Path] | None = None) -> dict:
    problems: dict[str, list[str]] = {}

    def report(rel: str, errors: list[str]) -> None:
        if errors:
            problems.setdefault(rel, []).extend(errors)

    if not project.exists(MANIFEST):
        report(MANIFEST, ["missing"])
    else:
        report(MANIFEST, schemas().validate(read_json(project.path(MANIFEST)), "project-manifest"))
    for rel in REGISTERS:
        if not project.exists(rel):
            continue
        data = read_json(project.path(rel))
        wrapper = schemas().validate(data, "common", "register")
        report(rel, wrapper)
        if wrapper:
            continue
        seen: set[str] = set()
        for index, item in enumerate(data["items"]):
            for error in validate_item(item, rel):
                report(rel, [f"items[{index}] {error}"])
            identifier = item.get("id") if isinstance(item, dict) else None
            if identifier:
                if identifier in seen:
                    report(rel, [f"items[{index}]: duplicate ID {identifier}"])
                seen.add(identifier)
    for cycle in project.cycle_dirs():
        rel = f"11-Cycle-History/{cycle}/cycle.json"
        if project.exists(rel):
            data = read_json(project.path(rel))
            report(rel, schemas().validate(data, "cycle"))
            if isinstance(data, dict) and data.get("id") != cycle:
                report(rel, [f"$.id: {data.get('id')} doesn't match its folder {cycle}"])
        for envelope in sorted(project.path(f"11-Cycle-History/{cycle}/envelopes").glob("*.json")):
            report(envelope.relative_to(project.root).as_posix(),
                   schemas().validate(read_json(envelope), "result-envelope"))
        review = f"{REVIEWS_DIR}/{cycle}/review.json"
        if project.exists(review):
            report(review, schemas().validate(read_json(project.path(review)), "finding", "review"))
    for path in extra or []:
        data = read_json(path)
        schema = "result-envelope" if isinstance(data, dict) and "skill" in data else None
        report(path.as_posix(), schemas().validate(data, schema) if schema else ["unknown file type"])
    return {"ok": not problems, "problems": problems}


REF_FIELDS = {"sourceRefs", "blocks", "blockedBy", "currentEvidence", "options", "drivers", "adrs", "qas", "flows",
              "validationQuestion", "supersededBy", "supersedes", "conflictsWith", "decisionPoint", "decisionPoints",
              "chosenOption", "componentId", "from", "to", "question", "gateQuestion", "sourceId", "topics", "topic",
              "raisedBy", "conditions", "risks", "components", "adr", "option", "finding", "basis", "followUp",
              "openQuestion", "assumption", "spike", "ruledOutBy", "ref", "dispositionRef", "otherwise", "target", "evidence"}
ADR_SECTIONS = ("## Context", "## Considered options", "## Decision", "## Consequences",
                "## Conditions and open items", "## Validation", "## Reconsider if", "## Links")
DP_SECTIONS = ("## Criteria", "## Options", "## Comparison")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
MERMAID_CLASS_RE = re.compile(r":::(confirmed|proposed|assumed|unresolved|external)\b")


def _refs(value: object, key: str | None = None):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from _refs(v, k)
    elif isinstance(value, list):
        for v in value:
            yield from _refs(v, key)
    elif isinstance(value, str) and key in REF_FIELDS and FULL_ID_RE.match(value):
        yield value


def live_reason_valid(project: Project, q: dict) -> bool:
    reason = q.get("askedBecause") or ""
    if reason == TECHNICAL_ROUND:
        return bool(q.get("technicalRound"))
    if reason == DECIDING_QUESTION:
        # The decision may no longer need the fact after the card is answered and the option is selected again.
        return any(h.get("cycle") == q.get("askedInCycle") and h.get("change") == f"asked ({reason})"
                   for h in q.get("history", []))
    if reason == PERSON_REQUESTED:
        return True
    if reason == FROM_REQUEST:
        return bool(q.get("answer") and (is_named_person(q["answer"].get("by")) or q["answer"].get("evidence")))
    if reason.startswith("blocks "):
        refs = reason[7:].split(", ")
        return all(prefix_of(i) in ("DP", "ADR") and project.item(i)
                   and q["id"] in prerequisites(project, project.item(i), historical=True) for i in refs)
    return any(root.get("raisedBy") and reason == f"needed to resolve blocking finding {root['raisedBy']}"
               and (project.item(root["raisedBy"]) or {}).get("severity") == "blocking"
               and q["id"] in _question_chain(project, root["id"]) for root in project.items("Q"))


def meeting_gaps(project: Project, pack: Path) -> list[str]:
    sheet = pack / "question-sheet.md"
    agenda = pack / "agenda.md"
    questions = sheet.read_text(encoding="utf-8") if sheet.is_file() else ""
    topics = agenda.read_text(encoding="utf-8") if agenda.is_file() else ""
    live = question_budget(project)["liveBlockers"]
    missing = [q["id"] for q in _open_information(project) if not _lead_question(q)
               and q["id"] not in live and q["id"] not in questions]
    missing += [c["id"] for c in project.items("CFL") if c["status"] == "open" and c["id"] not in topics]
    missing += [f["id"] for f in open_findings(project, ("blocking",)) if f["id"] not in topics]
    return missing


def _work_hints(project: Project) -> list[str]:
    """New statements with a time for each item, such as "15 minutes per form", that the agenda doesn't use."""
    pack = latest_meeting_pack(project)
    agenda = pack / "agenda.md" if pack else None
    if not agenda or not agenda.is_file():
        return []
    text = _authored_text(agenda.read_text(encoding="utf-8"))
    new = [item["id"] for item in project.items("EVD") if item.get("createdCycle") == project.current_cycle()
           and not _replaced(item) and TIME_PER_ITEM.search(item["statement"]) and item["id"] not in text]
    return [f"{', '.join(new)}: a time for each item. If this work has a deadline, calculate amount × time on the agenda, "
            "compare it with the available days and name the source. Otherwise ignore this."] if new else []


NO_PERSON = re.compile(r"(?i)\b(?:to (?:be )?(?:agree|name|confirm|decide)\w*|tbd|unknown|nobody)\b")
TIME_PER_ITEM = re.compile(r"(?i)\b(?:minutes?|hours?)\b[^.;,]{0,30}?\b(?:per|for each|for every|each)\b(?! (?:day|week|month|year|working))"
                           r"|\beach takes\b[^.;,]{0,20}\b(?:minutes?|hours?)\b")
HANDOFF_START = "<!-- workbench:state -->"
HANDOFF_END = "<!-- /workbench:state -->"
HANDOFF_MEETING_PAGES = ("agenda.md", "question-sheet.md", "slide-outline.md")
OPTION_PAGE = "<!-- workbench:generated-option -->"


DECISIONS_START = "<!-- workbench:decisions -->"
DECISIONS_END = "<!-- /workbench:decisions -->"
EARLIER = "**Written earlier**"
DIRECTION = "Provisional, no decision yet"
DIRECTION_START = "<!-- workbench:direction -->"
DIRECTION_END = "<!-- /workbench:direction -->"
DIRECTION_BLOCK = re.compile(
    rf"(?m)^{re.escape(DIRECTION_START)}\r?\n"
    rf"(?:(?!{re.escape(DIRECTION_START)}|{re.escape(DIRECTION_END)})[^\r\n]*\r?\n)*"
    rf"{re.escape(DIRECTION_END)}(?:\r?\n|\Z)"
)
LEGACY_DIRECTION = re.compile(rf"(?m)^ {{0,3}}(?:\*\*)?{DIRECTION}(?=[:.]|\*\*|[ \t]*\r?$)[^\r\n]*(?:\r?\n|\Z)")
DIRECTION_HEAD = re.compile(rf"(?m)^ {{0,3}}(?:\*\*)?{DIRECTION}(?::[ \t]*([^\r\n]*))?")
DECISIONS_BLOCK = re.compile(
    rf"(?ms)^(?:\r?\n)?{re.escape(DECISIONS_START)}\r?\n.*?^{re.escape(DECISIONS_END)}(?=\r?\n|\Z)"
    rf"(?:\r?\n\r?\n{re.escape(EARLIER)}\r?\n\r?\n)?"
)


RECORDS_START = "<!-- workbench:records -->"
RECORDS_END = "<!-- /workbench:records -->"
SHOWN_WORK = "What we tried and what we showed"
BRIEF_SECTIONS = ("Goals and success criteria", "Constraints", "Context and scope", "Solution strategy",
                  "Building blocks", "Runtime views", "Deployment view", "Cross-cutting concepts", "Decisions",
                  "Quality scenarios", "Risks and technical debt", "Open questions and assumptions", "Glossary")
RISKS, CONSTRAINTS, BLOCKS, RUNTIME, SCENARIOS, UNKNOWNS = (
    f"{number}. {BRIEF_SECTIONS[number - 1]}" for number in (11, 2, 5, 6, 10, 12))
NOT_KNOWN = "_Not yet known._"
# What a line of a section had to name when people still copied the register by hand.
OLD_COPY = {SHOWN_WORK: r"(?!)", CONSTRAINTS: r"\b(DRV-\d{3,})", BLOCKS: r"^(?:\|.*|[-*]\W*)\b(COMP-\d{3,})",
            RUNTIME: r"^\|\W*(\d+)\.\d+\W*\|", SCENARIOS: r"^\W*(QAS-\d{3,})", RISKS: r"^\|\W*(RSK-\d{3,})",
            UNKNOWNS: r"\b((?:Q|ASM|CFL)-\d{3,})"}
RECORDS_SECTION = re.compile(
    rf"(?ms)^(## ({'|'.join(map(re.escape, OLD_COPY))})[ \t]*\r?\n)(?:\r?\n)?{re.escape(RECORDS_START)}\r?\n"
    rf".*?^{re.escape(RECORDS_END)}\r?\n(.*?)(?=^## |\Z)"
)
LIST_OR_ROW = re.compile(r"(?m)^(?:\|[^\r\n]*|[-*][ \t][^\r\n]*(?:\r?\n[ \t]+\S[^\r\n]*)*)(?:\r?\n|\Z)")
EMPTY_TABLE = re.compile(r"(?m)^\|[^\r\n]*\r?\n\|[ :|-]+\r?\n(?!\|)")


def _authored_text(text: str, *, keep_lines: bool = False) -> str:
    for start, end in ((HANDOFF_START, HANDOFF_END), (DECISIONS_START, DECISIONS_END), (RECORDS_START, RECORDS_END),
                       *([("<!--", "-->")] if keep_lines else [])):
        text = re.sub(re.escape(start) + ".*?" + re.escape(end),
                      lambda m: re.sub(r"[^\r\n]+", "", m[0]) if keep_lines else "", text, flags=re.S)
    return text


def _undecided(project: Project, own_block: bool = True) -> list[dict]:
    """The technologies of the newest round about one that have no final decision, each with the facts that are missing.
    With `own_block`, without those that the text of a provisional decision names itself."""
    result = []
    for technology, facts in _fact_states(project, _deciding_round(project)).items():
        own = [dp for dp in project.items("DP") if dp.get("technology") == technology]
        named, missing = {ref for dp in own if own_block for ref in _waits_for(project, dp)}, []
        for code, fact in facts.items():
            words, role = DECIDING_FACTS[technology][code]
            if fact["state"] == "no question":
                missing.append({"id": None, "line": f"{words[0].upper()}{words[1:]} ({role} can know it; nobody was asked)",
                                "short": f"{words}: {role}, nobody was asked"})
            for ref in fact["questions"]:
                if not answered(project, ref) and ref not in named:
                    missing.append({"id": ref, "line": _missing_text(project, ref, refs=own_block),
                                    "short": f"{words}: {_knows(project.item(ref))}"})
        if missing or not own:
            result.append({"technology": technology, "decision": bool(own), "missing": missing})
    return result


def _unasked_before_acceptance(project: Project) -> list[str]:
    """What the acceptance of a decided technology still needs and nobody was asked. An open question names itself."""
    entry, found = _deciding_round(project), {}
    for technology, facts in _fact_states(project, entry, unaccepted=True).items():
        if _settled(project, technology):
            found.update((code, DECIDING_FACTS[technology][code]) for code, fact in facts.items() if fact["state"] == "no question")
    return [f"{words[0].upper()}{words[1:]} ({role} can know it; nobody was asked)" for words, role in found.values()]


def _no_ai(project: Project, refs: bool = True) -> str:
    topic = project.depth_map().get("TOP-ai") or {}
    if topic.get("applies") is not False or not (topic.get("note") or "").strip():
        return ""
    basis = f" ({', '.join(topic['basis'])})" if refs and topic.get("basis") else ""
    return f"{topic['note'].strip().rstrip('.')}{basis}."


def undecided_text(project: Project, own_block: bool = True) -> list[str]:
    """What the conversation and the brief say about technologies without a final decision, one block each. Without
    `own_block`, for the conversation: also what the text of a provisional decision names itself, and no IDs."""
    blocks = [f"No AI: {reason}"] if (reason := _no_ai(project, refs=own_block)) else []
    for entry in _undecided(project, own_block):
        first = f"Also open for {entry['technology']}" if entry["decision"] and own_block else f"Not decided yet: {entry['technology']}"
        lines = [fact["line"] for fact in entry["missing"]]
        blocks.append(f"{first}\n\n" + (_listed_part("Missing", lines) if lines else "Every deciding fact is known."))
    if lines := _unasked_before_acceptance(project):
        blocks.append("Before the decision is accepted\n\n" + _listed_part("Missing", lines))
    return blocks


def _undecided_points(project: Project) -> tuple[list[str], set[str]]:
    """The same in one line per technology, and the questions that they name."""
    undecided = _undecided(project, own_block=False)
    return ([entry["technology"] + (f" ({'; '.join(fact['short'] for fact in entry['missing'])})" if entry["missing"] else "")
             for entry in undecided], {fact["id"] for entry in undecided for fact in entry["missing"] if fact["id"]})


def shown_decision(project: Project, dp: dict) -> str:
    """The state of one decision in words: the conversation and the decision's page show this text unchanged."""
    choice, replacement = dp.get("selection") or {}, dp.get("pendingSelection") or {}
    technology = is_technology_decision(project, dp)

    def chosen(selection: dict, *, pending: bool = False) -> str:
        if selection["by"] == WORKBENCH:
            return decision_text(project, dp, pending=pending)
        return f"{project.item(selection['option'])['name']}, chosen by {selection['by']}"

    if choice:
        text = chosen(choice)
    else:
        waits = [_missing_text(project, ref) for ref in _waits_for(project, dp)]
        text = ("Not decided yet." if technology else "Waits for a person's choice (CP3).") + (
            f"\n\n{_listed_part('Missing', waits)}" if waits else "")
    if replacement:
        text += f"\n\nProposed replacement, not effective yet:\n\n{chosen(replacement, pending=True)}"
    return text


BRIEF_HEADER_COPY = re.compile(r"[ \t]*·[ \t]*\*\*(?:Cycle:\*\*[ \t]*C\d{3,}|Maturity:\*\*[ \t]*M\d|"
                               r"Updated:\*\*[ \t]*\d{4}-\d\d-\d\d)(?=[ \t]*(?:·|$))")


def _direction_name(head: re.Match) -> str:
    return (head[1] or "").replace("*", "").strip().rstrip(".").strip()


def _decided_direction(name: str, options: list[str]) -> bool:
    """Whether a decision point covers a direction. One without a technology ends with the first choice."""
    def holds(text: str, words: str) -> bool:
        return bool(re.search(rf"(?<!\w){re.escape(words)}(?!\w)", text, re.I))

    short = re.sub(r"\s*\(.*", "", name)
    several = re.search(r"[,;/+&]|\b(?:and|with)\b", short)
    return not short or any(holds(option, short) or not several and holds(short, option) for option in options)


def _without_direction(text: str, options: list[str] | None = None) -> str:
    """Remove the directions that these options cover, by default all. In older briefs, only the marked line is
    unambiguous."""
    def covered(head: re.Match) -> bool:
        return options is None or _decided_direction(_direction_name(head), options)

    def kept(block: re.Match) -> str:
        heads = list(DIRECTION_HEAD.finditer(block[0]))
        if not heads or all(map(covered, heads)):
            return ""
        ends = [*(head.start() for head in heads[1:]), block[0].rindex(DIRECTION_END)]
        parts = [block[0][head.start():end].strip() for head, end in zip(heads, ends) if not covered(head)]
        return "\n".join([DIRECTION_START, "\n\n".join(parts), DIRECTION_END, ""])

    def marked_line(line: re.Match) -> str:
        return "" if covered(DIRECTION_HEAD.match(line[0])) else line[0]

    result, last = [], 0
    for block in DIRECTION_BLOCK.finditer(text):
        result += [LEGACY_DIRECTION.sub(marked_line, text[last:block.start()]), kept(block)]
        last = block.end()
    return "".join([*result, LEGACY_DIRECTION.sub(marked_line, text[last:])])


def _direction_lines(project: Project) -> list[tuple[str, str]]:
    """The technologies that the brief names without a decision point, and what each one waits for."""
    path = project.path(BRIEF)
    if not path.is_file():
        return []
    text = _authored_text(path.read_text(encoding="utf-8"))
    section = re.search(rf"(?ms)^## 4\. {BRIEF_SECTIONS[3]}[ \t]*$(.*?)(?=^## |\Z)", text)
    heads = list(DIRECTION_HEAD.finditer(section[1])) if section else []
    options = [project.item(ref)["name"] for dp in project.items("DP") if is_technology_decision(project, dp)
               for ref in dp["options"]]
    found = []
    for head, following in zip(heads, [*heads[1:], None]):
        name = _direction_name(head)
        if not name or _decided_direction(name, options):
            continue
        part = section[1][head.end():following.start() if following else None].partition(DIRECTION_END)[0]
        missing = re.search(r"(?m)^[ \t]*(?:\*\*)?Missing:(?:\*\*)?[ \t]*(\S.*)?((?:\n+[ \t]*[-*] .*)*)", part)
        waits = [missing[1] or "", *re.findall(r"(?m)^[ \t]*[-*] (.*)", missing[2])] if missing else []
        waits = "; ".join(" ".join(entry.split()).rstrip(".") for entry in waits if entry.strip())
        found.append((name, "provisional, no decision yet" + (f"; waits for {waits}" if waits else "")))
    return found


def _with_decisions(project: Project, text: str) -> str:
    """The brief with its sections about decisions. Text that somebody wrote there stays below its label."""
    points, open_blocks, strategy = project.items("DP"), undecided_text(project), []
    if not points and not open_blocks:
        if DECISIONS_START not in text:
            return text
        open_blocks = ["Nothing is decided yet."]
    for dp in points:
        title = _local_link(BRIEF, dp["file"], f"{dp['id']} {dp['title']}") if dp.get("file") else _plain(
            f"{dp['id']} {dp['title']}")
        chosen = dp.get("selection") or {}
        reason = _reason_parts(chosen["reason"]).get("Why") if chosen.get("by") == WORKBENCH else None
        why = f". Why: {_plain(reason)}" if reason else f". Chosen by {_plain(chosen['by'])}." if chosen else ""
        strategy.append(f"- {title}{_plain(_decision_state(project, dp).removeprefix(dp['title']))}{why}")
    strategy = ["\n".join(strategy)] * bool(strategy) + [
        _plain_block(part) for block in open_blocks for part in block.split("\n\n")]
    records = [f"| {_local_link(BRIEF, adr['file'], adr['id'])} | {_plain(adr['title'])} | {adr['status']} | "
               f"{adr.get('decisionPoint') or '–'} |" for adr in project.items("ADR")]
    table = "\n".join(["| Record | Title | Status | Decision point |", "| --- | --- | --- | --- |", *records])
    for number, content in ((4, "\n\n".join(strategy)),
                            (9, table if records else "No decision record yet. Section 4 has the decisions.")):
        if number == 9 and not points:
            continue
        heading = f"## {number}. {BRIEF_SECTIONS[number - 1]}"
        found = re.search(rf"(?ms)^({re.escape(heading)}[ \t]*\r?\n)(.*?)(?=^## |\Z)", text)
        written = DECISIONS_BLOCK.sub("", found[2], count=1) if found else ""
        rest = text[found.end():] if found else ""
        if number == 4 and any(dp.get("selection") and is_technology_decision(project, dp) for dp in points):
            written = _without_direction(written, [
                project.item(ref)["name"] for dp in points if dp.get("selection") and is_technology_decision(project, dp)
                for ref in dp["options"]])
        section = (found[1] if found else f"{heading}\n") + f"\n{DECISIONS_START}\n\n{content}\n\n{DECISIONS_END}"
        if written.strip() not in ("", "_Not yet known._"):
            # Without a decision the text is still the current one, for example the direction of a first conversation.
            section += f"\n\n{EARLIER}\n\n{written}" if points else "\n\n" + written.lstrip("\r\n")
        else:
            section += "\n\n" if rest else "\n"
        text = (text[:found.start()] if found else f"{text}\n\n") + section + rest
    return text


def _shown_work(project: Project, *, finished: bool = False) -> list[tuple[str, str, str, dict]]:
    """Each experiment and each demo: what it is, how far it is, its page links as label and path."""
    spikes = {"proposed": "not approved yet", "approved": "approved, not run yet", "running": "running",
              "cancelled": "cancelled"}
    demos = {"requested": "nothing to show yet", "storyboard-draft": "storyboard not approved yet",
             "storyboard-approved": "storyboard approved", "prototyping": "in progress",
             "recorded": "recorded, not approved yet", "final-approved": "approved", "rejected": "rejected"}
    found = []
    for item in project.items("SPK"):
        state = (item.get("outcome") or "closed").replace("-", " ") if item["status"] == "closed" else spikes.get(item["status"])
        if state and (item["status"] == "closed" or not finished):
            found.append(("Experiment", item["question"], state,
                          {**item, "links": [("plan", item.get("plan")), ("result", item.get("result"))]}))
    for item in project.items("DEM"):
        state = demos.get(item["status"])
        if state and (item["status"] == "final-approved" or not finished):
            media = {ref: Path(ref).name for ref in item.get("media") or []}
            pages = [item.get("prototypeLink"), *(path.relative_to(project.root).as_posix() for path in sorted(
                project.path("10-Demonstrations").glob(f"{item['id']}-*/prototype-link.md")))]
            links = {**{ref: "how to open the prototype" for ref in pages if ref}, **media}
            found.append(("Demo", item.get("intent") or item["type"].replace("-", " "), state,
                          {**item, "links": [(label, ref) for ref, label in links.items()]}))
    return found


def _shown_links(project: Project, source: str, item: dict) -> list[str]:
    return [_local_link(source, ref, label) for label, ref in item["links"]
            if is_project_path(ref) and project.path(ref).is_file()]


def _shown_lines(project: Project, source: str) -> list[str]:
    return [f"- {kind}: {_plain(what)} ({'; '.join([state, *_shown_links(project, source, item), item['id']])})"
            for kind, what, state, item in _shown_work(project)]


def _shown_section(project: Project) -> str:
    lines = []
    for kind, what, state, item in _shown_work(project, finished=True):
        data = {"synthetic-only": "invented data only", "customer-data-approved": "with approved customer data"}.get(item.get("dataPolicy"))
        links = _shown_links(project, BRIEF, item)
        lines += [f"- **{kind} {item['id']}:** {_plain(what)}",
                  f"  - {'Result' if kind == 'Experiment' else 'State'}: {'; '.join(filter(None, [state, data]))}"]
        if item.get("implication"):
            lines.append(f"  - What it means: {_plain(item['implication'])}")
        if links:
            lines.append(f"  - Files: {', '.join(links)}")
    return "\n".join(lines)


def _current_risks(project: Project) -> list[dict]:
    return sorted((r for r in project.items("RSK") if r["status"] in ("open", "accepted")),
                  key=lambda r: [("high", "medium", "low").index(r[key]) for key in ("impact", "likelihood")])


def _risk_table(risks: list[dict]) -> str:
    return "\n".join(["| Risk | Likelihood | Impact | Mitigation | Status | Reference |", "| --- | --- | --- | --- | --- | --- |"] + [
        "| " + " | ".join(_plain(cell or "–") for cell in (r["description"], r["likelihood"], r["impact"],
                                                         _stop(r) or r.get("mitigation"),
                                                         r["status"], r["id"])) + " |" for r in risks]) if risks else ""


def _risk_lines(project: Project) -> str:
    """The risks that are high or grow already. The backlog has all of them."""
    risks = _current_risks(project)
    shown = [r for r in risks if r["impact"] == "high" or _stop(r)] or risks
    more = f"\n\n{len(risks) - len(shown)} more with a lower impact: {_local_link(BRIEF, BACKLOG, 'backlog')}"
    return _risk_table(shown) + more * (len(shown) < len(risks))


def _view_link(project: Project, diagram: dict) -> str:
    return _local_link(BRIEF, (_current_renders(project, diagram) or [diagram["source"]])[0], diagram["id"])


def _constraint_lines(project: Project, text: str) -> str:
    """The requirements that the brief names nowhere else. The measure of a scenario says what a quality asks for; the
    exact words of a constraint count, so it stays."""
    drivers = [d for d in project.items("DRV") if d.get("status") != "obsolete"]
    goals = re.search(rf"(?ms)^## 1\. {BRIEF_SECTIONS[0]}[ \t]*$(.*?)(?=^## |\Z)", text)
    named = set(re.findall(r"\bDRV-\d+", goals[1] if goals else ""))
    measured = {ref for q in project.items("QAS") for ref in q.get("drivers", [])}
    shown = [d for d in drivers if (d["type"], d["priority"]) == ("constraint", "must")
             or not (d["id"] in named or d["type"] == "quality" and d["id"] in measured)]
    lines = [f"- {_plain(d['statement'])} ({'' if d['priority'] == 'must' else d['priority'] + ', '}{d['id']})" for d in shown]
    if len(shown) < len(drivers):
        lines += [""] * bool(lines) + ["Goals are in section 1, measurable requirements in section 10."]
    return "\n".join(lines)


def _block_lines(project: Project) -> str:
    lines = []
    for part in project.items("COMP"):
        facts = [_plain(part.get("product") or part.get("technology") or ""), part["status"]]
        if (question := part.get("openQuestion")) and not answered(project, question):
            facts.append(f"open: {question}")
        lines.append(f"- **{_plain(part['name'])}** ({'; '.join(filter(None, [*facts, part['id']]))})"
                     + (f": {_plain(part['description'])}" if part.get("description") else ""))
    views = [_view_link(project, d) for d in project.items("DIA") if d["type"] in ("c4-container", "ms-solution")]
    return "\n".join(lines + ["", f"Pictures: {', '.join(views)}"] * bool(lines and views))


def _runtime_lines(project: Project) -> str:
    """Each flow with its sign-ins and protocols, which its sequence leaves out. Without a sequence, its steps too."""
    lines, tables = [], []
    for flow in project.items("FLW"):
        views = [_view_link(project, d) for d in project.items("DIA")
                 if d["type"] == "sequence" and flow["id"] in d.get("flows", [])]
        facts = [f"{len(flow['steps'])} step{'s' if len(flow['steps']) != 1 else ''}"]
        for label, key in (("sign-in", "auth"), ("over", "protocol")) if views else ():
            if values := dict.fromkeys(_plain(one) for step in flow["steps"] for one in (step.get(key) or "").split(", ") if one):
                facts.append(f"{label} {', '.join(values)}")
        lines.append(f"- {_plain(flow['name'])}: {'; '.join(facts)} ({', '.join([*views, flow['id']])})")
        if not views:
            name = {c["id"]: c["name"] for c in project.items("COMP")}
            tables += ["", f"| {flow['id']} | From | To | What happens | Protocol | Sign-in |",
                       "| --- | --- | --- | --- | --- | --- |"]
            tables += ["| " + " | ".join(_plain(cell or "–") for cell in (
                f"{id_number(flow['id'])}.{step['n']}", name.get(step["from"], step["from"]), name.get(step["to"], step["to"]),
                step["interaction"], step.get("protocol"), step.get("auth"))) + " |" for step in flow["steps"]]
    return "\n".join(lines + tables)


def _scenario_lines(project: Project) -> str:
    lines = [f"- {_plain(q['stimulus'])}: {_plain(q['measure'])} ({q['id']})" for q in project.items("QAS")]
    return "\n".join([*lines, "", f"More about each one: {_local_link(BRIEF, QAS_MD, 'quality scenarios')}"]) if lines else ""


def _unknown_lines(project: Project) -> str:
    lines = [f"- Assumption: {_plain(a['statement'])} (impact if wrong: {a['impactIfWrong']}; "
             + (f"to check with {a['validationQuestion']}; " if a.get("validationQuestion") else "") + f"{a['id']})"
             for a in project.items("ASM") if a["status"] == "unvalidated"]
    if project.items("Q"):
        lines += [""] * bool(lines) + [f"Every open question, with who can answer it: {_local_link(BRIEF, BACKLOG, 'backlog')}"]
    return "\n".join(lines)


def _without_records(text: str) -> str:
    """The brief as it was before the parts from the registers came in."""
    def written(section: re.Match) -> str:
        if section[3].strip():
            return section[1] + section[3]
        end = "\r\n" if section[1].endswith("\r\n") else "\n"
        return "" if section[2] == SHOWN_WORK else f"{section[1]}{end}{NOT_KNOWN}{end}{end}"

    return RECORDS_SECTION.sub(written, text)


def _with_records(project: Project, text: str) -> str:
    """The brief with what the registers say. Text that somebody wrote in such a section stays below, except for the
    copies of the register from older builds: they go on the first refresh, even when no entries are shown."""
    def copied(entry: re.Match) -> str:
        refs = re.findall(OLD_COPY[title], entry[0])
        return "" if any(project.item(f"FLW-{ref:0>3}" if title == RUNTIME else ref) for ref in refs) else entry[0]

    present = {section[2] for section in RECORDS_SECTION.finditer(text)}
    text = _without_records(text)
    end = "\r\n" if "\r\n" in text else "\n"
    for title, content in ((SHOWN_WORK, _shown_section(project)), (CONSTRAINTS, _constraint_lines(project, text)),
                           (BLOCKS, _block_lines(project)), (RUNTIME, _runtime_lines(project)),
                           (SCENARIOS, _scenario_lines(project)), (RISKS, _risk_lines(project)),
                           (UNKNOWNS, _unknown_lines(project))):
        heading = f"## {title}"
        found = re.search(rf"(?ms)^({re.escape(heading)}[ \t]*\r?\n)(.*?)(?=^## |\Z)", text)
        written = found[2] if found else ""
        if found and title not in present:
            written = re.sub(r"\A(\s*)Not yet known\.?(\s*)\Z", rf"\1{NOT_KNOWN}\2", written)
            rest = LIST_OR_ROW.sub(copied, written)
            if rest != written:
                written = EMPTY_TABLE.sub("", rest)
                written = written if written.strip() else f"{end}{NOT_KNOWN}{end}{end}"
            text = text[:found.start(2)] + written + text[found.end(2):]
        if not content and (not found or title == SHOWN_WORK):
            continue
        # Keep the markers even without records so later authored rows aren't mistaken for legacy copies.
        content = content.replace("\n", end)
        body = f"{end}{content}{end}{end}" if content else ""
        block = f"{end}{RECORDS_START}{end}{body}{RECORDS_END}{end}"
        if found:
            stop = found.start(2) + len(written)
            if content and written.strip() in ("", NOT_KNOWN):
                written = end
            elif not written.strip():
                written = f"{end}{NOT_KNOWN}{end}{end}"
            text = text[:found.start(2)] + block + written + text[stop:]
        else:
            number = int(title.partition(".")[0]) if title != SHOWN_WORK else 0
            later = next((h for h in re.finditer(r"(?m)^## (\d+)\. ", text) if int(h[1]) > number), None)
            before, after = (text[:later.start()], text[later.start():]) if later else (text.rstrip() + end + end, "")
            text = f"{before}{heading}{end}{block}{end}{after}"
    return text


def _refresh_decisions(project: Project) -> None:
    path = project.path(BRIEF)
    if path.is_file():
        text = path.read_bytes().decode("utf-8")
        updated = _with_records(project, _with_decisions(project, text))
        if updated != text:
            write_text(path, updated)


def _managed_text(original: str, state: str, path: str) -> str:
    block = f"{HANDOFF_START}\n{state.strip()}\n{HANDOFF_END}"
    if HANDOFF_START not in original and HANDOFF_END not in original:
        return block + "\n\n" + original
    if (original.count(HANDOFF_START) != 1 or original.count(HANDOFF_END) != 1
            or original.index(HANDOFF_END) < original.index(HANDOFF_START)):
        raise WorkbenchError(f"{path}: repair the ambiguous generated section; manual text was not replaced")
    return original[:original.index(HANDOFF_START)] + block + original[original.index(HANDOFF_END) + len(HANDOFF_END):]


def _local_link(source: str, target: str, label: str) -> str:
    relative = posixpath.relpath(target, posixpath.dirname(source))
    return f"[{_plain(label)}]({quote(relative)})"


def _must_count(project: Project) -> int:
    return sum(d["priority"] == "must" and d.get("status") != "obsolete" for d in project.items("DRV"))


def _earlier_record(project: Project, dp: dict) -> dict | None:
    """The accepted record that the points belong to, once a replacement is proposed or accepted. Its comparison is frozen,
    so the points say nothing about the replacement."""
    current = adr = project.item(dp.get("adr") or "")
    while (previous := project.item((adr or {}).get("supersedes") or "")) and previous.get("acceptedBy"):
        adr = previous
    return adr if dp["status"] == "decided" and (dp.get("pendingSelection") or adr is not current) else None


def _comparison(project: Project, dp: dict) -> str:
    weights, totals = _weighted_scores(project, dp)
    if not totals:
        return "No weighted assessment recorded."
    rows = ["| Criterion (weight) | " + " | ".join(totals) + " |", "| --- | --- | --- | --- |"]
    for name, weight in weights.items():
        values = [str(project.item(ref)["scores"][name]) for ref in totals]
        rows.append(f"| {_plain(name)} ({weight}) | " + " | ".join(values) + " |")
    earlier = _earlier_record(project, dp)
    possible = totals if earlier else _eligible(project, dp, totals)
    rows.append("| **Weighted total** | " + " | ".join(
        str(score) if ref in possible else f"{score}, ruled out by {', '.join(project.item(ref)['ruledOutBy'])}"
        for ref, score in totals.items()) + " |")
    if earlier:
        latest = dp.get("pendingSelection") or dp["selection"]
        return "\n".join([*rows, "", f"These points belong to the earlier decision {earlier['id']} of "
                          f"{earlier['acceptedBy']['at'][:10]}." + (" The facts under Why outweigh them."
                                                                   if latest["by"] == WORKBENCH else "")])
    best = max(possible.values(), default=0)
    leaders = [ref for ref, score in possible.items() if score == best]
    if leaders:
        rows += ["", ("Tie: " if len(leaders) > 1 else "Score leader: ") + ", ".join(leaders) + ". Not a selection."]
    for ref, score in totals.items():
        if ref not in possible or score >= best:
            continue
        gains = {k: (3 - project.item(ref)["scores"][k]) * w for k, w in weights.items()}
        rows.append(f"- {ref}: needs {best - score + 1} more to lead with other scores fixed. "
                    "Maximum gain per criterion: " + ", ".join(f"{_plain(k)} +{v}" for k, v in gains.items()) + ".")
    return "\n".join(rows)


def _objection_line(project: Project, dp: dict) -> str:
    """The last objection and what applies. The reason stands above it, unless an accepted decision stayed as it was."""
    last = dp["objections"][-1]
    choices = [dp.get(key) or {} for key in ("selection", "pendingSelection")]
    words, name = last["text"].strip(), _plain(project.item(last["option"])["name"])
    if last["option"] not in [choice.get("option") for choice in choices]:
        outcome = f"Outcome then: {name}, decided again since."
    else:
        outcome = f"Outcome: {name}." + ("" if last["reason"] in [choice.get("reason") for choice in choices]
                                         else f" {_plain(last['reason'])}")
    return (f"Objection by {_plain(last['by'])}, {last['at'][:10]}: {_plain(words)}{'' if words[-1:] in '.!?' else '.'} "
            f"{outcome}")


def _conflict_line(conflict: dict, source: str, blocks: str = "") -> str:
    """A contradiction in one line. Both statements stand in full in the context summary only."""
    link = _local_link(source, CONTEXT_SUMMARY, "Both statements")[:-1] + "#contradictions)"
    return (f"- Two sources disagree: {_plain(conflict['subject'])} ({_plain(conflict['owner'])} can settle it; "
            f"{', '.join([conflict['id'], *conflict['questions']])})" + (f" | Blocks: {blocks}" if blocks else "") + f" | {link}")


def _decision_line(project: Project, dp: dict, source: str) -> str:
    """A decision in one line: its state, everything that it still waits for with who can settle it, and the links. The
    reasons stand on its own page only, for the brief also the checks."""
    title = f"{dp['id']} {dp['title']}"
    line = [(_local_link(source, dp["file"], title) if dp.get("file") else _plain(title))
            + _plain(_decision_state(project, dp).removeprefix(dp["title"]))]
    records = [adr for adr in project.items("ADR") if adr.get("decisionPoint") == dp["id"] and adr["status"] != "superseded"]
    selection = dp.get("pendingSelection") or dp.get("selection") or {}
    if dp["status"] != "decided" or dp.get("pendingSelection"):
        waits = dict.fromkeys(ref for refs in (_waits_for(project, dp), *(
            unresolved(project, adr) for adr in records if adr["status"] == "proposed")) for ref in refs)
        checks = _open_checks(project, dp, selection, waits)
        line += [f"Waits for {', '.join(_plain(_short_missing(project, ref)) for ref in waits)}"] * bool(waits)
        line += [f"{len(checks)} check{'s' * (len(checks) > 1)} before acceptance" if source == BRIEF else
                 f"Check before acceptance: {'; '.join(map(_plain, checks))}"] * bool(checks)
    if (dp.get("selection") or {}).get("cycle") == project.current_cycle() and (correction := _correction(project, dp)):
        line.append(_plain(correction))
    if dp.get("objections"):
        line.append("Objection by {by}, {at:.10}".format_map({**dp["objections"][-1], "by": _plain(dp["objections"][-1]["by"])}))
    line += [f"{_local_link(source, adr['file'], adr['id'])} {adr['status']}" for adr in records]
    return "- " + " | ".join(line)


def _acceptance_checks(project: Project, adr: dict, dp: dict) -> list[str]:
    """What a proposed record still waits for besides its decision: questions, then checks that only a text names."""
    waits = _waits_for(project, dp)
    refs = [ref for ref in unresolved(project, adr) if ref not in waits]
    selection = next((choice for key in ("pendingSelection", "selection")
                      if (choice := dp.get(key) or {}).get("option") == adr.get("chosenOption")), {})
    return refs + _open_checks(project, dp, selection, [*waits, *refs])


def _record_state(project: Project, adr: dict, dp: dict) -> str:
    return (f"Decision: {_local_link(adr['file'], dp['file'], dp['id'])} / {adr.get('chosenOption') or 'not selected'}. "
            f"Decision blockers: {_plain(', '.join(_waits_for(project, dp))) or 'none'}. "
            f"ADR-only checks: {'; '.join(map(_plain, _acceptance_checks(project, adr, dp))) or 'none'}.")


def _choice_lines(project: Project, dp: dict, source: str) -> list[str]:
    label = f"{dp['id']} {dp['title']}"
    label = _local_link(source, dp["file"], label) if dp.get("file") and dp["file"] != source else _plain(label)
    choice = dp.get("selection") or {}
    replacement = dp.get("pendingSelection") or {}
    technology = is_technology_decision(project, dp)
    own = choice.get("by") == WORKBENCH
    provisional = is_provisional(project, dp)
    state = "Provisional" if provisional else "In force" if dp["status"] == "decided" else "Not accepted yet"

    def chosen(selection):
        if selection["by"] != WORKBENCH:
            return f"{selection['option']} by {_plain(selection['by'])}"
        return f"{_plain(_choice(project, selection['option'])['label'])}, decided by the Workbench"

    selected = f"{state}: {chosen(choice)}" if choice else "Not decided yet" if technology else "Awaiting CP3"
    lines = [f"- {label} | {selected}"]
    if own:
        lines += _decision_lines(decision_text(project, dp))
    if replacement:
        kind = "Provisional" if is_provisional(project, dp, pending=True) else "Proposed"
        lines.append(f"  - {kind} replacement: {chosen(replacement)}; not effective.")
        if replacement["by"] == WORKBENCH:
            lines += _decision_lines(decision_text(project, dp, pending=True))
    if dp.get("objections"):
        lines.append(f"  - {_objection_line(project, dp)}")
    advice = _plain_advice(project, dp)
    if dp["status"] == "decided" and WORKBENCH not in (choice.get("by"), replacement.get("by")):
        _, totals = _weighted_scores(project, dp)
        recommended = (dp.get("recommendation") or {}).get("option")
        if recommended in totals and totals[recommended] < max(totals.values()):
            advice = "Historical advice differs from the score leader; reassess before any new choice. " + advice
    lines.append("  - Advice: " + advice.replace("\n", "\n    "))
    waits = _waits_for(project, dp)
    if waits and not technology:
        lines.append("  - CP3 waits for " + ", ".join(waits))
    elif waits and not choice:
        lines += _decision_lines(shown_decision(project, dp))
    for adr in project.items("ADR"):
        if adr.get("decisionPoint") == dp["id"]:
            link = _local_link(source, adr["file"], adr["id"])
            waits = unresolved(project, adr) if adr["status"] == "proposed" else []
            lines.append(f"  - {link}: {adr['status']} ({adr.get('chosenOption') or 'not selected'})"
                         + (", CP5 waits for " + ", ".join(waits) if waits else ""))
    return lines


def _plain(value: object) -> str:
    """One line of a person's text that can't become markup, a link or a generated-block marker."""
    text = " ".join(str(value).split()).replace("&", "&amp;")
    for char, code in (("<", "&lt;"), (">", "&gt;"), ("[", "&#91;"), ("]", "&#93;"), ("`", "&#96;"),
                       ("*", "&#42;"), ("_", "&#95;"), ("~", "&#126;"), ("|", "&#124;"), ("\\", "&#92;"),
                       ("://", "&#58;//"), ("@", "&#64;")):
        text = text.replace(char, code)
    return re.sub(r"(?i)\b(www)\.", r"\1&#46;", text)


def _plain_cell(value: object) -> str:
    return _plain(value).replace("&#124;", r"\|")


def _plain_block(text: str) -> str:
    """A part of the decision text; its lists stay lists."""
    return "\n".join(f"- {_plain(line[2:])}" if line.startswith("- ") else _plain(line) for line in text.splitlines())


def _decision_lines(text: str) -> list[str]:
    """The decision text below the line that names the state and the technology."""
    return [f"    {line}" if line.startswith("- ") else f"  - {line}"
            for line in _plain_block(text).splitlines()[1:] if line.strip()]


def _answer_lines(project: Project) -> list[str]:
    """Each answer and proposal in full, for the context summary."""
    lines, topic = [], None
    for entry in current_answers(project):
        if not lines:
            lines += ["", "## Answers from this project"]
        if entry["topic"] != topic:
            topic = entry["topic"]
            lines += ["", f"### {TOPIC_NAMES.get(topic, topic)}", ""]
        source, date = entry["responseSource"], entry["at"][:10]
        source = f"{entry['source']}, " + ("response source unknown" if source == "unknown" else f"{source} response")
        lines += [f"- {entry['id']}: {_plain(entry['question'])}", f"  - Answer: {_plain(entry['answer'])}"]
        if entry["source"] == "file":
            statement = project.item(entry["evidence"])
            date = statement["sourceDate"]
            source = f"{'inferred from' if statement.get('inferred') else 'from a file'}: {_plain(statement.get('sourceTitle') or statement['sourceId'])}, {entry['evidence']}"
            if " ".join(statement["statement"].split()) not in entry["answer"]:
                lines.append(f"  - Statement: {_plain(statement['statement'])}")
        lines.append(f"  - {_plain(entry['by'])}, {date}; {source}; {entry['status']}")
    proposals = current_proposals(project)
    if proposals:
        lines += ["", "## Proposals awaiting a person's confirmation", ""]
    for entry in proposals:
        origin = ("scripted test response in the name of" if entry["responseSource"] == "scripted"
                  else "delegated to the assistant by")
        lines += [f"- {entry['id']}: {_plain(entry['question'])}", f"  - Proposal: {_plain(entry['answer'])}",
                  f"  - {origin} {_plain(entry['by'])}, {entry['at'][:10]}; not an answer, still open"]
    return lines


def _waiting_decisions(project: Project) -> list[tuple[str, str, str, str]]:
    """What waits for a person at a checkpoint: the question, who can settle it, what it means, and its reference.
    A card stands for its subject. Without one, it's a proposed source, a record or a rule that only needs a choice."""
    people = project.require_manifest()["people"]
    owner = people.get("primaryOwner") or UNASSIGNED_ROLE
    pending = _pending_gates(project)
    asked = {q.get("ref") for q in pending}
    due = [(q["title"], _knows(q), q.get("whyItMatters") or "", f"{q['id']}, {_checkpoint_name(q)}") for q in pending]
    if not any(q.get("variant") == "source-inclusion" for q in pending):
        due += [(f"May the source '{s['title']}' be used?", owner, "Nobody reads it until somebody agrees.", f"{s['id']}, CP1")
                for s in project.items("SRC") if s.get("status") == "proposed"]
    due += [(f"Which option applies: {dp['title']}?", owner, "Nobody can go on with this part before somebody chooses.",
             f"{dp['id']}, CP3") for dp in project.items("DP")
            if not is_technology_decision(project, dp) and not dp.get("selection") and dp["id"] not in asked
            and not _waits_for(project, dp)]
    for adr in project.items("ADR"):
        dp = project.item(adr.get("decisionPoint") or "") or {}
        if (adr["status"] == "proposed" and adr["id"] not in asked and not unresolved(project, adr)
                and not (dp and (_waits_for(project, dp) or is_provisional(project, dp)))
                and not _agreed(dp)):
            due.append((f"Is the decision '{adr['title']}' accepted?", ", ".join(people.get("deciders") or [owner]),
                        "It isn't in force until a named person accepts it.", f"{adr['id']}, CP5"))
    return due


def _new_sources(project: Project, cycle: str) -> list[dict]:
    return [s for s in project.items("SRC") if s.get("createdCycle") == cycle]


def _handoff_documents(project: Project, cycle: str) -> dict[str, str]:
    entry = project.cycle_record(cycle)
    pack = latest_meeting_pack(project)
    budget = question_budget(project, cycle)
    legacy = entry.get("legacyRecommendations", {})
    points = project.items("DP")
    must, remaining = _must_count(project), budget["openInformation"]
    facts = [f"{must} mandatory requirement{'s' if must != 1 else ''}; "
             f"{remaining} open question{'s' if remaining != 1 else ''}; "
             f"{budget['meetingItems']} for the meeting.", budget["statement"]]
    brief_context = []
    if entry.get("provisionalEvidence"):
        item = _provisional_evidence(project, entry)
        owner = project.require_manifest()["people"]["primaryOwner"]
        statement = _plain(_attributed(item))
        brief_context = [f"Initial brief ({item['id']}, {item['sourceId']}): {statement}"]
        facts[0] = (f"**Provisional discovery, not an accepted design.** The design and its views remain open.\n\n"
                    f"**Next:** {_plain(owner)} to verify scope, constraints and success criteria "
                    f"with the customer.\n\n{facts[0]}")
    caveats = []
    research = 0
    for item in project.items("EVD"):
        if item.get("sourceType") == "web-public" and item.get("research") and item["freshness"] == "current":
            citation = project.item(item["sourceId"]) or {}
            if citation.get("status") != "included":
                continue
            _check_research(item, citation)
            research += 1
        source = _evidence_source_text(project, item)
        additions = _unsupported_terms(item["statement"], source) if source else []
        if item.get("inferred") or additions:
            detail = _plain(", ".join(additions)) or "inference"
            caveats.append(f"- {item['id']} ({item['sourceId']}): unverified {detail}; confirm attribution.")
    open_items = _open_information(project)
    disagreements = _open_conflicts(project)
    settling = {ref for c in disagreements for ref in c["questions"]}  # The line of the contradiction names them.
    blockers, questions, blocked = [], [], {}
    for q in sorted(open_items, key=lambda q: (-priority(project, q, cycle, entry["sparse"])["score"], id_number(q["id"]))):
        verify = q.get("verifyWith") or {}
        role = (q.get("deferral") or {}).get("owner") or verify.get("stakeholderRole") or UNASSIGNED_ROLE
        targets = [s["id"] for s in points + project.items("ADR") if q["id"] in prerequisites(project, s)]
        topic = f"{q['id']} ({_plain(role)}; {_shown_status(project, q)}): {_plain(q['title'])}"
        if targets:
            blocked[q["id"]] = targets
            topic += " | Blocks: " + ", ".join(targets)
            if q["id"] not in settling:
                blockers.append("- " + topic)
        questions.append((role, topic, q))

    def conflicts(rel, listed=()):
        return [_conflict_line(c, rel, ", ".join(dict.fromkeys(ref for q in c["questions"] for ref in blocked.get(q, []))))
                for c in disagreements if not {*c["questions"]} & {*listed}]

    def decisions(rel):
        settled = [dp for dp in points if rel == BRIEF and dp["status"] == "decided" and dp.get("file") and not is_provisional(project, dp)
                   and not dp.get("pendingSelection") and not dp.get("objections") and not _correction(project, dp)]
        names = ", ".join(_local_link(rel, dp["file"], f"{dp['id']} {dp['title']}") for dp in settled)
        return [*([f"- In force, with the reasons in section 4: {names}"] if settled else []),
                *(_decision_line(project, dp, rel) for dp in points if dp not in settled),
                *(f"- {_plain(name)}: {_plain(state)}" for name, state in _direction_lines(project))]

    def views(rel):
        rows = []
        for diagram in project.items("DIA"):
            target = diagram["source"]
            link = _local_link(rel, target, f"{diagram['id']} {diagram['title']}")
            current = _current_renders(project, diagram)
            images = ", ".join(_local_link(rel, image, Path(image).suffix[1:].upper()) for image in current)
            rows.append(f"- {link} ({diagram['type']}): " + (images or "source only; no verified render"))
        return rows or ["No view source registered."]

    docs = {}
    for dp in points:
        if dp["id"] in legacy:
            continue
        rel = dp.get("file")
        if not rel or not re.fullmatch(rf"03-Options/{dp['id']}-[\w-]+\.md", rel):
            raise WorkbenchError(f"{dp['id']}: register a decision page in 03-Options")
        page = project.path(rel)
        generated = not page.exists() or OPTION_PAGE in page.read_text(encoding="utf-8")
        lines = ["## Current decision", *_choice_lines(project, dp, rel)]
        if generated:
            lines += [OPTION_PAGE, f"# {dp['id']} - {_plain(dp['title'])}", "## Criteria",
                      *[f"- {_plain(c['name'] if isinstance(c, dict) else c)}" for c in dp["criteria"]], "## Options"]
            for ref in dp["options"]:
                option = project.item(ref)
                lines.append(f"### {ref} - {_plain(option['name'])}")
                for key in ("summary", "fitsWhen", "advantages", "disadvantages", "risks", "reversibility"):
                    if option.get(key):
                        values = option[key] if isinstance(option[key], list) else [option[key]]
                        lines.append(f"- {key}: " + "; ".join(_plain(v) for v in values))
            lines.append("## Comparison")
        if earliest := dp.get("earliest"):
            lines += ["", f"Earliest date: {earliest['date']} ({_plain(earliest['why'])})."]
        lines += ["", _comparison(project, dp)]
        docs[rel] = "\n".join(lines)
    for adr in project.items("ADR"):
        if adr["status"] != "proposed" or not adr.get("decisionPoint"):
            continue
        if not re.fullmatch(rf"05-Decisions/{adr['id']}-[a-z0-9-]+\.md", adr["file"]):
            raise WorkbenchError(f"{adr['id']}: cannot refresh an unrelated decision file")
        dp = project.item(adr["decisionPoint"])
        if not dp or not dp.get("file"):
            raise WorkbenchError(f"{adr['id']}: missing option page")
        docs[adr["file"]] = _record_state(project, adr, dp)
    elsewhere = [f"{count} {name}{'s' if count != 1 else ''}{more}" for count, name, more in (
        (len(current_answers(project)), "answer", ""),
        (len(current_proposals(project)), "proposal", " that nobody confirmed yet"),
        (research, "statement", " from product research")) if count]
    docs[BRIEF] = "\n".join([
        f"## Current architecture - {cycle}", *brief_context, facts[0], *decisions(BRIEF), "### Open information", *blockers,
        *conflicts(BRIEF), *caveats,
        *([f"- Every open question ({remaining}), with who can answer it: {_local_link(BRIEF, BACKLOG, 'backlog')}"] if remaining else []),
        *([f"- In the {_local_link(BRIEF, CONTEXT_SUMMARY, 'context summary')}: {', '.join(elsewhere)}"] if elsewhere else []),
        "### Views", *views(BRIEF)])
    if not pack:
        return _with_notice(project, docs)
    folder = pack.relative_to(project.root).as_posix()
    agenda, sheet, slides = [f"{folder}/{name}" for name in HANDOFF_MEETING_PAGES]
    summary = f"11-Cycle-History/{cycle}/cycle-summary.md"
    reviewed = _review_for_preparation(project, cycle)
    owner = project.require_manifest()["people"].get("primaryOwner")

    def named(severity):
        return [f"- {_plain(f['description'])} {_plain(f['consequence'])} "
                f"({_plain(f.get('owner') or owner or UNASSIGNED_ROLE)} can settle it; {f['id']}, {severity})"
                for f in open_findings(project, (severity,))]

    blocking, findings = named("blocking"), named("major")
    deferred = [f"- {_plain(f['description'])} {_plain(f.get('dispositionNote') or '')} "
                f"({_plain(f.get('dispositionBy') or '')}: {f['disposition']}; {f['id']})"
                for f in project.items("F") if f["disposition"] in ("deferred", "accepted-risk")]
    decisions_due = [f"- {_plain(words)} ({refs})" for words, _, _, refs in _waiting_decisions(project)]
    outstanding = blocking + findings + blockers + conflicts(agenda) + deferred
    review_status = (f"Review: {reviewed.get('outcome') or 'outstanding'} "
                     f"({reviewed.get('iteration', 0)}/{review_limit(project)}). Reviewer independence: unverified.")
    # The numbers and the state of the review are for the team, not for the meeting.
    notice = [facts[0].rpartition("\n\n")[0]] if entry.get("provisionalEvidence") else []
    if scripts := _check_cp6(project, entry):
        scripted = f"Scripted routes only, not approvals: {', '.join(scripts)}."
        review_status += f" {scripted}"
        notice = [*notice, scripted]
    meeting = _meeting(project)
    when = " - ".join(_plain(meeting[key]) for key in ("title", "date", "details") if key in meeting)
    approvals = [f"- {a['checkpoint']}: {_plain(a['decision'])}, by {_plain(a['by'])}"
                 + (f" ({', '.join(a['refs'])})" if a.get("refs") else "") for a in entry.get("approvals", [])]
    sources = [f"- {_plain(s['title'])} ({s['status']}; {s['id']})" for s in _new_sources(project, cycle)]
    growing = [f"- {_plain(_stop(risk))}. {_plain(risk['description'])} ({risk['id']})" for risk in _growing(project)]
    docs[summary] = "\n".join([f"# {cycle} - not saved yet"] + [
        line for heading, lines in (
            ("Before the meeting, not done yet", growing), ("Decisions needed", decisions_due or ["None."]), ("Blocking findings", blocking or ["None."]),
            ("Contradictions", conflicts(summary)), ("Open questions that a decision waits for", blockers),
            ("Other findings", findings), ("Findings with a decision", deferred),
            ("Decisions", (decisions(summary) or ["None yet."]) + caveats),
            (SHOWN_WORK, _shown_lines(project, summary)), ("Approvals", approvals),
            ("New sources", sources), ("Views", views(summary)),
            ("Next meeting", [when, " | ".join(_local_link(summary, ref, label) for ref, label in (
                (BRIEF, "Brief"), (agenda, "Agenda"), (sheet, "Questions"), (slides, "Slides")))]),
            ("Questions and review", [*facts, review_status, *[f"- {s['id']}: {_plain(s['note'])}"
                                                               for s in auto_resolutions(project, cycle)]]))
        if lines for line in (f"## {heading}", *lines)])
    docs[agenda] = "\n".join([f"## {cycle} - next decisions", when, *notice,
                             *(["**Before the meeting, not done yet**", *growing, "", "**In the meeting**"] if growing else []),
                             *outstanding, *decisions_due, *decisions(agenda)])
    rows = ["# Question sheet", when, "", "Questions we'd like to discuss, grouped by who is most likely to know. \"We don't "
            "know yet\" is always a fine answer: we'll note who can find out."]
    questions = [row for row in questions if not _lead_question(row[2])]
    # A contradiction with a question below stands there, with both statements as the options.
    if unasked := conflicts(sheet, [q["id"] for *_, q in questions]):
        rows += ["## What we heard differently", *unasked]
    lead = 8 if entry["sparse"] else len(questions)
    for index, group in enumerate((questions[:lead], questions[lead:])):
        if index and group:
            rows.append("## Further questions")
        previous = None
        for role, topic, q in sorted(group, key=lambda item: item[0].casefold()):
            if previous != role:
                rows.append(f"{'###' if index else '##'} For: {_plain(role)}")
                previous = role
            blocks = topic.partition(" | Blocks: ")[2]
            choices = [o["label"] for o in q["options"][1:4]]
            if q.get("variant") == "conflict" and (heard := [c["sides"] for c in disagreements if c["id"] == q.get("ref")]):
                choices = [*heard[0], choices[2]]
            rows += [f"- **{_plain(q['title'])}**", f"  - Why it matters: {_plain(q['whyItMatters'])}",
                     "  - Options: " + " / ".join(map(_plain, choices)),
                     f"  - Reference: {q['id']}" + (f" (needed for {blocks})" if blocks else "")]
    docs[sheet] = "\n".join(rows)
    docs[slides] = "\n".join(["## Current scope", when, *notice, *decisions(slides), *views(slides)])
    return _with_notice(project, docs)


def _with_notice(project: Project, docs: dict[str, str]) -> dict[str, str]:
    """Every generated part of a test project says so, below its first line."""
    if not _is_test_project(project):
        return docs
    return {rel: "\n".join([text.partition("\n")[0], "", TEST_RECORD_BANNER, "", text.partition("\n")[2]]).rstrip()
            for rel, text in docs.items()}


def _page_text(project: Project, original: str, state: str, rel: str) -> str:
    if TEST_RECORD_BANNER in state:
        # The managed section now carries the notice that stood under the title.
        original = TEST_NOTE_LINE.sub("", original)
    if rel == BRIEF:
        # The generated part and the status page say it; the copy in the authored header only grew old.
        original = re.sub(r"(?m)^\*\*Status:\*\*[^\r\n]*", lambda line: BRIEF_HEADER_COPY.sub("", line[0]), original, count=1)
    text = _managed_text(original, state, rel)
    return _with_records(project, _with_decisions(project, text)) if rel == BRIEF else text


def _link_problems(project: Project, rel: str, text: str) -> list[str]:
    problems = []
    for target in LINK_RE.findall(text):
        if re.match(r"^[a-z]+:", target) or target.startswith("#"):
            continue
        path = (project.path(rel).parent / unquote(target.split("#")[0])).resolve()
        if not path.is_relative_to(project.root.resolve()) or not path.exists():
            problems.append(f"{rel}: broken or out-of-record link {target}")
    return problems


SAVE_STATE = re.compile(r"(?:\bpending:\s*|\b(?:computed|draft(?:ed)?|c\d{3,}(?: is)?)\W{1,5}|^\W*status\W{1,5})"
                        r"not (?:saved yet|(?:yet )?committed\b(?! to (?!the (?:project )?record\b)))", re.I)
SUMMARY_PENDING_STATUS = re.compile(
    r"^((?:\*\*Status:\*\*|Status:)[ \t]*)(?:drafted,[ \t]*)?(?:pending:[ \t]*not committed|not saved yet\.?)"
    r"([ \t]*(?:\(draft folder: [^\r\n]+\)[ \t]*)?)$", re.I | re.M)
CP8_REQUEST = re.compile(r"\bcp8\b[\s:|()\u2013\u2014-]{1,5}(?:(?:is|still) )*"
                         r"(?:confirm|pending|awaiting|needed|required|not confirmed)\b|"
                         r"\b(?:confirm|pending|awaiting|needs?|requires?)(?: the| final| your)* cp8\b|"
                         r"\bconfirm\b[^.|]{0,40}\(cp8\b", re.I)


def _save_state_problems(rel: str, text: str, *, summary: bool) -> list[str]:
    """A commit changes only the status of the summary, so any other line about it would be wrong afterwards."""
    problems = []
    status_seen = False
    for line in text.splitlines():
        plain = line.replace("*", "").replace("`", "")
        if summary and not status_seen and (status := SUMMARY_PENDING_STATUS.fullmatch(line)):
            status_seen = True
            stated = SAVE_STATE.search(status[2].replace("*", "").replace("`", ""))
        else:
            stated = SAVE_STATE.search(plain)
        if stated or CP8_REQUEST.search(plain):
            problems.append(f"{rel}: remove the {'save status' if stated else 'CP8 request'}, because a commit doesn't "
                            f"update it here; say it in the chat: {line.strip()[:160]}")
    return problems


def _authored_problems(project: Project, rel: str, text: str, *, own_page: bool = False) -> list[str]:
    problems = []
    budget = question_budget(project)
    counts = {"must drivers": _must_count(project), "open questions": budget["openInformation"],
              "open information questions": budget["openInformation"], "meeting items": budget["meetingItems"]}
    numbers = "zero one two three four five six seven eight nine ten eleven twelve".split()
    dp = next((p for p in project.items("DP") if p.get("file") == rel), None)
    if dp:
        _, totals = _weighted_scores(project, dp)
        for row in re.findall(r"(?im)^\|\s*\*{0,2}weighted total\*{0,2}\s*\|(.+)$", text):
            if [int(v) for v in re.findall(r"\d+", row)] != list(totals.values()):
                problems.append(f"{rel}: stale weighted totals; use scores from the register")
        try:
            _recommendation_section(project, dp)
        except WorkbenchError as exc:
            problems.append(str(exc))
    for number, line in enumerate(text.splitlines(), 1):
        plain = line.replace("*", "").replace("`", "")
        lower = plain.casefold()
        if own_page and (refs := re.findall(r"\bF-\d{3,}\b", plain)):
            problems.append(f"{rel}:{number}: own text names a finding ({', '.join(dict.fromkeys(refs))}), whose state "
                            f"can change; say it without the finding, the generated part lists it: {plain.strip()[:160]}")
        uncertain = re.search(r"\b(?:unverified|uncertain|unknown|unconfirmed|not confirmed|to verify|hypothesis)\b", lower)
        if not uncertain and re.search(r"\bindependent (?:review|reviewer)\b", lower):
            problems.append(f"{rel}: cannot attest reviewer independence")
        for token, what in re.findall(r"\b(\w+) (must drivers|open (?:information )?questions|meeting items)\b", lower):
            value = int(token) if token.isdecimal() else numbers.index(token) if token in numbers else None
            if value is not None and value != counts[what]:
                problems.append(f"{rel}: expected {counts[what]} {what}")
        if not uncertain and re.search(
                r"(?:facilitator|owner|architect).{0,35}\bmicrosoft\b|\bmicrosoft (?:facilitator|architect)\b|"
                r"confirmation (?:records?|logs?|receipts?).{0,80}(?:years?|retention)|"
                r"(?:years?|retention).{0,80}confirmation (?:records?|logs?|receipts?)|"
                r"(?:runtime ownership|platform permission).{0,30}confirmed|owns? the runtime|"
                r"policy allows .{0,50}confirmed in the deck", lower):
            evidence = [project.item(ref) or {} for ref in re.findall(r"\bEVD-\d+\b", plain)]
            claim = re.sub(r"[\s(:-]*EVD-\d+.*", "", plain).strip(" >-:|.").casefold()
            if not any(e.get("confidence") == "confirmed" and claim and claim in e["statement"].casefold()
                       for e in evidence):
                problems.append(f"{rel}: cite direct support or mark unverified: {plain[:100]}")
        for ref in re.findall(r"\bQ-\d+\b", plain):
            if answered(project, ref) and re.search(rf"\b{ref}\b\s*(?:is |: )?(?:still )?open\b", plain, re.I):
                problems.append(f"{rel}: {ref} is no longer open")
            if re.search(r"\b(?:blocks?|cannot be accepted|acceptance requires|depends on)\b", lower):
                for subject in re.findall(r"\b(?:ADR|DP)-\d+\b", plain):
                    if ref not in prerequisites(project, project.item(subject) or {"id": subject}, historical=True):
                        problems.append(f"{rel}: register {ref} as a prerequisite of {subject}")
        if rel == BRIEF and "no context view" in lower and any(d["type"] == "c4-context" for d in project.items("DIA")):
            problems.append(f"{rel}:{number}: says that there is no context view, but the list of views has one; leave it out")
        if dp and dp.get("selection") and re.search(r"\b(?:pending|awaiting) CP3\b", plain, re.I):
            problems.append(f"{rel}: stale CP3 status")
    return problems


def check_handoff(project: Project) -> dict:
    cycle = project.open_cycle()
    if not cycle:
        raise WorkbenchError("handoff checks need an open cycle")
    problems = []
    try:
        docs = _handoff_documents(project, cycle)
    except WorkbenchError as exc:
        return {"ok": False, "problems": [str(exc)]}
    summary = f"11-Cycle-History/{cycle}/cycle-summary.md"
    for rel, state in docs.items():
        path = project.path(rel)
        if not path.is_file():
            problems.append(f"{rel}: missing handoff page")
            continue
        text = path.read_bytes().decode("utf-8")
        problems.extend(_link_problems(project, rel, text))
        if rel == summary and not text.startswith(HANDOFF_START):
            problems.append(f"{rel}: lead with decision status and blockers")
        try:
            if _page_text(project, text, state, rel) != text:
                problems.append(f"{rel}: stale generated state; render handoff before review")
        except WorkbenchError as exc:
            problems.append(str(exc))
        authored = _authored_text(text, keep_lines=True)
        own_page = rel in (BRIEF, summary) or (rel.startswith("09-Meeting-Packs/")
                                               and Path(rel).name in HANDOFF_MEETING_PAGES)
        if own_page:
            problems.extend(_save_state_problems(rel, authored, summary=rel == summary))
        problems.extend(_authored_problems(project, rel, authored, own_page=own_page))
    for adr in project.items("ADR"):
        if adr["status"] == "accepted" and project.path(adr["file"]).is_file():
            problems.extend(_link_problems(project, adr["file"], project.path(adr["file"]).read_text("utf-8")))
    for item in [*_growing(project), *(dp for dp in project.items("DP") if dp.get("earliest") and not dp.get("selection"))]:
        # The start of the cycle, not the clock: what was right in Cowork stays right when the PC saves it later.
        if problem := _date_problem(project, item, project.cycle_record(cycle)["startedAt"][:10]):
            problems.append(f"{item['id']}: {problem}")
    backlog = project.path(BACKLOG)
    if (not backlog.is_file() or backlog.read_text("utf-8").partition("\n")[2]
            != render_backlog(project).partition("\n")[2]):
        problems.append(f"{BACKLOG}: stale verification backlog; render handoff before transfer")
    context = project.path(CONTEXT_SUMMARY)
    if not context.is_file() or context.read_text("utf-8") != render_context_summary(project):
        problems.append(f"{CONTEXT_SUMMARY}: stale context summary; render handoff before transfer")
    return {"ok": not problems, "problems": problems}


def _deck_slides(project: Project, outline: Path) -> list[tuple[str, list[str], str]]:
    """Title, points and diagram of each slide in the table of `slide-outline.md`. A second diagram gets its own slide."""
    slides = []
    for line in _authored_text(outline.read_text(encoding="utf-8")).splitlines():
        row = [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if len(row) != 4 or not re.fullmatch(r"\d+|\(opt\)", row[0]):
            continue
        title, content = (html.unescape(re.sub(r"\[([^\]]+)\]\([^)]*\)|[`*]", r"\1", cell).replace("\\|", "|")) for cell in row[1:3])
        title = re.sub(rf"\s*[(\[]?\b(?:{'|'.join(NUMBERED_PREFIXES)})-\d{{3,}}\b[)\]]?", "", title).strip(" :,-–")
        points = [point for part in re.split(r"(?i)<br\s*/?>", content) if (point := part.strip(" -•"))]
        shown = [(d["title"], d["id"]) for d in project.items("DIA") if d["id"] in re.findall(r"DIA-\d+", row[3])
                 and any(r.endswith(".png") for r in _current_renders(project, d))]
        if not points and not shown:
            continue
        slides.append((title, points, shown[0][1] if shown else ""))
        slides += [(f"{title}: {name}", [], ref) for name, ref in shown[1:]]
    return slides


def _slide_folder(project: Project) -> Path:
    """Pictures for slides are copies, so they stay outside the project: nobody saves, uploads or reviews them."""
    return Path(tempfile.gettempdir(), f"workbench-slides-{hashlib.sha256(str(project.root.resolve()).encode()).hexdigest()[:16]}")


def _slide_pictures(project: Project, refs: list[str]) -> tuple[dict[str, Path], list[str]]:
    """Draw the version for a customer of each diagram, unless the same one is there already, and say which ones failed."""
    browser, folder, pictures, kept = _browser(), _slide_folder(project), {}, set()
    hard, failed = [], []
    folder.mkdir(mode=0o700, exist_ok=True)
    info = folder.lstat()
    # On a shared computer, somebody else could have made this folder first.
    if folder.is_symlink() or os.name == "posix" and (info.st_uid != os.getuid() or info.st_mode & 0o077):
        raise WorkbenchError(f"{folder} isn't private. Delete it, then run `render handoff` again")
    for ref in refs:
        source = project.path(project.item(ref)["source"])
        try:
            text, blue = _customer_source(project, source)
        except (ET.ParseError, StopIteration, UnicodeError):
            failed.append(ref)
            continue
        name = hashlib.sha256(json.dumps([DRAWING_PAGE, text, blue]).encode()).hexdigest()
        picture, found, copied = (folder / f"{name}{suffix}" for suffix in (".png", ".json", source.suffix))
        if not found.is_file():
            script = _drawing_script(source)
            write_text(copied, text)
            problem, remarks = _draw(browser, script, copied, picture, blue) if browser and script else ("no browser", [])
            if problem:
                failed.append(ref)
                continue
            write_json(found, remarks)
        kept |= {picture, found}
        if read_json(found):
            hard.append(ref)
        else:
            pictures[ref] = picture
    for old in set(folder.iterdir()) - kept:
        old.unlink()
    return pictures, [f"Not on the slides, because {why}: {', '.join(names)}. {todo}, or say in words what it shows." for why, names, todo in (
        ("the picture is hard to read", hard, "Correct it and draw it again"),
        ("its version for a customer could not be drawn", failed, "Run `render handoff` again")) if names]


def _deck_rows(points: list[str], lines: int) -> tuple[list[list[str]], list[float], int]:
    """The rows below a title, their column widths in inches, and the largest text that fits. 0: too much text.
    If every point has a short beginning with a colon, such as "1 June: start", that is a column of its own."""
    rows = [list(match.groups()) if (match := re.match(r"(.{1,40}?): +(\S.*)", point)) else [point] for point in points]
    if any(len(row) == 1 for row in rows):
        rows = [[point] for point in points]
    first = min(4.5, 0.6 + 0.18 * max((len(row[0]) for row in rows), default=0))
    widths = [first, 12.1 - first] if rows and len(rows[0]) == 2 else [12.1]
    for size in (24, 20):
        # A letter is about half as wide as it is high.
        needed = sum(0.3 + size / 60 * max(1 + int(len(cell) * size / 144 / (width - 0.2)) for cell, width in zip(row, widths))
                     for row in rows)
        if needed < 5.8 - lines / 2:
            return rows, widths, size
    return rows, widths, 0


def build_deck(project: Project) -> dict:
    """Make `slides.pptx` from the outline: a title slide, then the same words, with the diagrams as pictures."""
    pack = latest_meeting_pack(project)
    if not pack or not (pack / "slide-outline.md").is_file():
        return {}
    outline = pack / "slide-outline.md"
    target, slides = pack / "slides.pptx", _deck_slides(project, outline)
    target.unlink(missing_ok=True)
    if not slides:
        return {}
    full = [title for title, points, picture in slides if len(title) > 110
            or (len(" · ".join(points)) > 110 if picture else not _deck_rows(points, 1 + len(title) // 72)[2])]
    slide_count = 1 + len(slides)  # Include the title slide.
    if full or slide_count > 10:
        return {"warnings": ["No PowerPoint file yet. Shorten the outline: " + (
            f"too much text on {', '.join(full)}." if full else f"{slide_count} slides are too many, at most 10 are right.")]}
    try:
        from PIL import Image, ImageOps
        from pptx import Presentation
        from pptx.enum.dml import MSO_THEME_COLOR as COLOR
        from pptx.enum.text import MSO_ANCHOR
        from pptx.opc.constants import RELATIONSHIP_TYPE
        from pptx.oxml import parse_xml
        from pptx.util import Inches, Pt
    except ImportError:
        return {"warnings": ["The slides are saved as an outline only, because this environment can't make a PowerPoint file."]}
    pictures, problems = _slide_pictures(project, list(dict.fromkeys(ref for *_, ref in slides if ref)))
    warnings = {"warnings": problems} if problems else {}
    slides = [(title, points, pictures.get(ref)) for title, points, ref in slides if points or ref in pictures]
    if not slides:
        return warnings
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    # The colors stand in the theme, so that a company's template can replace them.
    theme = deck.slide_master.part.part_related_by(RELATIONSHIP_TYPE.THEME)
    theme.blob = theme.blob.replace(b"1F497D", b"12304F").replace(b"4F81BD", b"0F6CBD")

    def write(frame, words: str, size: int, color=COLOR.TEXT_1, bold: bool = False) -> None:
        frame.text, frame.word_wrap = words, True
        for paragraph in frame.paragraphs:
            paragraph.font.size, paragraph.font.bold, paragraph.alignment = Pt(size), bold, 1
            paragraph.font.color.theme_color = color

    def place(shape, left: float, top: float, width: float, height: float) -> None:
        shape.left, shape.top, shape.width, shape.height = map(Inches, (left, top, width, height))

    def bar(slide, left: float, top: float, width: float, height: float) -> None:
        shape = slide.shapes.add_shape(1, *map(Inches, (left, top, width, height)))
        shape.fill.solid()
        shape.fill.fore_color.theme_color = COLOR.ACCENT_1
        shape.line.fill.background()
        shape.shadow.inherit = False

    name, cover = project.require_manifest()["project"]["name"], deck.slides.add_slide(deck.slide_layouts[0])
    cover.background.fill.solid()
    cover.background.fill.fore_color.theme_color = COLOR.TEXT_2
    meeting = _meeting(project)
    day = meeting["date"]
    with suppress(ValueError):
        day = f"{(date := _dt.date.fromisoformat(day)).day} {date:%B %Y}"
    about = [meeting["title"], *([day] if day != "TBD" else [])] if meeting["title"] != "Next meeting" else []
    subtitle = cover.placeholders[1]
    place(cover.shapes.title, 0.9, 1.7, 11.5, 1.8)
    place(subtitle, 0.9, 3.9, 11.5, 2.6)
    write(cover.shapes.title.text_frame, name, 44, COLOR.BACKGROUND_1, True)
    cover.shapes.title.text_frame.vertical_anchor = MSO_ANCHOR.BOTTOM
    write(subtitle.text_frame, "\n".join([*about, "Prepared with AI assistance", *(
        ["Test record: not a system of record"] if _is_test_project(project) else [])]), 18, COLOR.BACKGROUND_1)
    for paragraph in subtitle.text_frame.paragraphs[:len(about)]:
        paragraph.font.size = Pt(26)
    subtitle.text_frame.paragraphs[len(about)].space_before = Pt(24)
    bar(cover, 1, 3.65, 1.5, 0.06)
    for title, points, picture in slides:
        slide, lines = deck.slides.add_slide(deck.slide_layouts[5]), 1 + len(title) // 72
        top = 0.55 + 0.5 * lines
        place(slide.shapes.title, 0.6, 0.4, 12.1, 0.5 * lines + 0.1)
        write(slide.shapes.title.text_frame, title, 28, COLOR.TEXT_2, True)
        slide.shapes.title.text_frame.vertical_anchor = MSO_ANCHOR.TOP
        bar(slide, 0, 0.45, 0.16, 0.5 * lines)
        number = copy.deepcopy(next(p for p in slide.slide_layout.placeholders if p.placeholder_format.type == 13)._element)
        slide.shapes._spTree.append(number)
        place(slide.shapes[-1], 11.7, 6.98, 1, 0.35)
        if picture:
            if points:
                line = slide.shapes.add_textbox(*map(Inches, (0.6, top, 12.1, 0.4)))
                write(line.text_frame, " · ".join(points), 18)
                top += 0.55
            with Image.open(picture) as drawn:
                width, height = drawn.size
                left, above, right, below = ImageOps.invert(drawn.convert("L")).getbbox() or (0, 0, width, height)
            # Leave out the white margin, so that the text in the diagram is as large as possible.
            scale = min(Inches(12.1) / (right - left), Inches(6.85 - top) / (below - above))
            image = slide.shapes.add_picture(str(picture), 0, 0,
                                             int((right - left) * scale), int((below - above) * scale))
            image.crop_left, image.crop_right = left / width, 1 - right / width
            image.crop_top, image.crop_bottom = above / height, 1 - below / height
            image.left = (deck.slide_width - image.width) // 2
            image.top = Inches(top) + (Inches(6.85 - top) - image.height) // 2
            image._element.nvPicPr.cNvPr.set("descr", f"Diagram: {title}")
        elif points:
            rows, widths, size = _deck_rows(points, lines)
            tall = min(1.3, (6.7 - top - 0.2) / len(rows))
            frame = slide.shapes.add_table(len(rows), len(widths), *map(Inches, (0.6, top + 0.2, 12.1, tall * len(rows))))
            table = frame.table
            table.first_row = table.horz_banding = False
            table._tbl.tblPr[0].text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # No style, no grid.
            for column, width in zip(table.columns, widths):
                column.width = Inches(width)
            for n, row in enumerate(rows):
                for cell, words in zip(table.rows[n].cells, row):
                    label = len(row) == 2 and words is row[0]
                    write(cell.text_frame, words, size, COLOR.ACCENT_1 if label else COLOR.TEXT_1, label)
                    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                    if n < len(rows) - 1:
                        cell._tc.get_or_add_tcPr().insert(0, parse_xml(
                            '<a:lnB xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" w="9525"><a:solidFill>'
                            '<a:schemeClr val="tx1"><a:lumMod val="25000"/><a:lumOff val="75000"/></a:schemeClr></a:solidFill></a:lnB>'))
    about = deck.core_properties
    about.title, about.author, about.last_modified_by = name, "", ""
    deck.save(target)
    return {"slides": target.relative_to(project.root).as_posix(), **warnings}


def render_handoff(project: Project) -> dict:
    cycle = project.open_cycle()
    if not cycle:
        raise WorkbenchError("render handoff only in an open working copy")
    legacy = project.cycle_record(cycle).get("legacyRecommendations", {})
    created = []
    for dp in project.items("DP"):
        if dp.get("adr") and not dp.get("pendingSelection"):
            _close_proposals(project, dp, cycle)  # Older builds left them open.
        if dp["id"] in legacy or dp.get("file"):
            continue
        rel = f"03-Options/{dp['id']}-assessment.md"
        if project.exists(rel):
            raise WorkbenchError(f"{rel}: register the existing option page before refreshing")
        dp["file"] = rel
        created.append(rel)
    docs = _handoff_documents(project, cycle)
    updates = {}
    for rel, state in docs.items():
        path = project.path(rel)
        if not path.resolve().is_relative_to(project.root.resolve()) or path.is_symlink():
            raise WorkbenchError(f"{rel}: unsafe output path")
        if rel.startswith("05-Decisions/") and not path.is_file():
            raise WorkbenchError(f"{rel}: draft the proposed decision before refreshing")
        original = path.read_bytes().decode("utf-8") if path.is_file() else ""
        text = _page_text(project, original, state, rel)
        if rel == BRIEF:
            text = text.replace("**Status:** not started · reduced arc42 outline",
                                "**Status:** draft · reduced arc42 outline", 1)
        if text != original:
            if (review_iterations(project) >= review_limit(project) and rel.startswith(("00-", "03-", "05-"))
                    and (rel != BRIEF or _without_records(text) != _without_records(original))):
                raise WorkbenchError(f"{rel}: review limit reached; preserve the draft and start a fresh cycle")
            updates[rel] = text
    if created:
        project.save_register(PREFIX_REGISTER["DP"])
    for rel, text in ((BACKLOG, render_backlog(project)), (CONTEXT_SUMMARY, render_context_summary(project))):
        if not project.exists(rel) or project.path(rel).read_text("utf-8") != text:
            updates[rel] = text
    for rel, text in updates.items():
        write_text(project.path(rel), text)
    return {"written": sorted(updates)}


def lint_tree(project: Project, *, before_review: bool = False) -> dict:
    problems: list[str] = []
    warnings: list[str] = []
    manifest = project.manifest()
    if manifest is None:
        return {"ok": False, "problems": [f"{MANIFEST}: missing"], "warnings": []}
    for folder in FOLDERS:
        if folder not in EMPTY_FOLDERS and not project.path(folder).is_dir():
            problems.append(f"{folder}/: missing folder (§6.1)")
    known = project.all_ids() | {t for t, _, _ in TOPICS} | {PROCESS_TOPIC} | set(project.cycle_dirs())
    for rel in REGISTERS:
        for item in project.register(rel)["items"]:
            if not isinstance(item, dict):
                continue
            owner = item.get("id") or f"{rel} link"
            for ref in set(_refs(item)):
                if ref not in known and prefix_of(ref) != "ACT":
                    problems.append(f"{owner}: references unknown {ref}")
    if not manifest.get("project", {}).get("testRecord"):
        for name, data in ((MANIFEST, manifest),
                           *((f"11-Cycle-History/{cycle}/cycle.json", project.cycle_record(cycle, strict=True))
                             for cycle in project.cycle_dirs(strict=True)),
                           *((rel, project.register(rel)["items"]) for rel in REGISTERS)):
            problems += [f"{name}: \"{agent}\" doesn't come from a person; a real project can't use answers of a test agent"
                         for agent in sorted(set(_test_agents(data)))]
    unlisted = _incomplete_transfers(project)
    if unlisted:
        problems.append(f"transfer of {', '.join(unlisted)} is incomplete; discard this working copy and start again")
    # Six-choice contract and variants (CT-01, CT-03, CT-05).
    for question in project.items("Q"):
        kinds = [o.get("kind") for o in question.get("options", [])]
        if (question.get("purpose") == "CP3" and question.get("decisionDigest") and not question.get("supersededBy")
                and question.get("status") != "obsolete"):
            try:
                _check_choices(project, question)
            except WorkbenchError as exc:
                problems.append(str(exc))
        successor = project.item(question.get("supersededBy") or "") or {}
        if (successor and not checkpoint_card(question) and successor.get("topic") != question.get("topic")
                and not names_technology(question.get("title"), *(o.get("label") for o in question.get("options", [])))):
            warnings.append(f"{question['id']}: replaced by {successor['id']} about another topic; check that it asks "
                            "for the same fact")
        if question.get("status") == "answered" and not (question.get("answer") or {}).get("pos"):
            problems.append(f"{question['id']}: answered without an answer")
        if kinds != ["unknown", "option", "option", "option", "explain", "freetext"]:
            problems.append(f"{question['id']}: choices must be unknown, 3 options, explain, free text (got {kinds})")
            continue
        defaults = [o["pos"] for o in question["options"] if o.get("default")]
        if defaults != [1]:
            problems.append(f"{question['id']}: only choice 1 may be the default (got {defaults})")
        if question["options"][0].get("label") != UNKNOWN_LABEL:
            warnings.append(f"{question['id']}: choice 1 label differs from the contract wording")
        variant = question.get("variant", "standard")
        if variant in VARIANTS:
            codes = [o.get("code") for o in question["options"][1:4]]
            resolved = variant == "finding-disposition" and codes == [code for code, *_ in RESOLVED_ANSWERS]
            if not resolved and codes != [c for c, _ in VARIANTS[variant]]:
                problems.append(f"{question['id']}: {variant} variant needs codes {[c for c, _ in VARIANTS[variant]]}")
        if question.get("status") == "unknown-verify" and (question.get("answer") or {}).get("pos") == 1:
            linked = [a["id"] for a in project.items("ASM") if a.get("validationQuestion") == question["id"]
                      and a.get("origin") != "reviewer-accepted"]
            if linked:
                problems.append(f"{question['id']}: answered 'I don't know yet' but assumption(s) {linked} exist "
                                "(CT-06)")
    repeat = _decide_again(project)
    for dp in project.items("DP"):
        options = dp.get("options", [])
        if len(set(options)) != 3:
            problems.append(f"{dp['id']}: needs exactly three options, has {len(options)}")
        selection = dp.get("selection") or {}
        replacement = dp.get("pendingSelection") or {}
        outdated = (f"{dp['id']}: the comparison or recommendation changed since the Workbench decided; decide again "
                    "with `option select --reason`")
        if selection and not _bound_selection(project, dp):
            problems.append(outdated if selection.get("by") == WORKBENCH else
                            f"{dp['id']}: blocked, inconsistent or unapproved selection (CP3)")
        if replacement and (dp["status"] != "decided" or not _bound_selection(project, dp, pending=True)):
            problems.append(outdated if replacement.get("by") == WORKBENCH else
                            f"{dp['id']}: inconsistent replacement selection (CP3)")
        if dp["id"] in repeat:
            warnings.append(f"{dp['id']}: the missing facts are there; update the recommendation and decide again")
        warnings += _unused_prescriptions(project, dp)
        own = next((s for s in (replacement, selection) if s.get("by") == WORKBENCH), None)
        if own and (own is replacement or dp.get("status") != "decided"):
            if not re.search(r"\bwould change it\b", own.get("reason") or "", re.I):
                warnings.append(f"{dp['id']}: the decision text has no part `This would change it`; use the block "
                                "of technology-decisions.md")
        # The same choice for the same reasons isn't a replacement. An older build left it waiting beside the old number.
        replaced = replacement and (replacement.get("option") != selection.get("option")
                                    or dp.get("recommendation") != selection.get("recommendationAtSelection"))
        if old := [] if replaced else [fact["ref"] for fact in selection.get("facts", [])
                                       if _latest_statement(project, fact["ref"]) != fact["ref"]]:
            warnings.append(f"{dp['id']}: {', '.join(old)} was corrected; decide again with `option select`. With the same "
                            "option an accepted decision stays accepted")
        proposals = [adr["id"] for adr in project.items("ADR")
                     if adr["status"] == "proposed" and adr.get("decisionPoint") == dp["id"]]
        if (agreed := _agreed(dp)) and proposals and not _waits_for(project, dp) and not (
                is_provisional(project, dp, pending=bool(replacement)) or unresolved(project, project.item(proposals[-1]))):
            warnings.append(f"{dp['id']}: {agreed['by']} agreed on {agreed['on']}, and nothing is missing any more; run "
                            f"`adr accept --id {proposals[-1]}` without --by, and don't ask again")
        if proposals and dp.get("adr") and not replacement:
            warnings.append(f"{dp['id']}: {' and '.join(proposals)} can't be accepted beside {dp['adr']}; `render handoff` "
                            "closes what is left open")
        elif len(proposals) > 1:
            kept = old and dp.get("status") == "decided" and selection.get("by") == WORKBENCH
            warnings.append(f"{dp['id']}: {' and '.join(proposals)} are open for the same decision; " + (
                "`option select` with the same option closes them" if kept else
                "write the record of the current choice again with `add --prefix ADR`, which closes them"))
        if dp.get("status") == "decided" and (project.item(dp.get("adr") or "") or {}).get("status") != "accepted":
            problems.append(f"{dp['id']}: decided without an accepted ADR")
        if dp.get("recommendation") or dp.get("file"):
            try:
                _recommendation_section(project, dp)
            except WorkbenchError as exc:
                baseline = (project.cycle_record(project.current_cycle()) or {}).get("legacyRecommendations", {})
                if baseline.get(dp["id"]) == _recommendation_digest(project, dp):
                    warnings.append(f"{dp['id']}: legacy recommendation preserved, not valid for new selections")
                else:
                    problems.append(str(exc))
        if selection and not selection.get("decisionDigest"):
            warnings.append(f"{dp['id']}: legacy selection; obtain fresh CP3 before new acceptance")
        for option_id in options:
            option = project.item(option_id)
            if option and option.get("decisionPoint") != dp["id"]:
                problems.append(f"{option_id}: belongs to {option.get('decisionPoint')}, listed under {dp['id']}")
        if dp.get("file"):
            _lint_sections(project, dp["file"], DP_SECTIONS, problems, ordered=True)
            if project.exists(dp["file"]):
                text = project.path(dp["file"]).read_text(encoding="utf-8")
                headings = re.findall(r"^### (OPT-\d{3,})", text, re.MULTILINE)
                if len(headings) != 3:
                    problems.append(f"{dp['file']}: needs three `### OPT-###` sections, has {len(headings)}")
    for adr in project.items("ADR"):
        _lint_sections(project, adr.get("file", ""), ADR_SECTIONS, problems)
        if not re.match(r"^05-Decisions/ADR-\d{3,}-[a-z0-9-]+\.md$", adr.get("file", "")):
            problems.append(f"{adr['id']}: file should be 05-Decisions/ADR-###-<slug>.md")
        if adr.get("status") == "accepted":
            by = (adr.get("acceptedBy") or {}).get("by")
            if not is_named_person(by):
                problems.append(f"{adr['id']}: accepted without a named decider (CP5)")
            dp = project.item(adr.get("decisionPoint") or "")
            if (not dp or dp.get("adr") != adr["id"] or dp.get("status") != "decided"
                    or not _decision_matches(project, dp, adr)
                    or not _approved(project, "CP5", adr["id"], by, f"accepted {adr['id']}",
                                     (adr.get("acceptedBy") or {}).get("cycle"))):
                problems.append(f"{adr['id']}: missing or inconsistent CP3/CP5 decision chain")
        if project.exists(adr.get("file", "")):
            text = project.path(adr["file"]).read_text(encoding="utf-8")
            status = re.search(r"\*\*Status:\*\*\s*([a-z]+)", text)
            if status and status.group(1) != adr.get("status"):
                problems.append(f"{adr['file']}: status says {status.group(1)}, the register says {adr.get('status')}")
    for diagram in project.items("DIA"):
        source = diagram.get("source", "")
        if not project.exists(source):
            problems.append(f"{diagram['id']}: source {source} is missing")
            continue
        text = project.path(source).read_text(encoding="utf-8")
        if diagram["id"] not in text:
            problems.append(f"{source}: doesn't name its ID {diagram['id']}")
        if diagram.get("cycle", "") not in text:
            problems.append(f"{source}: doesn't name its cycle {diagram.get('cycle')}")
        if "legend" not in text.lower():
            problems.append(f"{source}: no legend (§15.2)")
        if source.endswith(".mmd") and "sequenceDiagram" not in text and not MERMAID_CLASS_RE.search(text):
            problems.append(f"{source}: elements carry no status class (:::confirmed, :::proposed, ...)")
        for rendered in diagram.get("rendered", []):
            if not project.exists(rendered):
                warnings.append(f"{diagram['id']}: rendered file {rendered} is missing")
        if diagram.get("renderStatus") == "rendered":
            current = _current_renders(project, diagram)
            if not current or current != diagram.get("currentRenders"):
                problems.append(f"{diagram['id']}: stale or unverified renders; sync or mark source-only")
        if diagram.get("renderStatus") == "source-only":
            warnings.append(f"{diagram['id']}: source-only, no current render")
    for spike in project.items("SPK"):
        if spike.get("status") == "closed" and (not spike.get("result") or not project.exists(spike["result"])):
            problems.append(f"{spike['id']}: closed without spike-result.md")
        if spike.get("status") in ("approved", "running", "closed") or spike.get("result") or spike.get("codeLink"):
            gate = spike_gate(project, spike["id"], completed=True)
            if not gate["allowed"]:
                problems.append(f"{spike['id']}: {'; '.join(gate['reasons'])} (CT-08)")
    capability = manifest.get("capabilities", {})
    if project.items("DEM") and not capability.get("demo", {}).get("enabled"):
        problems.append("10-Demonstrations: demos exist but the manifest doesn't enable them (CT-09)")
    for demo in project.items("DEM"):
        stage = "publish" if demo.get("status") == "final-approved" or demo.get("media") else (
            "prototype" if demo.get("status") in ("storyboard-approved", "prototyping", "recorded")
            or demo.get("prototypeLink") else "request")
        gate = demo_gate(project, demo, stage)
        if not gate["allowed"]:
            problems.append(f"{demo['id']}: {'; '.join(gate['reasons'])} (CT-09)")
        folder = _demo_dir(project, demo["id"])
        if folder and any((folder / "media").glob("*")) and demo.get("status") != "final-approved":
            problems.append(f"{demo['id']}: media stored before the final approval (CP7b)")
    excluded = set(manifest.get("governance", {}).get("excludedSources", []))
    for item in project.items("EVD"):
        if item.get("sourceId") in excluded:
            problems.append(f"{item['id']}: comes from excluded source {item['sourceId']} (§11.4)")
    for conflict in project.items("CFL"):
        if conflict.get("status") == "open" and (problem := _conflict_problem(project, conflict)):
            warnings.append(problem)
        if conflict.get("status") == "resolved" and not is_named_person((conflict.get("resolution") or {}).get("by")):
            problems.append(f"{conflict['id']}: resolved without a person's choice (conflicts are never "
                            "auto-resolved)")
    # Registered project-relative paths resolve inside the project, so a copied or
    # synced record is self-contained (fixtures, attached documents, snapshots).
    for source in project.items("SRC"):
        location = source.get("location") or ""
        if is_project_path(location) and not project.exists(location.replace("\\", "/")):
            problems.append(f"{source['id']}: location {location} doesn't exist in the project; put the "
                            f"document under {SOURCE_FILES}/ or register its SharePoint URL")
    for item in project.items("EVD"):
        snapshot = item.get("snapshot") or ""
        if is_project_path(snapshot) and not project.exists(snapshot.replace("\\", "/")):
            problems.append(f"{item['id']}: snapshot {snapshot} doesn't exist in the project")
    # Keep checking the most recent cycle after its manifest has been committed.
    open_cycle = project.current_cycle()
    if open_cycle and open_cycle != "C000":
        budget = question_budget(project, open_cycle)
        entry = project.cycle_record(open_cycle) or {}
        stop = budget["stopReason"]
        rounds = entry.get("technicalRounds")
        if rounds:
            issued = [q for q in project.items("Q") if q.get("askedInCycle") == open_cycle
                      and not checkpoint_card(q) and q.get("askedBecause") != FROM_REQUEST]
            if any(q.get("askedBecause") != TECHNICAL_ROUND
                   or not 1 <= q.get("technicalRound", 0) <= budget["round"] for q in issued):
                problems.append(f"{open_cycle}: invalid technical round membership")
            for n, boundary in enumerate(rounds["boundaries"], 1):
                if (not is_named_person(boundary["by"]) or boundary["after"] != n * rounds["limit"]
                        or sum(q.get("technicalRound") == n for q in issued) != rounds["limit"]):
                    problems.append(f"{open_cycle}: invalid continuation after technical round {n}")
            if (not 0 <= budget["roundAsked"] <= rounds["limit"] or stop == "cap-reached"
                    or stop and entry["clarification"].get("askedAtStop") != budget["asked"]):
                problems.append(f"{open_cycle}: inconsistent technical round counts or decision")
        elif any(_lead_question(q) and q.get("askedInCycle") == open_cycle and q.get("askedBecause") != FROM_REQUEST
                 and q.get("askedBecause") != DECIDING_QUESTION
                 and not (q.get("askedBecause") or "").startswith("blocks ") for q in project.items("Q")):
            problems.append(f"{open_cycle}: missing technical round history")
        elif budget["cap"] is not None and budget["asked"] > budget["cap"]:
            problems.append(f"{open_cycle}: live question cap exceeded")
        if stop == "person-stopped" and not is_named_person(entry["clarification"].get("by")):
            problems.append(f"{open_cycle}: person-stopped needs a named person")
        if not rounds and stop == "no-blocking-questions" and next_batch(project)["blockers"]:
            problems.append(f"{open_cycle}: unresolved live blockers remain")
        if entry.get("recordId"):
            for q in project.items("Q"):
                if q.get("askedInCycle") != open_cycle:
                    continue
                event = (q.get("answerEvents") or [{}])[-1]
                if q.get("presentationDigest") and q["status"] not in ("asked", "explained"):
                    if not (_matching_answer(q) or _cp6_proposal(q)):
                        problems.append(f"{q['id']}: missing or mismatched answer event")
                    if any(h["cycle"] == open_cycle and h["change"].startswith("Skip:") for h in q.get("history", [])) \
                            and not any(e.get("cycle") == open_cycle and e.get("action") == "skip"
                                        for e in q.get("answerEvents", [])):
                        problems.append(f"{q['id']}: missing Skip event")
                if event.get("action") == "skip":
                    retired = q.get("purpose") == "CP3" and q["status"] == "obsolete"
                    if (q["status"] not in ("unknown-verify", "deferred") and not retired or not _matching_answer(q)
                            or event.get("pos") != 1 or event.get("text") is not None
                            or not event.get("cardDigest") or event["cardDigest"] != q.get("pendingCard")):
                        problems.append(f"{q['id']}: Skip must stay unknown with its recorded card and response")
                    if not checkpoint_card(q) and not ((q.get("verifyWith") or {}).get("stakeholderRole") or "").strip():
                        problems.append(f"{q['id']}: Skip needs a stakeholder role for verification")
                    if q.get("variant") == "conflict":
                        conflict = project.item(q.get("ref") or "") or {}
                        if conflict.get("status") != "open" or len(set(conflict.get("evidence", []))) < 2:
                            problems.append(f"{q['id']}: Skip must preserve the open conflict and both statements")
                if q.get("presentationDigest") and q["status"] in ("asked", "explained"):
                    try:
                        render_card(project, q, "native")
                    except WorkbenchError as exc:
                        problems.append(f"{q['id']}: {exc}")
                if not checkpoint_card(q) and not live_reason_valid(project, q):
                    problems.append(f"{q['id']}: missing or invalid live reason")
                if q.get("status") in ("asked", "explained"):
                    warnings.append(f"{q['id']}: pending; wait for the answer or Skip")
                if ((q.get("answer") or {}).get("pos") not in (None, 1, 5) and not q["answer"].get("evidence")
                        and not is_named_person(q["answer"].get("by"))):
                    problems.append(f"{q['id']}: answer requires a named person")
            for approval in entry.get("approvals", []):
                if (not is_named_person(approval.get("by")) or (approval.get("basis", "asked") != "asked"
                        and approval.get("checkpoint") != "CP1") or (approval.get("basis") == "explicit-request"
                        and not (approval.get("quote") or "").strip())):
                    problems.append(f"{open_cycle}: invalid {approval.get('checkpoint')} approval")
        if stop == "cap-reached" and (budget["cap"] is None or budget["remaining"] > 0):
            problems.append(f"11-Cycle-History/{open_cycle}/cycle.json: stop reason cap-reached, but "
                            f"{budget['statement']}")
        for claim in false_cap_claims(project, open_cycle):
            problems.append(f"{claim}: says the question limit was reached, but {budget['statement']} "
                            "Use the sentence from `question budget`.")
        claimed = (entry.get("questions") or {}).get("asked")
        if claimed is not None and claimed != budget["asked"]:
            warnings.append(f"11-Cycle-History/{open_cycle}/cycle.json: questions.asked is {claimed}, but "
                            f"{budget['asked']} were asked live; the commit records {budget['asked']}")
        results: dict[str, list[tuple[str, str]]] = {}
        for stored in _envelopes(project, open_cycle):
            envelope = read_json(stored)
            rel = stored.relative_to(project.root).as_posix()
            if not isinstance(envelope, dict):
                problems.append(f"{rel}: not a JSON object")
                continue
            checked = check_envelope(project, {k: v for k, v in envelope.items()})
            problems += [f"{rel}: {p}" for p in checked["problems"]]
            warnings += [f"{rel}: {w}" for w in checked["warnings"]]
            if envelope.get("cycle") != open_cycle:
                problems.append(f"{rel}: result of another cycle")
            results.setdefault(str(envelope.get("skill")), []).append((rel, str(envelope.get("status"))))
        for skill, stored_results in results.items():
            *earlier, (last, status) = stored_results
            if status not in ("failed", "blocked"):
                warnings += [f"{rel}: this result of {skill} is {old}, but its latest one, {last}, is {status} "
                             "and counts" for rel, old in earlier if old in ("failed", "blocked")]
            elif not (before_review and skill == "arch-review"):
                problems.append(f"{last}: the latest result of {skill} is {status}; fix or retry the step and "
                                "record its new result")
    for item in project.items("EVD"):
        if not _quote_matches(project, item):
            problems.append(f"{item['id']}: quote is not in the stored original")
        if not item.get("inferred") and (text := _evidence_source_text(project, item)):
            if added := _unsupported_terms(item["statement"], text):
                warnings.append(f"EV-06 {item['id']}: verify attribution of {', '.join(added)} against {item['sourceId']}")
    if open_cycle and (project.cycle_record(open_cycle) or {}).get("recordId"):
        pack = latest_meeting_pack(project)
        if pack and (missing := meeting_gaps(project, pack)):
            problems.append(f"{pack.name}: agenda or question sheet missing {', '.join(missing)}")
    # Findings: a person disposes of them (CP6); only the orchestrator's re-review
    # settlement may resolve a non-blocking one without a person (D1).
    for finding in project.items("F"):
        if finding.get("disposition", "open") == "open":
            continue
        by = finding.get("dispositionBy")
        if by == AUTO_RESOLVER:
            if finding.get("severity") == "blocking" or finding.get("disposition") != "resolved":
                problems.append(f"{finding['id']}: a {finding.get('severity')} finding can't be "
                                f"{finding.get('disposition')} by re-review; a person decides (CP6)")
        elif not is_named_person(by):
            problems.append(f"{finding['id']}: {finding.get('disposition')} without a named person (CP6)")
    # START-HERE links resolve without chat history (CT-13).
    for rel in (START_HERE, CURRENT_STATUS):
        if not project.exists(rel):
            problems.append(f"{rel}: missing")
            continue
        base = project.path(rel).parent
        for target in LINK_RE.findall(project.path(rel).read_text(encoding="utf-8")):
            if re.match(r"^[a-z]+:", target) or target.startswith("#"):
                continue
            if not (base / target.split("#")[0]).exists():
                problems.append(f"{rel}: link {target} doesn't resolve (CT-13)")
    for cycle in project.cycle_dirs():
        if not project.exists(f"11-Cycle-History/{cycle}/cycle.json"):
            problems.append(f"11-Cycle-History/{cycle}: cycle.json is missing")
    for pack in sorted(project.path("09-Meeting-Packs").glob("*")) if project.path("09-Meeting-Packs").is_dir() else []:
        if pack.is_dir():
            for name in ("agenda.md", "question-sheet.md", "slide-outline.md"):
                if not (pack / name).exists():
                    problems.append(f"09-Meeting-Packs/{pack.name}: {name} is missing")
    return {"ok": not problems, "problems": problems, "warnings": warnings}


def _lint_sections(project: Project, rel: str, sections: tuple[str, ...], problems: list[str],
                   ordered: bool = False) -> None:
    if not rel or not project.exists(rel):
        problems.append(f"{rel or '(no file)'}: missing")
        return
    text = project.path(rel).read_text(encoding="utf-8")
    positions = []
    for heading in sections:
        match = re.search(rf"^{re.escape(heading)}\b", text, re.MULTILINE)
        if not match:
            problems.append(f"{rel}: missing section `{heading}`")
        else:
            positions.append(match.start())
    if ordered and positions != sorted(positions):
        problems.append(f"{rel}: sections out of order; criteria come before options (§14.1)")


# ---------------------------------------------------------------------------
# Onboarding: readiness (§10.2) and the project tree (§6.1)
# ---------------------------------------------------------------------------

REQUIRED_CHECKS = ("R1", "R2", "R3", "R5", "R6", "R9", "R10")
SHOULD_CHECKS = ("R4", "R7", "R8", "R11")
PERSONAL_ONEDRIVE_RE = re.compile(r"(^|[\\/])OneDrive( - [^\\/]+)?([\\/]|$)", re.IGNORECASE)


def is_personal_onedrive_path(path: str) -> bool:
    """A sync path, not proof of either personal or group ownership."""
    return bool(path and PERSONAL_ONEDRIVE_RE.search(path))


def _folder_url(value: str) -> str:
    """Compare resolved SharePoint folders, never opaque sharing or picker links."""
    try:
        url = urlsplit(value)
        parts = [unquote(part, errors="strict") for part in url.path.rstrip("/").split("/")[1:]]
    except ValueError as exc:
        raise WorkbenchError("invalid folder URL; select the exact folder again", EXIT_USAGE) from exc
    if (url.scheme != "https" or not re.fullmatch(r"[a-z0-9-]+\.sharepoint\.(com|us|de|cn)", url.netloc, re.I)
            or any(c in value for c in "?#\r\n\t") or len(parts) < 4
            or parts[0].lower() not in ("sites", "teams", "personal")
            or any(part.strip() in ("", ".", "..") or re.search(r"[/\\\x00-\x1f]", part) for part in parts)
            or parts[-1].lower().endswith(".aspx")):
        raise WorkbenchError("resolve the link to an exact HTTPS library folder without query or fragment", EXIT_USAGE)
    return "https://" + url.netloc.lower() + "/" + "/".join(quote(part, safe="") for part in parts)


def _personal_address(value: str) -> bool:
    return bool(re.search(r"-my\.sharepoint\.|/personal/", unquote(value), re.IGNORECASE))


def _group_folder(value: str) -> str:
    folder = _folder_url(value)
    url = urlsplit(folder)
    if (url.netloc.split(".")[0].endswith("-my") or "/personal/" in unquote(url.path).casefold()
            or re.search(r"%25[0-9a-f]{2}", folder, re.I)):
        raise WorkbenchError("select the original group-owned library folder", EXIT_ONBOARDING)
    return folder


def _check_mapping_path(root: Path) -> bool:
    """Reject filesystem aliases; an organizational sync shortcut is a normal directory."""
    path = root.absolute()
    parts = [p for p in path.parts if PERSONAL_ONEDRIVE_RE.fullmatch(p)]
    consumer = os.environ.get("OneDriveConsumer")
    if (any(p.is_symlink() or getattr(p, "is_junction", lambda: False)() for p in (path, *path.parents))
            or ".." in path.parts or len(parts) > 1
            or (consumer and path.is_relative_to(Path(consumer).resolve()))
            or (parts and (parts[0].casefold().strip() in ("onedrive", "onedrive - personal", "onedrive -")
                           or parts[0] == path.name))):
        raise WorkbenchError("select a regular group library folder, not personal storage or a link", EXIT_ONBOARDING)
    return bool(parts)


START_QUESTION = "Is OneDrive up to date, and is nobody else editing this project right now?"


def _session_evidence(project: Project, manifest: dict, user: str | None, write: bool, folder: str | None,
                      error: str) -> dict:
    """The person's current confirmation for exactly this folder and cycle; a test record has no `folder`."""
    proof = project.mapping_evidence
    if (project.exists(WORK_MARKER) or not proof or proof.is_symlink()
            or _short_form(proof.resolve()).is_relative_to(_short_form(project.root.resolve()))
            or _in_sync_folder(proof.resolve())
            or not proof.is_file() or proof.stat().st_nlink != 1):
        raise WorkbenchError(error, EXIT_ONBOARDING)
    evidence = read_json(proof)
    if not isinstance(evidence, dict):
        raise WorkbenchError(error, EXIT_ONBOARDING)
    observed, expires = (_dt.datetime.fromisoformat(evidence[k].replace("Z", "+00:00"))
                         for k in ("observedAt", "validUntil"))
    operator = evidence["operator"]
    # In a test project the helper replaces the name of the user by the test agent, so the answer can have the real one.
    other = user is not None and user != operator and not (manifest["project"].get("testRecord") and _is_test_agent(user))
    if (not is_named_person(operator) or other
            or not observed <= now_utc() < expires <= observed + _dt.timedelta(hours=1)
            or evidence["syncCurrent"] is not True or (write and evidence.get("singleWriter") is not True)
            or evidence["localRoot"] != str(project.root.resolve())
            or evidence["recordId"] != _identity(manifest)["recordId"]
            or evidence["currentCycle"] != manifest["state"]["currentCycle"]):
        raise WorkbenchError(error, EXIT_ONBOARDING)
    if folder is not None and (evidence["method"] not in ("open-online", "host-resolution")
                               or evidence["access"] not in ("read", "write")
                               or _group_folder(evidence["sharepointRoot"]) != folder):
        raise WorkbenchError(error, EXIT_ONBOARDING)
    return evidence


def _mapping_access(project: Project, manifest: dict, *, user: str | None = None, write: bool = False,
                    onboarding: bool = False, inspect_tree: bool = False) -> str:
    """Check independently supplied session evidence, never infer tenant rights from local bytes."""
    test = bool(manifest["project"].get("testRecord"))
    if test and not (write and (_in_sync_folder(project.root.resolve())
                                or (manifest["locations"].get("backend") in ("sharepoint", "onedrive-sync")
                                    and not project.exists(WORK_MARKER)))):
        return "test"
    error = "verify the original group mapping, current sync and access with the owner; supply --mapping-evidence"
    if test:
        error = "confirm this synced test folder before changing it; supply --mapping-evidence"
    unconfirmed = None
    try:
        shortcut = not test and _check_mapping_path(project.root)
        folder = None if test else _group_folder(manifest["locations"]["sharepointRoot"])
        if write:
            unconfirmed = {"question": START_QUESTION, "choices": ["Yes", "No"],
                           "next": "check the OneDrive sync status and ask the other participants, then answer again"}
        if not test and manifest["locations"].get("backend") not in ("sharepoint", "onedrive-sync"):
            raise WorkbenchError(error, EXIT_ONBOARDING)
        evidence = _session_evidence(project, manifest, user, write, folder, error)
        if test:
            return "test"
        unconfirmed = None
        now, identity = now_utc(), _identity(manifest)["recordId"]
        if shortcut or not onboarding:
            for key in ("R5", "R6"):
                att = manifest["onboarding"]["attestations"][key]
                if (att["result"] != "pass" or not is_named_person(att["by"]) or parse_ts(att["at"]) > now
                        or att["recordId"] != identity or att["sharepointRoot"] != folder):
                    raise WorkbenchError(error, EXIT_ONBOARDING)
        if inspect_tree:
            _check_unlinked_tree(project.root)
    except (WorkbenchError, OSError, ValueError, TypeError, AttributeError, KeyError, OverflowError) as exc:
        if unconfirmed:
            error += f'. First ask the person, also if this is a downloaded copy: "{START_QUESTION}"'
        raise WorkbenchError(error, EXIT_ONBOARDING, unconfirmed) from exc
    if evidence["access"] == "write" and os.access(project.root, os.W_OK):
        return "write"
    if write:
        raise WorkbenchError("read-only mapping; verify current write access before saving", EXIT_ONBOARDING)
    return "read"


def _check_unlinked_tree(root: Path) -> None:
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
                raise WorkbenchError("linked content in the selected folder", EXIT_ONBOARDING)
            if path.is_dir():
                pending.append(path)
            elif not path.is_file() or path.stat().st_nlink != 1:
                raise WorkbenchError("expected an ordinary file in the selected folder", EXIT_ONBOARDING)


def evaluate_readiness(project: Project, manifest: dict) -> dict:
    checks: list[dict] = []

    def add(check: str, result: str, note: str = "") -> None:
        checks.append({"id": check, "result": result, "note": note})

    info, people = manifest.get("project", {}), manifest.get("people", {})
    locations, governance = manifest.get("locations", {}), manifest.get("governance", {})
    onboarding = manifest.get("onboarding", {})
    attest = onboarding.get("attestations", {})
    slug = info.get("id", "").removeprefix("PRJ-")
    ok = all(info.get(k) for k in ("name", "customer", "initiative")) and bool(SLUG_RE.match(slug))
    add("R1", "pass" if ok else "fail", "" if ok else "The project needs a name, a customer, an initiative and a short name in lowercase with hyphens.")
    add("R2", "pass" if info.get("classification") else "fail", "" if info.get("classification") else
        "Set the sensitivity classification.")
    add("R3", "pass" if people.get("primaryOwner") else "fail", "" if people.get("primaryOwner") else
        "Name the primary owner.")
    add("R4", "pass" if people.get("secondaryOwner") else "exception", "" if people.get("secondaryOwner") else
        "There is only one owner. This is recorded as a risk.")
    url = locations.get("sharepointRoot") or ""
    backend = locations.get("backend") or "sharepoint"
    test_record = bool(info.get("testRecord"))
    personal = _personal_address(url)
    mapping_problem = None
    if not test_record and not project.exists(WORK_MARKER):
        try:
            _mapping_access(project, manifest)
        except WorkbenchError as exc:
            mapping_problem = str(exc)
    if test_record and is_personal_onedrive_path(str(project.root)):
        personal = True
    if personal and test_record:
        add("R5", "exception", "This is a test project in a personal OneDrive, not a system of record.")
    elif personal:
        add("R5", "fail", "A personal OneDrive can't be the system of record. Use the engagement's Team site, "
            "or mark the project as a test record (--test-record).")
    elif mapping_problem:
        add("R5", "fail", mapping_problem)
    elif backend == "local":
        add("R5", "exception", "This is a local test project, not a system of record.")
    elif attest.get("R5", {}).get("result") == "pass":
        add("R5", "pass", f"A group owns the library, confirmed by {attest['R5'].get('by', 'unknown')}.")
    elif test_record:
        add("R5", "exception", "This is a test project. Nobody has confirmed that a group owns the library.")
    else:
        add("R5", "fail", "Confirm that the library belongs to a group-owned Team site.")
    if attest.get("R6"):
        add("R6", attest["R6"]["result"], attest["R6"].get("note", ""))
    elif (backend == "local" or test_record) and project.root.is_dir() and os.access(project.root, os.W_OK):
        add("R6", "pass", "The folder is writable.")
    else:
        add("R6", "fail", "Confirm that you can write to the library.")
    if attest.get("R7"):
        add("R7", attest["R7"]["result"], attest["R7"].get("note", ""))
    else:
        add("R7", "exception", "Nobody has checked whether everybody in the project can open the folder. List who is missing.")
    verified, workspace = _workspace_verified(manifest), locations.get("workspace")
    add("R8", "pass" if verified else "exception" if workspace else "not-applicable",
        "The Workspace is private and belongs to this project." if verified else
        "Nobody has checked yet that the Workspace is private and belongs to this project." if workspace else "")
    has_sources = bool(project.items("SRC")) or bool(onboarding.get("noMaterialYet"))
    add("R9", "pass" if has_sources else "fail", "" if has_sources else
        "Register at least one source, or record that there is no material yet.")
    governed = isinstance(governance.get("customerDataInSpikes"), bool) and isinstance(
        governance.get("customerDataInDemos"), bool)
    add("R10", "pass" if governed else "fail", "" if governed else "Record whether customer data may be used in spikes and demos (default: no).")
    capabilities = manifest.get("capabilities", {})
    assessed = "spike" in capabilities and "demo" in capabilities
    add("R11", "pass" if assessed else "exception", "" if assessed else "Spikes and demos are switched off, because nobody has decided about them.")
    meeting = (manifest.get("state", {}).get("nextMeeting") or {}).get("date")
    add("R12", "pass" if meeting and meeting != "TBD" else "not-applicable", "" if meeting and meeting != "TBD"
        else "The date of the next meeting isn't known yet.")
    results = {c["id"]: c["result"] for c in checks}
    if any(results[c] == "fail" for c in REQUIRED_CHECKS):
        status = "not-ready"
    elif any(results[c] in ("fail", "exception") for c in SHOULD_CHECKS + ("R5", "R6")):
        status = "ready-with-exceptions"
    else:
        status = "ready"
    return {"readiness": status, "checks": checks,
            "blocking": [c for c in checks if c["id"] in REQUIRED_CHECKS and c["result"] == "fail"]}


def package_files(folder: Path) -> dict[str, str]:
    return {p.relative_to(folder).as_posix(): _digest(p) for p in folder.rglob("*")
            if p.is_file() and p.name != "schemas.bundle.json" and "__pycache__" not in p.parts}


def build_info() -> dict:
    """One source fingerprint for all layouts; verify the actual payload in each package."""
    here = Path(__file__).resolve().parent
    bundle = here / "schemas.bundle.json"
    if bundle.is_file():
        docs = read_json(bundle)
        info = docs["common.schema.json"].pop("x-workbench-build", {})
        files, actual = info.get("files"), package_files(here.parent)
        if not isinstance(files, dict):
            files = {}
        wrong = sorted(name for name, digest in files.items() if actual.get(name) != digest)
        if (wrong or not files or info.get("schemaDigest") != _fingerprint(docs)
                or set(info.get("skillVersions", {})) != set(SKILLS) or info.get("version") != VERSION
                or not re.fullmatch("[a-f0-9]{64}", info.get("buildId", ""))):
            named = ": " + ", ".join(wrong[:3]) if wrong else ""
            raise WorkbenchError(f"package content or version mismatch{named}; restore the complete reviewed build")
        return {key: info[key] for key in ("version", "buildId", "skillVersions")}
    root = here.parent
    if not (root / "skills").is_dir():
        raise WorkbenchError("missing Workbench catalog; restore the matching schema bundle")
    versions = {}
    for skill in SKILLS:
        text = (root / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
        match = re.search(r"^\s+version:\s*['\"]?([0-9]+\.[0-9]+\.[0-9]+)", text, re.MULTILINE)
        if not match:
            raise WorkbenchError(f"{skill} is missing a version")
        versions[skill] = match.group(1)
    inputs = {"skills": package_files(root / "skills"), "schemas": package_files(root / "schemas"),
              "tools": {name: _digest(here / name) for name in ("workbench.py", "package-skills.py")},
              "vendor": package_files(here / "vendor")}
    return {"version": VERSION, "buildId": _fingerprint(inputs), "skillVersions": versions}


def cmd_build_info(args: argparse.Namespace) -> int:
    info, here = build_info(), Path(__file__).resolve().parent
    bundle = here / "schemas.bundle.json"
    if bundle.is_file():
        # Cowork keeps files that a newer package no longer has. They change nothing, so they are only named.
        files = read_json(bundle)["common.schema.json"]["x-workbench-build"]["files"]
        if left := sorted(set(package_files(here.parent)) - set(files)):
            info["additionalFiles"] = left
    emit(info)
    return EXIT_OK


def skill_versions() -> dict[str, str]:
    return build_info()["skillVersions"]


def init_project(root: Path, args: argparse.Namespace) -> dict:
    project = Project(root)
    if project.exists(MANIFEST):
        raise WorkbenchError(f"{project.path(MANIFEST).as_posix()} exists; this project is already onboarded")
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        raise WorkbenchError("nonempty destination: do not initialize; recover the missing manifest from backup "
                             "or verify the correct folder with `diagnose`", EXIT_ONBOARDING)
    slug = args.slug or slugify(args.name)
    if not SLUG_RE.match(slug):
        raise WorkbenchError(f"slug {slug!r} must be lowercase and hyphenated", EXIT_USAGE)
    backend = args.backend or ("sharepoint" if args.sharepoint_url else "local")
    folder_url = _folder_url(args.sharepoint_url) if args.sharepoint_url else root.resolve().as_uri()
    build = build_info()
    test_record = bool(getattr(args, "test_record", False)) or backend == "local"
    owner, second, deciders, reviewers = (args.primary_owner, args.secondary_owner,
                                          args.decider or [args.primary_owner], args.reviewer or [])
    if test_record:
        owner, second, deciders, reviewers = (TEST_AGENT, second and TEST_AGENT, [TEST_AGENT],
                                              [TEST_AGENT] if reviewers else [])
    if not test_record:
        _group_folder(folder_url)
        if _check_mapping_path(root):
            raise WorkbenchError("initialize through the original group library, then verify its shortcut",
                                 EXIT_ONBOARDING)
    for folder in FOLDERS:
        project.path(folder).mkdir(parents=True, exist_ok=True)
    stamp = iso(now_utc())
    manifest = {
        "$schema": "../schemas/project-manifest.schema.json",
        "schemaVersion": SCHEMA_VERSION,
        "project": {"id": f"PRJ-{slug}", "recordId": uuid.uuid4().hex, "name": args.name, "customer": args.customer,
                    "initiative": args.initiative, "createdAt": today(), "classification": args.classification,
                    "engagementType": args.engagement_type, "testRecord": test_record},
        "locations": {"backend": backend, "workspace": args.workspace,
                      "sharepointRoot": folder_url,
                      "localPath": _real_pc_path(root), "teamChannel": args.team_channel,
                      "codeRepository": args.code_repository},
        "people": {"primaryOwner": owner, "secondaryOwner": second, "deciders": deciders, "reviewers": reviewers,
                   "customerStakeholders": []},
        "governance": {"allowedSourceTypes": list(SOURCE_TYPES), "excludedSources": [],
                       "customerDataInSpikes": False, "customerDataInDemos": False,
                       "retentionLabel": None, "sensitivityLabel": args.classification},
        "capabilities": {"mcp": args.mcp or [],
                         "spike": {"enabled": False, "environment": "cowork", "maxTimeboxHours": 16},
                         "demo": {"enabled": False, "prototypeTool": None, "videoTool": None},
                         "renderer": args.renderer, "iconPackageVersion": None},
        "state": {"currentCycle": "C000", "mode": "discovery", "maturity": "M0", "readiness": "not-ready",
                  "lock": {"heldBy": None, "since": None, "cycle": None, "flag": None},
                  "openBlockingFindings": 0,
                  "nextMeeting": {"date": args.next_meeting_date or "TBD", "title": args.next_meeting_title}},
        "skillVersions": build["skillVersions"], "buildId": build["buildId"],
        "onboarding": {"noMaterialYet": bool(args.no_material_yet), "attestations": {}, "readinessChecks": [],
                       **({"savePending": True} if backend != "local" and not _real_pc_path(root)
                          and not _in_sync_folder(root.resolve()) else {})},
    }
    for rel in REGISTERS:
        register = empty_register(rel)
        if rel == PREFIX_REGISTER["TOP"]:
            register["items"] = [{"id": t, "name": n, "level": None, "applies": None, "core": c, "basis": []}
                                 for t, n, c in TOPICS]
        if rel == CYCLE_LOG:
            register["items"] = [{"id": "C000", "startedAt": stamp, "committedAt": stamp, "mode": "onboarding",
                                  "status": "committed", "maturityAfter": "M0", "reviewOutcome": None,
                                  "summary": "11-Cycle-History/C000/cycle-summary.md"}]
        write_json(project.path(rel), register)
    project._registers.clear()
    errors = schemas().validate(manifest, "project-manifest")
    if errors:
        raise WorkbenchError("the manifest doesn't match its schema", EXIT_USAGE, errors)
    readiness = evaluate_readiness(project, manifest)
    manifest["state"]["readiness"] = readiness["readiness"]
    manifest["onboarding"]["readinessChecks"] = readiness["checks"]
    manifest["onboarding"]["evaluatedAt"] = stamp
    c000 = {"id": "C000", "startedAt": stamp, "committedAt": stamp,
            "startedBy": owner,
            "mode": "onboarding", "trigger": "project onboarding", "inputs": {"newSources": [], "openFindings": []},
            "skillsRun": [{"skill": "arch-onboarding", "version": manifest["skillVersions"].get(
                "arch-onboarding", VERSION), "result": "ok"}],
            "questions": {"asked": 0, "answered": 0, "unknown": 0, "explained": 0}, "artifactsChanged": [],
            "reviewOutcome": None, "reviewIterations": 0, "maturityBefore": None, "maturityAfter": "M0",
            "nextMeetingPack": None, "approvals": [], "skillVersions": manifest["skillVersions"],
            "buildId": manifest["buildId"],
            "commit": {"status": "committed", "writtenFiles": 0, "errors": [], "attempts": 1}}
    project.save_cycle_record(c000)
    project.save_manifest(manifest)
    write_text(project.path("11-Cycle-History/C000/cycle-summary.md"),
               f"# Cycle C000 summary – {today()}\n\n"
               "## What changed\n- Project onboarded: folder tree, empty registers, manifest.\n\n"
               "## Review outcome\nNo review in the onboarding cycle.\n\n## Open for next meeting\n"
               "See the verification backlog.\n\n## Skill versions\n" +
               "".join(f"- {k} {v}\n" for k, v in sorted(manifest["skillVersions"].items())))
    write_text(project.path("11-Cycle-History/C000/delta.md"),
               "# Delta – C000\n\nFirst cycle: every register was created empty.\n")
    write_text(project.path(BRIEF), render_brief(manifest))
    write_text(project.path(RACI), render_raci(manifest))
    write_text(project.path(QAS_MD), "# Quality scenarios\n\nNone yet. `arch-discovery` and `arch-clarify` "
               "add measurable scenarios here.\n")
    write_text(project.path(ICON_VERSION), icon_version_text(None))
    render_all(project)
    _add_test_note(project)
    return {"root": str(root), "project": manifest["project"]["id"], "readiness": readiness}


def icon_version_text(version: str | None) -> str:
    """04-Diagrams/icons/VERSION.txt: an informational copy of the manifest's
    capabilities.iconPackageVersion, the single source of truth (design v3, gap 28)."""
    if version:
        return f"{version}\n\nCopied from the manifest's capabilities.iconPackageVersion at the last commit.\n"
    return ("none\n\nNo approved Microsoft icon package. Diagrams use text-labelled shapes with full product names "
            "(platform assumption A10). The manifest's capabilities.iconPackageVersion is the source of truth.\n")


def render_brief(manifest: dict) -> str:
    lines = [f"# Architecture brief – {manifest['project']['name']}", "", *_banner(manifest),
             "**Status:** not started · reduced arc42 outline (design §12.4). `arch-discovery` and later skills "
             "fill the sections; every statement cites its evidence (EVD-###), assumption (ASM-###), or decision "
             "(ADR-###).", ""]
    for number, title in enumerate(BRIEF_SECTIONS, start=1):
        lines += [f"## {number}. {title}", "", "_Not yet known._", ""]
    return "\n".join(lines)


def render_raci(manifest: dict) -> str:
    people = manifest["people"]
    rows = [("Primary owner", people.get("primaryOwner")), ("Secondary owner", people.get("secondaryOwner") or "–"),
            ("Deciders", ", ".join(people.get("deciders", [])) or "–"),
            ("Reviewers", ", ".join(people.get("reviewers", [])) or "–")]
    lines = [f"# RACI – {manifest['project']['name']}", "", *_banner(manifest), "| Role | People |", "| --- | --- |"]
    lines += [f"| {role} | {who} |" for role, who in rows]
    lines += ["", "## Activities", "", "| Activity | Responsible | Accountable | Consulted | Informed |",
              "| --- | --- | --- | --- | --- |",
              "| Run a cycle | Primary owner | Primary owner | Reviewers | Deciders |",
              "| Accept an ADR (CP5) | Deciders | Primary owner | Reviewers | Project team |",
              "| Disposition of blocking findings (CP6) | Deciders | Primary owner | Reviewers | Project team |",
              "| Approve spikes and demos (CP4, CP7) | Primary owner | Primary owner | Deciders | Project team |",
              "", "## Customer stakeholders", "", "| Name | Role | Topics |", "| --- | --- | --- |"]
    for stakeholder in people.get("customerStakeholders", []):
        lines.append(f"| {stakeholder.get('name') or '–'} | {stakeholder['role']} | "
                     f"{', '.join(stakeholder.get('topics', []))} |")
    return "\n".join(lines) + "\n"


TEST_RECORD_BANNER = ("> **Test record:** not a system of record. Use it for testing only; real projects live in a "
                      "group-owned Team site library.")


TEST_NOTE_LINE = re.compile(r"^> \*\*Test record:\*\*[^\r\n]*(?:\r?\n|\Z)(?:[ \t]*\r?\n)?", re.M)


def _one_test_note(text: str) -> str:
    """The page with the helper's note exactly once. A skill may have typed its own, also in other words."""
    notes = list(TEST_NOTE_LINE.finditer(text))
    kept = next((n for n in notes if n[0].strip() == TEST_RECORD_BANNER), None)
    if len(notes) == 1 and kept:
        return text
    for note in reversed(notes):
        if note is not kept:
            text = text[:note.start()] + text[note.end():]
    return text if kept else _with_test_note(text)


def _banner(manifest: dict) -> list[str]:
    return [TEST_RECORD_BANNER, ""] if manifest.get("project", {}).get("testRecord") else []


def _pages_to_keep(project: Project) -> set[str]:
    """Copies of sources, and pages whose exact content a person approved. A change would undo the approval."""
    keep = {source["location"].replace("\\", "/") for source in project.items("SRC")
            if is_project_path(source.get("location"))}
    keep.update(adr.get("file") for adr in project.items("ADR") if adr.get("status") != "proposed")
    for cycle in project.cycle_dirs():
        for approval in (project.cycle_record(cycle) or {}).get("approvals", []):
            for item in filter(None, map(project.item, approval["refs"] if approval.get("subjectDigest") else [])):
                if approval["checkpoint"] == "CP4":
                    keep.add(item.get("plan"))
                elif approval["checkpoint"] in ("CP7a", "CP7b") and (folder := _demo_dir(project, item["id"])):
                    names = ("storyboard.md", "disclosures.md")[:1 if approval["checkpoint"] == "CP7a" else 2]
                    keep.update((folder / name).relative_to(project.root).as_posix() for name in names)
    legacy = (project.cycle_record(project.current_cycle()) or {}).get("legacyRecommendations", {})
    return keep | {dp.get("file") for dp in project.items("DP") if dp["id"] in legacy}


def _add_test_note(project: Project) -> None:
    """Put the note below the first heading of each page of a test project that lacks it. Saved history stays."""
    if _is_test_project(project):
        for path, text in _unmarked_test_pages(project, project.current_cycle()):
            _write_bytes(path, text.encode("utf-8"))


def _unmarked_test_pages(project: Project, cycle: str) -> Iterator[tuple[Path, str]]:
    """Pages without exactly one note, with their corrected text. A second note doesn't make a reviewed page stale."""
    keep = _pages_to_keep(project)
    reviewed = _reviewed_pages(project, cycle)
    for path in sorted(project.root.rglob("*.md")):
        rel = path.relative_to(project.root).as_posix()
        top, _, rest = rel.partition("/")
        if (rel in keep or path.is_symlink() or top.startswith(".")
                or rel.startswith((SOURCE_FILES + "/", "01-Evidence/snapshots/"))
                or top in (REVIEWS_DIR, "11-Cycle-History") and not rest.startswith(f"{cycle}/")
                or top == "09-Meeting-Packs" and f"-{cycle}-" not in rest.partition("/")[0]
                or rest.startswith(f"{cycle}/reviews/")):
            continue
        try:
            text = path.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            continue
        marked = _one_test_note(text)
        if marked != text and not (TEST_RECORD_BANNER in text and reviewed.get(rel) == _digest(path)):
            yield path, marked


def _reviewed_pages(project: Project, cycle: str) -> dict[str, str]:
    rel = f"{REVIEWS_DIR}/{cycle}/review.json"
    review = read_json(project.path(rel)) if project.exists(rel) else {}
    return review.get("reviewedInputs") or {} if isinstance(review, dict) else {}


def _with_test_note(text: str) -> str:
    line = "\r\n" if "\r\n" in text else "\n"
    heading = re.search(r"^#{1,6} [^\r\n]*(?:\r?\n)*", text, re.M)
    before, after = (text[:heading.end()].rstrip("\r\n") + line * 2, text[heading.end():]) if heading else ("", text)
    return f"{before}{TEST_RECORD_BANNER}{line}{line if after else ''}{after}"


_NAME_WORD = r"[A-ZÀ-ÖØ-Þ][^\W\d_]+(?:[-’'][^\W\d_]+)*"
_NAME = rf"(?P<name>Test agent\b|{_NAME_WORD}(?: (?:(?:van|von|de|der|den|di|da|la) )*{_NAME_WORD}){{1,3}})"
_ACT = r"(?P<act>approved|accepted|chosen|selected|decided|requested|asked|confirmed)"
# How a page says who asked, chose or approved. A name in front of the verb needs an object behind it: "Spike Plan
# approved" isn't a person, and neither is "Private Endpoints selected for all data stores".
ACT_BY_NAME = (
    re.compile(rf"\b(?i:{_ACT})\b(?:\s*\([^()]*\))?\s*(?:\w+\s)?(?i:by)\b[:*\s]*{_NAME}"),
    re.compile(rf"{_NAME}\s+(?:has\s+|have\s+)?(?:(?P<act>chose)\b|(?P<verb>approved|accepted|selected|decided|requested|"
               r"asked|confirmed)\s+(?:the|it|this|that|an?|both|option|choice|revision|[A-Z]{2,4}-?\d)\b)"),
    re.compile(rf"{_NAME}(?:[’']s|[’'])\s+(?P<act>request|choice|approval|decision|answer)\b"),
    # "Option 2 by X" and "option 2 (keep it), by X", but not "Option 2 replaces secrets by X".
    re.compile(rf"\b(?i:(?P<act>choice|option|answer)\s\d+(?:[^|;.]*?(?:[^\w\s]|\bgiven\b|\bmade\b))?\s*|"
               rf"(?P<noun>choice|answer|request|approval|decision)\s+)\bby\s+{_NAME}"),
    re.compile(rf"\b(?P<act>(?i:owner|responsible|accountable))(?::\**|\**:)\s*{_NAME}"),
)
OWNER_COLUMN = re.compile(r"\W*(?:owner|responsible|accountable)\W*", re.I)
GATE_REF = re.compile(r"\bCP\d+[a-c]?\b|\b(?:Q|DEM|SPK|ADR|DP|F)-\d{3,}\b")
# Still to come, or how somebody's process works: no statement about who did it here.
NOT_DONE_BEFORE = re.compile(r"\b(?:be|being|not|never|no|must|needs?|requires?|pending|awaiting|await|wait\w*|until|"
                             r"before|without|unless|if|once|when)\W+(?:\w+\W+){0,2}$", re.I)
HABIT = re.compile(r"\b(?:is|are)\W+(?:\w+\W+){0,2}$", re.I)  # "The storyboard is approved by … (CP7a)" isn't one.
NOT_DONE_AFTER = re.compile(r"^\W*(?:(?:is|was|are)\W+)?(?:still\W+)?(?:needed|pending|required|missing|open|outstanding)\b", re.I)
APPROVING = ("approved", "accepted", "approval")
APPROVED_BY = ("acceptedBy", "approval", "storyboardApproval", "finalApproval")
MANIFEST_PEOPLE = ("primaryOwner", "secondaryOwner", "deciders", "reviewers")


def _texts(value: object, key: str = "") -> Iterator[tuple[str, str]]:
    """Every text of a record with its key."""
    if isinstance(value, dict):
        for name, inner in value.items():
            yield from _texts(inner, name)
    elif isinstance(value, list):
        for inner in value:
            yield from _texts(inner, key)
    elif isinstance(value, str):
        yield key, value


def _names_of(value: object) -> list[str]:
    """The people that a record names for asking, choosing or approving. A role alone has done none of these."""
    return [text for key, text in _texts(value) if key in PERSON_KEYS and key not in (*MANIFEST_PEOPLE, "owner", "speakerOrAuthor")]


def _among(name: str, people: Iterable[str]) -> bool:
    """Whether the name is one of these people. "Kim Berg, CIO" is Kim Berg."""
    name, plain = f" {name.casefold()} ", (re.split(r"\s*[,(]", person.casefold())[0] for person in people)
    return any(f" {person} " in name or name in f" {person} " for person in plain if person)


class _Names:
    """Compare the people whom pages name for a request, a choice or an approval with the record. Only somebody whom the
    project knows can stop a step, because "accepted by Queue Storage" is correct, too. Other names are `unsure`."""

    def __init__(self, project: Project) -> None:
        self.project, self.test, self.unsure = project, _is_test_project(project), []
        manifest, entries = project.require_manifest(), [(c, project.cycle_record(c) or {}) for c in project.cycle_dirs()]
        self.approvals = [(cycle, approval) for cycle, entry in entries for approval in entry.get("approvals", [])]
        self.signed_in = read_json(project.path(WORK_MARKER)).get("signedIn", []) if project.exists(WORK_MARKER) else []
        self.speakers = [item.get("speakerOrAuthor") or "" for item in project.items("EVD")]
        self.known = [*self.signed_in, *filter(is_named_person, [
            *_names_of([manifest, *(entry for _, entry in entries), *(project.register(rel) for rel in REGISTERS)]),
            *(text for key, text in _texts(manifest["people"]) if key in (*MANIFEST_PEOPLE, "name"))])]

    def _source_text(self, item: dict) -> str:
        """What a question's evidence and its sources say: a name from there is a fact, not an approval."""
        found, todo, seen = [], [item], set()
        while todo:
            current = todo.pop()
            texts = [text for key, text in _texts(current) if key == "speakerOrAuthor" or key not in PERSON_KEYS]
            for ref in {r for text in texts for r in re.findall(r"\b(?:EVD|SRC)-\d{3,}\b", text)} - seen:
                seen.add(ref)
                todo += filter(None, [self.project.item(ref)])
            found += texts
            if prefix_of(current.get("id", "")) == "EVD":
                found.append(_evidence_source_text(self.project, current) or "")
        return "\n".join(found).casefold()

    def _recorded(self, refs: list[str], act: str, rel: str, cycles: set[str] | None) -> tuple[list[str], str]:
        """Who did it according to the record, and all other text that may name the person.

        A gate may get a new answer for the same item in a later cycle: that one counts, or the one of the `cycles` that
        the line names. None: all."""
        gates = [r for r in refs if r.startswith("CP")]
        nearby = set(refs) | set(re.findall(r"\b(?:DEM|SPK|ADR)-\d{3,}(?!\d)", rel))
        people, text, answered = [], [], set()  # The items that a gate of this line is about.
        for gate in gates:
            entries = [(c, a) for c, a in self.approvals if a.get("checkpoint") == gate]
            entries = [(c, a) for c, a in entries if nearby & set(a.get("refs", []))] or entries
            latest = {tuple(a.get("refs", [])): c for c, a in entries}
            for c, a in entries:
                answered |= {*a.get("refs", [])}
                if cycles is None or c in (cycles or {latest[tuple(a.get("refs", []))]}):
                    people.append(a["by"])
        for ref in set(refs) - set(gates):
            item = self.project.item(ref)
            if not item or act in ("asked", "confirmed"):
                continue
            # "Reports are requested by Kim Berg (Q-003)" tells what an answer says, not who gave it.
            if prefix_of(ref) == "Q" and not checkpoint_card(item) and act in ("requested", "request", "accepted",
                                                                              "approved", "approval"):
                continue
            if act not in APPROVING:
                people += _names_of(item)
            else:  # Who only asked for it hasn't approved it.
                people += _names_of({key: item.get(key) for key in APPROVED_BY}) or _names_of(
                    item if ref not in answered else {})
            if act in ("decided", "decision"):
                people += item.get("deciders") or []
            if ref not in answered:
                people += [a["by"] for _, a in self.approvals if ref in a.get("refs", [])]
            text.append(self._source_text(item))
        return list(dict.fromkeys(filter(is_named_person, people))), " ".join(text)

    def problems(self, rel: str, text: str, old: str = "") -> list[str]:
        """The wrong names in a text. `old` is the page before this cycle: its lines may tell of an earlier one."""
        unchanged, found, owners = set(old.splitlines()), {}, set()
        for number, line in enumerate(text.splitlines(), 1):
            cycles = None if line in unchanged else set(re.findall(r"\bC\d{3,}\b", line))
            cells = line.strip().strip("|").split("|") if line.lstrip().startswith("|") else []
            owners = (owners or {n for n, cell in enumerate(cells) if OWNER_COLUMN.fullmatch(cell)}) if cells else set()
            line += "".join(f" · Owner: {cells[n].strip(' *')}" for n in owners if n < len(cells))
            for part in re.split(r" · |(?<=[.;]) (?=\S)", line):
                refs = GATE_REF.findall(part) or ([] if re.search(r"\b(?:EVD|SRC)-\d{3,}\b", part) else GATE_REF.findall(line))
                for match in (m for pattern in ACT_BY_NAME for m in pattern.finditer(part)):
                    name, groups, before = match["name"], match.groupdict(), part[:match.start()]
                    if (NOT_DONE_BEFORE.search(before) or NOT_DONE_AFTER.search(part[match.end():])
                            or HABIT.search(before) and not any(r.startswith("CP") for r in refs)):
                        continue
                    act = (groups.get("act") or groups.get("verb") or groups.get("noun")).lower()
                    people, other = ([], "") if OWNER_COLUMN.fullmatch(act) else self._recorded(refs, act, rel, cycles)
                    if not people and _among(name, self.signed_in) and not _among(name, self.speakers):
                        people = [TEST_AGENT]  # Only a test project replaces the person who is signed in.
                    problem = (f"{rel} line {number}: names {name} for {', '.join(dict.fromkeys(refs)) or act}, but the "
                               f"record says {' and '.join(people)}")
                    if people and not _among(name, people) and name.casefold() not in other:
                        if _among(name, self.known):
                            found[number, name] = problem
                        else:
                            self.unsure.append(problem)
                    elif not self.test and _is_test_agent(name):
                        found[number, name] = f"{rel} line {number}: names {name}, but this is a real project"
        return list(found.values())


def _name_problems(record: Project, work: Project) -> tuple[list[str], list[str]]:
    """Wrong people on the pages that this cycle writes, and names that the project doesn't know. Sources, reviews and
    saved history stay as they are."""
    names, problems = _Names(work), []
    keep = {source["location"].replace("\\", "/") for source in work.items("SRC")
            if is_project_path(source.get("location"))}
    for rel in changed_files(record, work):
        if (rel.endswith(".md") and rel not in keep and not rel.endswith("/meeting-outcome.md") and not rel.startswith(
                (SOURCE_FILES + "/", "01-Evidence/snapshots/", REVIEWS_DIR + "/", "11-Cycle-History/"))):
            problems += names.problems(rel, *(p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
                                              for p in (work.path(rel), record.path(rel))))
    return problems, names.unsure


def _check_names(record: Project, work: Project) -> list[str]:
    problems, unsure = _name_problems(record, work)
    if problems:
        raise WorkbenchError("a page names the wrong person; nothing is saved. Write the name from the record, or only "
                             "its question or checkpoint", EXIT_FAIL, problems)
    return unsure


def _workspace_verified(manifest: dict) -> bool:
    check = manifest.get("onboarding", {}).get("attestations", {}).get("R8", {})
    name = manifest["locations"].get("workspace")
    return bool(name and check.get("result") == "pass" and is_named_person(check.get("by"))
                and check.get("workspace") == name and check.get("recordId") == manifest["project"].get("recordId")
                and check.get("recordId") and check.get("note"))


def render_start_here(project: Project) -> str:
    manifest = project.require_manifest()
    state, people = manifest["state"], manifest["people"]
    latest = state["currentCycle"]
    meeting = state.get("nextMeeting") or {}
    when = " – ".join(x for x in (meeting.get("date"), meeting.get("title")) if x) or "TBD"
    workspace = manifest["locations"].get("workspace")
    where = (f"Confirmed Workspace: {_cell(workspace)}. " if _workspace_verified(manifest) else
             f"Intended Workspace: {_cell(workspace)} (unverified). Verify the private project folder. " if workspace else "")
    owners = ", ".join(x for x in (people.get("primaryOwner"), people.get("secondaryOwner")) if x)
    shown = _shown_lines(project, START_HERE)
    return "\n".join([
        f"# {manifest['project']['name']} – Architecture START HERE", "",
        "<!-- Generated by workbench.py render start-here; changes here are overwritten. -->", "",
        *_banner(manifest),
        f"**Cycle:** {latest} · **Updated:** {today()}",
        f"**Owners:** {owners} · **Deciders:** {', '.join(people.get('deciders', [])) or '–'}",
        f"**Next meeting:** {when}", "",
        "## Read in this order",
        "1. [current-status.md](current-status.md) – where we are, blockers",
        "2. [architecture-brief.md](architecture-brief.md) – current architecture",
        f"3. [../11-Cycle-History/{latest}/cycle-summary.md](../11-Cycle-History/{latest}/cycle-summary.md) – "
        "what changed last",
        "4. [../06-Questions-Assumptions-Risks/verification-backlog.md]"
        "(../06-Questions-Assumptions-Risks/verification-backlog.md) – what we still need to know",
        "5. [../05-Decisions/](../05-Decisions/) – decision records", "",
        *([f"## {SHOWN_WORK}", *shown, ""] if shown else []),
        "## How to continue",
        f"{where}Open a new conversation in Cowork and write: \"Continue architecture design for {manifest['project']['id'].removeprefix('PRJ-')}\".",
        "No chat history is needed: everything above is in this library.", ""])


def _open_points(project: Project) -> list[tuple[str, str, str, str]]:
    """What somebody still has to settle: in plain words, who can do it, what it means, and the references."""
    owner = project.require_manifest()["people"].get("primaryOwner") or UNASSIGNED_ROLE

    def in_words(ref: re.Match) -> str:
        item = project.item(ref[0]) or {}
        title = " ".join(str(item.get("title") or item.get("name") or "").split())
        return f"'{title}'" if title and len(title) <= 60 else ref[0]

    def plain(words: str) -> str:
        words = re.sub(rf"\s[(\[](?:{ITEM_ID}(?:, )?)+[)\]]", "", words)
        return re.sub(ITEM_ID, in_words, words)

    def finding(f: dict, name: str = "") -> tuple[str, str, str, str]:
        refs = [f["id"], *(ref for ref in f["evidence"] if FULL_ID_RE.match(ref) and ref != f["id"])]
        return plain(f["description"]), f.get("owner") or owner, plain(f["consequence"]), ", ".join([*refs, *filter(None, [name])])

    statements = _local_link(CURRENT_STATUS, CONTEXT_SUMMARY, "both statements")[:-1] + "#contradictions)"
    points = [(f"Two sources disagree: {plain(c['subject'])}", c["owner"], "The design can't rely on either statement.",
               ", ".join([c["id"], *c["questions"], statements])) for c in _open_conflicts(project)]
    points += [(plain(words), who, plain(meaning), refs) for words, who, meaning, refs in _waiting_decisions(project)]
    listed = {q.get("ref") for q in _pending_gates(project) if q.get("variant") == "finding-disposition"}
    for severity, name in (("blocking", "CP6"), ("major", "")):
        points += [finding(f, name) for f in open_findings(project, (severity,)) if f["id"] not in listed]
    return points


def render_current_status(project: Project, *, live: bool = True) -> str:
    manifest = project.require_manifest()
    state = manifest["state"]
    lines = [f"# Current status – {manifest['project']['name']}", "",
             "<!-- Generated by workbench.py render current-status. -->", "", *_banner(manifest),
             f"**Updated:** {today()} · **Cycle:** {state['currentCycle']}", "", "## Readiness exceptions", ""]
    if (project.cycle_record(state["currentCycle"]) or {}).get("provisionalEvidence"):
        lines[1:1] = ["", "**Provisional discovery.** [Read the brief](architecture-brief.md) before continuing."]
    lines += [f"- {c['note']}" for c in evaluate_readiness(project, manifest)["checks"]
              if c["result"] in ("fail", "exception")] or ["None."]
    lines += ["", "## What is open", ""]
    points, directions = _open_points(project), _direction_lines(project)
    undecided = [entry for entry in _undecided(project) if not entry["decision"]]
    if points:
        lines += ["| What is open | Who can settle it | What it means | Reference |", "| --- | --- | --- | --- |"]
        lines += ["| " + " | ".join(map(_cell, point)) + " |" for point in points]
    else:
        lines.append("No decision waits for a person. The provisional ones below wait for facts."
                     if directions or any(is_provisional(project, dp) for dp in project.items("DP"))
                     else "Not every decision below is accepted yet."
                     if any(dp.get("selection") and dp["status"] != "decided" for dp in project.items("DP"))
                     else "Some technologies below do not have a decision yet."
                     if undecided
                     else "Nothing waits for a decision.")
    waiting = len(_uncovered(project))
    if (project.items("DP") or project.items("ADR")) and not _is_designed(project):
        lines += ["", "The parts of the solution haven't been designed yet" + (
            f"; {waiting} mandatory requirement{'s wait' if waiting != 1 else ' waits'} for that." if waiting else ".")]
    count = len(_open_information(project))
    lines += ["", f"{count or 'No'} question{'s are' if count != 1 else ' is'} open"
              + (": see the [backlog](../06-Questions-Assumptions-Risks/verification-backlog.md)." if count else ".")]
    states = {"proposed": "not accepted yet", "accepted": "in force"}
    decisions = []
    for dp in project.items("DP"):
        open_choice = is_technology_decision(project, dp) and (not dp.get("selection") or is_provisional(project, dp))
        waits = "; ".join(_short_missing(project, ref, title=True) for ref in _waits_for(project, dp)) if open_choice else ""
        if page := dp.get("file"):
            label = _local_link(CURRENT_STATUS, page, f"{dp['id']} {dp['title']}")
            decision = label + _plain(_decision_state(project, dp).removeprefix(dp["title"]))
        else:
            decision = _plain(_decision_state(project, dp, ref=dp["id"]))
        decisions.append(decision + (_plain(f"; waits for {waits}") if waits else ""))
    other_decisions = [f"{name}: {state}" for name, state in directions]
    other_decisions += [f"{entry['technology']}: not decided yet" + "".join(
        f"; {fact['short']}" for fact in entry["missing"]) for entry in undecided]
    other_decisions += [f"{adr['title']}: {states.get(adr['status'], adr['status'])} ({adr['id']})" for adr in project.items("ADR")
                        if not project.item(adr.get("decisionPoint") or "") and adr["status"] != "superseded"]
    decisions.extend(map(_plain, other_decisions))
    lines += ["", "## Decisions", "", *([f"- {line}" for line in decisions] or ["No decision yet."]),
              "", "## Next meeting", ""]
    if shown := _shown_lines(project, CURRENT_STATUS):
        lines[-2:-2] = [f"## {SHOWN_WORK}", "", *shown, ""]
    meeting = state.get("nextMeeting") or {}
    lines.append(" – ".join(x for x in (meeting.get("date"), meeting.get("title")) if x) or "TBD")
    lines += ["", "## Lock", ""]
    if live:
        lock = lock_status(project)
        lines.append(f"Held by {lock['heldBy']} since {lock['since']} ({lock['flag'] or 'active'})"
                     if lock["heldBy"] else "Free.")
    else:
        lines.append("Read the live lock with `cycle status --record <record>`.")
    lines.append("")
    return "\n".join(lines)


def _cell(value: object) -> str:
    return " ".join(str(value).splitlines()).replace("\\", "\\\\").replace("|", r"\|")


def render_backlog(project: Project) -> str:
    """The verification backlog grouped by stakeholder role (§12.3, §28.7): every
    customer question still open, whether it was marked for verification,
    deferred, or never asked live because it doesn't block the next step."""
    groups: dict[str, list[dict]] = {}
    following = _meeting(project)["date"]
    for question in _open_information(project):
        role = (question.get("verifyWith") or {}).get("stakeholderRole") or UNASSIGNED_ROLE
        groups.setdefault(role, []).append(question)
    lines = [f"# Verification backlog – updated {today()}", "",
             "<!-- Generated by workbench.py render backlog from questions.json. -->", "",
             *_banner(project.require_manifest())]
    if not groups:
        lines.append("Nothing to verify yet.")
    labels = {"open": "not asked yet", "unknown-verify": "to verify", "deferred": "deferred",
              "asked": "awaiting reply", "explained": "awaiting reply", "answered": "partial; follow-up needed",
              "obsolete": "closed without an answer"}
    for role in sorted(groups, key=lambda r: (r == UNASSIGNED_ROLE, r.lower())):
        lines += [f"## For: {_plain(role)}", "", "| Q | Question | Why it matters | Status | Blocks | Target meeting |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for question in sorted(groups[role], key=lambda q: id_number(q["id"])):
            meeting = (question.get("verifyWith") or {}).get("targetMeeting")
            if meeting in (None, "", "TBD"):
                meeting = following
            status = labels[_shown_status(project, question)]
            if status == "deferred" and (deferral := question.get("deferral")):
                status = f"{status}: {deferral['owner']} by {deferral['until']}"
            blocks = [subject["id"] for subject in project.items("DP") + project.items("ADR")
                      if question["id"] in prerequisites(project, subject)]
            cells = (question["id"], question["title"], question.get("whyItMatters", ""),
                     status, ", ".join(blocks) or "–", meeting)
            lines.append("| " + " | ".join(map(_plain_cell, cells)) + " |")
        lines.append("")
    if risks := _current_risks(project):
        lines += [""] * bool(lines[-1]) + ["## Risks", "", _risk_table(risks)]
    return "\n".join(lines).rstrip() + "\n"


def _research_note(project: Project, item: dict) -> str:
    """What the research looked at, its limits and its source, which other pages only count."""
    detail, source = item.get("research"), project.item(item["sourceId"]) or {}
    if not detail:
        return ""
    shown = _source_reference(source, item) if source.get("status") == "included" else {"reason": "it isn't included"}
    return (f" Product research, not deployment verification: {detail['conclusion']}. Scope: {_plain(detail['scope'])}. "
            f"Limits: {_plain(detail['limitations'])} Source: {_plain(detail['publisher'])}, "
            + (f"withheld; {shown['reason']}" if "reason" in shown else f"{_plain(source['title'])}, <{shown['url']}>")
            + f" (consulted {detail['consulted']}).")


def render_context_summary(project: Project) -> str:
    """What the sources say, per topic, from the evidence register. Without a date of its own, so that it changes
    only when the registers do."""
    evidence, sources = project.items("EVD"), project.items("SRC")
    replaced = [e for e in evidence if e["freshness"] == "superseded"]
    lines = [f"# Context summary – {project.require_manifest()['project']['name']}", "",
             "<!-- Generated by workbench.py from the evidence register: changes in this page are overwritten. -->", "",
             *_banner(project.require_manifest())]
    if not evidence:
        lines += ["No evidence collected yet.", ""]
    else:
        lines += [f"{len(sources)} sources, {len(evidence)} statements, {len(replaced)} of them no longer valid.",
                  "", "## What we know"]
    for topic, name in TOPIC_NAMES.items():
        known = [e for e in evidence if e not in replaced and topic in e.get("topics", [])]
        if known:
            lines += ["", f"### {name}", ""]
        for item in known:
            who = [item.get("speakerOrAuthor") or item.get("sourceTitle") or item["sourceId"], item.get("sourceDate")]
            notes = [", ".join(map(_plain, filter(None, who))), f"{item['confidence']} confidence"]
            notes += ["inferred"] * bool(item.get("inferred")) + ["possibly outdated"] * (item["freshness"] != "current")
            lines.append(f"- {_plain(item['statement'])} ({'; '.join([*notes, item['id']])}){_research_note(project, item)}")
    lines += _answer_lines(project)
    conflicts = [f"- {' / '.join(map(_plain, c['sides']))} ({_plain(c['owner'])} can settle it; "
                 f"{', '.join([c['id'], *c['questions']])})" for c in _open_conflicts(project)]
    thin = [f"- {TOPIC_NAMES[topic]}: {count or 'no'} statement{'s' if count != 1 else ''}"
            for topic, count in evidence_per_core_topic(project).items() if count < SPARSE_EVIDENCE_PER_TOPIC]
    old = [f"- {_plain(e['statement'])} ({e['id']}, {'replaced by ' + e['supersededBy'] if e.get('supersededBy') else 'no longer right'})" for e in replaced]
    for heading, rows in (("Contradictions", conflicts), ("Topics with little evidence", thin if evidence else []),
                          ("Replaced statements", old)):
        if rows:
            lines += ["", f"## {heading}", "", *rows]
    if sources:
        lines += ["", "## Sources", "", "| Source | Type | Date | State | Note | Reference |",
                  "| --- | --- | --- | --- | --- | --- |"]
        lines += ["| " + " | ".join(_plain_cell(v or "–") for v in (s["title"], s["type"], s.get("date"), s["status"],
                                                                   s.get("lastError"), s["id"])) + " |" for s in sources]
    return "\n".join(lines).rstrip() + "\n"


def render_all(project: Project) -> list[str]:
    written = []
    for rel, renderer in ((START_HERE, render_start_here), (CURRENT_STATUS, render_current_status),
                          (BACKLOG, render_backlog), (CONTEXT_SUMMARY, render_context_summary)):
        write_text(project.path(rel), render_current_status(project, live=False) if rel == CURRENT_STATUS else renderer(project))
        written.append(rel)
    return written


def _label(item: dict) -> str:
    for key in ("title", "name", "statement", "description", "response"):
        if item.get(key):
            text = str(item[key])
            return text if len(text) <= 80 else text[:77] + "..."
    return ""


def render_delta(record: Project, work: Project, cycle: str) -> str:
    """delta.md: what changed in each register compared with the record (§6.1)."""
    lines = [f"# Delta – {cycle}", "", f"Registers in the working copy compared with the record "
             f"({today()}).", "", *_banner(work.require_manifest())]
    changed_any = False
    for rel in REGISTERS:
        if rel == CYCLE_LOG:
            continue
        before = {i.get("id") or json.dumps(i, sort_keys=True): i for i in record.register(rel)["items"]
                  if isinstance(i, dict)}
        after = {i.get("id") or json.dumps(i, sort_keys=True): i for i in work.register(rel)["items"]
                 if isinstance(i, dict)}
        added = [k for k in after if k not in before]
        removed = [k for k in before if k not in after]
        updated = [k for k in after if k in before and after[k] != before[k]]
        if not (added or removed or updated):
            continue
        changed_any = True
        lines += [f"## {rel}", ""]
        for key in added:
            label = key if FULL_ID_RE.match(key) else "link"
            lines.append(f"- Added {label}: {_label(after[key])}".rstrip(": "))
        for key in updated:
            field = "status" if "status" in after[key] or "disposition" not in after[key] else "disposition"
            old, new = before[key].get(field), after[key].get(field)
            change = f"{field} {old} → {new}" if old != new else "updated"
            if field == "disposition" and old != new and after[key].get("dispositionBy") == AUTO_RESOLVER:
                change += " (resolved by re-review)"
            lines.append(f"- {key}: {change}")
        for key in removed:
            lines.append(f"- ⚠️ Removed {key}: registers never delete items; mark them obsolete instead")
        lines.append("")
    if not changed_any:
        lines.append("No register changes.")
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------------------
# Lock (§21.2) and the cycle lifecycle (§9, §21)
# ---------------------------------------------------------------------------

RECOVERY_PHASES = ("partial-commit", "verification-pending")


def _recovery_state(manifest: dict) -> dict | None:
    lock = manifest.get("state", {}).get("lock") or {}
    phase = lock.get("flag")
    if not phase and not any(k in lock for k in ("progress", "publication", "inventoryDigest")):
        return None
    return {"state": phase or "recovery-required", "access": "read-only", "cloudVerified": False,
            "currentCycle": manifest["state"].get("currentCycle"), "pendingCycle": lock.get("cycle"),
            "next": "Record partly written. Verify the original publication or reconcile with the owner. "
                    "Do not start another writer, discard, take over or force release."}


def _guard_record(project: Project, manifest: dict | None = None, *, writing: bool = False,
                  onboarding: bool = False) -> None:
    manifest = manifest if manifest is not None else project.manifest() or {}
    recovery = _recovery_state(manifest)
    if recovery:
        raise WorkbenchError(f"{recovery['state']}: {recovery['next']}", EXIT_LOCKED, recovery)
    terminal = _terminal_publication_status(project, manifest)
    if (terminal and terminal["state"] != "terminal-verified"
            and not manifest["project"].get("testRecord", False)):
        raise WorkbenchError(f"{terminal['state']}: {terminal['next']}", EXIT_LOCKED, terminal)
    if writing and manifest and not manifest["project"].get("testRecord"):
        if not project.exists(WORK_MARKER) or _in_sync_folder(project.root.resolve()):
            _mapping_access(project, manifest, write=True, onboarding=onboarding, inspect_tree=True)


def lock_status(record: Project) -> dict:
    manifest = record.require_manifest()
    lock = manifest["state"].get("lock") or {}
    result = {"heldBy": lock.get("heldBy"), "since": lock.get("since"), "cycle": lock.get("cycle"),
              "flag": lock.get("flag"), "stale": False, "ageHours": None}
    recovery = _recovery_state(manifest)
    if recovery:
        return {**result, **recovery}
    terminal = _terminal_publication_status(record, manifest)
    if terminal:
        return {**result, **terminal}
    if lock.get("heldBy") and lock.get("since"):
        age = (now_utc() - parse_ts(lock["since"])).total_seconds() / 3600
        result["ageHours"] = round(age, 1)
        result["stale"] = age > STALE_LOCK_HOURS
    return result


@contextmanager
def _local_writer(record: Project):
    """Guard the directory, not the manifest inode replaced by each write."""
    if not record.root.is_dir():
        raise WorkbenchError("no record directory: run onboarding first", EXIT_ONBOARDING)
    with ExitStack() as cleanup:
        try:
            if os.name == "nt":
                import ctypes
                from ctypes import wintypes

                # Use the lifetime of a named kernel object as the claim. The
                # last handle closes even on process death, with no synced file.
                info = record.root.stat()
                key = f"{info.st_dev}-{info.st_ino}" if info.st_ino else _fingerprint(
                    os.path.normcase(str(record.root.resolve())))
                kernel = ctypes.WinDLL("kernel32", use_last_error=True)
                kernel.CreateMutexW.argtypes = (ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR)
                kernel.CreateMutexW.restype = wintypes.HANDLE
                kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
                ctypes.set_last_error(0)
                handle = kernel.CreateMutexW(None, False, f"Global\\CoworkWorkbench-{key}")
                error = ctypes.get_last_error()
                if not handle:
                    raise ctypes.WinError(error)
                cleanup.callback(kernel.CloseHandle, handle)
                if error == 183:  # ERROR_ALREADY_EXISTS
                    raise BlockingIOError("record in use")
            else:
                import fcntl

                fd = os.open(record.root, os.O_RDONLY | os.O_DIRECTORY)
                cleanup.callback(os.close, fd)
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise WorkbenchError("another local writer is updating this record; retry later", EXIT_LOCKED) from exc
        except OSError as exc:
            raise WorkbenchError(f"cannot secure exclusive local access: {exc}", EXIT_LOCKED) from exc
        yield


def _serialized(operation):
    @wraps(operation)
    def guarded(record, *args, **kwargs):
        with _local_writer(record):
            return operation(record, *args, **kwargs)
    return guarded


def acquire_lock(record: Project, user: str, take_over: bool = False, cycle: str | None = None,
                 work_id: str | None = None) -> dict:
    with _local_writer(record):
        return _acquire_lock(record, user, take_over, cycle, work_id)


def _acquire_lock(record: Project, user: str, take_over: bool, cycle: str | None, work_id: str | None, *,
                  replace_lock: str | None = None) -> dict:
    if not is_named_person(user):
        raise WorkbenchError("the lock is held by a named person", EXIT_USAGE)
    manifest = record.require_manifest()
    _guard_record(record, manifest)
    _mapping_access(record, manifest, user=user, write=True, inspect_tree=True)
    status = lock_status(record)
    holder = status["heldBy"]
    previous = dict(manifest["state"].get("lock") or {})
    if record.open_cycle():
        raise WorkbenchError("a cycle was partly written: retry `cycle commit` in the original working copy, "
                             "or restore the complete base before an owner releases the lock", EXIT_LOCKED, status)
    if holder == user and status["cycle"] and (not work_id or previous.get("workId") != work_id):
        if not replace_lock or previous.get("workId") != replace_lock or status["cycle"] != cycle or status["flag"]:
            raise WorkbenchError("resume or discard the original working copy first", EXIT_LOCKED, status)
    if holder and holder != user:
        if not status["stale"]:
            raise WorkbenchError(f"{holder} holds the lock since {status['since']} (cycle {status['cycle']}). "
                                 "Offer read-only status instead.", EXIT_LOCKED, status)
        if not take_over:
            raise WorkbenchError(f"{holder}'s lock is stale ({status['ageHours']} h, over {STALE_LOCK_HOURS} h). "
                                 "Take it over only after the person confirms (--take-over).", EXIT_LOCKED, status)
    # A take-over never inherits the previous holder's cycle: that working copy can't commit any more.
    manifest["state"]["lock"] = {"heldBy": user, "since": iso(now_utc()),
                                 "cycle": cycle or (status["cycle"] if holder == user else None),
                                 "workId": work_id, "flag": None}
    record.save_manifest(manifest)
    return {"lock": manifest["state"]["lock"], "tookOverFrom": holder if holder and holder != user else None}


def release_lock(record: Project, user: str, force: bool = False) -> dict:
    with _local_writer(record):
        return _release_lock(record, user, force)


def _release_lock(record: Project, user: str, force: bool = False) -> dict:
    manifest = record.require_manifest()
    _guard_record(record, manifest)
    _mapping_access(record, manifest, user=user, write=True, inspect_tree=True)
    lock = manifest["state"].get("lock") or {}
    if lock.get("heldBy") and lock["heldBy"] != user and not force:
        raise WorkbenchError(f"{lock['heldBy']} holds the lock, not {user}", EXIT_LOCKED)
    manifest["state"]["lock"] = {"heldBy": None, "since": None, "cycle": None, "flag": None}
    record.save_manifest(manifest)
    return {"released": True, "previous": lock}


def _ignore_copy(directory: str, names: list[str]) -> set[str]:
    return {n for n in names if n == ".workbench-preview" or n.endswith(".tmp-workbench") or n == WORK_MARKER}


def _check_work_location(record: Project, work: Project) -> None:
    """The working copy is a folder of its own: never the record, inside it, or around it."""
    rec, wrk = record.root.resolve(), work.root.resolve()
    if rec == wrk or rec in wrk.parents or wrk in rec.parents:
        raise WorkbenchError(f"the working copy {wrk.as_posix()} must be a separate folder, not the record "
                             f"{rec.as_posix()}, a folder inside it, or a folder around it", EXIT_USAGE)


WORK_MARKER = ".workbench-work.json"


def _checked_mode(path: Path, name: str = "") -> int:
    """The path's file mode, 0 if it doesn't exist. `exists()` and `is_dir()` don't tell a
    missing path from an unreadable one: Python 3.14 answers False for both."""
    try:
        return path.stat().st_mode
    except (FileNotFoundError, NotADirectoryError):
        return 0
    except OSError as exc:
        raise _unreadable(path, exc, name) from exc


def _unreadable(path: Path, exc: OSError, name: str = "") -> WorkbenchError:
    return WorkbenchError(f"{name}{path.as_posix()} can't be checked ({exc.strerror or exc}): it may still be "
                          "there. Restore access to it, then run the command again.")


def _work_mode(work: Project) -> int:
    return _checked_mode(work.root, "the working copy ")


def _work_is_free(work: Project) -> bool:
    """Whether the working folder is missing or empty."""
    mode = _work_mode(work)
    try:
        return not mode or (stat.S_ISDIR(mode) and not any(work.root.iterdir()))
    except OSError as exc:
        raise _unreadable(work.root, exc, "the working copy ") from exc


def _pending_cycle(work: Project) -> str | None:
    return work.open_cycle(strict=True) if stat.S_ISDIR(_work_mode(work)) else None


def _removable_work(record: Project, work: Project) -> bool:
    """Only an empty folder, or a working copy whose marker names this record,
    may be replaced. A record (of this or any other project) never carries the
    marker, so it's never removed."""
    root = work.root
    if _work_is_free(work):
        return True
    marker = root / WORK_MARKER
    if not marker.is_file():
        return False
    try:
        data = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return (isinstance(data, dict) and data.get("record") == str(record.root.resolve())
            and data.get("recordId") == record.require_manifest()["project"].get("recordId")
            and data.get("work") == str(root.resolve()))


def _require_removable(record: Project, work: Project) -> None:
    if not _removable_work(record, work):
        raise WorkbenchError(f"{work.root.as_posix()} isn't empty and isn't a working copy of this record: "
                             "choose a dedicated folder for --work", EXIT_USAGE)


def _check_work_belongs(record: Project, work: Project) -> None:
    """A working copy is resumed, summarized, or committed only into the record it
    was made from: its marker names that record, and the project IDs match."""
    try:
        data = json.loads((work.root / WORK_MARKER).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise WorkbenchError(f"{work.root.as_posix()} has no working-copy marker ({WORK_MARKER}): it wasn't made "
                             "by `cycle start` for this record", EXIT_USAGE) from None
    made_from = data.get("record") if isinstance(data, dict) else None
    if made_from != str(record.root.resolve()):
        raise WorkbenchError(f"{work.root.as_posix()} is a working copy of {made_from}, not of "
                             f"{record.root.resolve().as_posix()}: pass the record it was made from", EXIT_USAGE)
    identity = _identity(record.require_manifest())
    if (_identity(work.require_manifest()) != identity or data.get("recordId") != identity["recordId"]
            or data.get("work") != str(work.root.resolve()) or not data.get("workId")):
        raise WorkbenchError("the working copy belongs to a different project, record instance or work path", EXIT_USAGE)
    cycle = work.open_cycle()
    if cycle:
        entry = work.cycle_record(cycle)
        if (cycle != data.get("cycle") or entry.get("baseCycle") != data.get("baseCycle")
                or any(entry.get(key) != value for key, value in identity.items())):
            raise WorkbenchError("working cycle identity does not match its original base", EXIT_LOCKED)
        lock = record.require_manifest()["state"]["lock"]
        if lock.get("workId") and lock["workId"] != data["workId"]:
            raise WorkbenchError("the record is locked to a different working copy", EXIT_LOCKED)


def _remove_tree(folder: Path) -> None:
    """Delete a folder. A copy of a synced record can carry Windows' read-only flag, which blocks deletion."""
    def unlock(remove, path, _error):
        if os.name != "nt" or remove not in (os.unlink, os.rmdir):
            raise
        tag = getattr(os.lstat(path), "st_reparse_tag", 0)
        if tag in (stat.IO_REPARSE_TAG_SYMLINK, stat.IO_REPARSE_TAG_MOUNT_POINT):
            raise
        os.chmod(path, 0o700)
        remove(path)

    shutil.rmtree(folder, **{"onexc" if sys.version_info >= (3, 12) else "onerror": unlock})


def _discard_folder(folder: Path) -> str | None:
    """Delete a folder nobody needs any more. If it stays, return the reason: that never changes a result."""
    reason = None
    for attempt in range(MAX_DELETE_ATTEMPTS):
        if attempt:
            time.sleep(0.5 * attempt)
        try:
            try:
                folder.lstat()
            except FileNotFoundError:
                return None
            _remove_tree(folder)
            return None
        except OSError as exc:
            reason = exc.strerror or str(exc)
    return reason


@contextmanager
def _temporary_folder(parent: Path | None = None):
    """A temporary folder. If it can't be deleted, warn: its work is done or has already failed."""
    folder = Path(tempfile.mkdtemp(dir=parent))
    try:
        yield folder
    finally:
        reason = _discard_folder(folder)
        if reason:
            print(f"The temporary folder {folder} could not be deleted ({reason}). This doesn't change the result: "
                  "delete that folder if it is still there.", file=sys.stderr)


def _remove_work(record: Project, work: Project) -> None:
    _require_removable(record, work)
    if _work_mode(work):
        shutil.rmtree(_slide_folder(work), ignore_errors=True)
        _remove_tree(work.root)


def _identity(manifest: dict) -> dict:
    info = manifest["project"]
    if not info.get("recordId"):
        raise WorkbenchError("legacy record: back up the idle record and run `readiness --write` once; "
                             "start a fresh draft from that manifest", EXIT_ONBOARDING)
    return {"projectId": info["id"], "recordId": info["recordId"]}


def _ready(record: Project) -> dict:
    manifest = record.require_manifest()
    _guard_record(record, manifest)
    readiness = evaluate_readiness(record, manifest)
    if manifest["state"]["readiness"] == "not-ready" or readiness["blocking"]:
        raise WorkbenchError("readiness is not-ready: finish onboarding (R1–R12) before the first cycle",
                             EXIT_ONBOARDING, readiness["blocking"])
    _identity(manifest)
    return manifest


def _handoff_step(project: Project, cycle: str) -> str:
    if project.exists(WORK_MARKER):
        return "run `assess --root <work> --handoff`, then continue"
    return (f"in this draft, set `mode` and `sparse` in `11-Cycle-History/{cycle}/cycle.json` to the result of "
            "`assess --root <draft>`, add `handoff: true` and `handoffAt`, then continue")


def _handoff_outdated_text(project: Project, cycle: str) -> str:
    return f"the recorded mode and sparse flag no longer match the evidence: {_handoff_step(project, cycle)}"


def _new_decision_points(project: Project, cycle: str) -> bool:
    """Decision points that rest on this cycle's assessment. An early one doesn't."""
    return any(dp.get("createdCycle") == cycle and not dp.get("early") for dp in project.items("DP"))


def _handoff_outdated(project: Project, entry: dict, *, assessment: dict | None = None) -> bool:
    """The evidence moved on after the saved handoff, so its sparse flag or its mode no longer fits."""
    if not entry.get("handoff"):
        return False
    now = select_mode(project) if assessment is None else assessment
    return (entry.get("sparse") != now["sparse"] or entry["mode"] not in MODES
            or (now["mode"] == "candidate-design" and entry["mode"] != "candidate-design"))


def _require_first_design_handoff(project: Project, entry: dict) -> None:
    if entry["mode"] != "candidate-design" or core_coverage(project, 2) < 1:
        raise WorkbenchError("first design needs L2 core coverage and a candidate-design handoff")


def _require_decision_handoff(project: Project) -> None:
    """What a new decision point needs, and so an option that is added before its decision point."""
    cycle = project.open_cycle()
    if not cycle:
        return
    entry = project.cycle_record(cycle)
    assessment = select_mode(project)
    if not _new_decision_points(project, cycle) and _handoff_outdated(project, entry, assessment=assessment):
        raise WorkbenchError(_handoff_outdated_text(project, cycle))
    if assessment["sparse"]:
        raise WorkbenchError("sparse context: collect current evidence before proposing a target design")
    if not entry.get("handoff"):
        raise WorkbenchError("record the post-discovery handoff before creating decision points: "
                             + _handoff_step(project, cycle))
    if not _full_design(project):
        _require_first_design_handoff(project, entry)


def _compatible_build(entry: dict) -> None:
    build = build_info()
    ids = [entry[k] for k in ("buildId", "checkedByBuild") if entry.get(k)]
    if (not ids or any(i != build["buildId"] for i in ids)
            or entry.get("skillVersions") and entry["skillVersions"] != build["skillVersions"]):
        raise WorkbenchError("incompatible or legacy pending cycle: resume with the original build or restore "
                             "the complete idle base; never edit the pending version or fingerprint", EXIT_LOCKED)


def _base_digest(record: Project) -> str:
    """Bind the idle manifest and registers without opening proposed source documents."""
    manifest = record.require_manifest()
    manifest["state"].pop("lock", None)
    return _fingerprint([manifest, {rel: _digest(record.path(rel)) for rel in REGISTERS if record.exists(rel)}])


def _registered_sync_roots() -> list[Path]:
    """Folders the Windows sync client registered, such as `<organization>\\<site> - <library>`.

    Only for comparison: never print them, they name other sites and customers.
    """
    try:
        import winreg
    except ImportError:
        return []
    roots: list[Path] = []
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\SyncEngines\Providers\OneDrive") as providers:
            for index in range(1000):
                name = winreg.EnumKey(providers, index)
                try:
                    with winreg.OpenKey(providers, name) as entry:
                        folder = winreg.QueryValueEx(entry, "MountPoint")[0]
                except OSError:
                    continue
                if isinstance(folder, str) and Path(folder).is_absolute():
                    roots.append(Path(folder))
    except OSError:  # no such key, or no more entries
        pass
    return roots


def _short_form(path: Path) -> Path:
    """Drop the Windows extended-length prefix, which `resolve` keeps, so equal folders compare as equal."""
    text = str(path)
    if text.upper().startswith("\\\\?\\UNC\\"):
        return Path("\\\\" + text[8:])
    return Path(text[4:]) if text.startswith("\\\\?\\") else path


def _in_sync_folder(target: Path) -> bool:
    if is_personal_onedrive_path(str(target)) or "/Library/CloudStorage/" in target.as_posix():
        return True
    roots = [Path(os.environ[k]) for k in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer") if os.environ.get(k)]
    return any(_short_form(target).is_relative_to(_short_form(root.resolve()))
               for root in roots + _registered_sync_roots())


def _check_staging_path(destination: Path, *inputs: Path) -> Path:
    target = destination.resolve()
    if _in_sync_folder(target) or target.drive.startswith("\\\\"):
        raise WorkbenchError("use a private local work folder outside sync", EXIT_USAGE)
    parent = next((p for p in target.parents if p.exists()), None)
    if not parent or not parent.is_dir() or not os.access(parent, os.W_OK):
        raise WorkbenchError("cannot prepare the private working directory", EXIT_USAGE)
    size = 0
    for root in inputs:
        for path in root.rglob("*"):
            if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
                raise WorkbenchError("cannot safely stage linked content; use a regular local copy")
            if path.is_file():
                size += path.stat().st_size
    if shutil.disk_usage(parent).free <= size:
        raise WorkbenchError("not enough space to stage the record and draft; choose another local folder")
    return parent


@contextmanager
def _staging_folder(parent: Path):
    """A temporary folder beside the result. A failure also removes the parent folders created for it."""
    created = [p for p in (parent, *parent.parents) if not p.exists()]
    try:
        parent.mkdir(parents=True, exist_ok=True)
        with _temporary_folder(parent) as temp:
            yield temp
    except BaseException:
        for folder in created:
            with suppress(OSError):
                folder.rmdir()
        raise


def _folder_that_renames(chosen: Path) -> Path | None:
    """The system temporary folder, if it is outside sync and the chosen folder, and renaming works there."""
    folder = Path(tempfile.gettempdir()).resolve()
    if _short_form(chosen.resolve()).is_relative_to(_short_form(folder)) or _in_sync_folder(folder):
        return None
    try:
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            probe = Path(temp) / "probe"
            probe.mkdir()
            (probe / "file").write_bytes(b"")
            probe.rename(Path(temp) / "renamed")
    except OSError:
        return None
    return folder


def _move_folder(source: Path, target: Path, chosen: Path, option: str, outcome: str) -> None:
    """Rename a finished folder, or explain which folder to choose instead of `chosen`."""
    try:
        _past_short_lock(lambda: source.rename(target))
    except OSError as exc:
        folder = _folder_that_renames(chosen)
        where = (f"a new folder under {folder}. Files there may not outlast this session, so save or hand off "
                 "before it ends" if folder else
                 "a new private local folder outside sync, on a drive that can rename folders")
        raise WorkbenchError(f"could not rename a folder in {chosen.parent} ({exc.strerror or exc}): {outcome} and "
                             f"the record is unchanged. Repeat the command with {option} set to {where}",
                             EXIT_USAGE) from exc


def _replace_folder(source: Path, target: Path, previous: Path) -> None:
    """Publish a finished working copy. An earlier one stays in `previous`."""
    outcome = "nothing was started"
    if _work_mode(Project(target)):
        _move_folder(target, previous, target, "--work", outcome)
    try:
        _move_folder(source, target, target, "--work", outcome)
    except BaseException as exc:
        if previous.exists():
            try:
                _move_folder(previous, target, target, "--work", outcome)
            except WorkbenchError:
                raise WorkbenchError(f"{exc}. The earlier working copy is complete in {previous}: rename it back to "
                                     f"{target.name} if you still need it", EXIT_USAGE) from exc
        raise


def _delete_previous(previous: Path) -> None:
    reason = _discard_folder(previous)
    if reason:
        print(f"The new working copy is ready, but the earlier one in {previous} could not be deleted "
              f"({reason}): delete that folder.", file=sys.stderr)


def _run_identity(record: Project, work: Project, cycle: str, work_id: str) -> dict:
    return {"record": str(record.root.resolve()), "recordId": _identity(record.require_manifest())["recordId"],
            "cycle": cycle, "work": str(work.root.resolve()), "workId": work_id}


def _interrupted_run(record: Project, work: Project, user: str, cycle: str) -> str | None:
    """The workId of the lock that this person's own stopped run on this PC left behind without a working copy."""
    status, work_id = lock_status(record), (record.require_manifest()["state"].get("lock") or {}).get("workId")
    if (not work_id or status["heldBy"] != user or status["cycle"] != cycle or status["flag"]
            or not _work_is_free(work) or not work.root.parent.is_dir()):
        return None
    own = _run_identity(record, work, cycle, work_id)
    for marker in work.root.parent.glob(f"tmp*/{WORK_MARKER}"):
        with suppress(WorkbenchError, OSError, ValueError, AttributeError):
            left = read_json(marker)
            if all(left.get(key) == value for key, value in own.items()):
                return work_id
    return None


@contextmanager
def _stage(record: Project, work: Project, user: str, take_over: bool, cycle: str, *, isolated: bool = False,
           preview: bool = False, draft: Path | None = None, replace_work_id: str | None = None):
    """Publish a complete working copy only after staging and validation succeed."""
    _require_removable(record, work)
    manifest = record.require_manifest()
    lock = manifest["state"]["lock"]
    replace_lock = replace_work_id if lock.get("workId") == replace_work_id else None
    if replace_work_id and lock["heldBy"] and (not replace_lock or lock["heldBy"] != user
                                              or lock["cycle"] != cycle or lock["flag"]):
        raise WorkbenchError("the working copy's lock changed before staging the replacement", EXIT_LOCKED)
    work_id = (None if isolated or preview else _interrupted_run(record, work, user, cycle)) or uuid.uuid4().hex
    inputs = (record.root, draft) if draft else (record.root,)
    parent = _check_staging_path(work.root, *inputs)
    with _staging_folder(parent if preview else work.root.parent) as temp:
        staged = Project(Path(temp) / "tree")
        if not isolated and not preview:
            write_json(Path(temp) / WORK_MARKER, _run_identity(record, work, cycle, work_id))
            _acquire_lock(record, user, take_over, cycle, work_id, replace_lock=replace_lock)
        published = released = False
        try:
            shutil.copytree(record.root, staged.root, ignore=_ignore_copy)
            write_json(staged.root / WORK_MARKER, {"record": str(record.root.resolve()), **_identity(manifest),
                       "cycle": cycle, "baseCycle": manifest["state"]["currentCycle"], "workId": work_id,
                       "work": str(work.root.resolve()), "createdAt": iso(now_utc()),
                       "baseFilesDigest": _fingerprint(_local_files(staged))})
            yield staged
            if preview:
                return
            _require_removable(record, work)
            if replace_work_id:
                marker = read_json(work.root / WORK_MARKER)
                if marker.get("workId") != replace_work_id or marker.get("uploadSnapshot") != _snapshot(work, cycle):
                    raise WorkbenchError("the older working copy changed while staging and was kept", EXIT_UNCOMMITTED)
            if isolated and replace_lock:
                if record.require_manifest()["state"]["lock"] != manifest["state"]["lock"]:
                    raise WorkbenchError("the working copy's lock changed while staging the replacement", EXIT_LOCKED)
                _release_lock(record, user)
                released = True
            previous = work.root.with_name(f"previous-{work_id[:8]}")
            _replace_folder(staged.root, work.root, previous)
            published = True
            _delete_previous(previous)
        finally:
            if not published and (released or not isolated and not preview):
                current = record.require_manifest()
                lock = current["state"]["lock"]
                if (released and not lock.get("heldBy") and not lock.get("workId")) or lock.get("workId") == work_id:
                    current["state"]["lock"] = manifest["state"]["lock"]
                    record.save_manifest(current)


def _resume_state(work: Project, entry: dict, lock: dict) -> dict:
    pending = [q["id"] for q in work.items("Q") if q["status"] in ("asked", "explained")]
    if len(pending) > 1:
        raise WorkbenchError("multiple pending cards: reconcile the working copy before resuming")
    marker = read_json(work.root / WORK_MARKER)
    if pending:
        phase, action = "awaiting-answer", "Wait for the pending card; repeat only that card."
    elif (state := question_budget(work, entry=entry).get("roundState", "stopped")) != "stopped":
        phase = "round-decision" if state == "decision" else "technical-round"
        action = next_batch(work)["next"]
    elif marker.get("shownSnapshot") == _snapshot(work, entry["id"]):
        phase, action = "confirmation", "Wait for distinct CP8 confirmation."
    elif entry.get("provisionalEvidence") and not review_iterations(work):
        phase, action = "review", "Obtain independent review of the provisional brief before the summary."
    elif entry.get("nextMeetingPack"):
        phase, action = "meeting", "Verify the bound meeting pack and run cycle summary."
    elif review_iterations(work):
        phase, action = "review", "Settle and route the saved review before preparing the meeting."
    elif any(a.get("createdCycle") == entry["id"] for a in work.items("ADR")):
        phase, action = "decisions", "Continue the saved proposals; check CP5 before treating any as accepted."
    elif any(dp.get("createdCycle") == entry["id"] for dp in work.items("DP")):
        phase, action = "options", "Continue the saved options and CP3 gates without repeating the handoff."
    elif entry.get("handoff"):
        phase, action = "handoff", "Continue the saved mode; do not repeat discovery or the handoff."
    else:
        phase, action = "intake", "Continue collecting existing sources before the discovery handoff."
    if (phase not in ("awaiting-answer", "round-decision", "technical-round") and _handoff_outdated(work, entry)
            and not _new_decision_points(work, entry["id"])):
        action = f"{_handoff_outdated_text(work, entry['id'])}. Run `cycle start --resume` again to get the next step."
    return {"mode": entry["mode"], "sparse": entry["sparse"], "phase": phase,
            "pendingCard": pending[0] if pending else None, "next": action,
            "nativeCard": render_card(work, work.item(pending[0]), "native") if phase == "awaiting-answer" else None}


RELABELED = {
    (".doc", ".docx", ".docm", ".dot", ".dotx", ".dotm", ".xls", ".xlsx", ".xlsm", ".xlsb", ".xlt", ".xltx", ".xltm",
     ".ppt", ".pptx", ".pptm", ".pot", ".potx", ".potm", ".pps", ".ppsx", ".ppsm"): (b"PK", b"\xd0\xcf\x11\xe0"),
    (".pdf",): (b"%PDF",),
}
NOT_COMPARED = "0" * 64


def _relabeled(path: Path) -> bool:
    """Whether Microsoft 365 may change this file after the upload, for example to add a sensitivity label.

    An empty or damaged file doesn't count, so it's compared like any other file and stops."""
    kinds = next((start for suffixes, start in RELABELED.items() if path.suffix.lower() in suffixes), None)
    if not kinds:
        return False
    with path.open("rb") as stream:
        return stream.read(8).startswith(kinds)


def _shared_digest(path: Path) -> str:
    """The digest for every comparison between Cowork and the PC or between two cycles."""
    return NOT_COMPARED if _relabeled(path) else _digest(path)


def _terminal_payload_files(project: Project, cycle: str, digest=_shared_digest) -> dict[str, str]:
    files = _local_files(project, digest)
    rel = f"11-Cycle-History/{cycle}/cycle.json"
    if project.exists(rel):
        files.pop(rel, None)
    return files


def _terminal_publication_status(record: Project, manifest: dict | None = None) -> dict | None:
    """Verify an exact terminal publication receipt or report terminal uncertainty.

    The receipt lives in the final manifest itself, so it is not a sidecar or
    a second shared write.  Exact inventory and manifest fingerprints prove
    completion; an absent or mismatched receipt keeps the record blocked.
    """
    manifest = manifest if manifest is not None else record.require_manifest()
    if record.exists(WORK_MARKER):
        return None
    receipt = manifest.get("lastPublication")
    if not isinstance(receipt, dict):
        return None
    cycle = receipt.get("cycle")
    entry = record.cycle_record(cycle) if isinstance(cycle, str) else None
    canonical = copy.deepcopy(manifest)
    canonical.pop("lastPublication", None)
    cp8 = receipt.get("cp8")
    exact = (
        isinstance(cp8, dict)
        and cp8.get("checkpoint") == "CP8"
        and is_named_person(cp8.get("by"))
        and isinstance(entry, dict)
        and receipt.get("recordId") == manifest["project"].get("recordId")
        and receipt.get("previousCycle") == entry.get("baseCycle")
    )
    exact = bool(exact and isinstance(entry, dict)
                 and entry.get("publishedWorkId") == receipt.get("workId")
                 and entry.get("commit", {}).get("status") == "committed"
                 and entry.get("approvals")
                 and entry["approvals"][-1].get("checkpoint") == "CP8"
                 and entry["approvals"][-1].get("by") == cp8.get("by")
                 and manifest["state"].get("currentCycle") == cycle
                 and receipt.get("manifestDigest") == _fingerprint(canonical)
                 # Earlier builds compared the content of every file.
                 and any(receipt.get("inventoryDigest") == _fingerprint({
                     **_terminal_payload_files(record, cycle, digest), "manifestDigest": _fingerprint(canonical)})
                     for digest in (_shared_digest, _digest)))
    if exact:
        return {"state": "terminal-verified", "access": "read-only", "cloudVerified": False,
                "currentCycle": cycle, "pendingCycle": None,
                "next": "The exact terminal publication is verified; no replay or second CP8 is required."}
    return {"state": "terminal-verification-pending", "access": "read-only", "cloudVerified": False,
            "currentCycle": manifest["state"].get("currentCycle"), "pendingCycle": cycle,
            "next": "Terminal receipt or inventory is uncertain. Do not start or overwrite another cycle; "
                    "the owner must reconcile the exact publication or restore and verify the complete base."}


def _published(record: Project, work: Project, cycle: str | None) -> bool:
    """A committed record wins over a stale local copy, but not another writer's same-numbered cycle."""
    if not cycle or not work.exists(WORK_MARKER):
        return False
    manifest = record.require_manifest()
    if _recovery_state(manifest):
        return False
    terminal = _terminal_publication_status(record, manifest)
    if (terminal and terminal["state"] != "terminal-verified"
            and not manifest["project"].get("testRecord", False)):
        raise WorkbenchError("terminal publication is uncertain; reconcile with the owner", EXIT_PARTIAL)
    if cycle_number(manifest["state"]["currentCycle"]) < cycle_number(cycle):
        return False
    marker = read_json(work.path(WORK_MARKER))
    entry = record.cycle_record(cycle) or {}
    published = bool(marker.get("workId") and marker["workId"] == entry.get("publishedWorkId")
                and marker.get("record") == str(record.root.resolve()) and marker.get("work") == str(work.root.resolve())
                and marker.get("cycle") == cycle and marker.get("baseCycle") == entry.get("baseCycle")
                and marker.get("recordId") == entry.get("recordId") == manifest["project"].get("recordId")
                and entry.get("commit", {}).get("status") == "committed")
    if (published and manifest["state"]["currentCycle"] == cycle and marker.get("expectedPublication")
            and marker["expectedPublication"] != _fingerprint({**_local_files(record), MANIFEST: _digest(record.path(MANIFEST))})):
        raise WorkbenchError("manifest advanced but local verification failed; reconcile with the owner, do not republish",
                             EXIT_PARTIAL)
    return published


def _published_result(cycle: str) -> dict:
    return {"status": "committed", "cycle": cycle, "alreadyCommitted": True, "writtenFiles": 0,
            "cloudVerified": False,
            "message": f"{cycle} is already committed locally. No publication or confirmation was repeated. "
                       "Cloud sync remains unverified.",
            "next": "Keep the stale working copy for comparison. Use a fresh work folder for the next cycle."}


@_serialized
def start_cycle(record: Project, work: Project, user: str, trigger: str | None, take_over: bool,
                resume: bool, discard: bool, enable: Sequence[str] = ()) -> dict:
    later = ("a cycle is open. Experiments and demos can be switched on only at the start: save or discard this cycle, "
             "then start the next one with " + " ".join(f"--enable {name}" for name in enable))
    if resume and enable:
        raise WorkbenchError(later, EXIT_USAGE)
    _check_work_location(record, work)
    if record.require_manifest()["onboarding"].get("savePending"):
        raise WorkbenchError("the set-up of this project isn't saved on the PC yet, and that save changes it. Save it first "
                             "(upload, then the block), then download the project again and start from that copy. Without an upload, because "
                             "the helper wrote the shared folder directly, run `readiness --write` on the PC instead",
                             EXIT_ONBOARDING)
    record_manifest = _ready(record)
    _mapping_access(record, record_manifest, user=user, write=True, inspect_tree=True)
    pending = _pending_cycle(work)
    if pending:
        if _published(record, work, pending) and not discard:
            return _published_result(pending)
        if resume:
            _check_work_belongs(record, work)
            entry = work.cycle_record(pending) or {}
            _compatible_build(entry)
            base = entry.get("baseCycle")
            if base and record_manifest["state"]["currentCycle"] != base:
                raise WorkbenchError(f"the record moved on to {record_manifest['state']['currentCycle']} since "
                                     f"{pending} started from {base}: this working copy can't be committed any "
                                     "more; discard it and start a new cycle", EXIT_LOCKED)
            status = lock_status(record)
            marker = read_json(work.root / WORK_MARKER)
            if status["heldBy"] != user or status["cycle"] != pending:
                if "reviewFloor" in marker:
                    if user != entry["lockHolder"]:
                        raise WorkbenchError("the original staging operator must resume after fresh review")
                    _preflight(record, work, pending)
                _acquire_lock(record, user, take_over, pending, marker["workId"])
            elif record.require_manifest()["state"]["lock"].get("workId") != marker["workId"]:
                raise WorkbenchError("lock is not bound to this working copy", EXIT_LOCKED)
            if entry and entry.get("lockHolder", entry.get("startedBy")) != user:
                entry["lockHolder"] = user
                work.save_cycle_record(entry)
            return {"cycle": pending, "resumed": True, "work": str(work.root), **_resume_state(work, entry, status)}
        if not discard:
            raise WorkbenchError(f"cycle {pending} in {work.root.as_posix()} isn't committed: resume it "
                                 "(--resume) or discard it (--discard)" + (f"; {later}" if enable else ""),
                                 EXIT_UNCOMMITTED, {"cycle": pending})
        _discard_cycle(record, work, user)
    _require_removable(record, work)
    numbers = [cycle_number(c) for c in record.cycle_dirs()] + [cycle_number(record_manifest["state"]["currentCycle"])]
    cycle = cycle_id(max(numbers) + 1)
    mode = select_mode(record)
    build = build_info()
    open_ids = [f["id"] for f in open_findings(record)]
    baseline = sorted(_baseline_checks(record))
    record_entry = {
        "id": cycle, "startedAt": iso(now_utc()), "committedAt": None, "startedBy": user, "lockHolder": user,
        **_identity(record_manifest), "baseCycle": record_manifest["state"]["currentCycle"],
        "startMode": mode["mode"], "mode": mode["mode"],
        "sparse": bool(mode.get("sparse")), "trigger": trigger,
        "inputs": {"newSources": [], "openFindings": open_ids}, "skillsRun": [],
        "questions": {"asked": 0, "answered": 0, "unknown": 0, "explained": 0}, "artifactsChanged": [],
        "reviewOutcome": None, "reviewIterations": 0, "maturityBefore": record_manifest["state"]["maturity"],
        "maturityAfter": None, "nextMeetingPack": None, "approvals": [], "skillVersions": build["skillVersions"],
        "buildId": build["buildId"], "baseDigest": _base_digest(record),
        "legacyRecommendations": _legacy_recommendations(record),
        "commit": {"status": "pending", "writtenFiles": 0, "errors": [], "attempts": 0}}
    switched_on = _newly_enabled(record_manifest, enable)
    if switched_on:
        record_entry["enabled"] = switched_on
    with _stage(record, work, user, take_over, cycle) as staged:
        record_entry["baseFilesDigest"] = read_json(staged.root / WORK_MARKER)["baseFilesDigest"]
        staged.save_cycle_record(record_entry)
        _carry_enabled(staged, record_entry)
    return {"cycle": cycle, "resumed": False, "work": str(work.root), "record": str(record.root),
            "baselineChecks": baseline, **mode, **({"switchedOn": switched_on} if enable else {})}


def _newly_enabled(manifest: dict, enable: Sequence[str]) -> list[str]:
    return [name for name in OPTIONAL_WORK if name in enable and not manifest["capabilities"][name].get("enabled")]


def _carry_enabled(work: Project, entry: dict) -> None:
    """The manifest isn't part of a draft, so the cycle carries what its start switched on. The marker keeps the
    list too: nothing can be added later in the cycle."""
    enabled = _enabled(entry)
    if enabled:
        manifest = work.require_manifest()
        _switch_on(manifest, enabled)
        work.save_manifest(manifest)
        write_json(work.root / WORK_MARKER, {**read_json(work.root / WORK_MARKER), "enabled": enabled})


def discard_cycle(record: Project, work: Project, user: str) -> dict:
    """Delete the working copy and release the person's own lock, also if there is no copy at this place."""
    with _local_writer(record):
        result = _discard_cycle(record, work, user)
        lock = lock_status(record)
        if not result["discarded"] and lock["heldBy"] == user and not lock["flag"]:
            _release_lock(record, user)
            result["lockReleased"] = True
        cycle = result["discarded"]
        copy = "the working copy was removed" if cycle else "there was no working copy at this place"
        if result["lockReleased"]:
            text = "the lock was released"
            if not cycle:
                text += (f". A copy of {lock['cycle']} in another folder can still be resumed, and takes the lock again")
        elif not lock["heldBy"]:
            text = "nobody holds the lock"
        elif lock["flag"]:
            text = f"the lock stays, because saving {lock['cycle']} was interrupted while it wrote the project"
        elif lock["heldBy"] != user:
            text = f"the lock stays, because {lock['heldBy']} holds it for {lock['cycle']}"
        else:
            text = f"the lock stays, because it belongs to another working copy of {lock['cycle']}"
        return {**result, "note": f"{copy}; {text}"}


def _discard_cycle(record: Project, work: Project, user: str) -> dict:
    _guard_record(record)
    _mapping_access(record, record.require_manifest(), user=user, write=True, inspect_tree=True)
    _check_work_location(record, work)
    pending = _pending_cycle(work)
    if pending:
        entry = work.cycle_record(pending, strict=True) or {}
        moved_on = bool(entry.get("baseCycle")) and record.require_manifest()["state"]["currentCycle"] != \
            entry.get("baseCycle")
        if entry.get("commit", {}).get("status") == "partial" and not moved_on:
            raise WorkbenchError(f"{pending} was partly written to the record; retry `cycle commit` instead of "
                                 "discarding")
    lock = lock_status(record)
    if lock["flag"] and lock["cycle"] == pending:
        raise WorkbenchError("cannot discard a partial commit; retry with the original working copy", EXIT_LOCKED)
    work_id = read_json(work.root / WORK_MARKER).get("workId") if pending and work.exists(WORK_MARKER) else None
    _remove_work(record, work)
    released = False
    if (pending and lock["heldBy"] == user and lock["cycle"] == pending and not lock["flag"]
            and record.require_manifest()["state"]["lock"].get("workId") == work_id):
        _release_lock(record, user)
        released = True
    return {"discarded": pending, "lockReleased": released}


def _digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _still_has(path: Path, digest: str | None) -> bool:
    """Whether a file still has this content. A file that nobody can read doesn't tell."""
    with suppress(OSError):
        return digest is not None and _digest(path) == digest
    return False


def _local_files(project: Project, digest=_shared_digest) -> dict[str, str]:
    """Hash local payload files. The manifest has a separate transient lock and write guard."""
    files = {}
    pending = [project.root]
    while pending:
        for path in pending.pop().iterdir():
            if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
                raise WorkbenchError("linked path in local publication", EXIT_LOCKED)
            rel = path.relative_to(project.root).as_posix()
            if (rel in (MANIFEST, ".workbench-preview") or path.name == WORK_MARKER
                    or path.name.endswith(".tmp-workbench")):
                continue
            if path.is_dir():
                pending.append(path)
            elif path.is_file() and path.stat().st_nlink == 1:
                files[rel] = digest(path)
            else:
                raise WorkbenchError(f"{rel}: expected a regular local file", EXIT_LOCKED)
    return files


DRAFT_SKIP = (MANIFEST, START_HERE, CURRENT_STATUS, CYCLE_LOG)
DRAFTS_DIR = "Architecture-drafts"
TRANSFER_LIST = "transfer-files.json"
UNPRINTABLE_RE = re.compile("[\x00-\x1f\x7f-\x9f\u2028\u2029]")
ASK_PC_PATH = ("For the commands on the PC, ask where the synced project folder is there, then run upload prepare on this "
               "folder with --pc-path and --user.")
UPLOAD_RULE = ("Call the OneDrive upload tool directly, once per file, with all {} calls in parallel in one single step. "
               "Don't call it from a script: a script needs one prompt per file. Don't create folders first: the upload "
               "creates them.")
UPLOAD_MAX = 50  # Of 82 uploads in one step 76 arrived; the prompt for the rest needed a reload. 62 worked.
SYNC_HINT = ("wait until OneDrive has finished, then run it again. If files are missing in the browser too, "
             "upload them again")


def _upload_steps(count: int) -> int:
    return -(-count // UPLOAD_MAX)


def _continue_with(project_id: str | None, first: bool = False) -> str | None:
    """The sentence for the next or the first cycle. It needs a new conversation, because an old one keeps its copies of the files."""
    return (f"{'Run' if first else 'Continue'} architecture design for {project_id.removeprefix('PRJ-')}."
            if project_id else None)


def _next_upload(count: int, commands: dict, new_project: bool = False) -> str:
    """What Cowork reads right before the upload; a rule read earlier gets lost in a long conversation."""
    rule = UPLOAD_RULE.format(count)
    if count > UPLOAD_MAX:
        steps = _upload_steps(count)
        rule = (f"Upload the {count} files in {steps} steps, one after the other, with at most {UPLOAD_MAX} files each. "
                + UPLOAD_RULE.format("its").replace("one single step", "that step"))
        if new_project:
            rule = f"Say on the card that the upload needs {steps} approvals. {rule}"
    if commands:
        return f"{rule} Then compare the names and give pcCommands unchanged."
    # The manifest of a new project stores the path, so it has to be known before the upload.
    return f"{ASK_PC_PATH} {rule} Then compare the names." if new_project else \
        f"{rule} Then compare the names. {ASK_PC_PATH}"


def _handoff_digest(entry: dict, files: dict[str, str]) -> str:
    cycle_path = f"11-Cycle-History/{entry['id']}/cycle.json"
    return _fingerprint({**files, cycle_path: {k: v for k, v in entry.items() if k != "handoffDigest"}})


def _review_history(cycle: str) -> tuple[str, tuple[str, str]]:
    """The one file that carries the results of all steps and review rounds in an upload, and their folders.

    A long cycle has dozens of them. The PC needs each one to verify the reviews, but nobody reads them there."""
    history = f"11-Cycle-History/{cycle}/"
    return history + "review-history.json", (history + "envelopes/", history + "reviews/")


def _unpack_history(draft: Path, cycle: str) -> dict[str, bytes]:
    bundle, folders = _review_history(cycle)
    path = draft / bundle
    if not path.is_file():
        return {}
    try:
        files = json.loads(path.read_bytes().decode("utf-8"))["files"]
        valid = (len({mediated_path_key(rel) for rel in files}) == len(files)
                 and all(rel.startswith(folders) and not (draft / rel).exists() for rel in files))
        content = {rel: text.encode("utf-8") for rel, text in files.items()}
    except (WorkbenchError, AttributeError, KeyError, TypeError, ValueError):
        valid = False
    if not valid:
        raise WorkbenchError(f"{bundle} isn't valid; upload the complete folder again")
    return content


def prepare_handoff(record: Project, work: Project, destination: Path, user: str) -> dict:
    """Export the reviewed delta from private work, not the entire working copy."""
    _check_work_location(record, work)
    _check_work_location(record, Project(destination))
    _check_work_location(work, Project(destination))
    if destination.exists() or destination.is_symlink() or not is_named_person(user):
        raise WorkbenchError("handoff needs a fresh private output folder and named operator", EXIT_USAGE)
    if destination.parent.name == DRAFTS_DIR:
        slug = record.require_manifest()["project"]["id"].removeprefix("PRJ-")
        if destination.parent.parent.name != slug:
            raise WorkbenchError("handoff folder must match the project slug", EXIT_USAGE)
    try:
        _check_staging_path(destination, record.root, work.root)
        cycle = work.open_cycle()
        if not cycle or (destination.parent.name == DRAFTS_DIR and destination.name != cycle):
            raise WorkbenchError("handoff requires the pending cycle in a complete private working copy")
        entry = work.cycle_record(cycle)
        if entry["commit"]["status"] != "pending" or any(a["checkpoint"] == "CP8" for a in entry["approvals"]):
            raise WorkbenchError("never transfer publication or confirmation state")
        _add_test_note(work)
        original = _snapshot(work, cycle)
        _preflight(record, work, cycle)
        with _staging_folder(destination.parent) as temp:
            output = Project(Path(temp) / "handoff")
            files, packed = {}, {}
            bundle, folders = _review_history(cycle)
            tops = {folder.split("/")[0] for folder in FOLDERS}
            for rel in changed_files(record, work):
                parts = rel.split("/")
                if (rel in DRAFT_SKIP or parts[0] not in tops or any(p.startswith(".") for p in parts)
                        or rel == f"11-Cycle-History/{cycle}/cycle.json"):
                    continue
                if parts[0] == "11-Cycle-History" and parts[1] != cycle:
                    raise WorkbenchError("cannot hand off edits to earlier cycle history")
                path = work.path(rel)
                if path.stat().st_nlink != 1:
                    raise WorkbenchError("cannot hand off linked content")
                content = path.read_bytes()
                if rel.startswith(folders):
                    with suppress(UnicodeDecodeError):
                        packed[rel] = content.decode("utf-8")
                        continue
                files[rel] = _shared_digest(path)
                _write_bytes(output.path(rel), content)
            if packed:
                write_json(output.path(bundle), {"files": packed})
                files[bundle] = _digest(output.path(bundle))
            for key in ("lockHolder", "drafted", "checkedByBuild"):
                entry.pop(key, None)
            entry["handoffDigest"] = _handoff_digest(entry, files)
            output.save_cycle_record(entry)
            digests = _upload_digests(output.root)
            files = _write_transfer_list(output.root, digests)
            # A downloaded copy may carry this cycle's own lock. In the synced original it would stop the save.
            own = None if _in_sync_folder(record.root.resolve()) else read_json(work.path(WORK_MARKER)).get("workId")
            checked = import_draft(record, output.root, Project(Path(temp) / "check"), user, preview=True,
                                   replace_work_id=own)
            if checked["skipped"] or _snapshot(work, cycle) != original or destination.exists():
                raise WorkbenchError("handoff changed during preparation; keep the original work and check again")
            _move_folder(output.root, destination, destination, "--draft", "nothing was handed off")
    except OSError as exc:
        raise WorkbenchError(f"could not prepare the private handoff: {exc}") from exc
    with suppress(OSError):  # Only the upload question shows this number.
        write_json(work.path(WORK_MARKER), {**read_json(work.path(WORK_MARKER)), "uploadFiles": len(files)})
    commands = {}
    with suppress(WorkbenchError):
        commands = _pc_commands(cycle, entry, record.require_manifest()["locations"].get("localPath") or "", user)
    return {**checked, "lintWarnings": checked["lintWarnings"] + _kept_versions(record, work),
            "draft": str(destination), "cloudVerified": False, "fileCount": len(files), "files": files,
            "pcCommands": commands, "savedLine": _saved_line(cycle, digests),
            "continueWith": _continue_with(entry["projectId"]),
            "status": "reviewed private handoff, not saved yet",
            "next": _next_upload(len(files), commands)}


def _pc_path(value: str) -> str:
    """A full Windows path without the person's profile name, as it is stored and printed."""
    path = value.strip().replace("/", "\\").rstrip("\\")
    if (not re.fullmatch(r"(?:[a-z]:|%USERPROFILE%)(?:\\[^\\]+)+", path, re.I)
            or re.search(r'[:*?"<>|]', path[2:]) or UNPRINTABLE_RE.search(path)
            or any(not part.strip(" .") for part in path.split("\\"))):
        raise WorkbenchError("the path on the PC must be a full Windows path, for example C:\\Projects\\Example",
                             EXIT_USAGE)
    return re.sub(r"^(?:[a-z]:\\Users\\(?!Public\\)[^\\]+|%USERPROFILE%)\\", lambda _: "%USERPROFILE%\\", path, flags=re.I)


def _real_pc_path(root: Path) -> str | None:
    """Only a folder on a Windows PC can be opened again later; Cowork's and temporary ones can't."""
    path = _short_form(root.resolve())
    if os.name != "nt" or path.is_relative_to(_short_form(Path(tempfile.gettempdir()).resolve())):
        return None
    try:
        return _pc_path(str(path))
    except WorkbenchError:
        return None


def _ps(value: str) -> str:
    """A literal PowerShell text; PowerShell ends it at every kind of apostrophe unless it is doubled."""
    if '"' in value or UNPRINTABLE_RE.search(value):
        raise WorkbenchError("a name or path must not contain a double quote or line break", EXIT_USAGE)
    return "'" + re.sub("['\u2018-\u201b]", r"\g<0>\g<0>", value) + "'"


def _ps_path(path: str) -> str:
    profile, rest = path.startswith("%USERPROFILE%"), path.removeprefix("%USERPROFILE%")
    if profile:
        return "$env:USERPROFILE" + (f" + {_ps(rest)}" if rest else "")
    return _ps(path + "\\" if path.endswith(":") else path)


def _review_verified(draft: Path, cycle: str) -> bool:
    """The import's check of the review rounds, and the draft's own files as they were reviewed.

    Questions, risks and files that aren't in the draft need the record, so only the import can check them.
    """
    with suppress(WorkbenchError, OSError, ValueError, TypeError, AttributeError, KeyError):
        review = read_json(draft / REVIEWS_DIR / cycle / "review.json")
        reviewed = review["reviewedInputs"]
        with _temporary_folder() as rounds:
            for rel in (f"11-Cycle-History/{cycle}", f"{REVIEWS_DIR}/{cycle}"):
                shutil.copytree(draft / rel, rounds / rel)
            for rel, content in _unpack_history(draft, cycle).items():
                _write_bytes(rounds / rel, content)
            verified = bool(_verify_rounds(Project(rounds), review))
        return verified and all(
            reviewed.get(rel) == digest for rel, digest in _design_files(draft).items()
            if rel not in (PREFIX_REGISTER["Q"], PREFIX_REGISTER["RSK"]))
    return False


def _pc_commands(cycle: str, entry: dict, pc_path: str, user: str, helper: str | None = None) -> dict[str, str]:
    """One complete PowerShell block for the person's PC. `save` does the work, so it can run again at any time."""
    new = cycle == "C000"
    slug = str(entry["project"]["id"] if new else entry.get("projectId")).removeprefix("PRJ-")
    folder, _, name = _pc_path(pc_path).rpartition("\\")
    if name.lower() != "architecture" or not is_named_person(user) or not SLUG_RE.match(slug):
        raise WorkbenchError("the commands for the PC need the project's Architecture folder there, the person's name "
                             "and the project's ID", EXIT_USAGE)
    script = Path(__file__).resolve()
    skill = script.parents[1].name
    if script.parent.name != "scripts" or not re.fullmatch(r"[\w.-]+", skill):
        skill = "arch-orchestrator"
    located = _ps_path(_pc_path(helper)) if helper else (
        f'"$env:OneDriveCommercial\\Documents\\Cowork\\skills\\{skill}\\scripts\\workbench.py"')
    start = [f"$wb = {located}",
             f"$record = {_ps_path(f'{folder}\\{name}')}",
             f"$who = {_ps(user)}"]
    check = ["if (-not (Get-Command python -ErrorAction SilentlyContinue) -or -not (Test-Path -LiteralPath $wb)) {",
             '  Write-Host "Nothing was run: Python or the helper is missing. Expected helper: $wb"',
             "  return",
             "}"]
    run = "python $wb save --root $record --by $who" + ("" if new else f" --cycle {cycle}")
    return {"save": "& {\n" + "\n".join(f"  {line}" for line in [*start, *check, run]) + "\n}"}


def _listed_names(names: list[str]) -> str:
    return ", ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else "")


def _upload_digests(folder: Path) -> dict[str, str]:
    files = _mediated_inventory(folder)[1]
    files.pop(TRANSFER_LIST, None)
    return {rel: NOT_COMPARED if _relabeled(folder / rel) else detail["sha256"] for rel, detail in files.items()}


def _saved_line(cycle: str, listed: dict[str, str] | None) -> str:
    """The line that the person copies into Cowork. The manifest of a new project changes on the PC, so it isn't in it."""
    subject = "Project" if cycle == "C000" else cycle
    if listed is None:
        return f"{subject} saved, without a check value"
    known = {rel: digest for rel, digest in listed.items() if rel != f"Architecture/{MANIFEST}"}
    check = hashlib.sha256(json.dumps(known, sort_keys=True).encode()).hexdigest()[:6]
    return f"{subject} saved, {len(listed) + 1} files, check {check}"


def _write_transfer_list(folder: Path, files: dict[str, str]) -> list[str]:
    """List every file with its digest beside the files, so that the PC can name what is missing."""
    write_json(folder / TRANSFER_LIST, {"files": dict(sorted(files.items()))})
    return sorted([*files, TRANSFER_LIST])


def _guard_upload_root(folder: Path) -> None:
    if folder.is_symlink() or getattr(folder, "is_junction", lambda: False)():
        raise WorkbenchError("the uploaded folder must not be a symlink or junction")


def _compare_upload(folder: Path, below: str = "") -> dict[str, list[str]]:
    return _inspect_upload(folder, below)[0]


def _inspect_upload(folder: Path, below: str = "") -> tuple[dict[str, list[str]], dict[str, str], str]:
    """Compare a folder with its list. It only reads, also while files are still arriving."""
    _guard_upload_root(folder)
    present = set()
    for path in folder.rglob("*"):
        if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
            raise WorkbenchError(f"linked content in the uploaded folder: {path.name}")
        if path.is_file():
            present.add(path.relative_to(folder).as_posix())
    if TRANSFER_LIST not in present:
        raise WorkbenchError(f"{TRANSFER_LIST} isn't there yet: {SYNC_HINT}")
    inventory = (folder / TRANSFER_LIST).read_bytes()
    try:
        listed = json.loads(inventory.decode("utf-8"))["files"]
        keys = {mediated_path_key(rel) for rel in listed}
        valid = (isinstance(listed, dict) and listed and len(keys) == len(listed) and TRANSFER_LIST not in listed
                 and all(re.fullmatch("[a-f0-9]{64}", digest) for digest in listed.values()))
    except (WorkbenchError, AttributeError, KeyError, TypeError, ValueError):
        valid = False
    if not valid:
        raise WorkbenchError(f"{TRANSFER_LIST} isn't valid; upload the complete folder again")
    missing, changed = [], []
    for rel, digest in sorted(listed.items()):
        try:
            if rel not in present:
                missing.append(rel)
            elif not _relabeled(folder / rel) and _digest(folder / rel) != digest:
                changed.append(rel)
        except OSError:  # OneDrive knows the file, but its content isn't here yet
            missing.append(rel)
    return ({"missing": missing, "changed": changed,
             "unexpected": sorted(rel for rel in present - {*listed, TRANSFER_LIST} if rel.startswith(below))},
            listed, hashlib.sha256(inventory).hexdigest())


def _require_upload(folder: Path) -> tuple[dict[str, str], str]:
    found, listed, list_digest = _inspect_upload(folder)
    if found["missing"]:
        raise WorkbenchError(f"{len(found['missing'])} files of the upload aren't here yet "
                             f"({_listed_names(found['missing'])}): {SYNC_HINT}", details=found)
    different = found["changed"] + found["unexpected"]
    if different:
        raise WorkbenchError(f"the folder differs from the uploaded files ({_listed_names(different)}); "
                             "delete it and upload the complete folder again", details=found)
    return listed, list_digest


def _upload_content(folder: Path) -> tuple[str, dict]:
    """The cycle ID and record of a private cycle folder, or C000 and the manifest of a private new project."""
    project = Project(folder / "Architecture")
    if not _in_sync_folder(folder.resolve()):
        if project.exists(MANIFEST) and not project.exists(WORK_MARKER):
            manifest = project.require_manifest()
            if manifest["state"]["currentCycle"] == "C000" and not project.open_cycle():
                sources = folder / "sources.json"
                if not sources.is_file() or not isinstance(read_json(sources), list):
                    raise WorkbenchError("write the list of sources to sources.json first, or [] if there is no "
                                         "material yet", EXIT_USAGE)
                return "C000", manifest
        elif not (folder / WORK_MARKER).exists():
            draft = Project(folder)
            entries = [entry for cycle in draft.cycle_dirs() if (entry := draft.cycle_record(cycle))
                       and entry.get("id") == cycle and (entry.get("commit") or {}).get("status") == "pending"]
            if len(entries) == 1:
                return entries[0]["id"], entries[0]
    raise WorkbenchError("--folder needs a private cycle folder or a private new project folder that contains "
                         "Architecture", EXIT_USAGE)


def resolve_draft(record: Project, path: Path) -> Path:
    """The draft's root (the folder holding the numbered tree) from what the
    person has: the cycle folder itself, an `Architecture-drafts` folder, or a
    Cowork task's output folder (`...\\Cowork\\Tasks\\<task>\\output`, where
    Cowork writes `<project>/Architecture-drafts/C###/` when it can't write next
    to the record). It picks the record's next cycle for this project."""
    path = Path(path)
    if not path.is_dir():
        raise WorkbenchError(f"draft folder {path.as_posix()} doesn't exist", EXIT_USAGE)
    manifest = record.require_manifest()
    numbers = [cycle_number(c) for c in record.cycle_dirs()] + [cycle_number(manifest["state"]["currentCycle"])]
    expected = cycle_id(max(numbers) + 1)
    slug = manifest["project"]["id"].removeprefix("PRJ-")

    def belongs(cycle_folder: Path) -> bool:
        """A person's PC may give the project folder another name; then it must hold this record."""
        project = cycle_folder.parent.parent
        return project.name == slug or project.resolve() == record.root.resolve().parent

    def uploaded(folder: Path) -> bool:
        return (folder / "11-Cycle-History").is_dir() or (folder / TRANSFER_LIST).is_file()

    if uploaded(path):
        if path.parent.name == DRAFTS_DIR and not belongs(path):
            raise WorkbenchError(f"draft folder doesn't match project {slug}", EXIT_USAGE)
        return path
    roots = [path] if path.name == DRAFTS_DIR else []
    if not roots:
        base_depth = len(path.parts)
        for current, dirs, _ in os.walk(path):
            depth = len(Path(current).parts) - base_depth
            if Path(current).name == DRAFTS_DIR:
                roots.append(Path(current))
                dirs[:] = []
            elif depth >= 4:
                dirs[:] = []
            else:
                dirs[:] = [d for d in dirs if not d.startswith(".")]
    candidates = [r / expected for r in roots if uploaded(r / expected)]
    candidates = [c for c in candidates if belongs(c)]
    if len(candidates) == 1:
        return candidates[0]
    found = sorted(str(p) for r in roots for p in r.iterdir() if p.is_dir()) if roots else []
    raise WorkbenchError(f"no single draft of {expected} for {slug} under {path.as_posix()} (found: "
                         f"{found or 'no ' + DRAFTS_DIR + ' folder'}). Pass the cycle folder, for example "
                         f"<task>\\output\\{slug}\\{DRAFTS_DIR}\\{expected}", EXIT_USAGE)


@_serialized
def import_draft(record: Project, draft: Path, work: Project, user: str, take_over: bool = False,
                 *, isolated: bool = False, preview: bool = False, before_review: bool = False,
                 replace_work_id: str | None = None) -> dict:
    return _import_draft(record, draft, work, user, take_over, isolated=isolated, preview=preview,
                         before_review=before_review, replace_work_id=replace_work_id)


def _import_draft(record: Project, draft: Path, work: Project, user: str, take_over: bool = False, *,
                  isolated: bool = False, preview: bool = False, before_review: bool = False,
                  replace_work_id: str | None = None) -> dict:
    """D2 (design v3, gaps 26 and 31): Cowork couldn't write the record or run
    Python, so it drafted the cycle in its output folder (synced by OneDrive).
    On the PC this turns the draft into a working copy of the record, after the
    optimistic lock checks: the record is still at the draft's base cycle and
    nobody else holds the lock. `cycle summary` (CP8) and `cycle commit` follow."""
    _guard_record(record)
    _mapping_access(record, record.require_manifest(), user=user, write=not preview, inspect_tree=True)
    if (before_review and not preview) or (preview and isolated):
        raise WorkbenchError("use preflight --before-review only for an outstanding review", EXIT_USAGE)
    draft = resolve_draft(record, Path(draft))
    uploaded = (draft / TRANSFER_LIST).is_file()
    if uploaded:
        _require_upload(draft)
    _check_work_location(record, work)
    rec, drf = record.root.resolve(), draft.resolve()
    if rec == drf or rec in drf.parents or drf in rec.parents:
        raise WorkbenchError("the draft must be a separate folder, not the record or a folder inside or around it",
                             EXIT_USAGE)
    wrk = work.root.resolve()
    if (isolated or preview) and (take_over or not is_named_person(user)
                                  or not (replace_work_id or _work_is_free(work))):
        raise WorkbenchError("stage and preflight require a named operator and fresh local folder; no takeover")
    if wrk == drf or wrk in drf.parents or drf in wrk.parents:
        raise WorkbenchError("the draft and the working copy must be separate folders: pass another --work",
                             EXIT_USAGE)
    record_manifest = _ready(record)
    candidates = sorted((d for d in (draft / "11-Cycle-History").glob("C*") if d.is_dir() and CYCLE_RE.match(d.name)
                         and (d / "cycle.json").is_file()), key=lambda d: cycle_number(d.name)) \
        if (draft / "11-Cycle-History").is_dir() else []
    drafted = [d for d in candidates if not record.exists(f"11-Cycle-History/{d.name}/cycle.json")]
    if not drafted and candidates:
        raise WorkbenchError(f"the draft's cycle {candidates[-1].name} is already in the record: it was committed, so "
                             "there's nothing to import (delete the draft folder by hand)", EXIT_USAGE)
    if len(drafted) != 1:
        raise WorkbenchError("the draft needs exactly one new 11-Cycle-History/C###/cycle.json (the cycle Cowork "
                             f"drafted); found {[d.name for d in drafted] or 'none'}", EXIT_USAGE)
    cycle = drafted[0].name
    entry = read_json(drafted[0] / "cycle.json")
    if not isinstance(entry, dict):
        raise WorkbenchError(f"{cycle}/cycle.json isn't a JSON object", EXIT_USAGE)
    if (entry.get("id") != cycle or (draft.parent.name == DRAFTS_DIR and draft.name != cycle)
            or any(entry.get(key) != value for key, value in _identity(record_manifest).items())):
        raise WorkbenchError("draft cycle, projectId or recordId mismatch: start a fresh draft from this record",
                             EXIT_USAGE)
    if (draft / MANIFEST).is_file():
        supplied = Project(draft).require_manifest()
        if (_identity(supplied) != _identity(record_manifest)
                or any(supplied.get(k) != record_manifest.get(k) for k in ("buildId", "skillVersions"))):
            raise WorkbenchError("draft manifest differs from the base record identity or build", EXIT_USAGE)
    base = entry.get("baseCycle")
    current = record_manifest["state"]["currentCycle"]
    if not base:
        raise WorkbenchError(f"{cycle}/cycle.json has no baseCycle: Cowork records the record's current cycle "
                             "when the draft starts, so the commit can check nobody committed in between", EXIT_USAGE)
    if base != current:
        raise WorkbenchError(f"the record moved on to {current} since the draft started from {base}: someone "
                             "committed in between. Start a new draft from the current record.", EXIT_LOCKED)
    expected = cycle_id(max([cycle_number(c) for c in record.cycle_dirs()] + [cycle_number(current)]) + 1)
    if cycle != expected:
        raise WorkbenchError(f"the draft's cycle is {cycle}, but the record's next cycle is {expected}", EXIT_USAGE)
    pending = _pending_cycle(work)
    if pending and not replace_work_id:
        raise WorkbenchError(f"cycle {pending} in {work.root.as_posix()} isn't committed: commit or discard it first",
                             EXIT_UNCOMMITTED, {"cycle": pending})
    errors = schemas().validate(entry, "cycle")
    if (errors or entry["commit"]["status"] != "pending" or entry["commit"]["writtenFiles"]
            or entry.get("committedAt") or entry.get("publishedWorkId")):
        raise WorkbenchError("expected a valid pending draft cycle with zero writes", EXIT_FAIL, errors)
    if not isolated and (not entry.get("buildId") or not entry.get("skillVersions")):
        raise WorkbenchError("verified transfer needs the creating helper's buildId and role versions; "
                             "use private stage for manual drafts, never supply a guessed build")
    if entry.get("buildId") or entry.get("checkedByBuild"):
        _compatible_build(entry)
    elif entry.get("skillVersions") and entry["skillVersions"] != skill_versions():
        raise WorkbenchError("incompatible skill versions in manual draft")
    lock = record_manifest["state"]["lock"]
    replace_lock = replace_work_id if (lock.get("workId") == replace_work_id and lock["heldBy"] == user
                                      and lock["cycle"] == cycle and not lock["flag"]) else None
    if (isolated or preview) and ((lock["heldBy"] and not replace_lock) or record.open_cycle()):
        raise WorkbenchError("record is busy; do not stage, preflight or take over", EXIT_LOCKED)
    if entry.get("baseDigest") and entry["baseDigest"] != _base_digest(record):
        raise WorkbenchError("draft base manifest or registers changed; start from the current record", EXIT_LOCKED)
    if not isolated and not entry.get("baseDigest"):
        raise WorkbenchError("verified transfer needs the original baseDigest; use private stage for manual drafts")
    if entry.get("baseFilesDigest") and entry["baseFilesDigest"] != _fingerprint(_local_files(record)):
        raise WorkbenchError("draft base files changed; start from the current record", EXIT_LOCKED)
    if not isolated and not entry.get("baseFilesDigest"):
        raise WorkbenchError("verified transfer needs the original baseFilesDigest; use private stage for manual "
                             "drafts")
    with _stage(record, work, user, take_over, cycle, isolated=isolated, preview=preview, draft=draft,
                replace_work_id=replace_work_id) as staged:
        result = _overlay(record, staged, draft, entry, user, isolated=isolated, preview=preview,
                          before_review=before_review)
        if not preview and (not isolated or uploaded):
            marker = read_json(staged.root / WORK_MARKER)
            marker["uploadSnapshot"] = _snapshot(staged, cycle)
            if isolated:
                marker["uploadStagedBy"] = user
            write_json(staged.root / WORK_MARKER, marker)
    if preview:
        if "imported" in result:
            result["checkedFiles"] = result.pop("imported")
        return {**result, "status": "review outstanding; not transferable" if before_review else
                "verified pending draft; not imported or committed",
                "next": "Complete review and repeat final preflight." if before_review else
                "Import the unchanged draft against the same base. No lock or CP8 was taken."}
    return {**result, "work": str(work.root)}


def _upload_id(draft: Path, entry: dict) -> str:
    """What tells one upload of a cycle from the next one."""
    listed = draft / TRANSFER_LIST
    return entry.get("handoffDigest") or (_digest(listed) if listed.is_file() else str(draft.resolve()))


def _overlay(record: Project, work: Project, draft: Path, entry: dict, user: str, *, isolated: bool,
             preview: bool = False, before_review: bool = False) -> dict:
    cycle, base = entry["id"], entry["baseCycle"]
    record_manifest = record.require_manifest()
    tops = {f.split("/")[0] for f in FOLDERS}
    imported, skipped, fingerprints = [], [], {}
    bundle = _review_history(cycle)[0]
    for path in sorted(draft.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(draft).as_posix()
        if rel == TRANSFER_LIST:
            continue
        parts = rel.split("/")
        history = parts[0] == "11-Cycle-History" and (len(parts) < 3 or parts[1] != cycle)
        if history and (not record.path(rel).is_file() or _shared_digest(path) != _shared_digest(record.path(rel))):
            raise WorkbenchError(f"preserve original cycle history: {rel}")
        if parts[0] not in tops or any(p.startswith(".") or p == ".." for p in parts) or history \
                or rel in DRAFT_SKIP or path.name.endswith(".tmp-workbench"):
            skipped.append(rel)
            continue
        content = path.read_bytes()
        fingerprints[rel] = _shared_digest(path)
        for name, data in _unpack_history(draft, cycle).items() if rel == bundle else [(rel, content)]:
            _write_bytes(work.path(name), data)
            imported.append(name)
    manifest = work.require_manifest()
    if work.cycle_record(cycle) != entry:
        raise WorkbenchError("cycle changed during transfer; retry with a stable draft")
    if "handoffDigest" in entry:
        if skipped or entry["handoffDigest"] != _handoff_digest(entry, fingerprints):
            raise WorkbenchError("the reviewed handoff changed or isn't complete yet; wait until OneDrive has "
                                 "finished, then run it again, or request the original complete folder")
    entry = {**entry, "id": cycle, "baseCycle": base, "lockHolder": user}
    entry.setdefault("baseFilesDigest", read_json(work.root / WORK_MARKER)["baseFilesDigest"])
    if isolated:
        entry.setdefault("baseDigest", _base_digest(record))
    entry["startMode"] = select_mode(record)["mode"]
    entry["maturityBefore"] = record_manifest["state"]["maturity"]
    entry["commit"] = {"status": "pending", "writtenFiles": 0, "errors": [], "attempts": 0}
    entry["drafted"] = {"in": "cowork", "from": _upload_id(draft, entry)}
    entry["checkedByBuild"] = build_info()["buildId"]
    entry["legacyRecommendations"] = _legacy_recommendations(record)
    if switched_on := _newly_enabled(record_manifest, _enabled(entry)):
        entry["enabled"] = switched_on
    else:
        entry.pop("enabled", None)
    work.save_cycle_record(entry)
    _carry_enabled(work, entry)
    manifest = work.require_manifest()
    _take_over_meeting(work, manifest)
    pc_path = _real_pc_path(record.root)
    if pc_path and manifest["locations"].get("localPath") != pc_path:
        manifest["locations"]["localPath"] = pc_path
        work.save_manifest(manifest)
    lint = _preflight(record, work, cycle, stage_only=isolated, before_review=before_review)
    evidence = {"draftDigest": _fingerprint(fingerprints), "baseDigest": entry["baseDigest"],
                "buildId": entry.get("buildId"), "checkedByBuild": entry["checkedByBuild"],
                "reviewIndependence": "unverified"}
    if isolated or before_review:
        marker = read_json(work.root / WORK_MARKER)
        review = _review_for_preparation(work, cycle)
        marker["reviewFloor"] = review.get("iteration", 0)
        if marker["reviewFloor"] >= review_limit(work):
            raise WorkbenchError("manual review limit reached; preserve the draft and start a fresh cycle")
        if before_review:
            history = _verify_rounds(work, review, preparing=True) if marker["reviewFloor"] else []
            return {**evidence, "cycle": cycle, "reviewStatus": "outstanding", "lintWarnings": lint["warnings"],
                    "recheckRequired": sorted(_rechecks(work, history))}
        write_json(work.root / WORK_MARKER, marker)
        return {**evidence, "cycle": cycle, "draft": str(draft), "status": "staged locally; unverified, no lock or CP8",
                "reviewStatus": "unverified", "lintWarnings": lint["warnings"],
                "next": "Run fresh independent review and record its report and envelope in this local copy. "
                        "Then resume to lock and recheck the base before showing the PC summary."}
    if preview and (problem := _commit_blocker(work, lint["review"])):
        raise WorkbenchError(problem)  # `cycle handoff` and `cycle preflight`: nothing is uploaded that can't be saved.
    return {**evidence, "cycle": cycle, "draft": str(draft), "reviewStatus": "verified",
            "status": f"{cycle} imported, not saved yet. The record is still at {base}.",
            "imported": imported, "skipped": skipped,
            "valid": True, "problems": [], "lint": lint["problems"],
            "lintWarnings": lint["warnings"], "project": manifest["project"]["id"],
            "next": "Run `cycle summary` and show CP8. Stop for a separate named confirmation."}


def _kept_versions(record: Project, work: Project) -> list[str]:
    return [f"{rel}: the project keeps its saved version; give a changed Office or PDF file a new name"
            for rel, digest in _local_files(work).items() if digest == NOT_COMPARED and record.exists(rel)
            and _relabeled(record.path(rel)) and _digest(record.path(rel)) != _digest(work.path(rel))]


def changed_files(record: Project, work: Project) -> list[str]:
    changed = []
    for path in sorted(work.root.rglob("*")):
        if not path.is_file() or path.name.endswith(".tmp-workbench") or path.name == WORK_MARKER:
            continue
        rel = path.relative_to(work.root).as_posix()
        if rel.startswith(".workbench-preview/"):
            continue
        target = record.path(rel)
        if not target.exists() or _shared_digest(target) != _shared_digest(path):
            changed.append(rel)
    return changed


def commit_groups(files: list[str], cycle: str) -> dict[str, list[str]]:
    """§21.2 order: artifacts → registers → cycle record → START-HERE and
    status → manifest (last: the commit marker)."""
    groups: dict[str, list[str]] = {"artifacts": [], "registers": [], "cycle": [], "status": [], "manifest": []}
    for rel in files:
        if rel == MANIFEST:
            groups["manifest"].append(rel)
        elif rel in (START_HERE, CURRENT_STATUS):
            groups["status"].append(rel)
        elif rel == CYCLE_LOG or rel.startswith(f"11-Cycle-History/{cycle}/"):
            groups["cycle"].append(rel)
        elif rel in REGISTERS:
            groups["registers"].append(rel)
        else:
            groups["artifacts"].append(rel)
    return groups


def _question_counts(project: Project, cycle: str, *, entry: dict | None = None) -> dict:
    budget = question_budget(project, cycle, entry=entry)
    return {k: budget[k] for k in ("asked", "answered", "unknown", "explained", "explainRepeats",
                                   "checkpointPrompts", "answeredFromRequest", "notAskedForMeeting",
                                   "cap", "remaining", "openInformation", "meetingItems", "stillOpen",
                                   "liveBlockers", "pendingGates")}


def _design_files(root: Path) -> dict[str, str]:
    files = {}
    for path in root.rglob("*"):
        rel = path.relative_to(root).as_posix()
        if (path.is_file() and re.match(r"^0[0-7]-", rel) and not path.name.endswith(".tmp-workbench")
                and rel not in (MANIFEST, START_HERE, CURRENT_STATUS, BACKLOG, CONTEXT_SUMMARY, ICON_VERSION)):
            # Experiments, demos and risks in the brief repeat registers, and a demo or an accepted risk may follow the review.
            files[rel] = (hashlib.sha256(_without_records(path.read_bytes().decode("utf-8")).encode()).hexdigest()
                          if rel == BRIEF else _shared_digest(path))
    return files


def _review_inputs(work: Project, disposition_risks: set[str] | frozenset = frozenset()) -> dict[str, str]:
    """Design inputs only. Settlement, generated status and meeting bookkeeping follow review."""
    files = _design_files(work.root)
    manifest = work.require_manifest()
    files[MANIFEST] = _fingerprint({k: manifest[k] for k in ("project", "governance", "capabilities")})
    # CP6 questions and the exact new risk accepted after review are decision bookkeeping, not design edits.
    for prefix in ("Q", "RSK"):
        rel = PREFIX_REGISTER[prefix]
        data = work.register(rel)
        items = [i for i in data["items"] if not (prefix == "Q" and i.get("variant") == "finding-disposition")
                 and i["id"] not in disposition_risks]
        files[rel] = _fingerprint({**data, "items": items})
    files[FINDINGS] = _fingerprint([_reviewed_finding(f) for f in work.items("F")])
    for finding in work.items("F"):
        for ref in finding["affectedArtifacts"] + finding["evidence"]:
            if ref not in files and _current_page(work, ref):
                files[ref] = _item_digest(work, ref)
    return files


def _after_review(work: Project, review: dict) -> list[dict]:
    """Reconcile only human decisions explicitly tied to this immutable reviewer output."""
    path = work.path(f"{REVIEWS_DIR}/{review['cycle']}/review.json")
    decisions = []
    for identifier in review["findings"]:
        finding = work.item(identifier)
        if not finding or finding.get("severity") != "blocking" or finding.get("disposition") == "open":
            continue
        approvals = approvals_for(work, "CP6", identifier)
        if not approvals:
            raise WorkbenchError(f"{identifier}: missing CP6 disposition")
        approval = approvals[-1]
        if (not _approved(work, "CP6", identifier, finding.get("dispositionBy"), finding["disposition"], review["cycle"])
                or approval.get("reviewDigest") != _digest(path)
                or approval.get("subjectDigest") != _disposition_digest(work, finding)):
            raise WorkbenchError(f"{identifier}: CP6 does not match this review and disposition")
        decisions.append({"id": identifier, "by": approval["by"], "disposition": finding["disposition"],
                          "note": finding.get("dispositionNote"), "ref": finding.get("dispositionRef"),
                          "consequence": finding["consequence"]})
    return decisions


def review_changes(work: Project) -> list[str]:
    path = work.path(f"{REVIEWS_DIR}/{work.current_cycle()}/review.json")
    review = read_json(path) if path.is_file() else {}
    previous = review.get("reviewedInputs", {})
    decisions = _after_review(work, review) if review else []
    risks = {d["ref"] for d in decisions if d["disposition"] == "accepted-risk"}
    current = _review_inputs(work, risks)
    return sorted(k for k in previous.keys() | current.keys() if previous.get(k) != current.get(k))


def _check_review_delivery(cycle: str, envelope: dict, review: dict, text: str) -> None:
    rel = f"{REVIEWS_DIR}/{cycle}"
    named = review["findings"] + review.get("noLongerDetected", []) + review.get("rechecked", [])
    if (cycle not in text or review["outcome"] not in text
            # A source approved after this review raises the limit, but the report keeps the old one.
            or not re.search(rf"(?<!\d){review['iteration']}/\d", text)
            or any(fid not in text for fid in named)):
        raise WorkbenchError("review report does not describe the current cycle, iteration, outcome and findings")
    paths = {w["path"] for w in envelope["writes"]}
    if (envelope["cycle"] != cycle or envelope["skill"] != "arch-review" or envelope["status"] != "ok"
            or envelope["version"] != review["reviewer"]["version"] or envelope["routes"] != review["routes"]
            or not {f"{rel}/review.json", f"{rel}/review-report.md"} <= paths):
        raise WorkbenchError(f"{cycle}: review handoff disagrees with the reviewed outcome or routes")


def _review_receipt(work: Project, cycle: str, envelope: dict) -> dict:
    rel = f"{REVIEWS_DIR}/{cycle}"
    report = work.path(f"{rel}/review-report.md")
    outcome = work.path(f"{rel}/review.json")
    if not report.is_file() or not outcome.is_file():
        raise WorkbenchError(f"{cycle}: missing review report or outcome")
    review = read_json(outcome)
    _check_review_delivery(cycle, envelope, review, report.read_text(encoding="utf-8"))
    _check_review_inputs(work, review)
    return {"review": _digest(outcome), "report": _digest(report), "iteration": review["iteration"]}


def _check_review_inputs(work: Project, review: dict) -> None:
    changes = review_changes(work)
    if changes or not review.get("reviewedInputs"):
        if review["iteration"] >= review_limit(work):
            raise WorkbenchError("review limit reached: preserve a separate copy of material edits, restore the "
                                 "reviewed inputs and take the edits into the next cycle; "
                                 "never reset the review counter", EXIT_FAIL, changes)
        raise WorkbenchError("review missing input fingerprints or design changed; re-review affected files",
                             EXIT_FAIL, changes)


def _round_folder(work: Project, cycle: str, iteration: int) -> Path:
    return work.path(f"11-Cycle-History/{cycle}/reviews/{iteration}")


def _envelopes(project: Project, cycle: str) -> list[Path]:
    """The stored results of a cycle in the order of their numbers: 99 comes before 100."""
    return sorted(project.path(f"11-Cycle-History/{cycle}/envelopes").glob("*.json"),
                  key=lambda path: (path.name.partition("-")[0].zfill(9), path.name))


def _can_retry_review(work: Project, cycle: str, iteration: int) -> bool:
    entry = work.cycle_record(cycle) or {}
    marker = read_json(work.root / WORK_MARKER) if work.exists(WORK_MARKER) else {}
    received = max(entry.get("reviewIterations", 0), marker.get("reviewFloor", 0))
    results = [s["result"] for s in entry.get("skillsRun", []) if s["skill"] == "arch-review"]
    if (iteration != received + 1 or not results or results[-1] not in ("failed", "blocked")
            or results.count("ok") > received):
        return False
    # The archive can exist before its receipt, and the receipt before the cycle record is saved.
    for path in _envelopes(work, cycle):
        envelope = read_json(path)
        if schemas().validate(envelope, "result-envelope"):
            raise WorkbenchError(f"{cycle}: invalid handoff envelope")
        if (envelope["skill"] == "arch-review" and envelope["status"] == "ok"
                and (envelope.get("reviewReceipt") or {}).get("iteration", 0) >= iteration):
            return False
    return True


def _review_for_preparation(work: Project, cycle: str) -> dict:
    """Use the previous round if the latest outcome is a failed, unreceipted attempt."""
    path = work.path(f"{REVIEWS_DIR}/{cycle}/review.json")
    review = read_json(path) if path.is_file() else {}
    if not isinstance(review, dict):
        raise WorkbenchError("invalid review history")
    prior = review.get("priorReviews", [])
    iteration = len(prior) + 1
    if review.get("iteration") == iteration and _can_retry_review(work, cycle, iteration):
        return {**prior[-1], "priorReviews": prior[:-1]} if prior else {}
    return review


def _verify_rounds(work: Project, review: dict, *, preparing: bool = False) -> list[dict]:
    """Match *each* flat history entry to the exact outcome, report and receipt from that round."""
    cycle = work.current_cycle()
    errors = schemas().validate(review, "finding", "review")
    if errors:
        raise WorkbenchError("invalid review history", EXIT_FAIL, errors)
    history = review.get("priorReviews", []) + [review]
    if any(r["cycle"] != cycle or r["iteration"] != i for i, r in enumerate(history, 1)):
        raise WorkbenchError("missing or mismatched review iterations")
    entry = work.cycle_record(cycle)
    marker = read_json(work.root / WORK_MARKER) if work.exists(WORK_MARKER) else {}
    floor = marker.get("reviewFloor", 0)
    if len(history) < floor:
        raise WorkbenchError("cannot reset staged review history")
    envelopes = [read_json(p) for p in _envelopes(work, cycle)]
    if any(schemas().validate(e, "result-envelope") for e in envelopes):
        raise WorkbenchError(f"{cycle}: invalid handoff envelope")
    delivered = [e for e in envelopes if e.get("skill") == "arch-review"]
    runs = [s for s in entry["skillsRun"] if s["skill"] == "arch-review"]
    verified = len(history) - floor
    if not verified:
        if preparing:
            return history
        raise WorkbenchError("unverified stage: obtain a fresh checked review before settling findings")
    if not runs or not delivered or not preparing and (
            runs[-1]["result"] != "ok" or delivered[-1]["status"] != "ok"):
        raise WorkbenchError(f"{cycle}: missing or unsuccessful review handoff")
    delivered = [e for e in delivered if e["status"] == "ok"]
    runs = [s for s in runs if s["result"] == "ok"]
    if (entry["reviewIterations"] != len(history) or not verified <= len(delivered) <= len(history)
            or not verified <= len(runs) <= len(history)):
        raise WorkbenchError(f"{cycle}: missing or mismatched review handoff; never infer a reviewer run")
    version = skill_versions()["arch-review"]
    for index, (envelope, run) in enumerate(zip(delivered[-verified:], runs[-verified:]), floor):
        revision = history[index]
        receipt = envelope.get("reviewReceipt") or {}
        folder = _round_folder(work, cycle, index + 1)
        outcome, report = folder / "review.json", folder / "review-report.md"
        if (receipt.get("iteration") != index + 1 or not revision.get("reviewedInputs")
                or run["version"] != envelope["version"] or envelope["version"] != version
                or not outcome.is_file() or not report.is_file() or receipt.get("review") != _digest(outcome)
                or receipt.get("report") != _digest(report)
                or read_json(outcome) != {**revision, "priorReviews": history[:index]}):
            raise WorkbenchError(f"{cycle}: missing or mismatched review handoff receipt for round {index + 1}")
        _check_review_delivery(cycle, envelope, revision, report.read_text(encoding="utf-8"))
    receipt = delivered[-1]["reviewReceipt"]
    current = work.path(f"{REVIEWS_DIR}/{cycle}")
    if preparing and read_json(current / "review.json") != review:
        return history  # a failed attempt lies there; the rounds before it are verified above
    if (not (current / "review-report.md").is_file() or _digest(current / "review-report.md") != receipt["report"]
            or _digest(current / "review.json") != receipt["review"]):
        raise WorkbenchError(f"{cycle}: current review report or outcome differs from the logged receipt")
    return history


def _check_settlements(work: Project, history: list[dict], hits: set) -> None:
    cycle = history[-1]["cycle"]
    floor = read_json(work.path(WORK_MARKER)).get("reviewFloor", 0) if work.exists(WORK_MARKER) else 0
    for finding in work.items("F"):
        for event in finding.get("history", []):
            if (event.get("cycle") != cycle or event.get("by") != AUTO_RESOLVER
                    or not event.get("change", "").startswith("resolved by re-review")):
                continue
            fid, index = finding["id"], event.get("iteration")
            if (type(index) is not int or not 0 < index <= len(history)
                    or fid not in history[index - 1].get("noLongerDetected", [])
                    or finding["severity"] == "blocking"):
                raise WorkbenchError(f"{fid}: missing settlement revision")
            outcome = _round_folder(work, cycle, index) / "review.json"
            if not outcome.is_file() or event.get("reviewDigest") != _digest(outcome):
                raise WorkbenchError(f"{fid}: settlement does not match the reviewed revision")
            if (index <= floor and finding.get("origin") != "deterministic"
                    and not any(fid in r.get("rechecked", []) for r in history[floor:])):
                raise WorkbenchError(f"{fid}: fresh recheck of staged settlement required")
            evidence = {**history[index - 1], "priorReviews": history[:index - 1]}
            _check_resolution(work, evidence, fid, hits, tuple(history[index:]))


def _review_snapshot(work: Project, cycle: str) -> dict:
    path = work.path(f"{REVIEWS_DIR}/{cycle}/review.json")
    if not path.is_file():
        raise WorkbenchError(f"{cycle}: independent review required before CP8")
    review = read_json(path)
    marker = read_json(work.root / WORK_MARKER) if work.exists(WORK_MARKER) else {}
    if "reviewFloor" in marker and (review["iteration"] <= marker["reviewFloor"]
                                    or review.get("stagingId") != marker["workId"]):
        raise WorkbenchError("unverified manual stage: fresh independent review and matching handoff required")
    history = _verify_rounds(work, review)
    _check_review_inputs(work, review)
    hits = deterministic_checks(work)
    keys = {_finding_key(f) for f in hits}
    recorded = {_finding_key(f): f for f in work.items("F") if f.get("disposition") != "resolved"}
    for candidate in hits:
        matched = recorded.get(_finding_key(candidate))
        if matched and (matched["severity"] != candidate["severity"] or matched["type"] != candidate["type"]):
            raise WorkbenchError(f"{matched['id']}: review check severity or type changed")
        if (candidate["severity"] in ROUTABLE_SEVERITIES and not matched
                and not review.get("exclusions", {}).get(_candidate_id(candidate), "").strip()):
            raise WorkbenchError(f"{_candidate_id(candidate)}: current finding missing from review")
    settled = {s["id"] for s in auto_resolutions(work, cycle)}
    _check_settlements(work, history, keys)
    for finding_id in review.get("noLongerDetected", []):
        _check_resolution(work, review, finding_id, keys)
        if (work.item(finding_id) or {}).get("severity") != "blocking" and finding_id not in settled:
            raise WorkbenchError(f"{finding_id}: run finding settle before CP8")
    plan = route_plan(work)
    routes = [{"finding": r["finding"], "to": r["to"][0]} for r in plan["routes"]]
    outcome = review_outcome(work, review["iteration"])["outcome"]
    current = open_findings(work)
    decisions = _after_review(work, review)
    counts = {s: sum(f["severity"] == s for f in current) for s in ("blocking", "major", "minor", "observation")}
    reviewed_counts = {**counts, "blocking": counts["blocking"] + len(decisions)}
    disposed = {d["id"] for d in decisions}
    remaining_routes = [r for r in review["routes"] if r["finding"] not in disposed]
    if ((not decisions and review["outcome"] != outcome) or review["counts"] != reviewed_counts
            or sorted(review["findings"]) != sorted([f["id"] for f in current] + list(disposed))
            or (not plan["limitReached"] and remaining_routes != routes)):
        raise WorkbenchError(f"{cycle}: stale review outcome, findings or routes; re-review the current work")
    carried = [{"id": f["id"], "severity": f["severity"], "consequence": f["consequence"]}
               for f in current if f["id"] in plan["carriedForward"]]
    return {"reviewOutcome": review["outcome"], "reviewIterations": review["iteration"], "routes": routes,
            "postReviewDispositions": decisions, "reconciledOutcome": outcome, "remainingCounts": counts,
            "reviewIndependence": "unverified", "carriedConsequences": carried,
            "carriedForward": plan["carriedForward"], "reviewer": review["reviewer"],
            "exclusions": review.get("exclusions", {})}


def _check_timeline(record: Project, work: Project, entry: dict, *, before_review: bool) -> None:
    cycle, now = entry["id"], now_utc()

    def timestamp(value, label, earliest):
        if (not isinstance(value, str) or not _format_ok(value, "date-time")
                or not re.search(r"(Z|[+-]\d\d:\d\d)$", value)):
            raise WorkbenchError(f"{label}: record the actual timestamp with its time zone")
        stamp = parse_ts(value)
        if stamp < earliest or stamp > now:
            raise WorkbenchError(f"{label}: timestamp outside the cycle or out of order")
        return stamp

    started = timestamp(entry["startedAt"], cycle, _dt.datetime.min.replace(tzinfo=_dt.timezone.utc))
    prior = started
    for approval in entry["approvals"]:
        prior = timestamp(approval["at"], approval["checkpoint"], prior)
    handoff = None
    if entry.get("handoff") or entry.get("handoffAt"):
        if entry.get("handoff") is not True:
            raise WorkbenchError("record a boolean handoff before the first design")
        handoff = timestamp(entry.get("handoffAt"), "handoff", started)
    boundary_at = started
    for boundary in entry.get("technicalRounds", {}).get("boundaries", []):
        boundary_at = timestamp(boundary["at"], "technical round continuation", boundary_at)
    if entry.get("clarification"):
        timestamp(entry["clarification"].get("at"), "clarification stop", boundary_at)
    last_design_event = started
    for identifier in sorted(work.all_ids()):
        if prefix_of(identifier) in ("TOP", "C"):
            continue
        item = work.item(identifier)
        old = record.item(identifier)
        if old == item:
            continue
        changed = started
        if old:
            if any(old.get(key) != item.get(key) for key in ("createdAt", "createdCycle")):
                raise WorkbenchError(f"{identifier}: preserve creation history")
        else:
            if item.get("createdCycle") != cycle:
                raise WorkbenchError(f"{identifier}: createdCycle must be {cycle} for a new item")
            changed = timestamp(item.get("createdAt"), identifier, started)
            if prefix_of(identifier) == "DP" and not item.get("early") and (not handoff or changed < handoff):
                raise WorkbenchError(f"{identifier}: record the discovery handoff before creating a decision point")
        if item.get("updatedAt") != (old or {}).get("updatedAt"):
            changed = timestamp(item.get("updatedAt"), identifier, changed)
        if (prefix_of(identifier) not in ("F", "RSK") and item.get("variant") != "finding-disposition"):
            last_design_event = max(last_design_event, changed)
    for question in work.items("Q"):
        old = record.item(question["id"]) or {}
        for key in ("history", "answerEvents"):
            previous = started
            for event in question.get(key, [])[len(old.get(key, [])):]:
                if event.get("cycle") != cycle:
                    raise WorkbenchError(f"{question['id']}: new {key} must belong to {cycle}")
                previous = timestamp(event.get("at"), question["id"], previous)
    review_path = work.path(f"{REVIEWS_DIR}/{cycle}/review.json")
    rounds = review_iterations(work)
    if (entry["reviewIterations"] > rounds or sum(s["skill"] == "arch-review" and s["result"] == "ok"
                                                  for s in entry["skillsRun"]) > rounds):
        raise WorkbenchError("review required: restore missing review history; never reset the round count")
    if review_path.is_file():
        review = read_json(review_path)
        previous = started
        for revision in review.get("priorReviews", []) + [review]:
            previous = timestamp(revision.get("reviewedAt"), "review", previous)
        if not before_review and previous < last_design_event:
            raise WorkbenchError("review predates design inputs; restore reviewed content or re-review affected files")


def _only_corrected(record: Project, work: Project, prior: dict, dp: dict) -> bool:
    """Whether the Workbench only corrected facts: the technology, comparison and recommendation that a person accepted."""
    before, after = (((choice := point.get("selection") or {}).get("by"), choice.get("option"), _decision_digest(
        project, {**point, "recommendation": choice.get("recommendationAtSelection")}))
        for project, point in ((record, prior), (work, dp)))
    return (before == after and before[0] == WORKBENCH
            and bool(_correction(work, dp) or _correction(record, prior)))


def _preflight(record: Project, work: Project, cycle: str, *, stage_only: bool = False,
               before_review: bool = False) -> dict:
    record, work = Project(record.root, record.mapping_evidence), Project(work.root)
    base = _ready(record)
    check = validate_tree(work)
    if not check["ok"]:
        raise WorkbenchError("schema validation failed; nothing committed", EXIT_FAIL, check["problems"])
    manifest = _ready(work)
    entry = work.cycle_record(cycle)
    _compatible_build(entry)
    if (entry.get("baseDigest") != _base_digest(record)
            or any(entry.get(k) != v for k, v in _identity(base).items())
            or _identity(manifest) != _identity(base)
            or any(manifest["locations"].get(k) != base["locations"].get(k) for k in ("backend", "sharepointRoot"))):
        raise WorkbenchError("working cycle identity or base changed; check the original record", EXIT_LOCKED)
    if entry.get("baseFilesDigest") and entry["baseFilesDigest"] != _fingerprint(_local_files(record)):
        raise WorkbenchError("base files changed; reconcile the original record before continuing", EXIT_LOCKED)
    if entry.get("legacyRecommendations", {}) != _legacy_recommendations(record):
        raise WorkbenchError("legacy recommendation history must match the original record")
    if (entry.get("baseCycle") != base["state"]["currentCycle"] or manifest["state"]["currentCycle"] != entry["baseCycle"]
            or work.open_cycle() != cycle or not is_named_person(entry["startedBy"])):
        raise WorkbenchError("cycle base moved, invalid starter, or working cycle not pending", EXIT_LOCKED)
    enabled, fixed = _enabled(entry), copy.deepcopy(base)
    _switch_on(fixed, enabled)
    # A private copy without a marker can be reviewed, but not saved.
    if (work.exists(WORK_MARKER) and enabled != read_json(work.root / WORK_MARKER).get("enabled", [])
            or any(manifest["capabilities"][k] != fixed["capabilities"][k] for k in OPTIONAL_WORK)):
        raise WorkbenchError("the settings for experiments and demos can't change within a cycle; switch them on at the "
                             "start of the next cycle (`cycle start --enable demo`)")
    if (manifest["project"].get("testRecord") != base["project"].get("testRecord")
            or manifest["governance"] != base["governance"]):
        raise WorkbenchError("change test status or source permissions on the idle record, not inside a cycle")
    for approval in entry["approvals"]:
        _validate_approval(work, record, approval)
    _check_timeline(record, work, entry, before_review=stage_only or before_review)
    scripted = _check_cp6(work, entry)
    if any(q["status"] in ("asked", "explained") for q in work.items("Q")):
        raise WorkbenchError("a card is pending; wait for its answer or Skip before CP8")
    budget = question_budget(work, entry=entry)
    if "round" in budget and "decisions" not in entry["technicalRounds"]:
        raise WorkbenchError("the round doesn't say which technologies it is about: add technicalRounds.decisions, empty for "
                             "none, and technicalRounds.known")
    waiting = budget["deciding"] + budget["factsWithoutQuestion"]
    if waiting and ("round" in budget or budget["remaining"] != 0):
        raise WorkbenchError(f"a decision waits for {', '.join(waiting)}, and nobody was asked: ask with "
                             "`question next` (first `question start` if nothing was asked yet), or record that the person "
                             "stopped")
    if budget["stopReason"] != "person-stopped" and _needs_round(work, budget):
        raise WorkbenchError(f"{START_ROUND} Or record that the person stopped")
    if budget.get("roundState", "stopped") != "stopped":
        raise WorkbenchError("finish technical clarification before CP8; do not infer a stop")
    for q in work.items("Q"):
        if (q.get("purpose") == "CP3" and q.get("askedInCycle") == cycle and not q.get("supersededBy")
                and q["status"] != "obsolete"
                and (q.get("decisionDigest") or q["status"] == "answered")):
            _check_choices(work, q)
        if ((q.get("answer") or {}).get("classification") == "partial" and not q["answer"].get("followUp")
                and not proposal(q)):
            raise WorkbenchError(f"{q['id']}: link the outstanding follow-up before CP8")
    if set(work.cycle_dirs()) != set(record.cycle_dirs()) | {cycle}:
        raise WorkbenchError("only the next cycle may be added to the record")
    for old in record.cycle_dirs():
        if work.cycle_record(old) != record.cycle_record(old):
            raise WorkbenchError(f"cannot rewrite the approval history of {old}")
    _preserve_history(record, work)
    for topic in work.items("TOP"):
        if topic != record.item(topic["id"]):
            _check_depth_basis(work, topic.get("basis", []))
    for source in work.items("SRC"):
        if source["type"] == "web-public" and source != record.item(source["id"]):
            _public_reference(source)
        if source["status"] == "included" and (source != record.item(source["id"]) or any(
                a["checkpoint"] == "CP1" and source["id"] in a["refs"] for a in entry["approvals"])):
            _source_permission(record, work, source, cycle)
        location = source.get("location")
        if (source["status"] == "included" and is_project_path(location) and record.exists(location)
                and work.exists(location)
                and _shared_digest(record.path(location)) != _shared_digest(work.path(location))):
            raise WorkbenchError(f"{source['id']}: keep the original intact; register a changed copy as a new source")
    for item in work.items("EVD"):
        if item != record.item(item["id"]):
            source = work.item(item["sourceId"])
            if not source or item["sourceType"] != source["type"]:
                raise WorkbenchError(f"{item['id']}: missing or inconsistent source")
            _check_research(item, source)
            _source_permission(record, work, source, cycle)
            if not record.item(item["id"]) and not _previously_included(record, work, source):
                included = source.get("includedBy") or {}
                if source.get("location") or source["type"] != "user":
                    if not included.get("at") or parse_ts(included["at"]) > parse_ts(item["createdAt"]):
                        raise WorkbenchError(f"{item['id']}: evidence predates CP1 source inclusion")
            if item.get("inferred") and item["confidence"] != "confirmed" and (
                    item["statementType"] != "opinion" or item["confidence"] != "low"):
                raise WorkbenchError(f"{item['id']}: unconfirmed inferences are low-confidence opinions")
    for finding in record.items("F"):
        current = work.item(finding["id"])
        if not current or any(current.get(k) != finding.get(k) for k in ("severity", "origin", "checkId", "firstSeen")):
            raise WorkbenchError(f"{finding['id']}: preserve the original finding and severity")
    for finding in work.items("F"):
        previous = record.item(finding["id"]) or {}
        if (finding["severity"] == "blocking" and finding["disposition"] == "open"
                and finding.get("dispositionBy") and finding.get("dispositionBy") != previous.get("dispositionBy")
                and not _approved(work, "CP6", finding["id"], finding["dispositionBy"], "open", cycle)):
            raise WorkbenchError(f"{finding['id']}: missing CP6 answer for attributed routing")
        if finding["disposition"] == "open" or finding == previous:
            continue
        if finding.get("dispositionBy") == AUTO_RESOLVER:
            if finding["id"] not in {s["id"] for s in auto_resolutions(work, cycle)}:
                raise WorkbenchError(f"{finding['id']}: missing settlement history")
        elif finding["severity"] == "blocking" and not _approved(
                work, "CP6", finding["id"], finding.get("dispositionBy"), finding["disposition"], cycle):
            raise WorkbenchError(f"{finding['id']}: missing CP6 for this disposition")
    for dp in work.items("DP"):
        _preserve_dependencies(record, work, dp)
        prior = record.item(dp["id"]) or {}
        if (dp.get("early") != prior.get("early") if prior else dp.get("early") and not (
                is_technology_decision(work, dp) and dp.get("facts"))):
            raise WorkbenchError(f"{dp['id']}: restore the `early` mark that the helper recorded")
        # An early yes doesn't change the choice.
        selection, proposed, *before = ({k: v for k, v in (point.get(key) or {}).items() if k != "agreedBy"}
                                        for point in (dp, prior) for key in ("selection", "pendingSelection"))
        if selection and not selection.get("decisionDigest") and (
                not prior or selection != before[0] or _decision_digest(record, prior) !=
                _decision_digest(work, {**dp, "recommendation": prior.get("recommendation")})):
            raise WorkbenchError(f"{dp['id']}: changed legacy decision requires fresh CP3")
        for own in (selection, proposed):
            if (own and own.get("by") == WORKBENCH and own not in before
                    and (own.get("cycle") != cycle
                         or not _bound_selection(work, dp, pending=own is not selection))):
                raise WorkbenchError(f"{dp['id']}: incomplete or outdated decision of the Workbench; decide again")
        if selection and selection.get("by") != WORKBENCH and selection not in before and not _approved(
                work, "CP3", dp["id"], selection.get("by"), f"selected {selection['option']}", cycle, selection["option"]):
            raise WorkbenchError(f"{dp['id']}: missing new CP3")
        if proposed and proposed != before[1] and proposed.get("cycle") != cycle:
            raise WorkbenchError(f"{dp['id']}: replacement requires a current CP3")
        if (prior.get("status") == "decided" and selection != before[0] and dp.get("adr") == prior.get("adr")
                and not _only_corrected(record, work, prior, dp)):
            raise WorkbenchError(f"{dp['id']}: do not replace the active selection without superseding CP5")
    for adr in work.items("ADR"):
        _preserve_dependencies(record, work, adr)
        if adr["status"] == "accepted" and unresolved(work, adr):
            raise WorkbenchError(f"{adr['id']}: unresolved CP5 prerequisites {', '.join(unresolved(work, adr))}")
        if adr["status"] == "accepted" and adr != record.item(adr["id"]) and not (
                (work.item(adr.get("decisionPoint") or "") or {}).get("selection") or {}).get("decisionDigest"):
            raise WorkbenchError(f"{adr['id']}: new acceptance requires a content-bound CP3")
        if adr["status"] == "accepted" and adr != record.item(adr["id"]) and not _approved(
                work, "CP5", adr["id"], adr["acceptedBy"]["by"], f"accepted {adr['id']}", cycle):
            raise WorkbenchError(f"{adr['id']}: missing new CP5")
    assessment = select_mode(work)
    if (_handoff_outdated(work, entry, assessment=assessment) or (not entry.get("handoff") and (
            entry.get("sparse") != assessment["sparse"] or entry["mode"] not in MODES))):
        if _new_decision_points(work, cycle):
            raise WorkbenchError("the evidence no longer supports the handoff behind this cycle's decision points: "
                                 "restore current evidence, or discard the cycle and start again")
        raise WorkbenchError(_handoff_outdated_text(work, cycle))
    if entry.get("provisionalEvidence"):
        item = _provisional_evidence(work, entry)
        _source_permission(record, work, work.item(item["sourceId"]), cycle)
    if assessment["sparse"]:
        early = {dp["id"] for dp in work.items("DP") if dp.get("early")}
        if (entry["mode"] not in ("discovery", "review") or any(
                not record.item(i["id"]) and i.get("decisionPoint", i["id"]) not in early
                for prefix in ("DP", "OPT", "ADR") for i in work.items(prefix)) or any(d != record.item(d["id"]) and (
                    d["type"] != "c4-context" or not d.get("provisional")) for d in work.items("DIA"))):
            raise WorkbenchError("sparse context: no target design, only provisional context")
    elif not _full_design(record) and any(not dp.get("early") for dp in work.items("DP")):
        _require_first_design_handoff(work, entry)
    elif not entry.get("handoff") and assessment["mode"] == "candidate-design" and entry["mode"] == "discovery":
        raise WorkbenchError(_handoff_outdated_text(work, cycle))
    for prefix, folder in (("SPK", "07-Technical-Spikes"), ("DEM", "10-Demonstrations")):
        for path in work.path(folder).rglob("*"):
            if not path.is_file() or path.name == ".gitkeep" or path == work.path(PREFIX_REGISTER[prefix]):
                continue
            parts = path.relative_to(work.path(folder)).parts
            item = work.item("-".join(parts[0].split("-", 2)[:2]))
            if not item or len(parts) < 2 or prefix_of(item["id"]) != prefix:
                raise WorkbenchError(f"{path.name}: unregistered optional artifact")
            if prefix == "SPK":
                if path.name == "spike-plan.md" and item.get("plan") == path.relative_to(work.root).as_posix():
                    continue
                gate = spike_gate(work, item["id"], completed=True)
            else:
                stage = "publish" if parts[1] == "media" else (
                    "request" if path.name in ("storyboard.md", "disclosures.md") else "prototype")
                gate = demo_gate(work, item, stage)
            if not gate["allowed"]:
                raise WorkbenchError(f"{path.name}: optional gate closed", EXIT_FAIL, gate["reasons"])
    for demo in work.items("DEM"):
        if demo.get("status") == "final-approved":
            _media_manifest(work, demo, published=True)
    lint = lint_tree(work, before_review=stage_only or before_review)
    lint["warnings"] += _kept_versions(record, work)
    if not lint["ok"]:
        raise WorkbenchError("cycle lint failed; nothing committed", EXIT_FAIL, lint["problems"])
    lint["warnings"] += _check_names(record, work)
    if entry["reviewIterations"]:
        outcome = latest_review(work)
        if outcome and outcome.get("cycle") == cycle:
            errors = schemas().validate(outcome, "finding", "review")
            if errors:
                raise WorkbenchError("invalid review history", EXIT_FAIL, errors)
            _check_baseline(record, work, (outcome.get("priorReviews") or [outcome])[0],
                            final=not stage_only and not before_review)
    if stage_only:
        return lint
    pack = latest_meeting_pack(work)
    if before_review and not pack and review_iterations(work) < review_limit(work) - 1:
        return lint
    review = {} if before_review else _review_snapshot(work, cycle)
    review["scriptedRoutes"] = scripted
    coverage = check_diagrams(work)
    if not coverage["ok"]:
        raise WorkbenchError("diagram coverage failed; repair the editable sources", EXIT_FAIL, coverage["problems"])
    if before_review and not pack:
        return lint
    if pack:
        if record.path(pack.relative_to(work.root).as_posix()).exists() or not (pack / "meeting-outcome.md").is_file():
            raise WorkbenchError("use a new meeting instance with its own outcome page")
        handoff = check_handoff(work)
        if not handoff["ok"]:
            raise WorkbenchError("handoff pages disagree with the final record", EXIT_FAIL, handoff["problems"])
        agenda = (pack / "agenda.md").read_text(encoding="utf-8")
        if any(fid not in agenda for fid in review.get("carriedForward", [])):
            raise WorkbenchError("put every carried-forward finding on the agenda")
    elif not review["routes"]:
        raise WorkbenchError("prepare the final meeting pack before CP8")
    return {**lint, "review": review}


def _preserve_history(record: Project, work: Project) -> None:
    removed = record.all_ids() - work.all_ids()
    if removed:
        raise WorkbenchError(f"preserve prior register entries; missing {', '.join(sorted(removed))}")
    reused = (work.all_ids() - record.all_ids()) & _reserved_ids(record)
    if reused:
        raise WorkbenchError(f"cannot reuse retired IDs: {', '.join(sorted(reused))}")
    for rel in REGISTERS:
        if not work.exists(rel):
            raise WorkbenchError(f"preserve register {rel}")
        existing = record.register(rel)["items"]
        if rel in (TRACEABILITY, CYCLE_LOG):
            if work.register(rel)["items"][:len(existing)] != existing:
                raise WorkbenchError(f"preserve append-only history in {rel}")
            continue
        for original in existing:
            updated = work.item(original["id"])
            if rel == PREFIX_REGISTER["ADR"] and original["status"] in ("accepted", "superseded", "deprecated"):
                _preserve_adr(record, work, original, updated)
            for key in ("history", "answerEvents", "selectionHistory", "objections"):
                events = original.get(key, [])
                if updated.get(key, [])[:len(events)] != events:
                    raise WorkbenchError(f"preserve {original['id']} {key}")
    for top in (REVIEWS_DIR, "09-Meeting-Packs", "11-Cycle-History"):
        for path in record.path(top).rglob("*"):
            if path.is_file():
                rel = path.relative_to(record.root).as_posix()
                if rel == FINDINGS:
                    continue
                if not work.path(rel).is_file() or _shared_digest(path) != _shared_digest(work.path(rel)):
                    raise WorkbenchError(f"preserve prior review, meeting and cycle files: {rel}")


def _preserve_adr(record: Project, work: Project, original: dict, updated: dict) -> None:
    identifier = original["id"]
    path = original["file"]
    error = f"{identifier}: preserve the accepted ADR; supersede it with a new named CP5 decision"
    if not record.path(path).is_file() or not work.path(path).is_file():
        raise WorkbenchError(error)
    expected = record.path(path).read_bytes()
    if original != updated:
        mutable = {"status", "history", "updatedAt", "updatedCycle"}
        if updated["status"] == "superseded":
            mutable.add("supersededBy")
        if original["status"] != "accepted" or {k: v for k, v in original.items() if k not in mutable} != {
                k: v for k, v in updated.items() if k not in mutable}:
            raise WorkbenchError(error)
        if updated["status"] == "superseded":
            successor = work.item(updated.get("supersededBy") or "")
            if (not successor or successor.get("status") != "accepted" or successor.get("supersedes") != identifier
                    or successor.get("decisionPoint") != original.get("decisionPoint")
                    or not _approved(work, "CP5", successor["id"], (successor.get("acceptedBy") or {}).get("by"),
                                     f"accepted {successor['id']}", work.current_cycle())):
                raise WorkbenchError(error)
            expected = _adr_status(expected, "accepted", f"superseded by {successor['id']}")
        elif updated["status"] == "deprecated":
            entries = approvals_for(work, "CP5", identifier)
            if (not entries or entries[-1]["cycle"] != work.current_cycle()
                    or not re.fullmatch(r"deprecated:\s*\S.+", entries[-1]["decision"])):
                raise WorkbenchError(error)
            expected = _adr_status(expected, "accepted", "deprecated")
        else:
            raise WorkbenchError(error)
    if work.path(path).read_bytes() != expected:
        raise WorkbenchError(error)


def summarize_cycle(record: Project, work: Project) -> dict:
    """What CP8 shows before the commit: changed artifacts, new IDs, status changes."""
    record, work = Project(record.root, record.mapping_evidence), Project(work.root)
    _check_work_belongs(record, work)
    with _local_writer(work):
        return _summarize_cycle(record, work)


def _summarize_cycle(record: Project, work: Project) -> dict:
    cycle = work.open_cycle()
    if not cycle:
        raise WorkbenchError("no open cycle in the working copy")
    record_entry = work.cycle_record(cycle) or {}
    checked = _preflight(record, work, cycle)
    marker = read_json(work.root / WORK_MARKER)
    if record.require_manifest()["state"]["lock"].get("workId") != marker["workId"]:
        raise WorkbenchError("resume to acquire the lock and recheck the base before CP8", EXIT_LOCKED)
    if marker.get("baseFilesDigest") != record_entry.get("baseFilesDigest"):
        raise WorkbenchError("restore the original local base before showing the summary", EXIT_LOCKED)
    new_ids = sorted(work.all_ids() - record.all_ids(), key=lambda x: (prefix_of(x), id_number(x)))
    status_changes = []
    for identifier in sorted(work.all_ids() & record.all_ids(), key=lambda x: (prefix_of(x), id_number(x))):
        before, after = record.item(identifier) or {}, work.item(identifier) or {}
        for key in ("status", "disposition"):
            if before.get(key) != after.get(key) and after.get(key) is not None:
                status_changes.append(f"{identifier}: {key} {before.get(key)} → {after.get(key)}")
    files = changed_files(record, work)
    maturity = compute_maturity(work)
    budget = question_budget(work, cycle)
    summary = {"cycle": cycle, "recordStatus": f"{cycle} is not saved yet: only `cycle commit` saves it. The "
                                            f"record is at {record.require_manifest()['state']['currentCycle']}",
            "mode": record_entry.get("mode"), "changedFiles": commit_groups(files, cycle),
            "newIds": new_ids, "statusChanges": status_changes, "questions": _question_counts(work, cycle),
            "questionStatement": budget["statement"], "clarification": record_entry.get("clarification"),
            "maturity": {"before": record_entry.get("maturityBefore"), "after": maturity["maturity"]},
            "openBlockingFindings": [f["id"] for f in open_findings(work, ("blocking",))],
            "autoResolved": auto_resolutions(work, cycle),
            "approvals": record_entry.get("approvals", []), "skillsRun": record_entry.get("skillsRun", []),
            "startMode": record_entry["startMode"], "sparse": record_entry["sparse"],
            "nextMode": select_mode(work)["mode"], "warnings": checked["warnings"], **checked["review"],
            "confirm": "Show this summary to the person (CP8), including every finding resolved by re-review. "
                       "Commit only after they confirm."}
    if record_entry.get("enabled"):
        summary["switchedOn"] = record_entry["enabled"]
    if record_entry.get("provisionalEvidence"):
        summary["provisionalEvidence"] = record_entry["provisionalEvidence"]
    marker["shownSnapshot"] = _snapshot(work, cycle)
    write_json(work.root / WORK_MARKER, marker)
    return summary


def _write_bytes(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".tmp-workbench")
    tmp.write_bytes(data)
    _replace_file(tmp, target)


def _durable_replace(target: Path, data: bytes) -> None:
    """Publish a complete checkpoint or item, never a partially written file."""
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=target.parent, suffix=".tmp-workbench")
    tmp = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        _replace_file(tmp, target)
        if os.name != "nt":
            fd = os.open(target.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        if target.read_bytes() != data:
            raise WorkbenchError("durable write read-back mismatch", EXIT_PARTIAL)
    finally:
        with suppress(OSError):
            tmp.unlink(missing_ok=True)


def _journal_progress(binding: str, step: int, phase: str = "partial-commit") -> dict:
    # Even positions are verified prefixes; an odd position fences the next item.
    count, active = divmod(step, 2)
    return {"version": 1, "verified": count, "inFlight": count if active else None,
            "seal": _fingerprint([binding, step, phase])}


def _checkpoint_publication(record: Project, work: Project, marker: dict, control: dict,
                            previous: str, step: int, *, verifying: bool = False, writer=None) -> str:
    if _digest(record.path(MANIFEST)) != previous:
        raise WorkbenchError("publication lock changed before checkpoint")
    guard = copy.deepcopy(control)
    phase = "verification-pending" if verifying else "partial-commit"
    guard["state"]["lock"].update(flag=phase, progress=_journal_progress(marker["lockedManifest"], step, phase))
    if schemas().validate(guard, "project-manifest"):
        raise WorkbenchError("invalid publication checkpoint", EXIT_PARTIAL)
    _mapping_access(record, guard, user=guard["state"]["lock"]["heldBy"], write=True)
    data = dump_json(guard).encode("utf-8")
    (writer or _durable_replace)(record.path(MANIFEST), data)
    if record.path(MANIFEST).read_bytes() != data:
        raise WorkbenchError("publication checkpoint read-back mismatch", EXIT_PARTIAL)
    # This high-water mark detects a rollback of the shared journal. It cannot
    # authorize a write without the corresponding shared state and byte checks.
    marker["lastStep"] = step + int(verifying)
    _durable_replace(work.path(WORK_MARKER), dump_json(marker).encode("utf-8"))
    return hashlib.sha256(data).hexdigest()


def _snapshot(work: Project, cycle: str) -> str:
    """Fingerprint the confirmed work, excluding only mutable retry bookkeeping."""
    files = {}
    for path in work.root.rglob("*"):
        if not path.is_file() or path.name == WORK_MARKER or path.name.endswith(".tmp-workbench"):
            continue
        rel = path.relative_to(work.root).as_posix()
        if rel == f"11-Cycle-History/{cycle}/cycle.json":
            files[rel] = {k: v for k, v in read_json(path).items() if k != "commit"}
        else:
            files[rel] = _digest(path)
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def _commit_blocker(work: Project, review: dict) -> str | None:
    """Why a reviewed cycle can't be saved. It's asked before the upload and again before the save."""
    blocking = open_findings(work, ("blocking",))
    found = blocking or ([] if review["carriedForward"] else [work.item(route["finding"]) for route in review["routes"]])
    if found:
        names = "; ".join(f"{finding['id']}: {finding['description'].strip().rstrip('.')}" for finding in found)
        return (f"{_count(found, 'finding is', 'findings are')} still open ({names}). "
                + ("A named person has to decide about this (CP6)" if blocking else
                   "Correct this and review again: another review is allowed"))
    return None if latest_meeting_pack(work) else "prepare the final meeting pack before commit"


@_serialized
def commit_cycle(record: Project, work: Project, confirmed_by: str, writer=None, *,
                 shown_snapshot: str | None = None) -> dict:
    """The cycle commit (§21.1). Nothing is done until the record's manifest is
    written, and it is written last. The working copy's cycle stays open
    (pending, failed, or partial) until the record's manifest is verified, so a
    failure at any step can be retried and the working copy is never discarded
    silently."""
    record, work = Project(record.root, record.mapping_evidence), Project(work.root)
    _check_work_location(record, work)
    if not work.root.is_dir():
        _check_work_belongs(record, work)  # Keep the missing working-copy diagnostic.
    with _local_writer(work):
        return _commit_cycle(record, work, confirmed_by, writer or _durable_replace, shown_snapshot=shown_snapshot)


def _commit_cycle(record: Project, work: Project, confirmed_by: str, writer, *,
                  shown_snapshot: str | None = None) -> dict:
    cycle = work.open_cycle()
    if _published(record, work, cycle):
        return _published_result(cycle)
    _check_work_belongs(record, work)
    if not cycle:
        raise WorkbenchError("no open cycle in the working copy")
    if not is_named_person(confirmed_by) or _is_test_agent(confirmed_by) and not _is_test_project(work):
        raise WorkbenchError("a named person confirms the commit summary (CP8); \"Test agent\" only in a test project")
    entry = work.cycle_record(cycle) or {}
    _compatible_build(entry)
    lock = lock_status(record)
    holder = entry.get("lockHolder") or entry.get("startedBy")
    _mapping_access(record, record.require_manifest(), user=holder, write=True, inspect_tree=True)
    if lock["heldBy"] != holder or lock["cycle"] != cycle:
        raise WorkbenchError(f"the record's lock is held by {lock['heldBy'] or 'nobody'} for "
                             f"{lock['cycle'] or 'no cycle'}, not by {holder} for {cycle}. Resume the cycle "
                             "(`cycle start --resume`) to take the lock again; a cycle whose lock was taken over "
                             "can't be committed.", EXIT_LOCKED, lock)
    current = record.require_manifest()["state"]["currentCycle"]
    if entry.get("baseCycle") and current != entry["baseCycle"]:
        raise WorkbenchError(f"the record moved on to {current} since {cycle} started from {entry['baseCycle']}",
                             EXIT_LOCKED)
    bound = record.require_manifest()["state"]["lock"]
    marker = read_json(work.root / WORK_MARKER)
    if bound.get("workId") != marker["workId"]:
        raise WorkbenchError("lock is not bound to this working copy", EXIT_LOCKED)
    if shown_snapshot is not None and (shown_snapshot != marker.get("shownSnapshot")
                                       or bound.get("flag") in RECOVERY_PHASES and shown_snapshot != bound.get("snapshot")):
        raise WorkbenchError("the cycle summary changed after it was shown in this window. Run the block again")
    if bound.get("flag") in RECOVERY_PHASES:
        folder = bound.get("publication") or ""
        if not re.fullmatch(r"wb-publish-[a-f0-9]{32}", folder):
            raise WorkbenchError("legacy partial commit: use the original helper or restore the complete base",
                                 EXIT_LOCKED)
        staged = Project(work.root.parent / folder)
        if (not staged.root.is_dir() or staged.root.resolve().parent != work.root.resolve().parent
                or _snapshot(work, cycle) != bound.get("snapshot")
                or _snapshot(staged, cycle) != bound.get("publicationDigest")):
            raise WorkbenchError("retry only the original confirmed snapshot and confirmer; otherwise restore the base",
                                 EXIT_LOCKED)
        prepared = staged.cycle_record(cycle)
        if (not prepared or not prepared.get("approvals") or prepared["approvals"][-1].get("checkpoint") != "CP8"
                or prepared["approvals"][-1].get("by") != confirmed_by):
            raise WorkbenchError("retry with the original confirmer", EXIT_LOCKED)
        return _write_commit(record, staged, cycle, prepared, writer, work)
    _guard_record(record)
    if marker.get("expectedPublication"):
        raise WorkbenchError("missing publication guard; reconcile the prior attempt with the owner", EXIT_PARTIAL)
    stamp = iso(now_utc())
    attempts = int(entry.get("commit", {}).get("attempts", 0)) + 1
    original = work
    publication = work.root.parent / f"wb-publish-{uuid.uuid4().hex}"
    try:
        checked = _preflight(record, work, cycle)
        if not marker.get("shownSnapshot") or marker["shownSnapshot"] != _snapshot(work, cycle):
            raise WorkbenchError("show the current cycle summary before confirming CP8")
        review = checked["review"]
        problem = _commit_blocker(work, review)
        if problem:
            raise WorkbenchError(problem)
        # Render into a private sibling. The resumable copy never advances ahead of the record.
        shutil.copytree(original.root, publication)
        work = Project(publication)
        if _snapshot(work, cycle) != marker["shownSnapshot"]:
            raise WorkbenchError("the approved work changed while staging; show the summary again")
        entry["reservedIds"] = sorted(work.all_ids() | _reserved_ids(record))
        entry["publishedWorkId"] = marker["workId"]
        entry.setdefault("approvals", []).append({"checkpoint": "CP8", "by": confirmed_by, "at": stamp,
                                                  "decision": "commit summary confirmed", "refs": [cycle]})
        maturity = compute_maturity(work)["maturity"]
        entry.update(review)
        entry.update({"committedAt": stamp, "maturityAfter": maturity, "questions": _question_counts(work, cycle),
                      "reviewIterations": review_iterations(work)})
        entry.setdefault("inputs", {})["newSources"] = [s["id"] for s in _new_sources(work, cycle)]
        entry["commit"] = {"status": "pending", "writtenFiles": 0, "errors": [], "attempts": attempts}
        work.save_cycle_record(entry)
        summary = work.path(f"11-Cycle-History/{cycle}/cycle-summary.md")
        text = summary.read_text(encoding="utf-8")
        heading = f"# {cycle} - committed\n"
        text = text.replace(f"{HANDOFF_START}\n# {cycle} - not saved yet\n", f"{HANDOFF_START}\n{heading}", 1)
        state, marker_end, authored = text.partition(HANDOFF_END)
        if marker_end:
            text = state + marker_end + SUMMARY_PENDING_STATUS.sub(r"\g<1>committed\g<2>", authored, count=1)
        if review["postReviewDispositions"]:
            text += "\n## Human decisions after review\n\n"
            for d in review["postReviewDispositions"]:
                text += f"- {d['id']}: {d['disposition']} by {d['by']}. {d['note'] or ''} {d['consequence']}\n"
        if "committed" not in text.lower():
            text += f"\n**Record status:** {cycle} committed.\n"
        confirmed = f"CP8: commit summary confirmed by {_plain(confirmed_by)} on {stamp[:10]}\n"
        text = text.replace(heading, heading + confirmed, 1) if heading in text else f"{text}\n{confirmed}"
        write_text(summary, text)
        write_text(work.path(f"11-Cycle-History/{cycle}/delta.md"), render_delta(record, work, cycle))
        log = work.register(CYCLE_LOG)
        log["items"] = [i for i in log["items"] if i.get("id") != cycle] + [{
            "id": cycle, "startedAt": entry.get("startedAt"), "committedAt": stamp, "mode": entry.get("mode"),
            "status": "committed", "maturityAfter": maturity, "reviewOutcome": entry.get("reviewOutcome"),
            "summary": f"11-Cycle-History/{cycle}/cycle-summary.md"}]
        work.save_register(CYCLE_LOG)
        manifest = work.require_manifest()
        manifest["state"].update({
            "currentCycle": cycle,
            "mode": entry.get("mode") if entry.get("mode") in MODES else manifest["state"]["mode"],
            "maturity": maturity, "openBlockingFindings": len(open_findings(work, ("blocking",))),
            "lock": {"heldBy": None, "since": None, "cycle": None, "flag": None}})
        build = build_info()
        manifest.update(skillVersions=build["skillVersions"], buildId=build["buildId"])
        readiness = evaluate_readiness(work, manifest)
        manifest["state"]["readiness"] = readiness["readiness"]
        manifest["onboarding"]["readinessChecks"] = readiness["checks"]
        canonical = copy.deepcopy(manifest)
        canonical.pop("lastPublication", None)
        manifest["lastPublication"] = {
            "workId": marker["workId"],
            "recordId": record.require_manifest()["project"]["recordId"],
            "previousCycle": entry["baseCycle"],
            "cycle": cycle,
            "cp8": {"by": confirmed_by, "at": stamp, "checkpoint": "CP8"},
            "manifestDigest": _fingerprint(canonical),
            "inventoryDigest": "0" * 64,
        }
        work.save_manifest(manifest)
        icon_text = icon_version_text(manifest["capabilities"].get("iconPackageVersion"))
        if not work.exists(ICON_VERSION) or work.path(ICON_VERSION).read_text(encoding="utf-8") != icon_text:
            write_text(work.path(ICON_VERSION), icon_text)
        render_all(work)
        _add_test_note(work)
        check = validate_tree(work)
        if not check["ok"]:
            raise WorkbenchError("schema validation failed: nothing was written to the record (§23)", EXIT_FAIL,
                                 check["problems"])
        manifest = work.require_manifest()
        receipt = manifest["lastPublication"]
        receipt["inventoryDigest"] = _fingerprint({
            **_terminal_payload_files(work, cycle), "manifestDigest": receipt["manifestDigest"]})
        work.save_manifest(manifest)
        files = changed_files(record, work)
        groups = commit_groups(files, cycle)
        entry["artifactsChanged"] = sorted(set(entry.get("artifactsChanged", [])) | set(
            sorted(work.all_ids() - record.all_ids())) | {Path(f).stem for f in groups["artifacts"]})
        entry["commit"]["writtenFiles"] = len(files)
        entry["commit"]["status"] = "committed"
        work.save_cycle_record(entry)
        before = _local_files(record)
        expected = _local_files(work)
        expected[MANIFEST] = _digest(work.path(MANIFEST))
        data = record.require_manifest()
        if (data["state"]["lock"] != bound or data["state"]["currentCycle"] != current
                or _base_digest(record) != entry["baseDigest"]
                or _fingerprint(before) != marker.get("baseFilesDigest")
                or not before.keys() <= expected.keys()
                or _snapshot(original, cycle) != marker["shownSnapshot"]):
            raise WorkbenchError("record or work changed before writing; check the original cycle", EXIT_LOCKED)
        previous = _digest(record.path(MANIFEST))
        if record.require_manifest() != data:
            raise WorkbenchError("record changed while preparing the publication", EXIT_LOCKED)
        data["state"]["lock"].update(flag="partial-commit", snapshot=marker["shownSnapshot"],
                                     publication=publication.name, publicationDigest=_snapshot(work, cycle),
                                     baseDigest=entry["baseDigest"], baseFilesDigest=entry["baseFilesDigest"],
                                     inventoryDigest=_fingerprint([before, expected]))
        marker["expectedPublication"] = _fingerprint(expected)
        marker["publicationBase"] = before
        marker["lockedManifest"] = _fingerprint(data)
        marker["lastStep"] = 0
        _durable_replace(work.path(WORK_MARKER), dump_json(marker).encode("utf-8"))
    except (WorkbenchError, OSError) as exc:
        reason = _discard_folder(publication)
        if reason:
            print(f"The unused copy {publication} could not be deleted ({reason}): delete that folder.",
                  file=sys.stderr)
        problems = getattr(exc, "details", None)
        errors = ([f"{k}: {v[0]}" for k, v in problems.items()] if isinstance(problems, dict) and problems
                  and all(isinstance(v, list) and v for v in problems.values()) else [str(exc)])
        failed = original.cycle_record(cycle)
        failed["commit"] = {"status": "failed", "writtenFiles": 0, "attempts": attempts, "errors": errors}
        original.save_cycle_record(failed)
        raise
    # Once a checkpoint may be visible, retain the frozen publication even if
    # flushing or reading back its acknowledgment fails.
    original_marker = None
    try:
        original_marker = read_json(original.path(WORK_MARKER))
        original_marker["expectedPublication"] = marker["expectedPublication"]
        _durable_replace(original.path(WORK_MARKER), dump_json(original_marker).encode("utf-8"))
        _checkpoint_publication(record, work, marker, data, previous, 0)
    except (OSError, WorkbenchError) as exc:
        if (isinstance(exc, PermissionError) and original_marker is not None
                and _still_has(record.path(MANIFEST), previous)):
            # The project doesn't know this publication yet, so the next run starts it afresh.
            original_marker.pop("expectedPublication")
            _durable_replace(original.path(WORK_MARKER), dump_json(original_marker).encode("utf-8"))
            _discard_folder(publication)
            raise
        raise WorkbenchError("cannot confirm initial publication guard; reconcile before retrying", EXIT_PARTIAL) from exc
    return _write_commit(record, work, cycle, entry, writer, original)


def _write_verified(record: Project, work: Project, rel: str, before: dict, expected: dict, writer,
                    warnings: list[str]) -> None:
    manifest = record.require_manifest()
    _mapping_access(record, manifest, user=manifest["state"]["lock"]["heldBy"], write=True)
    target = record.path(rel)
    data = work.path(rel).read_bytes()
    written = hashlib.sha256(data).hexdigest()
    if _shared_digest(work.path(rel)) != expected[rel]:
        raise WorkbenchError(f"{rel}: staged bytes changed")
    if rel.startswith("10-Demonstrations/") and "/media/" in rel:
        demo = next((d for d in work.items("DEM") if rel in d.get("media", [])), None)
        if not demo or not demo_gate(work, demo, "publish")["allowed"]:
            raise WorkbenchError("CP7b no longer matches the final assets")
    if (not target.resolve().is_relative_to(record.root.resolve()) or target.is_symlink()
            or (target.exists() and target.stat().st_nlink != 1)
            or (_shared_digest(target) if target.exists() else None) != before.get(rel)
            or _digest(record.path(MANIFEST)) != before[MANIFEST]):
        raise WorkbenchError(f"{rel}: destination or lock changed before write")
    try:
        writer(target, data)
    except OSError as exc:
        if not target.is_file() or _digest(target) != written:
            raise
        if rel == MANIFEST:
            if {**_local_files(record), MANIFEST: _digest(target)} != expected:
                raise WorkbenchError("terminal inventory uncertain; reconcile with the owner") from exc
        elif writer is _durable_replace:
            raise
        warnings.append(f"{rel}: verified local bytes despite a writer error: {exc.strerror or 'lost completion signal'}")
    if _digest(target) != written:
        raise WorkbenchError(f"{rel}: local read-back mismatch")


def _write_commit(record: Project, work: Project, cycle: str, entry: dict, writer, original: Project) -> dict:
    """Never dispatch a payload item whose shared intent already exists."""
    written, warnings = [], []
    pending = original.cycle_record(cycle)
    verified = set()
    rel = MANIFEST
    try:
        marker = read_json(work.path(WORK_MARKER))
        before = marker.get("publicationBase")
        expected = _local_files(work)
        expected[MANIFEST] = _digest(work.path(MANIFEST))
        guard_digest = _digest(record.path(MANIFEST))
        control = record.require_manifest()
        lock = control["state"]["lock"]
        phase = lock["flag"]
        verifying = phase == "verification-pending"
        lock["flag"] = "partial-commit"
        progress = lock.pop("progress", {})
        step = 2 * progress.get("verified", 0) + int(progress.get("inFlight") is not None)
        binding = _fingerprint(control)
        if (not isinstance(before, dict) or lock.get("inventoryDigest") != _fingerprint([before, expected])
                or binding != marker.get("lockedManifest") or progress != _journal_progress(binding, step, phase)
                or type(marker.get("lastStep")) is not int or step + int(verifying) - marker["lastStep"] not in (0, 1)
                or marker.get("expectedPublication") != _fingerprint(expected)
                or read_json(original.path(WORK_MARKER)).get("expectedPublication") != _fingerprint(expected)):
            raise WorkbenchError("publication inventory or lock changed")
        files = sorted(rel for rel in expected if rel != MANIFEST and expected[rel] != before.get(rel))
        ordered = [rel for group in commit_groups(files, cycle).values() for rel in group]
        if step > len(ordered) * 2 or (verifying and step != len(ordered) * 2):
            raise WorkbenchError("publication progress exceeds the confirmed inventory")
        attempted = (step + 1) // 2
        verified.update(ordered[:step // 2])
        required = {**before, **{path: expected[path] for path in ordered[:attempted]}}
        actual = _local_files(record)
        if actual != required:
            rel = next(path for path in sorted(actual.keys() | required.keys()) if actual.get(path) != required.get(path))
            raise WorkbenchError(f"{rel}: does not match durable write progress")
        before = {**before, MANIFEST: guard_digest}
        if _digest(record.path(MANIFEST)) != guard_digest:
            raise WorkbenchError("publication lock changed during reconciliation")
        if step % 2:
            rel = ordered[attempted - 1]
            before[MANIFEST] = _checkpoint_publication(record, work, marker, control, before[MANIFEST], step + 1)
            verified.add(rel)
        for index, rel in enumerate(ordered[attempted:], attempted):
            before[MANIFEST] = _checkpoint_publication(record, work, marker, control, before[MANIFEST], 2 * index + 1)
            _write_verified(record, work, rel, before, expected, writer, warnings)
            written.append(rel)
            before[MANIFEST] = _checkpoint_publication(record, work, marker, control, before[MANIFEST], 2 * index + 2)
            verified.add(rel)
        rel = MANIFEST
        payload = {k: v for k, v in expected.items() if k != MANIFEST}
        if not verifying:
            if _local_files(record) != payload:
                raise WorkbenchError("incomplete or changed local inventory before the manifest")
            before[MANIFEST] = _checkpoint_publication(record, work, marker, control, before[MANIFEST],
                                                        len(ordered) * 2, verifying=True, writer=writer)
        if _local_files(record) != payload or _digest(record.path(MANIFEST)) != before[MANIFEST]:
            raise WorkbenchError("incomplete or changed local inventory before the manifest")
        # Only this atomic publication advances the cycle and releases the lock.
        _write_verified(record, work, MANIFEST, before, expected, _durable_replace, warnings)
        written.append(MANIFEST)
        verified.add(MANIFEST)
    except (OSError, WorkbenchError) as exc:
        pending["commit"] = {"status": "partial", "writtenFiles": len(verified), "verified": sorted(verified),
                             "attempts": pending["commit"].get("attempts", 0) + 1, "errors": [str(exc)]}
        original.save_cycle_record(pending)
        raise WorkbenchError(f"partial commit of {cycle}: {exc}. Preserve the snapshot and reconcile the record "
                             "before retrying.", EXIT_PARTIAL, {"written": written,
                             "failed": [{"path": rel, "error": str(exc)}], "cloudVerified": False}) from exc
    try:
        for rel in (MANIFEST, START_HERE, CURRENT_STATUS, BACKLOG, CYCLE_LOG, ICON_VERSION,
                    f"11-Cycle-History/{cycle}/cycle-summary.md", f"11-Cycle-History/{cycle}/delta.md"):
            _write_bytes(original.path(rel), work.path(rel).read_bytes())
        original.save_cycle_record(entry)
    except OSError as exc:
        warnings.append(f"{cycle} committed; local refresh failed: {exc}. Do not republish. "
                        f"Keep {original.root} and {work.root} for comparison and use a fresh work folder next time.")
    else:
        reason = _discard_folder(work.root)
        if reason:
            warnings.append(f"{cycle} committed; the temporary copy {work.root} could not be deleted ({reason}). "
                            "Do not republish: delete that folder.")
    links = [START_HERE, f"11-Cycle-History/{cycle}/cycle-summary.md", BACKLOG]
    return {"status": "committed", "cycle": cycle, "writtenFiles": len(written), "order": written, "warnings": warnings,
            "localVerified": True, "cloudVerified": False, "verifiedFiles": len(verified),
            "maturity": entry["maturityAfter"], "links": [record.path(rel).as_posix() for rel in links],
            "message": f"Cycle {cycle} committed and verified locally, manifest last. Cloud sync is unverified."}


def write_review(project: Project, scope: str, trigger: str | None, version: str,
                 no_longer_detected: list[str] | None = None, *, rechecked: list[str] | None = None,
                 base: Project | None = None) -> dict:
    """Write 08-Reviews/{cycle}/review.json for the next review iteration (at
    most three after the newest source, §18.7). `noLongerDetected` lists the open findings the
    re-review no longer raises: the deterministic ones the helper finds, plus the
    judgement findings the reviewer names. The reviewer doesn't resolve them; the
    orchestrator settles them afterwards (`finding settle`). The outcome and the
    routes already leave out the non-blocking ones."""
    cycle = project.current_cycle()
    old = _review_for_preparation(project, cycle)
    previous = int(old.get("iteration", 0))
    most = review_limit(project)
    if previous >= most:
        raise WorkbenchError(f"{cycle} already used {most} review iterations: carry the remaining "
                             "findings forward and surface them in the meeting pack")
    if (_round_folder(project, cycle, previous + 1).exists()
            and not _can_retry_review(project, cycle, previous + 1)):
        raise WorkbenchError("review archive already exists; restore the recorded review instead of resetting it")
    open_ids = {f["id"] for f in open_findings(project)}
    still = reading(project)
    closed = [f"{key}={','.join(sorted(set(re.findall(ITEM_ID, why)) - {key}))}" for key, why in still["correct"].items()
              if key in open_ids and why.startswith("closed: ")
              and not any(re.match(rf"\s*{key}\b", str(entry)) for entry in no_longer_detected or [])]
    refs: dict[str, list[str]] = {}
    named: list[str] = []
    for entry in [*(no_longer_detected or []), *closed]:
        finding_id, _, tail = str(entry).partition("=")
        finding_id = finding_id.strip()
        named.append(finding_id)
        if tail:
            refs[finding_id] = [r.strip() for r in re.split(r"[,\s]+", tail) if r.strip()]
    unknown = [i for i in named if i not in open_ids]
    if unknown:
        raise WorkbenchError(f"not open findings: {', '.join(unknown)}", EXIT_USAGE)
    for finding_id in named:
        finding = project.item(finding_id) or {}
        if finding.get("origin") == "deterministic":
            continue
        given = refs.get(finding_id, [])
        if not given:
            raise WorkbenchError(f"{finding_id} is a judgement finding: name what resolved it "
                                 f"(--no-longer-detected {finding_id}=Q-###,EVD-###), so nothing is hidden "
                                 "(design v3.1)", EXIT_USAGE)
        missing = [r for r in given if r != BRIEF and not _current_page(project, r) and not project.item(r)]
        if missing:
            raise WorkbenchError(f"{finding_id}: unknown resolving IDs {', '.join(missing)}", EXIT_USAGE)
        # The meeting folder may have a new name since the finding was written: keep the finding's own spelling.
        own = {_pack_ref(r): r for r in finding.get("affectedArtifacts", []) + finding.get("evidence", [])}
        refs[finding_id] = [own.get(_pack_ref(r), r) for r in given]
    if left := [key for key in [*still["read"], *still["correct"]] if key not in named]:
        raise WorkbenchError("read every text in `review checks` against what is new and record the result; correct what "
                             "is no longer right", EXIT_FAIL, left)
    path = project.path(f"{REVIEWS_DIR}/{cycle}/review.json")
    marker = read_json(project.root / WORK_MARKER) if project.exists(WORK_MARKER) else {}
    current_entry = project.cycle_record(cycle) or {}
    if max(current_entry.get("reviewIterations", 0), marker.get("reviewFloor", 0)) > previous:
        raise WorkbenchError("missing previous review; restore the history, never reset the round count")
    if previous:
        _verify_rounds(project, old, preparing=True)
    if base is None and marker.get("record"):
        base = Project(marker["record"])
    if base and base.exists(MANIFEST):
        _check_names(base, project)
    _add_test_note(project)
    if previous == most - 1:
        if not base:
            raise WorkbenchError("provide --record with the actual base before spending the last review")
        _preflight(base, project, cycle, before_review=True)
    if version != skill_versions()["arch-review"]:
        raise WorkbenchError("reviewer version must match the current build")
    prior = old.get("priorReviews", []) + [{k: v for k, v in old.items() if k != "priorReviews"}] if old else []
    required = _rechecks(project, prior)
    if set(rechecked or []) != set(required):
        raise WorkbenchError("recheck changed settlement evidence and name each verified finding with --rechecked",
                             EXIT_FAIL, required)
    raised = {fid for r in prior for fid in r["findings"]}
    gone = sorted((set(undetected_findings(project)) & raised) | set(named), key=id_number)
    settling = {i for i in gone if (project.item(i) or {}).get("severity") != "blocking"}
    iteration = previous + 1
    outcome = review_outcome(project, iteration, settling)
    findings = [f for f in open_findings(project) if f["id"] not in settling]
    counts = {s: sum(f.get("severity") == s for f in findings) for s in ("blocking", "major", "minor", "observation")}
    limit = iteration >= most
    routable = [f for f in findings if f.get("severity") in ROUTABLE_SEVERITIES]
    hits = {_finding_key(f) for f in deterministic_checks(project)}
    excluded = path.with_name("exclusions.json")
    tracked = {r for f in project.items("F") if f.get("origin") != "deterministic"
               and (f["id"] in open_ids or f["id"] in raised) for r in _finding_inputs(project, f)}
    if not previous:
        tracked.update(ref for f in findings if f.get("origin") == "deterministic" and f.get("checkId") == "QQ-01"
                       for ref in f["evidence"])
    tracked.update(r for values in refs.values() for r in values)
    tracked.update(ref for revision in prior for values in revision.get("resolutionRefs", {}).values() for ref in values)
    contents = {r: _resolution_content(project, r) for r in sorted(tracked)}
    record = {
        "reviewedInputs": _review_inputs(project),
        "findingDigests": {f["id"]: _fingerprint(_reviewed_finding(f)) for f in findings if f["severity"] == "blocking"},
        "priorReviews": prior, "items": {r: _fingerprint(content) for r, content in contents.items()},
        "fieldDigests": {r: {k: _fingerprint(v) for k, v in content.items()} for r, content in contents.items()},
        "rechecked": sorted(required),
        "detected": {f["id"]: _candidate_id(f) for f in findings if f.get("origin") == "deterministic"
                     and _finding_key(f) in hits},
        "exclusions": read_json(excluded) if excluded.exists() else {},
        "cycle": cycle, "iteration": iteration, "scope": scope, "trigger": trigger, "reviewedAt": iso(now_utc()),
        "outcome": outcome["outcome"], "findings": [f["id"] for f in findings],
        "newFindings": [f["id"] for f in findings if f.get("firstSeen") == cycle],
        "reopenedFindings": [f["id"] for f in findings if any("reopened" in h.get("change", "")
                                                              and h.get("cycle") == cycle
                                                              for h in f.get("history", []))],
        "noLongerDetected": gone, "resolutionRefs": refs,
        "carriedForward": [f["id"] for f in routable] if limit else [],
        "routes": [] if limit and not outcome["outcome"] == "return-to-stage" else
        [{"finding": r["finding"], "to": r["to"][0]} for r in route_plan(project, settling)["routes"]],
        "counts": counts, "reviewer": {"skill": "arch-review", "version": version},
        "previousOutcomes": (old.get("previousOutcomes", []) + [old.get("outcome")]) if old else []}
    if "reviewFloor" in marker:
        record["stagingId"] = marker["workId"]
    errors = schemas().validate(record, "finding", "review")
    if errors:
        raise WorkbenchError("review.json doesn't match its schema", EXIT_USAGE, errors)
    if not previous and current_entry.get("baseCycle") not in (None, "C000"):
        if base is None and marker.get("record"):
            base = Project(marker["record"])
        if not base:
            raise WorkbenchError("provide --record with the original follow-up base before the first review")
        _check_baseline(base, project, record)
    for fid in gone:
        _check_resolution(project, record, fid, hits)
    _check_settlements(project, prior + [record], hits)
    write_json(path, record)
    return {**record, "limit": most, "reason": outcome["reason"]}


def record_envelope(project: Project, envelope: dict, check: dict) -> dict:
    """Store a checked envelope in the cycle record (audit) and add the skill run.
    Only envelopes that passed the check are stored: a stored envelope is
    validated again at commit, and its file name comes from a known skill name."""
    if not check["ok"]:
        raise WorkbenchError("the envelope didn't pass the check, so it isn't stored; fix it and check it again",
                             EXIT_FAIL, check["problems"])
    cycle = project.open_cycle()
    if not cycle:
        raise WorkbenchError("no open cycle in this tree")
    folder = project.path(f"11-Cycle-History/{cycle}/envelopes")
    folder.mkdir(parents=True, exist_ok=True)
    number = len(list(folder.glob("*.json"))) + 1
    skill = envelope.get("skill") if envelope.get("skill") in SKILLS else "unknown"
    entry = project.cycle_record(cycle) or {}
    if skill == "arch-review" and envelope["status"] == "ok":
        _add_test_note(project)
        receipt = _review_receipt(project, cycle, envelope)
        archive = _round_folder(project, cycle, receipt["iteration"])
        if entry["reviewIterations"] >= receipt["iteration"]:
            raise WorkbenchError("already recorded this review; preserve its receipt")
        for name, key in (("review.json", "review"), ("review-report.md", "report")):
            source = project.path(f"{REVIEWS_DIR}/{cycle}/{name}")
            target = archive / name
            exists = target.exists()
            if not exists or _digest(target) != receipt[key]:
                if exists and not _can_retry_review(project, cycle, receipt["iteration"]):
                    raise WorkbenchError("preserve archived review evidence; never replace a logged round")
                _write_bytes(target, source.read_bytes())
            if _digest(target) != receipt[key]:
                raise WorkbenchError("review changed while recording; restore the reviewed files")
        entry["reviewIterations"] = receipt["iteration"]
        envelope = {**envelope, "reviewReceipt": receipt}
    target = folder / f"{number:02d}-{skill}.json"
    if target.exists():
        raise WorkbenchError("envelope sequence has a gap; restore the original history")
    write_json(target, envelope)
    result = envelope.get("status") if check["ok"] else "failed"
    entry.setdefault("skillsRun", []).append({"skill": envelope.get("skill"), "version": envelope.get("version"),
                                              "result": result, "summary": envelope.get("summary")})
    entry.setdefault("artifactsChanged", [])
    for change in envelope.get("stateChanges", []):
        if change.get("entity") not in entry["artifactsChanged"]:
            entry["artifactsChanged"].append(change["entity"])
    project.save_cycle_record(entry)
    return {"stored": target.relative_to(project.root).as_posix(), "result": result}


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------

def _load_input(value: str) -> object:
    text = sys.stdin.read() if value == "-" else Path(value).read_text(encoding="utf-8")
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise WorkbenchError(f"input isn't valid JSON: {exc}", EXIT_USAGE) from exc


def _project(args: argparse.Namespace) -> Project:
    return Project(args.root, args.mapping_evidence)


def cmd_init(args: argparse.Namespace) -> int:
    emit(init_project(Path(args.root), args))
    return EXIT_OK


def _clean_folder(value: str) -> str | None:
    """A folder address that is safe to repeat, or None."""
    try:
        return _folder_url(value)
    except WorkbenchError:
        return None


def _match_destination(manifest: dict, folder: str | None, args: argparse.Namespace) -> None:
    """Name both sides of a mismatch, but never repeat an address that isn't clean."""
    test, record_id = manifest["project"].get("testRecord", False), _identity(manifest)["recordId"]
    if args.record_id is not None and args.record_id != record_id:
        wanted = args.record_id if re.fullmatch(r"[0-9a-f]{32}", args.record_id) else "not a valid record ID"
        raise WorkbenchError("record identity mismatch; reopen the original folder and check its record ID",
                             EXIT_LOCKED, {"expected": wanted, "actual": record_id})
    if args.sharepoint_url is None:
        return
    wanted = _folder_url(args.sharepoint_url)
    if folder is None:
        raise WorkbenchError("this test record has no web location; open its recorded local folder and leave out "
                             "the web address", EXIT_LOCKED, {"expected": wanted, "actual": "local test folder"})
    if wanted != folder:
        raise WorkbenchError("folder mismatch; select the record's own "
                             + ("test location" if test else "shared location") + " and check again",
                             EXIT_LOCKED, {"expected": wanted, "actual": folder})


def cmd_destination(args: argparse.Namespace) -> int:
    project = _project(args)
    try:
        manifest = project.require_manifest()
        recovery = _recovery_state(manifest)
        if recovery:
            emit(recovery)
            return EXIT_OK
        terminal = _terminal_publication_status(project, manifest)
        if terminal and terminal["state"] != "terminal-verified":
            emit(terminal)
            return EXIT_OK
        recorded_url = manifest["locations"].get("sharepointRoot") or ""
        if not manifest["project"].get("testRecord") and _personal_address(recorded_url):
            raise WorkbenchError("a real record can't be in personal storage; open the original group-owned library "
                                 "folder with its owner", EXIT_ONBOARDING,
                                 {"expected": "group-owned library folder",
                                  "actual": _clean_folder(recorded_url) or "personal storage"})
        capability = _mapping_access(project, manifest, inspect_tree=True)
        identity = _identity(manifest)
        current = manifest["state"]["currentCycle"]
        entry = project.cycle_record(current) or {}
        context = [START_HERE, CURRENT_STATUS, BRIEF, CONTEXT_SUMMARY, BACKLOG,
                   f"11-Cycle-History/{current}/cycle-summary.md"]
        if (project.exists(WORK_MARKER) or entry.get("id") != current
                or (entry.get("commit") or {}).get("status") != "committed"
                or any(not project.path(rel).is_file() for rel in (*REGISTERS, *context))):
            raise WorkbenchError("incomplete record or private working copy", EXIT_ONBOARDING)
        readiness = evaluate_readiness(project, manifest)
        lock = lock_status(project)
    except (WorkbenchError, OSError, UnicodeError) as exc:
        details = getattr(exc, "details", None)
        if isinstance(details, dict) and "expected" in details:
            raise
        raise WorkbenchError("cannot open a complete record; verify the exact Architecture folder, "
                             "--mapping-evidence and R5/R6; use "
                             "diagnose or recover from backup, never reinitialize", EXIT_ONBOARDING) from exc
    test = manifest["project"].get("testRecord", False)
    folder = _clean_folder(recorded_url) if test else _folder_url(recorded_url)
    _match_destination(manifest, folder, args)
    if not test and any(c["id"] == "R5" for c in readiness["blocking"]):
        raise WorkbenchError("verify the group-owned library; personal folders are for tests only", EXIT_ONBOARDING)
    access = "read-only"
    if lock["heldBy"] or lock["flag"]:
        action = "Check the existing lock with the owner; do not start a second writer."
    elif readiness["blocking"] or manifest["state"]["readiness"] == "not-ready":
        action = "Resolve readiness checks with the owner before starting."
    elif not test and (not args.sharepoint_url or not any(c["id"] == "R6" and c["result"] == "pass"
                                                          for c in readiness["checks"])):
        action = "Match the current mapping to the original shared folder before writing."
    elif args.access != "write" or capability == "read" or not os.access(project.root, os.W_OK):
        action = "Read the saved context; use private output only if requested."
    else:
        access = "local-write-candidate"
        action = "Check current sync and single-writer ownership before starting a cycle."
    emit({**identity, "folder": folder, "location": "test" if test else "shared-library", "testRecord": test,
          "currentCycle": current, "access": access,
          "provisionalEvidence": entry.get("provisionalEvidence"),
          "cloudVerified": False, "context": context, "next": action})
    return EXIT_OK


def cmd_diagnose(args: argparse.Namespace) -> int:
    project = _project(args)
    files = [rel for rel in (*REGISTERS, START_HERE, BRIEF) if project.exists(rel)]
    try:
        manifest = project.require_manifest()
    except WorkbenchError as exc:
        emit({"state": "recovery-required", "problem": str(exc), "existing": files,
              "next": "Verify the project path and restore the matching manifest from backup. Never reinitialize."})
        return EXIT_ONBOARDING
    emit(_recovery_state(manifest) or {"state": "readable", "project": manifest["project"], "lock": lock_status(project),
          "workspaceVerified": _workspace_verified(manifest), "readiness": evaluate_readiness(project, manifest)})
    return EXIT_OK


def cmd_readiness(args: argparse.Namespace) -> int:
    project = _project(args)
    with _local_writer(project) if args.write else nullcontext():
        return _readiness(project, args)


def _setup_saved(project: Project) -> None:
    manifest = project.require_manifest()
    if manifest["onboarding"].pop("savePending", None):
        project.save_manifest(manifest)


def _readiness(project: Project, args: argparse.Namespace) -> int:
    result = _evaluate_readiness(project, args)
    if args.write and not result["blocking"] and _real_pc_path(project.root):
        _setup_saved(project)  # The helper wrote the shared folder directly, so there is no upload to save.
    emit(result)
    return EXIT_OK if result["readiness"] != "not-ready" else EXIT_FAIL


def _evaluate_readiness(project: Project, args: argparse.Namespace) -> dict:
    manifest = project.require_manifest() if not args.attest else project.manifest()
    if manifest is None:
        raise WorkbenchError("no manifest", EXIT_ONBOARDING)
    if args.write:
        _guard_record(project, manifest)
    _mapping_access(project, manifest, user=args.by or None, write=args.write,
                    onboarding=bool(args.attest), inspect_tree=True)
    attestations = manifest.setdefault("onboarding", {}).setdefault("attestations", {})
    for pair in args.attest or []:
        check, _, value = pair.partition("=")
        result, _, note = value.partition(":")
        if check not in ("R5", "R6", "R7", "R8") or result not in ("pass", "fail", "exception"):
            raise WorkbenchError("attest R5, R6, R7 or R8 as pass, fail, or exception[:note]", EXIT_USAGE)
        attestations[check] = {"result": result, "by": args.by or "unknown", "at": iso(now_utc()), "note": note}
        if check in ("R5", "R6") and result == "pass" and not manifest["project"].get("testRecord"):
            if not is_named_person(args.by):
                raise WorkbenchError("R5/R6 require a named verifier", EXIT_ONBOARDING)
            attestations[check].update(recordId=_identity(manifest)["recordId"],
                                       sharepointRoot=_group_folder(manifest["locations"]["sharepointRoot"]))
        if check == "R8" and result == "pass":
            if not (is_named_person(args.by) and note.strip() and manifest["locations"].get("workspace")):
                raise WorkbenchError("R8 needs the intended workspace, named verifier and evidence of the association")
            attestations[check].update(workspace=manifest["locations"]["workspace"],
                                       recordId=_identity(manifest)["recordId"])
    if args.no_material_yet:
        manifest["onboarding"]["noMaterialYet"] = True
    result = evaluate_readiness(project, manifest)
    if args.write:
        if not manifest["project"].get("recordId"):
            if project.open_cycle() or manifest["state"]["lock"].get("heldBy") or project.exists(WORK_MARKER):
                raise WorkbenchError("finish or recover the legacy cycle before binding the idle record")
            manifest["project"]["recordId"] = uuid.uuid4().hex
        manifest["state"]["readiness"] = result["readiness"]
        manifest["onboarding"]["readinessChecks"] = result["checks"]
        manifest["onboarding"]["evaluatedAt"] = iso(now_utc())
        project.save_manifest(manifest, onboarding=bool(args.attest))
        single = next((c for c in result["checks"] if c["id"] == "R4" and c["result"] == "exception"), None)
        if single and not any("single owner" in r.get("description", "").lower() for r in project.items("RSK")):
            result["risk"] = _add_item(project, "RSK", {
                "description": "Single owner: no secondary owner for the architecture (readiness R4)",
                "likelihood": "medium", "impact": "medium", "mitigation": "Name a secondary owner",
                "owner": manifest["people"]["primaryOwner"], "status": "open"}, project.current_cycle())
        render_all(project)
    return result


def cmd_validate(args: argparse.Namespace) -> int:
    result = validate_tree(_project(args), [Path(f) for f in args.files])
    emit(result)
    return EXIT_OK if result["ok"] else EXIT_FAIL


def cmd_lint(args: argparse.Namespace) -> int:
    project = _project(args)
    result = lint_tree(project)
    marker = read_json(project.root / WORK_MARKER) if project.exists(WORK_MARKER) else {}
    if marker.get("record") and (record := Project(marker["record"])).exists(MANIFEST):
        for key, found in zip(("problems", "warnings"), _name_problems(record, project)):
            result[key] += found
        result["ok"] = not result["problems"]
    emit(result)
    return EXIT_OK if result["ok"] else EXIT_FAIL


def cmd_next_id(args: argparse.Namespace) -> int:
    print(next_id(_project(args), args.prefix))
    return EXIT_OK


def _add_items(project: Project, prefix: str, items: list) -> list:
    together = _saved_together(project, PREFIX_REGISTER["SRC"]) if prefix == "SRC" and items else nullcontext()
    with together:
        return [add_item_with_rules(project, prefix, item) for item in items]


def cmd_add(args: argparse.Namespace) -> int:
    data = _load_input(args.file)
    project = _project(args)
    project.require_manifest()
    items = data if isinstance(data, list) else [data]
    results = _add_items(project, args.prefix, items)
    if args.prefix == "SRC" and project.open_cycle() and review_iterations(project):
        cycle = project.current_cycle()
        text = (f"Say this before recording CP1: {cycle} goes on with its answers and approvals. The review is repeated, "
                f"because it doesn't know this source. If the files were uploaded already, delete {DRAFTS_DIR}/{cycle} "
                "first. Then prepare and upload them again.")
        results = [{**item, "next": text} if project.item(item["id"])["type"] != "web-public" else item
                   for item in results]
    emit(results if isinstance(data, list) else results[0])
    return EXIT_OK


def cmd_research(args: argparse.Namespace) -> int:
    """Check manually selected public terms locally. Never access a search provider here."""
    manifest = _project(args).require_manifest()
    if "web-public" not in manifest["governance"]["allowedSourceTypes"]:
        raise WorkbenchError("public research is disabled for this project")
    project, people = manifest["project"], manifest["people"]
    names = [project["customer"], people["primaryOwner"], people.get("secondaryOwner"), *people["deciders"],
             *people.get("reviewers", []), *(s.get("name") for s in people.get("customerStakeholders", []))]
    names = [n for n in names if not _is_test_agent(n)]  # "Agent" is also a word of many product names.
    private = [project["name"], project["initiative"], project["id"], project.get("recordId"),
               manifest["locations"].get("workspace"), *names]
    query = f"{args.product} {args.capability}"
    words = set(re.findall(r"\w+", query.casefold()))
    name_words = {w for name in names if name for w in re.findall(r"\w+", name.casefold()) if len(w) >= 3}
    if (not all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 +.-]{0,79}", term) for term in (args.product, args.capability))
            or re.search(r"\S\.[A-Za-z]|\d{6}|[A-Za-z0-9]{32}", query)
            or any(re.search(rf"(?<!\w){re.escape(value.casefold())}(?!\w)", query.casefold())
                   for value in private if value)
            or words & name_words):
        raise WorkbenchError("unsafe or project-specific terms; omit the search and record an unresolved gap")
    emit({"query": query, "searched": False, "next": "Verify every term is public before using approved web search."})
    return EXIT_OK


def cmd_assess(args: argparse.Namespace) -> int:
    project = _project(args)
    result = select_mode(project)
    if args.handoff:
        cycle = project.open_cycle()
        if not cycle or not project.exists(WORK_MARKER):
            raise WorkbenchError("record the post-discovery handoff in an open working copy")
        entry = project.cycle_record(cycle)
        if _new_decision_points(project, cycle):
            raise WorkbenchError("the handoff can't change after this cycle created decision points")
        if entry.get("handoff"):
            _compatible_build(entry)
        if not entry.get("handoff") or _handoff_outdated(project, entry):
            entry.update(mode=result["mode"], sparse=result["sparse"], handoff=True, handoffAt=iso(now_utc()))
            if not result["sparse"]:
                entry.pop("provisionalEvidence", None)
            project.save_cycle_record(entry)
    if project.manifest() is not None:
        result["maturityDetail"] = compute_maturity(project)
        result["allowedDepth"] = {t: level_str(a) if (a := allowed_level(project, t, bool(result.get("sparse"))))
                                  is not None else "closed" for t in project.depth_map()}
        result["cycle"] = project.current_cycle()
    emit(result)
    return EXIT_OK if result["mode"] != "onboarding" else EXIT_ONBOARDING


def cmd_depth(args: argparse.Namespace) -> int:
    applies = None if args.applies is None else args.applies == "yes"
    emit(set_depth(_project(args), args.topic, args.level, applies, args.basis or [], args.note))
    return EXIT_OK


def cmd_question(args: argparse.Namespace) -> int:
    project = _project(args)
    if args.evidence and (args.action != "answer" or args.by or args.text is not None or args.response_source
                          or args.classification or args.record_assumption or args.skip or args.defer_owner
                          or args.defer_until):
        raise WorkbenchError("--evidence takes author and words from the statement: use it only with "
                             "`question answer --id --choice`", EXIT_USAGE)
    args.by = args.by or (TEST_AGENT if _is_test_project(project) else "user")
    if args.action == "answer" and not args.skip and args.choice is None:
        if (args.text or "").strip().casefold() == "skip":
            args.skip, args.text = True, None
        elif args.defer_owner and args.defer_until:
            args.choice = 1
        else:
            raise WorkbenchError("no response recorded; keep the same card pending until an explicit "
                                 "--choice or --skip arrives", EXIT_USAGE)
    if args.skip and (args.action != "answer" or args.choice is not None or args.text is not None
                      or args.classification or args.from_request or args.record_assumption
                      or args.defer_owner or args.defer_until):
        raise WorkbenchError("--skip is a standalone response to a pending question", EXIT_USAGE)
    if args.action == "add":
        return cmd_add(argparse.Namespace(root=args.root, prefix="Q", file=args.file,
                                          mapping_evidence=args.mapping_evidence))
    if args.known and args.action not in ("start", "next"):
        raise WorkbenchError("--known belongs to `question start` and `question next`", EXIT_USAGE)
    if args.action == "next":
        if args.known:
            _add_known(project, args.known)
        emit(next_batch(project, args.limit, args.include_non_blocking))
        return EXIT_OK
    if args.action == "budget":
        emit(question_budget(project))
        return EXIT_OK
    if args.action == "summary":
        emit(round_summary(project, args.access) if args.upload_to is None else upload_card(project, args.upload_to))
        return EXIT_OK
    if args.action in ("start", "continue"):
        scope = None
        if args.action == "start":
            if not args.decision:
                raise WorkbenchError("say with --decision which technologies the round is about: "
                                     f"{', '.join(DECIDING_FACTS)}, or none", EXIT_USAGE)
            scope = _round_scope(project, args.decision, args.known)
        elif args.decision:
            raise WorkbenchError("--decision belongs to `question start`", EXIT_USAGE)
        result = technical_round(project, args.action, args.by, args.round_size, scope)
        if scope and scope["known"]:
            _withdraw_known(project, scope["known"], result["cycle"])
            result = question_budget(project)
        emit(result)
        return EXIT_OK
    if args.action == "reopen":
        emit(reopen_gate(project, args.id or ""))
        return EXIT_OK
    if args.action == "follow-up":
        emit(link_follow_up(project, args.id or "", args.follow_up or ""))
        return EXIT_OK
    if args.action == "stop":
        if not args.reason:
            raise WorkbenchError(f"stop needs --reason ({', '.join(STOP_REASONS)})", EXIT_USAGE)
        emit(stop_clarification(project, args.reason, args.by, args.text))
        return EXIT_OK
    question = project.item(args.id or "")
    if question is None:
        raise WorkbenchError(f"unknown question {args.id}", EXIT_USAGE)
    if args.skip and question.get("status") not in ("asked", "explained"):
        raise WorkbenchError("Skip requires the currently pending card")
    if args.action == "card":
        mode = select_mode(project)
        if question.get("status") == "open":
            reason = depth_check(project, question, bool(mode.get("sparse")))
            if reason and question["id"] not in question_budget(project)["deciding"]:
                raise WorkbenchError(f"don't ask {question['id']} yet: {reason} (depth gating, CT-07)")
        if args.mark_asked:
            mark_asked(project, question["id"], args.person_requested)
            question = project.item(question["id"])
        emit(render_card(project, question, args.format),
             "json" if args.format in ("json", "native") else "text")
        return EXIT_OK
    if args.action == "defer":
        if not (args.defer_owner and args.defer_until):
            raise WorkbenchError("deferring needs --owner and --until", EXIT_USAGE)
        emit(defer_question(project, question["id"], args.defer_owner, args.defer_until, args.by))
        if args.render:
            render_all(project)
        return EXIT_OK
    deferral = (args.defer_owner, args.defer_until) if args.defer_owner or args.defer_until else None
    if deferral and not all(deferral):
        raise WorkbenchError("deferring needs --defer-owner and --defer-until", EXIT_USAGE)
    if args.choice in CONTENT_CHOICES and not args.response_source and not args.evidence:
        raise WorkbenchError("say who gave the answer with --response-source "
                             "human, delegated or scripted", EXIT_USAGE)
    emit(apply_answer(project, question["id"], args.choice, args.text, args.by, args.classification,
                      args.record_assumption, args.impact, args.role, args.meeting, deferral, args.from_request,
                      args.response_source, evidence=args.evidence))
    if args.render:
        render_all(project)
    return EXIT_OK


def cmd_option(args: argparse.Namespace) -> int:
    project = _project(args)
    if args.action == "text":
        points = [dp for dp in project.items("DP") if args.dp in (None, dp["id"])]
        if args.dp and not points:
            raise WorkbenchError("unknown decision point", EXIT_USAGE)
        texts = [shown_decision(project, dp) if args.dp else f"{dp['id']} {dp['title']}\n\n{shown_decision(project, dp)}"
                 for dp in points]
        texts += [] if args.dp else undecided_text(project)
        emit("\n\n".join(texts) or "Nothing is decided yet.", "text")
        return EXIT_OK
    if not args.dp:
        raise WorkbenchError("name the decision point with --dp", EXIT_USAGE)
    if args.action == "recommendation":
        dp = project.item(args.dp)
        if not dp or prefix_of(args.dp) != "DP":
            raise WorkbenchError("unknown decision point", EXIT_USAGE)
        emit(_recommendation_section(project, dp, True) if args.write else recommendation_text(project, dp), "text")
    elif args.reason is not None:
        if args.by:
            raise WorkbenchError("--reason records a decision of the Workbench; leave out --by", EXIT_USAGE)
        emit(decide_technology(project, args.dp, args.option, args.reason, objection=args.objection,
                               objection_by=args.objection_by, facts=args.fact))
    elif args.objection is not None or args.objection_by is not None:
        raise WorkbenchError("an objection needs its outcome: add --option and --reason, without --by", EXIT_USAGE)
    else:
        emit(select_option(project, args.dp, args.option, args.by))
    return EXIT_OK


def cmd_adr(args: argparse.Namespace) -> int:
    emit(accept_adr(_project(args), args.id, args.by, args.on))
    return EXIT_OK


def cmd_route(args: argparse.Namespace) -> int:
    if args.type:
        emit(route_for(args.type))
        return EXIT_OK
    if not args.root:
        emit({t: route_for(t) for t in ROUTES})
        return EXIT_OK
    emit(route_plan(_project(args)))
    return EXIT_OK


def cmd_review(args: argparse.Namespace) -> int:
    project = _project(args)
    project.require_manifest()
    if args.action == "changes":
        path = project.path(f"{REVIEWS_DIR}/{project.current_cycle()}/review.json")
        review = read_json(path) if path.is_file() else {}
        emit({"affected": review_changes(project),
              "recheckRequired": sorted(_rechecks(project, review.get("priorReviews", []) + [review]))})
        return EXIT_OK
    if args.action == "checks":
        found = deterministic_checks(project)
        result: dict = {"candidates": [{**f, "candidateId": _candidate_id(f)} for f in found],
                        **reading(project, _load_input(args.results) if args.results else None)}
        if args.write:
            result["recorded"] = record_checks(project, found, args.exclude)
        emit(result)
        return EXIT_OK
    if args.write:
        emit(write_review(project, args.scope, args.trigger, args.version, args.no_longer_detected or None,
                          rechecked=args.rechecked, base=Project(args.record, args.mapping_evidence) if args.record else None))
    else:
        emit(review_outcome(project))
    return EXIT_OK


def cmd_finding(args: argparse.Namespace) -> int:
    project = _project(args)
    if args.action == "settle":
        result = settle_findings(project)
        if result.get("resolved"):
            render_all(project)
        emit(result)
        return EXIT_OK
    if not (args.id and args.disposition and args.by):
        raise WorkbenchError("dispose needs --id, --disposition, and --by", EXIT_USAGE)
    emit(dispose_finding(project, args.id, args.disposition, args.by, args.note, args.ref, args.owner,
                         args.until))
    return EXIT_OK


def cmd_envelope(args: argparse.Namespace) -> int:
    project = _project(args)
    envelope = _load_input(args.file)
    result = check_envelope(project, envelope)
    if result["ok"]:
        # Only here: a stored result can't be corrected any more.
        names = _Names(project)
        result["problems"] = names.problems("summary", envelope.get("summary") or "")
        result["warnings"] += names.unsure
        result["ok"] = not result["problems"]
    if args.record and isinstance(envelope, dict):
        if result["ok"]:
            result["recorded"] = record_envelope(project, envelope, result)
        else:
            result["recorded"] = None
            result["note"] = "not stored: stop this branch, fix or retry the sub-skill, and check its envelope again"
    emit(result)
    return EXIT_OK if result["ok"] else EXIT_FAIL


def cmd_gate(args: argparse.Namespace) -> int:
    project = _project(args)
    if args.kind == "spike":
        result = spike_gate(project, args.id)
    else:
        demo = project.item(args.id)
        if demo is None:
            raise WorkbenchError(f"unknown demo {args.id}", EXIT_USAGE)
        result = demo_gate(project, demo, args.stage)
    emit(result)
    return EXIT_OK if result["allowed"] else EXIT_FAIL


def cmd_approve(args: argparse.Namespace) -> int:
    project = _project(args)
    entry = record_approval(project, args.checkpoint, args.by, args.decision, args.ref or [], args.basis,
                            args.quote, scope=OFFICIAL_DOCS if args.official_docs else None)
    if _is_test_project(project):
        stamp = {key: entry[key] for key in ("by", "at", "cycle")}
        if args.checkpoint == "CP1" and args.basis != "prior-decision" and _includes(args.decision):
            changed = False
            for ref in entry["refs"]:
                source = project.item(ref)
                if not source.get("includedBy") or source["status"] == "proposed":
                    source["includedBy"] = stamp
                    changed = True
            if changed:
                project.save_register(PREFIX_REGISTER["SRC"])
        elif args.decision.lower() in OPTIONAL_DECISIONS.get(args.checkpoint, ()):
            field = {"CP4": "approval", "CP7a": "storyboardApproval", "CP7b": "finalApproval"}[args.checkpoint]
            ref = entry["refs"][0]
            project.item(ref)[field] = stamp
            project.save_register(PREFIX_REGISTER[prefix_of(ref)])
    emit(entry)
    return EXIT_OK


def cmd_lock(args: argparse.Namespace) -> int:
    record = Project(args.record, args.mapping_evidence)
    if args.action == "status":
        emit(lock_status(record))
    elif args.action == "acquire":
        emit(acquire_lock(record, args.user, args.take_over))
    else:
        emit(release_lock(record, args.user, args.force))
    return EXIT_OK


def _work_dir(args: argparse.Namespace) -> Path:
    if args.work:
        return Path(args.work)
    record = Path(args.record).resolve()
    return record.parent / f"{record.name}-work"


def mediated_path_key(rel: str) -> str:
    """Use a portable collision key, even on case-sensitive rehearsal hosts."""
    for part in rel.split("/"):
        if (not part or part != part.strip() or part.startswith(".") or part.endswith((".", ".tmp-workbench"))
                or re.search(r'[\\:*?"<>|\x00-\x1f]', part)
                or re.fullmatch(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", part, re.I)):
            raise WorkbenchError("unsafe or temporary path in mediated inventory")
    return unicodedata.normalize("NFC", rel).casefold()


def _mediated_inventory(root: Path, *, working: bool = False) -> tuple[list[str], dict[str, dict]]:
    folders, files, seen = [], {}, set()
    pending = [root]
    try:
        while pending:
            path = pending.pop()
            if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
                raise WorkbenchError("linked content in mediated inventory")
            if path != root:
                rel = path.relative_to(root).as_posix()
                if working and rel == WORK_MARKER and path.is_file() and path.stat().st_nlink == 1:
                    continue
                key = mediated_path_key(rel)
                if key in seen:
                    raise WorkbenchError("colliding paths in mediated inventory")
                seen.add(key)
                if path.is_file():
                    info = path.stat()
                    if info.st_nlink != 1:
                        raise WorkbenchError("linked content in mediated inventory")
                    files[rel] = {"bytes": info.st_size, "sha256": _digest(path)}
                    continue
                folders.append(rel)
            if not path.is_dir():
                raise WorkbenchError("expected a regular file or directory in mediated inventory")
            pending.extend(path.iterdir())
    except OSError as exc:
        raise WorkbenchError("cannot read the complete mediated inventory") from exc
    return sorted(folders), files


def _check_mediated_target(target: dict) -> None:
    if (not isinstance(target, dict)
            or not all(isinstance(target.get(k), str) and target[k].strip()
                       for k in ("driveId", "folderId", "revision"))
            or not all(target.get(k) is True for k in ("private", "exclusive", "complete"))
            or not isinstance(target.get("items"), list)):
        raise WorkbenchError("expected an identified private target with exclusive ownership and complete inventory")


def _mediated_entries(folders: list[str], files: dict[str, dict], cycle: str, prior: dict) -> list[dict]:
    entries = [{"path": rel, "group": "folders", "condition": "absent"} for rel in folders if rel not in prior]
    changed = [rel for rel in sorted(files) if files[rel]["sha256"] != prior.get(rel, {}).get("sha256")]
    for group, paths in commit_groups(changed, cycle).items():
        for rel in paths:
            old = prior.get(rel)
            condition = {"itemId": old["itemId"], "version": old["version"]} if old else "absent"
            entries.append({"path": rel, "group": group, "condition": condition, **files[rel]})
    return entries


def _mediated_request(request: dict) -> dict:
    return {"status": "rehearsal-only", "cloudVerified": False, "binding": _fingerprint(request), **request}


def prepare_mediated_onboarding(project: Project, target: dict) -> dict:
    """Bind a synthetic C000 candidate to an empty test target. Never authorizes a write."""
    _check_mediated_target(target)
    if target["items"] or not is_named_person(target.get("onboardingBy")):
        raise WorkbenchError("expected an authorized, private, exclusively held and completely empty test target")
    project = Project(project.root)
    folders, files = _mediated_inventory(project.root)
    required = {MANIFEST, START_HERE, CURRENT_STATUS, BRIEF, RACI, CONTEXT_SUMMARY, QAS_MD, BACKLOG,
                ICON_VERSION, *REGISTERS, "11-Cycle-History/C000/cycle.json",
                "11-Cycle-History/C000/cycle-summary.md", "11-Cycle-History/C000/delta.md"}
    if not required.issubset(files) or not validate_tree(project)["ok"]:
        raise WorkbenchError("incomplete or invalid onboarding candidate")
    manifest = _ready(project)
    state = manifest["state"]
    cycle = project.cycle_record("C000")
    if (manifest["project"].get("testRecord") is not True or state["currentCycle"] != "C000"
            or any(state["lock"].values()) or project.cycle_dirs() != ["C000"] or not cycle
            or cycle.get("mode") != "onboarding" or cycle["commit"]["status"] != "committed"):
        raise WorkbenchError("expected an idle onboarded C000 test record")
    _compatible_build(manifest)
    _compatible_build(cycle)
    sources = {s["location"] for s in project.items("SRC") if is_project_path(s.get("location"))}
    allowed_folders = set(FOLDERS) | {parent.as_posix() for rel in files for parent in Path(rel).parents}
    if (set(files) != required | sources or set(folders) - allowed_folders
            or any(not rel.startswith(SOURCE_FILES + "/") for rel in sources) or not lint_tree(project)["ok"]):
        raise WorkbenchError("unexpected or missing onboarding content; check the source inventory")
    if (folders, files) != _mediated_inventory(project.root):
        raise WorkbenchError("candidate changed during onboarding checks")
    entries = _mediated_entries(folders, files, "C000", {})
    request = {"operationId": uuid.uuid4().hex, "target": copy.deepcopy(target), **_identity(manifest),
               "baseCycle": None, "cycle": "C000", "workId": uuid.uuid4().hex, "buildId": manifest["buildId"],
               "operator": target["onboardingBy"], "snapshot": _fingerprint(entries), "entries": entries}
    return _mediated_request(request)


def _mediated_base(record: Project, target: dict) -> dict:
    _check_mediated_target(target)
    folders, files = _mediated_inventory(record.root)
    expected = {rel: {"kind": "folder"} for rel in folders}
    expected.update({rel: {"kind": "file", **info} for rel, info in files.items()})
    prior, identities = {}, set()
    for item in target["items"]:
        if not isinstance(item, dict) or not all(isinstance(item.get(k), str) and item[k].strip()
                                                for k in ("path", "itemId", "version")):
            raise WorkbenchError("missing base item identity or version")
        rel = item["path"]
        if (rel not in expected or rel in prior or item["itemId"] in identities
                or any(item.get(k) != v for k, v in expected[rel].items())):
            raise WorkbenchError("base inventory conflicts with the test record")
        prior[rel] = item
        identities.add(item["itemId"])
    if prior.keys() != expected.keys():
        raise WorkbenchError("incomplete base inventory")
    return prior


def mediated_update_summary(record: Project, work: Project, target: dict, review: dict) -> dict:
    """Show a rehearsal summary bound to the destination, reviewer and exact pending work."""
    _check_work_location(record, work)
    _mediated_base(record, target)
    _mediated_inventory(work.root, working=True)
    _check_work_belongs(record, work)
    manifest = record.require_manifest()
    lock = manifest["state"]["lock"]
    cycle = work.open_cycle()
    if (manifest["project"].get("testRecord") is not True or not cycle or lock.get("flag")
            or not lock.get("workId") or lock.get("cycle") != cycle or not is_named_person(lock.get("heldBy"))):
        raise WorkbenchError("expected a locked test record with a pending cycle")
    _compatible_build(manifest)
    entry = work.cycle_record(cycle)
    _compatible_build(entry)
    owner = lock["heldBy"]
    authors = {" ".join(name.split()).casefold() for name in (owner, entry["startedBy"])}
    if (not isinstance(review, dict) or not is_named_person(review.get("reviewer"))
            or " ".join(review["reviewer"].split()).casefold() in authors
            or not isinstance(review.get("runId"), str) or not review["runId"].strip()
            or review["runId"].strip().casefold() == lock["workId"].casefold()):
        raise WorkbenchError("a separate reviewer and run are required")
    folder = work.path(f"{REVIEWS_DIR}/{cycle}")
    outcome, report = folder / "review.json", folder / "review-report.md"
    if not outcome.is_file() or not report.is_file():
        raise WorkbenchError("missing review delivery")
    expected = {"cycle": cycle, "workId": lock["workId"], "recordId": entry["recordId"],
                "inputs": _fingerprint(read_json(outcome).get("reviewedInputs")),
                "outcome": _digest(outcome), "report": _digest(report)}
    if set(review) != set(expected) | {"reviewer", "runId"} or any(review.get(k) != v for k, v in expected.items()):
        raise WorkbenchError("review does not match this work and its reviewed inputs")
    if open_findings(work, ("blocking",)) or _check_cp6(work, entry):
        raise WorkbenchError("resolve blocking findings with human CP6 decisions")
    summary = summarize_cycle(record, work)
    marker = read_json(work.root / WORK_MARKER)
    summary["mediated"] = {"target": _fingerprint(target), "review": _fingerprint(review),
                           "operator": owner, "buildId": entry["buildId"], "workId": marker["workId"],
                           "baseCycle": entry["baseCycle"], "snapshot": marker["shownSnapshot"], **_identity(manifest)}
    summary["mediated"]["operationId"] = _fingerprint(summary)
    marker["shownMediated"] = _fingerprint(summary)
    write_json(work.root / WORK_MARKER, marker)
    return summary


@contextmanager
def prepare_mediated_update(record: Project, work: Project, target: dict, review: dict, confirmation: dict):
    """Render the native publication in a disposable mirror, never in the caller's record."""
    _check_work_location(record, work)
    prior = _mediated_base(record, target)
    work_inventory = _mediated_inventory(work.root, working=True)
    _check_work_belongs(record, work)
    marker = read_json(work.root / WORK_MARKER)
    shown = marker.get("shownMediated")
    operator = record.require_manifest()["state"]["lock"].get("heldBy")
    if not shown or confirmation != {"checkpoint": "CP8", "source": "human", "by": operator,
                                     "decision": "confirm", "summary": shown}:
        raise WorkbenchError("explicit human CP8 for the displayed mediated summary is required")
    with _temporary_folder() as tmp:
        candidate = Project(Path(tmp) / "record")
        pending = Project(Path(tmp) / "work")
        shutil.copytree(record.root, candidate.root, symlinks=True)
        shutil.copytree(work.root, pending.root, symlinks=True)
        if _mediated_inventory(pending.root, working=True) != work_inventory:
            raise WorkbenchError("working copy changed during preparation")
        marker.update(record=str(candidate.root.resolve()), work=str(pending.root.resolve()))
        write_json(pending.root / WORK_MARKER, marker)
        summary = mediated_update_summary(candidate, pending, target, review)
        if _fingerprint(summary) != shown:
            raise WorkbenchError("target, work or review changed after confirmation")
        commit_cycle(candidate, pending, operator)
        folders, files = _mediated_inventory(candidate.root)
        cycle = summary["cycle"]
        entries = _mediated_entries(folders, files, cycle, prior)
        request = {**summary["mediated"], "cycle": cycle,
                   "target": copy.deepcopy(target), "review": copy.deepcopy(review),
                   "confirmation": dict(confirmation), "entries": entries}
        yield _mediated_request(request), candidate


def _check_mediated_candidate(request: dict, candidate: Project) -> dict:
    payload = {k: v for k, v in request.items() if k not in ("status", "cloudVerified", "binding")}
    if (request.get("cloudVerified") is not False or request.get("status") != "rehearsal-only"
            or request.get("binding") != _fingerprint(payload)):
        raise WorkbenchError("mediated rehearsal request changed")
    target = request["target"]
    _check_mediated_target(target)
    prior = {item["path"]: item for item in target["items"]}
    folders, files = _mediated_inventory(candidate.root)
    cycle = request["cycle"]
    entries = _mediated_entries(folders, files, cycle, prior)
    if (set(prior) - set(folders) - files.keys() or not entries or entries[-1]["path"] != MANIFEST
            or entries != request["entries"]):
        raise WorkbenchError("candidate inventory differs from the ordered request")
    manifest = candidate.require_manifest()
    entry = candidate.cycle_record(cycle)
    if (manifest["project"].get("testRecord") is not True or manifest["buildId"] != request["buildId"]
            or any(request.get(k) != v for k, v in _identity(manifest).items())
            or manifest["state"]["currentCycle"] != cycle or any(manifest["state"]["lock"].values())
            or not entry or entry.get("commit", {}).get("status") != "committed"):
        raise WorkbenchError("candidate lacks the matching final cycle and released lock")
    if cycle != "C000" and (entry.get("publishedWorkId") != request["workId"]
                            or entry.get("baseCycle") != request["baseCycle"]
                            or entry.get("recordId") != request["recordId"]):
        raise WorkbenchError("final cycle belongs to another publication")
    return prior


class _MissingEvidence(WorkbenchError):
    """The connector supplied no usable evidence for the requested operation."""


class _MissingDownload(WorkbenchError):
    """The original bytes are unavailable as a separate download."""


def _mediated_exchange(context: dict, action: str, *, before_send=None, **fields):
    """Yield one challenge to the rehearsal driver. Never execute a connector operation here."""
    challenge = {**context, "action": action, "nonce": uuid.uuid4().hex, **fields}
    if before_send is not None:
        before_send(challenge)
    response = yield copy.deepcopy(challenge)
    if (not isinstance(response, dict) or response.get("ok") is not True or "notApplied" in response
            or any(response.get(k) != v for k, v in challenge.items())):
        raise _MissingEvidence(f"missing, failed or mismatched {action} evidence; stop and reconcile")
    return response


def _check_mediated_listing(items: dict, listing: dict) -> None:
    if (not all(listing.get(k) is True for k in ("complete", "private", "exclusive"))
            or not isinstance(listing.get("items"), list)):
        raise WorkbenchError("incomplete inventory or lost exclusive access; preserve the checkpoint")
    remaining = items.copy()
    for observed in listing["items"]:
        if not isinstance(observed, dict) or not isinstance(observed.get("path"), str):
            raise WorkbenchError("invalid mediated inventory entry")
        if remaining.pop(observed["path"], None) != observed:
            raise WorkbenchError("unexpected, duplicate or changed item after read-back")
    if remaining:
        raise WorkbenchError("missing item after read-back")


def _mediated_item(entry: dict, result: dict, identities: set[str]) -> dict:
    item_id, version = result.get("itemId"), result.get("version")
    if not all(isinstance(v, str) and v.strip() for v in (item_id, version)):
        raise _MissingEvidence("write did not identify the saved item and revision")
    condition = entry["condition"]
    if condition == "absent":
        if item_id in identities:
            raise WorkbenchError("create returned an existing item")
    elif item_id != condition["itemId"] or version == condition["version"]:
        raise WorkbenchError("replacement must advance the expected item version")
    identities.add(item_id)
    item = {"path": entry["path"], "kind": "folder" if entry["group"] == "folders" else "file",
            "itemId": item_id, "version": version}
    if item["kind"] == "file":
        item.update(bytes=entry["bytes"], sha256=entry["sha256"])
    return item


def _read_mediated_item(context: dict, candidate: Project, item: dict):
    identity = {key: item[key] for key in ("path", "kind", "itemId", "version")}
    observed = yield from _mediated_exchange(context, "read", **identity)
    if observed.get("fresh") is not True or observed.get("versionBound") is not True:
        raise _MissingEvidence("fresh version-bound read-back required")
    if item["kind"] == "file":
        download = observed.get("download")
        if (not isinstance(download, Path) or not download.is_file() or download.is_symlink()
                or download.resolve().is_relative_to(candidate.root.resolve())):
            raise _MissingDownload("separate original download required")
        comparison = compare_download(candidate.path(item["path"]), download)
        for key in ("bytes", "sha256"):
            if comparison[key] != item[key] or observed.get(key) != item[key]:
                raise WorkbenchError("saved content does not match the bound entry")


def _mediated_progress(request: dict, prefix: list[dict], outstanding: dict | None) -> dict:
    state = {"binding": request["binding"], "owner": request["operator"],
             "prefix": prefix, "outstanding": outstanding}
    return {**copy.deepcopy(state), "checksum": _fingerprint(state)}


def _restore_mediated_progress(request: dict, progress: dict, operator: str, context: dict, identities: set[str]):
    entries = request["entries"]
    if (not isinstance(progress, dict) or operator != request["operator"]
            or not isinstance(progress.get("prefix"), list) or len(progress["prefix"]) > len(entries)
            or progress != _mediated_progress(request, progress["prefix"], progress.get("outstanding"))):
        raise WorkbenchError("missing or changed rehearsal checkpoint, request or original operator")
    prefix = copy.deepcopy(progress["prefix"])
    for entry, item in zip(entries, prefix):
        if not isinstance(item, dict) or _mediated_item(entry, item, identities) != item:
            raise WorkbenchError("checkpoint no longer matches the ordered publication")
    pending = copy.deepcopy(progress["outstanding"])
    listing = yield from _mediated_exchange(context, "inventory", phase="resume")
    if pending is not None:
        if not isinstance(pending, dict) or len(prefix) == len(entries):
            raise WorkbenchError("invalid outstanding operation")
        entry = entries[len(prefix)]
        receipt = listing.get("receipt")
        if (not isinstance(receipt, dict) or not pending.get("nonce") or pending.get("path") != entry["path"]
                or any(pending.get(k) != v for k, v in context.items())
                or any(receipt.get(k) != v for k, v in pending.items())):
            raise WorkbenchError("uncertain delivery: recover the original operation receipt before retrying")
        if receipt.get("ok") is True and "notApplied" not in receipt:
            prefix.append(_mediated_item(entry, receipt, identities))
        elif not (receipt.get("ok") is False and receipt.get("notApplied") is True
                  and "itemId" not in receipt and "version" not in receipt):
            raise WorkbenchError("uncertain delivery: stop without replaying the write")
    return prefix, listing


def rehearse_mediated_save(request: dict, candidate: Project, *, checkpoint=None,
                           progress: dict | None = None, operator: str | None = None):
    """Drive a controlled exchange. The harness persists checkpoints before dispatch, never cloud credentials."""
    boundary = {"stage": "candidate", "checked": 0}
    try:
        return (yield from _rehearse_mediated_save(request, candidate, checkpoint, progress, operator, boundary))
    except (WorkbenchError, OSError) as exc:
        # Report only this run's completed reads. Neither a checkpoint nor an acknowledgment proves a read.
        reason = {_MissingEvidence: "missing-evidence", _MissingDownload: "missing-download"}.get(
            type(exc), "verification-failed")
        details = {"status": "interrupted", "cloudVerified": False, **boundary, "reason": reason,
                   "next": "Preserve the original checkpoint and reconcile the destination before retrying."}
        raise WorkbenchError(f"rehearsal interrupted at {boundary['stage']}; preserve the checkpoint",
                             EXIT_FAIL, details) from None


def _rehearse_mediated_save(request, candidate, checkpoint, progress, operator, boundary):
    request = copy.deepcopy(request)
    items = _check_mediated_candidate(request, candidate)
    identities = {item["itemId"] for item in items.values()}
    target = request["target"]
    context = {"operationId": request["operationId"], "binding": request["binding"],
               "driveId": target["driveId"], "folderId": target["folderId"],
               "owner": request["operator"], "baseRevision": target["revision"]}
    if progress is not None or operator is not None:
        boundary["stage"] = "recovery"
        prefix, listing = yield from _restore_mediated_progress(request, progress, operator, context, identities)
    else:
        boundary["stage"] = "initial-inventory"
        prefix = []
        listing = yield from _mediated_exchange(context, "inventory", phase="start")
    items.update({item["path"]: item for item in prefix})
    _check_mediated_listing(items, listing)

    def save(outstanding=None):
        if checkpoint is not None:
            previous = boundary["stage"]
            boundary["stage"] = "checkpoint"
            checkpoint(_mediated_progress(request, prefix, outstanding))
            boundary["stage"] = previous

    verified = set()

    def verify(item):
        boundary["stage"] = "read-back"
        yield from _read_mediated_item(context, candidate, item)
        verified.add(item["itemId"])
        boundary["checked"] = len(verified)

    for item in prefix:
        yield from verify(item)
    already_completed = len(prefix) == len(request["entries"])
    for entry in request["entries"][len(prefix):]:
        rel, condition = entry["path"], entry["condition"]
        if rel == MANIFEST:
            boundary["stage"] = "before-manifest"
            listing = yield from _mediated_exchange(context, "inventory", phase="before-manifest")
            _check_mediated_listing(items, listing)
            _check_mediated_candidate(request, candidate)
        kind = "folder" if entry["group"] == "folders" else "file"
        boundary["stage"] = "write"
        result = yield from _mediated_exchange(context, "write", before_send=save,
                                               path=rel, kind=kind, condition=condition)
        item = _mediated_item(entry, result, identities)
        save({**context, "action": "write", "nonce": result["nonce"], "condition": condition,
              "path": rel, "kind": kind, "itemId": item["itemId"], "version": item["version"]})
        yield from verify(item)
        items[rel] = item
        prefix.append(item)
        save()

    # Even unchanged history needs a fresh byte read; listing metadata alone can be stale.
    boundary["stage"] = "final-inventory"
    listing = yield from _mediated_exchange(context, "inventory", phase="final")
    _check_mediated_listing(items, listing)
    for item in items.values():
        if item["kind"] == "file":
            yield from verify(item)
    boundary["stage"] = "final-inventory"
    _check_mediated_candidate(request, candidate)
    if already_completed:
        save()
    return {"status": "rehearsed", "cloudVerified": False, "cycle": request["cycle"],
            "recordRef": _fingerprint(["mediated-record", request["recordId"]])[:16],
            "alreadyCompleted": already_completed, "checked": boundary["checked"],
            "next": "Stop. Controlled evidence cannot verify a cloud save."}


def compare_download(source: Path, download: Path) -> dict:
    """Compare streams, not their cloud origin. A downloaded file can be cached."""
    digest = hashlib.sha256()
    size = 0
    try:
        if any(p.is_symlink() or not p.is_file() for p in (source, download)):
            raise WorkbenchError("provide two separate regular files", EXIT_USAGE)
        with source.open("rb") as original, download.open("rb") as saved:
            before = [os.fstat(f.fileno()) for f in (original, saved)]
            if os.path.samestat(*before):
                raise WorkbenchError("download a separate copy before comparing", EXIT_USAGE)
            while True:
                chunk = original.read(1024 * 1024)
                if chunk != saved.read(1024 * 1024):
                    raise WorkbenchError("source and downloaded bytes differ; stop and check the saved item")
                if not chunk:
                    break
                digest.update(chunk)
                size += len(chunk)
            for path, initial in zip((source, download), before):
                current = path.stat()
                if (not os.path.samestat(initial, current) or initial.st_mtime_ns != current.st_mtime_ns
                        or initial.st_size != size or current.st_size != size):
                    raise WorkbenchError("input changed during comparison; obtain a fresh download")
    except OSError as exc:
        raise WorkbenchError("cannot read both files; check access and retry", EXIT_USAGE) from exc
    return {"status": "bytes-match", "bytes": size, "sha256": digest.hexdigest(), "cloudVerified": False,
            "next": "Check item identity and version independently. Matching bytes do not prove a save."}


# ---------------------------------------------------------------------------
# Transfer sets: discovery from a chat that could only read the record
# ---------------------------------------------------------------------------

TRANSFER_FORMAT = "workbench-transfer/1"
TRANSFER_LISTS = ("sources", "evidence", "questions", "answers", "open")
TRANSFER_LIMIT = ("The digest shows that the file is unchanged only since it was packed. It can't show that the chat "
                  "was copied completely or correctly; the person who confirms this list checks that.")
TRANSFER_STATUS = {None: "complete", "direct": "complete", "partial": "partial", "new-information": "open",
                   "assumption": "open", "out-of-scope": "out of scope"}


def _address(source: dict) -> str:
    return str(source.get("location") or "").rstrip("/").casefold()


def _title_key(title: str) -> str:
    return " ".join(title.casefold().split())


def _check_transfer(data: object, definition: str | None = None) -> None:
    """Everything about a transfer set that the file alone can show. Any problem refuses the whole set."""
    errors = schemas().validate(data, "transfer", definition)
    if errors:
        errors = [re.sub(r"(?i)https?://[^\s'\"]+", "(address withheld)", e) for e in errors]
        raise WorkbenchError("the transfer items don't match transfer.schema.json", EXIT_USAGE, {"errors": errors})
    if definition is None:
        if data["counts"] != {k: len(data[k]) for k in TRANSFER_LISTS}:
            raise WorkbenchError("the transfer counts don't match its lists; pack it again")
        if data["digest"] != _fingerprint({k: v for k, v in data.items() if k != "digest"}):
            raise WorkbenchError("the transfer file changed after it was packed; pack it again")
    if not any(data[k] for k in TRANSFER_LISTS):
        raise WorkbenchError("the transfer set is empty")
    keys = [item["key"] for name in ("sources", "evidence", "questions") for item in data[name]]
    repeated = sorted({k for k in keys if keys.count(k) > 1})
    if repeated:
        raise WorkbenchError(f"repeated keys: {', '.join(repeated)}")
    sources, addresses = {s["key"]: s for s in data["sources"]}, {}
    for key, source in sources.items():
        reason = _source_reference({**source, "id": key}).get("reason")
        if reason:
            raise WorkbenchError(f"source {key}: {reason}")
        if source["consulted"] > today():
            raise WorkbenchError(f"source {key}: its consultation date is in the future")
        first = addresses.setdefault(_address(source), key)
        if first != key:
            raise WorkbenchError(f"sources {first} and {key} have the same address")
    findings: dict = {}
    for item in data["evidence"]:
        source = sources.get(item["source"])
        if not source:
            raise WorkbenchError(f"evidence {item['key']}: its source {item['source']} isn't in the set")
        try:
            _check_research({**item, "sourceType": "web-public"}, source)
        except WorkbenchError as exc:
            raise WorkbenchError(f"evidence {item['key']}: {exc}") from exc
        if item["research"]["publisher"] != source["publisher"]:
            raise WorkbenchError(f"evidence {item['key']}: its publisher differs from source {item['source']}")
        first = findings.setdefault((item["source"], _title_key(item["statement"])), item["key"])
        if first != item["key"]:
            raise WorkbenchError(f"evidence {first} and {item['key']} are the same finding")
    new, titles = {q["key"]: q for q in data["questions"]}, {}
    for key, question in new.items():
        try:
            normalize_question(question)
        except WorkbenchError as exc:
            raise WorkbenchError(f"question {key}: {exc}") from exc
        first = titles.setdefault((question["topic"], _title_key(question["title"])), key)
        if first != key:
            raise WorkbenchError(f"questions {first} and {key} have the same title")
    used = [item["question"] for item in data["answers"] + data["open"]]
    for ref in used:
        if used.count(ref) > 1:
            raise WorkbenchError(f"{ref} is answered or left open more than once")
        if not ref.startswith("Q-") and ref not in new:
            raise WorkbenchError(f"question {ref} isn't in the set")
    missing = sorted(set(new) - set(used))
    if missing:
        raise WorkbenchError(f"say whether these questions were answered or left open: {', '.join(missing)}")
    for item in data["answers"] + data["open"]:
        if definition is None and item["question"].startswith("Q-") and not item.get("title"):
            raise WorkbenchError(f"{item['question']}: its title is missing")
    for answer in data["answers"]:
        ref = answer["question"]
        if not is_named_person(answer["by"]):
            raise WorkbenchError(f"{ref}: name the person who answered")
        if parse_ts(answer["at"]) > now_utc():
            raise WorkbenchError(f"{ref}: its answer time is in the future")
        if ref in new:
            _check_transfer_choice(answer, normalize_question(new[ref]))


def _check_transfer_choice(answer: dict, question: dict) -> None:
    if answer["choice"] != 6 and answer["text"] != question["options"][answer["choice"] - 1]["label"]:
        raise WorkbenchError(f"{answer['question']}: the text isn't the label of choice {answer['choice']}")


def _check_transfer_items(project: Project, data: dict) -> None:
    """The same set against the record or working copy it's for."""
    manifest = project.require_manifest()
    if data["recordId"] != _identity(manifest)["recordId"]:
        raise WorkbenchError("the items belong to another record")
    governance = manifest["governance"]
    if data["sources"] and "web-public" not in governance["allowedSourceTypes"]:
        raise WorkbenchError("this project doesn't allow public web sources")
    pages, listed = {_address(s): s for s in project.items("SRC") if _address(s)}, {}
    for source in data["sources"]:
        old = pages.get(_address(source))
        if not old:
            continue
        if old["status"] == "excluded" or old["id"] in governance["excludedSources"]:
            raise WorkbenchError(f"source {source['key']}: the project excluded this page as {old['id']}")
        if (old["type"], old["title"]) != (source["type"], source["title"]):
            raise WorkbenchError(f"source {source['key']}: the project lists this page as {old['id']}; use its "
                                 "recorded title and type")
        listed[source["key"]] = old["id"]
    recorded = {(e["sourceId"], _title_key(e["statement"])): e["id"] for e in project.items("EVD")}
    for item in data["evidence"]:
        old = recorded.get((listed.get(item["source"]), _title_key(item["statement"])))
        if old:
            raise WorkbenchError(f"evidence {item['key']}: already recorded as {old}")
    topics = {**TOPIC_NAMES, **project.depth_map()}
    for item in data["evidence"]:
        unknown = [t for t in item["topics"] if t not in topics]
        if unknown:
            raise WorkbenchError(f"evidence {item['key']}: unknown topic {', '.join(unknown)}")
    known = {(q["topic"], _title_key(q["title"])): q["id"] for q in project.items("Q")
             if not checkpoint_card(q) and q["status"] != "obsolete"}
    sparse = bool(select_mode(project).get("sparse")) if data["questions"] else False
    for question in data["questions"]:
        topic, key = question["topic"], question["key"]
        if topic == PROCESS_TOPIC or topic not in topics or allowed_level(project, topic, sparse) is None:
            raise WorkbenchError(f"question {key}: {topic} is unknown, closed or only for approvals")
        old = known.get((topic, _title_key(question["title"])))
        if old:
            raise WorkbenchError(f"question {key}: use the existing question {old}")
    for item in data["answers"] + data["open"]:
        ref = item["question"]
        if not ref.startswith("Q-"):
            continue
        question = project.item(ref)
        if not question:
            raise WorkbenchError(f"{ref} isn't in the record")
        if checkpoint_card(question):
            raise WorkbenchError(f"{ref} is an approval; it can't be transferred")
        if question["status"] not in ("open", "unknown-verify", "deferred") or question.get("supersededBy"):
            state = "replaced" if question.get("supersededBy") else question["status"]
            raise WorkbenchError(f"{ref} is already {state} in the record")
        if item.get("title", question["title"]) != question["title"]:
            raise WorkbenchError(f"{ref} has another title in the record")
        if "choice" in item:
            _check_transfer_choice(item, question)
            if any((e.get("text"), e.get("by"), e.get("responseSource"))
                   == (item["text"], item["by"], item["responseSource"])
                   and parse_ts(e.get("respondedAt") or e["at"]) == parse_ts(item["at"])
                   for e in question.get("answerEvents", [])):
                raise WorkbenchError(f"{ref} already has this answer in the record")
    if (any(a["responseSource"] == "scripted" for a in data["answers"])
            and not manifest["project"].get("testRecord")):
        raise WorkbenchError("scripted responses are only for test records")


def _check_transfer_output(out: Path) -> Path:
    if out.exists() or out.is_symlink():
        raise WorkbenchError("the output file already exists; choose a new name", EXIT_USAGE)
    _check_staging_path(out)
    target = out.resolve()
    if any((p / name).exists() for p in target.parents for name in (MANIFEST, WORK_MARKER)):
        raise WorkbenchError("choose a private folder outside every Architecture folder and working copy", EXIT_USAGE)
    return target


def pack_transfer(record: Project, items: object, out: Path) -> dict:
    """Bind a chat's discovery to the record it read. Reads the record and writes only `out`."""
    target = _check_transfer_output(out)
    if record.exists(WORK_MARKER):
        raise WorkbenchError("pack against the record, not a working copy", EXIT_USAGE)
    manifest = record.require_manifest()
    _guard_record(record, manifest)
    _mapping_access(record, manifest, inspect_tree=True)
    if isinstance(items, dict):
        items = {**{k: [] for k in TRANSFER_LISTS}, **items}
    _check_transfer(items, "items")
    if items["baseCycle"] != manifest["state"]["currentCycle"]:
        raise WorkbenchError(f"the items belong to cycle {items['baseCycle']}, but the record is at "
                             f"{manifest['state']['currentCycle']}; check them against the current record")
    if _is_test_project(record):
        items["answers"] = [{**a, "by": TEST_AGENT, "responseSource": "scripted" if a["responseSource"] == "human"
                             else a["responseSource"]} for a in items["answers"]]
    _check_transfer_items(record, items)
    for item in items["answers"] + items["open"]:
        if item["question"].startswith("Q-"):
            item["title"] = record.item(item["question"])["title"]
    project = manifest["project"]
    data = {"format": TRANSFER_FORMAT, "id": uuid.uuid4().hex, "createdAt": iso(now_utc()),
            "buildId": build_info()["buildId"], **items, "project": project["name"], "customer": project["customer"],
            "initiative": project["initiative"], "baseDigest": _base_digest(record),
            "baseFilesDigest": _fingerprint(_local_files(record)), "counts": {k: len(items[k]) for k in TRANSFER_LISTS}}
    data["digest"] = _fingerprint(data)
    _check_transfer(data)
    created = False
    try:
        payload = dump_json(data).encode("utf-8")
        with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600),
                       "wb") as stream:
            created = True
            stream.write(payload)
    except (OSError, UnicodeError) as exc:
        if created:
            target.unlink(missing_ok=True)
        raise WorkbenchError(f"cannot write the transfer file: {type(exc).__name__}", EXIT_USAGE) from exc
    return {"id": data["id"], "digest": data["digest"], "counts": data["counts"], "file": str(target),
            "digestLimit": TRANSFER_LIMIT, "next": "Run transfer show and let a person confirm the whole list once."}


def show_transfer(data: dict) -> dict:
    """The one list a person confirms."""
    _check_transfer(data)
    titles = {q["key"]: q["title"] for q in data["questions"]}
    sources = [{"key": s["key"], "publisher": s["publisher"], "consulted": s["consulted"],
                **{k: v for k, v in _source_reference({**s, "id": s["key"]}).items() if k in ("title", "url")}}
               for s in data["sources"]]
    by_key = {s["key"]: s["title"] for s in sources}
    evidence = [{"key": e["key"], "statement": e["statement"], "source": by_key[e["source"]],
                 "confidence": e["confidence"], "conclusion": e["research"]["conclusion"],
                 "limitations": e["research"]["limitations"]} for e in data["evidence"]]
    answers, proposals = [], []
    for a in data["answers"]:
        human = a["responseSource"] != "delegated"
        by = TEST_AGENT if a["responseSource"] == "scripted" else a["by"]
        (answers if human else proposals).append({
            "ref": a["question"], "question": titles.get(a["question"]) or a["title"], "answer": a["text"], "by": by,
            "at": a["at"], "responseSource": a["responseSource"],
            "status": TRANSFER_STATUS[a.get("classification")] if human else "open"})
    left = [{"ref": o["question"], "question": titles.get(o["question"]) or o["title"], "note": o.get("note")}
            for o in data["open"]]

    def section(title: str, lines: list[str]) -> list[str]:
        return ["", f"{title} ({len(lines)}):", *(lines or ["- None"])]

    def said(a: dict) -> str:
        return (f"- {a['ref']}: {_plain(a['question'])} Answer: {_plain(a['answer'])} "
                f"({_plain(a['by'])}, {a['at']}, {a['responseSource']}, {a['status']})")

    text = [f"Transfer to {_plain(data['project'])} for {_plain(data['customer'])}, based on {data['baseCycle']}",
            *section("Public sources to include", [
                f"- {s['title']} - {s['url']} ({_plain(s['publisher'])}, consulted {s['consulted']})" for s in sources]),
            *section("Findings", [
                f"- {_plain(e['statement'])} Source: {e['source']}. {e['conclusion'].capitalize()}, {e['confidence']} "
                f"confidence. Limits: {_plain(e['limitations'])}" for e in evidence]),
            *section("Answers", [said(a) for a in answers]),
            *section("Proposals that still need a person's answer", [said(a) for a in proposals]),
            *section("Still open", [f"- {o['ref']}: {_plain(o['question'])}"
                                    + (f" {_plain(o['note'])}" if o["note"] else "") for o in left])]
    return {**{k: data[k] for k in ("id", "digest", "recordId", "project", "customer", "initiative", "baseCycle", "counts")},
            "sources": sources, "evidence": evidence, "answers": answers, "proposals": proposals, "open": left,
            "summaryText": "\n".join(text),
            "confirmation": {
                "question": "Is this list complete and correct, and should I add all of it, including its sources?",
                "choices": ["Yes", "No"],
                "effect": "Yes adds the whole list to the private working copy and includes the listed sources in this "
                          "cycle. It grants no decision, review or save approval."},
            "digestLimit": TRANSFER_LIMIT}


def _incomplete_transfers(project: Project) -> list[str]:
    """Items from a transfer that no cycle lists: its last file, the cycle record, was never replaced."""
    listed = {t["id"] for c in project.cycle_dirs() for t in (project.cycle_record(c) or {}).get("transfers", [])}
    marked = [(i["id"], i.get("transfer")) for p in ("SRC", "EVD", "Q") for i in project.items(p)]
    marked += [(q["id"], e.get("transfer")) for q in project.items("Q") for e in q.get("answerEvents", [])]
    return sorted({i for i, transfer in marked if transfer and transfer not in listed})


def _tree_digests(project: Project) -> dict[str, str]:
    return {**_local_files(project), MANIFEST: _digest(project.path(MANIFEST))}


def _check_transfer_target(work: Project, data: dict) -> str:
    """The set belongs to this open working copy and to the base it started from."""
    if not work.exists(WORK_MARKER):
        raise WorkbenchError("apply a transfer only to an open private working copy, never to the record", EXIT_USAGE)
    marker = read_json(work.path(WORK_MARKER))
    record = Project(marker["record"])
    _check_work_belongs(record, work)
    cycle = work.open_cycle()
    entry = work.cycle_record(cycle) if cycle else None
    if not entry or entry["commit"]["status"] != "pending":
        raise WorkbenchError("the working copy has no open cycle that can take a transfer")
    _compatible_build(entry)
    project = work.require_manifest()["project"]
    if data["recordId"] != project["recordId"]:
        raise WorkbenchError("the transfer belongs to another record")
    for key, value in (("project", project["name"]), ("customer", project["customer"]),
                       ("initiative", project["initiative"])):
        if data[key] != value:
            raise WorkbenchError(f"the transfer names another {key}")
    if any(data[k] != entry.get(k) for k in ("baseCycle", "baseDigest", "baseFilesDigest")):
        raise WorkbenchError("the transfer was packed from another base than this working copy; check the items "
                             "against the current record and pack them again")
    if (record.require_manifest()["state"]["currentCycle"] != entry["baseCycle"]
            or _base_digest(record) != entry["baseDigest"]
            or _fingerprint(_local_files(record)) != entry["baseFilesDigest"]):
        raise WorkbenchError("the record moved on since this cycle started; start a new cycle and pack again")
    done = [t for c in work.cycle_dirs() for t in (work.cycle_record(c) or {}).get("transfers", [])]
    if any(data["id"] == t["id"] or data["digest"] == t["digest"] for t in done):
        raise WorkbenchError("this transfer was already applied")
    if _incomplete_transfers(work):
        raise WorkbenchError("an earlier transfer is incomplete; discard this working copy and start again")
    return cycle


def _add_transfer(staged: Project, data: dict, cycle: str, by: str) -> dict:
    """Write the set through the same rules as live work. Only the listed sources are approved."""
    old = {i["id"] for p in ("SRC", "EVD") for i in staged.items(p)}
    pages, sources, include = {_address(s): s for s in staged.items("SRC") if _address(s)}, {}, []
    for source in data["sources"]:
        found = pages.get(_address(source))
        sources[source["key"]] = found["id"] if found else add_item_with_rules(staged, "SRC", {
            **{k: source[k] for k in ("type", "title", "location", "publisher")}, "status": "proposed",
            "addedCycle": cycle, "date": source["consulted"]})["id"]
        if not found or found["status"] != "included":
            include.append(sources[source["key"]])
    if include:
        record_approval(staged, "CP1", by, "include", include)
        for identifier in include:
            item = staged.item(identifier)
            item.update(status="included", includedBy={"by": by, "at": iso(now_utc()), "cycle": cycle})
            touch(item, cycle)
        staged.save_register(PREFIX_REGISTER["SRC"])
    for item in data["evidence"]:
        source = sources[item["source"]]
        add_item_with_rules(staged, "EVD", {
            **{k: v for k, v in item.items() if k not in ("key", "source")}, "sourceId": source,
            "sourceType": "web-public", "sourceTitle": staged.item(source)["title"]})
    questions = {q["key"]: add_item_with_rules(staged, "Q", {
        **{k: v for k, v in q.items() if k != "key"}, "transfer": data["id"]})["id"] for q in data["questions"]}
    result: dict = {"answered": [], "notAnswered": [], "proposals": [], "followUpNeeded": []}
    for a in data["answers"]:
        identifier, free = questions.get(a["question"], a["question"]), a["choice"] == 6
        outcome = apply_answer(staged, identifier, a["choice"], a["text"] if free else None, a["by"],
                               a["classification"] if free else None, from_request=True,
                               response_source=a["responseSource"],
                               transferred={"respondedAt": a["at"], "transfer": data["id"]})
        if outcome.get("proposal"):
            result["proposals"].append(identifier)
        elif outcome["status"] == "answered":
            result["answered"].append(identifier)
        else:
            result["notAnswered"].append({"question": identifier, "status": outcome["status"]})
        if outcome.get("followUpNeeded"):
            result["followUpNeeded"].append({"question": identifier, "next": outcome["followUpNeeded"]})
    created = []
    for prefix in ("SRC", "EVD"):
        for item in staged.items(prefix):
            if item["id"] not in old:
                item["transfer"] = data["id"]
                created.append(item["id"])
        staged.save_register(PREFIX_REGISTER[prefix])
    created += questions.values()
    entry = staged.cycle_record(cycle)
    entry.setdefault("transfers", []).append({"id": data["id"], "digest": data["digest"], "by": by,
                                              "at": iso(now_utc()), "created": created})
    staged.save_cycle_record(entry)
    return {"created": created, **result, "open": [questions.get(o["question"], o["question"]) for o in data["open"]]}


def _replace_changed(work: Project, staged: Project, backup: Path, before: dict[str, str], last: str) -> None:
    """Move the checked files into the working copy; on any failure put the originals back."""
    after = _tree_digests(staged)
    if set(before) - set(after):
        raise WorkbenchError("the transfer would remove files; nothing changed")
    if _tree_digests(work) != before:
        raise WorkbenchError("the working copy changed during the transfer; check the change and apply it again")
    replaced: list[str] = []
    try:
        for rel in sorted((r for r in after if after[r] != before.get(r)), key=lambda r: (r == last, r)):
            target = work.path(rel)
            if rel in before:
                (backup / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, backup / rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(staged.path(rel), target)
            replaced.append(rel)
        if _tree_digests(work) != after:
            raise WorkbenchError("the working copy doesn't match the checked transfer")
    except BaseException as exc:
        failed = []
        for rel in reversed(replaced):
            try:
                if rel in before:
                    os.replace(backup / rel, work.path(rel))
                else:
                    work.path(rel).unlink()
            except OSError:
                failed.append(rel)
        if failed:
            raise WorkbenchError("the transfer stopped halfway and some files couldn't be restored; discard this "
                                 "working copy and start again. The record is unchanged.", EXIT_PARTIAL,
                                 {"files": failed}) from exc
        if isinstance(exc, OSError):
            raise WorkbenchError(f"cannot write the working copy ({type(exc).__name__}); its files are restored and "
                                 "nothing was transferred") from exc
        raise


def apply_transfer(work: Project, data: dict, digest: str, confirmed_by: str) -> dict:
    """Apply a confirmed set as a whole to the private working copy, or change nothing."""
    if not is_named_person(confirmed_by):
        raise WorkbenchError("name the person who confirmed the list", EXIT_USAGE)
    _check_transfer(data)
    if digest != data["digest"]:
        raise WorkbenchError("the confirmed digest isn't this file's digest; show the list again", EXIT_USAGE)
    with _local_writer(work):
        cycle = _check_transfer_target(work, data)
        _check_transfer_items(work, data)
        _check_staging_path(work.root, work.root)
        with _temporary_folder(work.root.parent) as temp:
            before = _tree_digests(work)
            staged = Project(Path(temp) / "tree")
            shutil.copytree(work.root, staged.root, ignore=_ignore_copy)
            shutil.copy2(work.path(WORK_MARKER), staged.path(WORK_MARKER))
            problems = set(lint_tree(staged)["problems"])
            result = _add_transfer(staged, data, cycle, confirmed_by)
            new = [p for p in lint_tree(Project(staged.root))["problems"] if p not in problems]
            if new:
                raise WorkbenchError("the transfer would leave the working copy inconsistent", EXIT_FAIL, new)
            _replace_changed(work, staged, Path(temp) / "backup", before, f"11-Cycle-History/{cycle}/cycle.json")
    return {"id": data["id"], "digest": digest, "cycle": cycle, "confirmedBy": confirmed_by, **result,
            "next": "Continue the cycle in the working copy. Nothing was reviewed, approved or saved to the record."}


def cmd_transfer(args: argparse.Namespace) -> int:
    try:
        data = _load_input(args.file)
    except (OSError, UnicodeError) as exc:
        raise WorkbenchError(f"cannot read the transfer file: {type(exc).__name__}", EXIT_USAGE) from exc
    if args.action == "pack":
        emit(pack_transfer(_project(args), data, args.out))
    elif args.action == "apply":
        emit(apply_transfer(_project(args), data, args.digest, args.confirmed_by))
    else:
        emit(show_transfer(data))
    return EXIT_OK


def cmd_mediated(args: argparse.Namespace) -> int:
    if args.action == "compare":
        emit(compare_download(args.source, args.download))
        return EXIT_OK
    # No trusted connector binding ships with this helper. CLI assertions cannot supply one.
    emit({"status": "unsupported", "cloudVerified": False,
          "missing": ["private target identity", "complete inventory", "exclusive ownership",
                      "create if absent", "conditional replacement", "version-bound read-back",
                      "durable recovery", "independent review", "human confirmation channel"],
          "next": "Stop before writing. Provide a trusted connector evidence path; do not switch to draft."})
    return EXIT_FAIL


@_serialized
def reconcile_base(record: Project, backup: Project, owner: str) -> dict:
    """Verify a manually restored payload. Never delete or restore files on the owner's behalf."""
    _check_work_location(record, backup)
    guard = _digest(record.path(MANIFEST))
    current = record.require_manifest()
    _mapping_access(record, current, user=owner, write=True, inspect_tree=True)
    lock = current["state"]["lock"]
    if (lock.get("flag") not in RECOVERY_PHASES or not lock.get("progress")
            or not lock.get("workId") or not lock.get("cycle") or not lock.get("heldBy")):
        raise WorkbenchError("a bound recovery checkpoint and trusted base backup are required", EXIT_LOCKED)
    control = copy.deepcopy(current)
    progress = control["state"]["lock"].pop("progress")
    control["state"]["lock"]["flag"] = "partial-commit"
    step = 2 * progress["verified"] + int(progress["inFlight"] is not None)
    if progress != _journal_progress(_fingerprint(control), step, lock["flag"]):
        raise WorkbenchError("inconsistent recovery checkpoint; verify the complete backup with the owner", EXIT_LOCKED)
    base = backup.require_manifest()
    owners = base["people"]
    if not is_named_person(owner) or (
            owner not in (owners["primaryOwner"], owners.get("secondaryOwner"))
            and not (base["project"].get("testRecord") and _is_test_agent(owners["primaryOwner"]))):
        raise WorkbenchError("reconciliation requires the named project owner", EXIT_LOCKED)
    restored = copy.deepcopy(current)
    restored["state"]["lock"] = base["state"]["lock"]
    if (restored != base or any(base["state"]["lock"].values()) or backup.exists(WORK_MARKER)
            or backup.open_cycle() or _base_digest(backup) != lock.get("baseDigest")
            or _fingerprint(_local_files(backup)) != lock.get("baseFilesDigest")
            or _fingerprint(_local_files(record)) != lock.get("baseFilesDigest")
            or _digest(record.path(MANIFEST)) != guard):
        raise WorkbenchError("restore the complete original payload and verify the matching backup first", EXIT_LOCKED)
    restored["state"]["lastRecovery"] = {"by": owner, "at": iso(now_utc()), "action": "base-restored",
                                         "cycle": lock["cycle"], "workId": lock["workId"]}
    if schemas().validate(restored, "project-manifest"):
        raise WorkbenchError("cannot verify the restored manifest", EXIT_LOCKED)
    _durable_replace(record.path(MANIFEST), dump_json(restored).encode("utf-8"))
    return {"status": "base-restored", "cycle": restored["state"]["currentCycle"], "cloudVerified": False,
            "next": "Verify shared sync before a fresh cycle. A new save requires fresh confirmation."}


def cmd_cycle(args: argparse.Namespace) -> int:
    record = Project(args.record, args.mapping_evidence)
    if args.before_review and args.action != "preflight":
        raise WorkbenchError("--before-review is only for cycle preflight", EXIT_USAGE)
    if args.enable and args.action != "start":
        raise WorkbenchError("--enable is only for cycle start", EXIT_USAGE)
    if args.action == "reconcile":
        if not args.backup or args.draft_only or args.take_over or args.discard or args.resume or args.confirmed_by:
            raise WorkbenchError("reconcile requires --backup and --user; it does not confirm a save", EXIT_USAGE)
        emit(reconcile_base(record, Project(args.backup), args.user))
        return EXIT_OK
    if args.action != "commit":
        recovery = _recovery_state(record.require_manifest())
        if recovery and args.action == "status":
            emit(recovery)
            return EXIT_OK
        if recovery:
            raise WorkbenchError(recovery["next"], EXIT_LOCKED, recovery)
        _mapping_access(record, record.require_manifest(), user=args.user or None, inspect_tree=True,
                        write=args.action == "start" and not args.draft_only)
    if args.draft_only:
        if args.action != "start" or args.take_over or args.resume or args.discard:
            raise WorkbenchError("draft-only is a read-only start, not a lock, resume or commit", EXIT_USAGE)
        manifest = _ready(record)
        if lock_status(record)["heldBy"] or record.open_cycle():
            raise WorkbenchError("record is busy; do not start or take over", EXIT_LOCKED)
        emit({"mode": "draft-only", **_identity(manifest), "baseCycle": manifest["state"]["currentCycle"],
              **build_info(), "baseDigest": _base_digest(record),
              "baseFilesDigest": _fingerprint(_local_files(record)),
              "baselineChecks": sorted(_baseline_checks(record)),
              "nextCycle": next_id(record, "C"), "assessment": select_mode(record),
              **({"enabled": _newly_enabled(manifest, args.enable)} if args.enable else {}),
              "next": "Write only to a private task output folder. No probe, lock, import, approval or commit."})
        return EXIT_OK
    if args.action == "preflight":
        if not args.draft:
            raise WorkbenchError("preflight requires the actual --draft folder; for a private working copy, "
                                 "the last review runs the same check itself", EXIT_USAGE)
        destination = Path(args.work) if args.work else Path(tempfile.gettempdir()) / f"wb-check-{uuid.uuid4().hex}"
        emit(import_draft(record, Path(args.draft), Project(destination), args.user, args.take_over,
                          preview=True, before_review=args.before_review))
        return EXIT_OK
    work = Project(_work_dir(args))
    if args.action == "handoff":
        if not args.work or not args.draft or args.take_over or args.resume or args.discard or args.confirmed_by:
            raise WorkbenchError("handoff needs --work and a new --draft; no lock changes or confirmation", EXIT_USAGE)
        emit(prepare_handoff(record, work, Path(args.draft), args.user))
    elif args.action == "start":
        emit(start_cycle(record, work, args.user, args.trigger, args.take_over, args.resume, args.discard, args.enable))
    elif args.action == "status":
        pending = _pending_cycle(work)
        current = record.require_manifest()["state"]["currentCycle"]
        lock = lock_status(record)
        if _published(record, work, pending):
            state = f"{pending} is committed. Local bookkeeping is stale; use a fresh working folder."
            pending = None
        elif pending:
            state = (f"{pending} is open in {work.root.as_posix()} and not saved yet. The record is at "
                     f"{current}.")
        elif lock["heldBy"]:
            state = f"{lock['heldBy']} holds the lock for {lock['cycle']}; the record is at {current}."
        else:
            state = f"Nothing pending: the record's last committed cycle is {current}."
        emit({"state": state, "lock": lock, "work": str(work.root), "openCycle": pending, "recordCycle": current,
              "pendingChanges": len(changed_files(record, work)) if pending else 0})
    elif args.action == "provisional":
        if not args.evidence:
            raise WorkbenchError("supply --evidence EVD-### for the initial brief", EXIT_USAGE)
        emit(prepare_provisional(record, work, args.evidence))
    elif args.action == "summary":
        emit(summarize_cycle(record, work))
    elif args.action == "delta":
        _check_work_belongs(record, work)
        if lock_status(record)["flag"]:
            raise WorkbenchError("preserve the original delta and retry the partial commit", EXIT_LOCKED)
        cycle = work.open_cycle()
        if not cycle:
            raise WorkbenchError("no open cycle in the working copy")
        rel = f"11-Cycle-History/{cycle}/delta.md"
        write_text(work.path(rel), render_delta(record, work, cycle))
        emit({"written": rel})
    elif args.action == "commit":
        emit(commit_cycle(record, work, args.confirmed_by))
    elif args.action in ("import", "stage"):
        if not args.draft:
            raise WorkbenchError("import needs --draft (the folder where Cowork drafted the cycle)", EXIT_USAGE)
        if args.action == "stage" and not args.work:
            raise WorkbenchError("stage needs an explicit private local --work folder", EXIT_USAGE)
        result = import_draft(record, Path(args.draft), work, args.user, args.take_over, isolated=args.action == "stage")
        emit(result)
        return EXIT_OK
    else:
        emit(discard_cycle(record, work, args.user))
    return EXIT_OK


def cmd_diagrams(args: argparse.Namespace) -> int:
    project = _project(args)
    if args.action == "check":
        report = check_diagrams(project)
        emit(report)
        return EXIT_OK if report["ok"] else EXIT_FAIL
    if not args.cycle:
        raise WorkbenchError("diagrams draw, sync and record require --cycle", EXIT_USAGE)
    if args.action == "record":
        emit(record_render(project, args.cycle, args.id or "", args.outputs or [], args.source_digest or ""))
    elif args.action == "draw":
        emit(draw_diagrams(project, args.cycle))
    else:
        emit(sync_rendered(project, args.cycle))
    return EXIT_OK


def cmd_render(args: argparse.Namespace) -> int:
    project = _project(args)
    if args.what == "current-status":
        manifest = project.require_manifest()
        terminal = _terminal_publication_status(project, manifest)
        if terminal and terminal["state"] != "terminal-verified":
            text = render_current_status(project)
            text += f"\n\n## Terminal publication recovery\n\n`{terminal['state']}` — {terminal['next']}\n"
            emit(text, "text")
        else:
            emit(render_current_status(project), "text")
        return EXIT_OK
    if not project.exists(WORK_MARKER) and lock_status(project)["heldBy"]:
        raise WorkbenchError("locked record: use read-only current-status instead", EXIT_LOCKED)
    if args.what == "handoff":
        result = render_handoff(project)
        checked = check_handoff(project)
        deck = build_deck(project)
        if warnings := [*deck.pop("warnings", []), *_work_hints(project)]:
            deck["warnings"] = warnings
        emit({**result, **checked, **deck, **({"stopNow": [_stop(risk) for risk in growing]} if (growing := _growing(project)) else {})})
        return EXIT_OK if checked["ok"] else EXIT_FAIL
    targets = {"start-here": (START_HERE, render_start_here), "current-status": (CURRENT_STATUS,
               render_current_status), "backlog": (BACKLOG, render_backlog),
               "context-summary": (CONTEXT_SUMMARY, render_context_summary)}
    names = list(targets) if args.what == "all" else [args.what]
    for name in names:
        rel, renderer = targets[name]
        write_text(project.path(rel), render_current_status(project, live=False) if rel == CURRENT_STATUS else renderer(project))
    emit({"written": [targets[n][0] for n in names]})
    return EXIT_OK


def cmd_meeting(args: argparse.Namespace) -> int:
    project = _project(args)
    if any(value is not None for value in (args.date, args.title, args.details)):
        meeting = set_meeting(project, args.date, args.title, args.details)
        pack = _bound_pack(project)
        emit({"pack": pack.relative_to(project.root).as_posix() if pack else None, "meeting": meeting,
              "saveStatus": f"pending: {PRIVATE_ONLY.format('The meeting is')}"})
        return EXIT_OK
    emit({"pack": meeting_pack(project).relative_to(project.root).as_posix()})
    return EXIT_OK


def _ask(question: str, alone: str) -> bool:
    if not sys.stdin or not sys.stdin.isatty():
        raise WorkbenchError(alone, EXIT_ONBOARDING)
    try:
        return input(f"{question} [Yes/No] ").strip().casefold() in ("yes", "y")
    except (EOFError, KeyboardInterrupt) as exc:
        raise WorkbenchError(alone, EXIT_ONBOARDING) from exc


def cmd_confirm_access(args: argparse.Namespace) -> int:
    emit(_confirm_access(args.root, args.by, args.out))
    return EXIT_OK


def _confirm_access(root: Path, by: str, out: Path, what: str = "command") -> dict:
    project = Project(root, out)
    manifest = project.require_manifest()
    if not is_named_person(by) or project.exists(WORK_MARKER):
        raise WorkbenchError("confirm-access needs the project's Architecture folder and the person's name", EXIT_USAGE)
    location, shared = manifest["locations"], not manifest["project"].get("testRecord")
    if not shared and not _in_sync_folder(project.root.resolve()) and location.get("backend") not in (
            "sharepoint", "onedrive-sync"):
        return {"written": None, "next": "This local test project needs no confirmation. Go on."}
    if (out.is_symlink() or _in_sync_folder(out.resolve())
            or _short_form(out.resolve()).is_relative_to(_short_form(project.root.resolve()))):
        raise WorkbenchError("--out must be a private file outside the project and outside sync", EXIT_USAGE)
    folder = None
    if shared:
        _check_mapping_path(project.root)
        folder = _group_folder(location.get("sharepointRoot") or "")
    with suppress(WorkbenchError, OSError, ValueError, TypeError, AttributeError, KeyError, OverflowError):
        saved = _session_evidence(project, manifest, by, True, folder, "")
        if not shared or saved["access"] == "write":
            return {"written": None, "validUntil": saved["validUntil"], "next": "Your last confirmation is still valid."}
    alone = f"a person has to run this {what} in PowerShell and answer there; nothing was written"
    questions = [START_QUESTION]
    if shared:
        questions.append(f"Did you open {location['sharepointRoot']} in the browser, do you see this project there, "
                         "and may you change its files?")
    observed = now_utc()
    for question in questions:
        if not _ask(question, alone):
            raise WorkbenchError(f"not confirmed, so nothing was written. Clarify it, then run the {what} again",
                                 EXIT_ONBOARDING)
    evidence = {"operator": by, "syncCurrent": True, "singleWriter": True, "observedAt": iso(observed),
                "validUntil": iso(observed + _dt.timedelta(minutes=55)), "localRoot": str(project.root.resolve()),
                "recordId": _identity(manifest)["recordId"], "currentCycle": manifest["state"]["currentCycle"]}
    if shared:
        evidence.update(method="open-online", access="write", sharepointRoot=location["sharepointRoot"])
    write_json(out, evidence)
    return {"written": str(out), "validUntil": evidence["validUntil"], "next": "Go on with the next command."}


def _prepare_test_upload(project: Project, cycle: str, entry: dict) -> list[Path]:
    pages = list(_unmarked_test_pages(project, cycle))
    if not pages:
        return []
    review_rel = f"{REVIEWS_DIR}/{cycle}/"
    has_review = project.exists(review_rel + "review.json")
    if has_review:
        review = read_json(project.path(review_rel + "review.json"))
        reviewed = {rel for round_ in [*review.get("priorReviews", []), review]
                    for rel in round_.get("reviewedInputs", {})}
    else:
        reviewed = set()
    blocked = [rel for path, _ in pages if (rel := path.relative_to(project.root).as_posix()) in reviewed
               or entry.get("handoffDigest") or (has_review and rel.startswith(review_rel))]
    if blocked:
        raise WorkbenchError(f"test notice missing from reviewed pages ({_listed_names(blocked)}); add it before "
                             "reviewing again and prepare a fresh draft")
    for path, text in pages:
        _write_bytes(path, text.encode("utf-8"))
    return [path for path, _ in pages]


def cmd_upload(args: argparse.Namespace) -> int:
    folder = args.folder
    if args.action == "check":
        found = _compare_upload(folder, "Architecture/")
        if found["missing"]:
            step = f"Not all files are here yet: {SYNC_HINT}."
        elif any(found.values()):
            step = "Compare the named files with the uploaded project before you go on."
        else:
            step = "Every uploaded file is here. Go on with the next step."
        emit({"complete": not any(found.values()), **found, "next": step})
        return EXIT_FAIL if any(found.values()) else EXIT_OK
    _guard_upload_root(folder)
    cycle, entry = _upload_content(folder)
    _compatible_build(entry)  # The save refuses another build, too: then nothing is uploaded for nothing.
    # A draft has no manifest, but the test agent started its cycle.
    test = entry["project"].get("testRecord") if cycle == "C000" else _is_test_agent(entry.get("startedBy"))
    user = TEST_AGENT if test and args.user else args.user
    digests = _upload_digests(folder)
    if test:
        project = Project(folder / "Architecture" if cycle == "C000" else folder)
        for path in _prepare_test_upload(project, cycle, entry):
            digests[path.relative_to(folder).as_posix()] = _digest(path)
    commands = {}
    if args.pc_path is not None:
        path = _pc_path(args.pc_path)
        if not path.lower().endswith("\\architecture"):
            path = _pc_path(args.pc_path.strip().rstrip("\\/") + "\\Architecture")
        commands = _pc_commands(cycle, entry, path, user, args.helper_path)
        if cycle == "C000":
            entry["locations"]["localPath"] = path
            manifest = f"Architecture/{MANIFEST}"
            write_json(folder / manifest, entry)
            digests[manifest] = _digest(folder / manifest)
    files = _write_transfer_list(folder, digests)
    emit({"fileCount": len(files), "files": files, "pcCommands": commands, "savedLine": _saved_line(cycle, digests),
          "continueWith": _continue_with(entry["project"]["id"] if cycle == "C000" else entry.get("projectId"), cycle == "C000"),
          "next": _next_upload(len(files), commands, cycle == "C000")})
    return EXIT_OK


SAVE_LABEL = "Copy this line into Cowork:"
# Notes that need nobody. Everything else that a step of Cowork reports stays a warning, without its file and code.
INTERNAL = re.compile(r"no[- ]current[- ]render|renderer-unavailable|duplicate-removed|questions\.asked is ")
REPORTED = re.compile(r"^\S+/envelopes/\S+\.json: (?!this result of )(?:[a-z]+(?:-[a-z]+)+: )?")


class _SaveRun:
    """What one run of `save` shows, and its private result file."""

    def __init__(self, root: Path, private: Path, subject: str) -> None:
        self.access, self.path, self.subject, self.named = private / "access.json", private / "last-save.json", subject, False
        self.old = {}
        with suppress(WorkbenchError, OSError, ValueError):
            found = read_json(self.path)
            if isinstance(found, dict) and found.get("record") == str(root):
                self.old = found
        self.data = {"record": str(root), "passedList": self.old.get("passedList")}

    @staticmethod
    def say(*paragraphs: str) -> None:
        for text in paragraphs:
            print(f"{text}\n", flush=True)

    def keep(self, **values) -> None:
        self.data.update(values)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        write_json(self.path, self.data)

    def finish(self, status: str, line: str | None, **values) -> None:
        with suppress(OSError, WorkbenchError):  # The result doesn't depend on its private copy.
            self.keep(status=status, line=line, **values)
            self.name_file()
        if line:
            print(f"{SAVE_LABEL}\n{line}")

    def name_file(self) -> None:
        if not self.named:
            self.say(f"All details: {self.path}")
        self.named = True


def cmd_save(args: argparse.Namespace) -> int:
    """Everything that saves one upload. It prints text, and its last line goes back to Cowork."""
    root, cycle, local = Path(os.path.abspath(args.root)), args.cycle, os.environ.get("LOCALAPPDATA")
    subject, run, before = cycle or "Project", None, None
    try:
        if not is_named_person(args.by) or cycle and (not CYCLE_RE.match(cycle) or cycle == "C000"):
            raise WorkbenchError("the block needs the person's name and a cycle like C001. Ask Cowork for the block "
                                 "again", EXIT_USAGE)
        if not local:
            raise WorkbenchError("this command only works on a Windows PC (LOCALAPPDATA is missing). Use `cycle import`, "
                                 "`cycle summary` and `cycle commit` for a cycle, or run `save` on the PC for a new "
                                 "shared project", EXIT_USAGE)
        record = Project(root)
        if not cycle and not record.exists(MANIFEST):
            _require_files(_compare_upload(root.parent, "Architecture/"))
        slug = str(record.require_manifest()["project"].get("id")).removeprefix("PRJ-")
        if not SLUG_RE.match(slug):
            raise WorkbenchError("the project has no valid ID", EXIT_USAGE)
        run = _SaveRun(root, Path(local) / "ArchWorkbench" / slug, subject)
        record, before = Project(root, run.access), _digest(record.path(MANIFEST))
        line = _save_cycle(run, record, args.by, cycle) if cycle else _save_project(run, record, args.by)
        run.say(f"For the {'next' if cycle else 'first'} cycle, open a new conversation in Cowork and write: "
                f"{_continue_with(slug, first=not cycle)}")
        run.finish("saved", line)
        return EXIT_OK
    except (WorkbenchError, OSError) as exc:
        reason, code = " ".join(str(exc).split()).rstrip("."), getattr(exc, "code", EXIT_FAIL)
        if isinstance(exc, PermissionError) and Path(exc.filename or "").is_relative_to(root):
            # A new project is written in several steps, so only a cycle can say that nothing was changed.
            unchanged = cycle and _still_has(root / MANIFEST, before)
            reason = (f"OneDrive is holding a file of the project. {'Nothing was changed. ' if unchanged else ''}"
                      "Wait a minute and run the same block again")
        line, details = f"{subject} not saved: {reason}.", getattr(exc, "details", None)
        if SYNC_HINT in reason:
            _SaveRun.say(f"Not all files are here yet: {reason.replace('run it again', 'run the block again')}.")
            line, code = None, EXIT_FAIL
        elif isinstance(details, list) and details:
            _SaveRun.say("\n".join(["What has to be corrected:", *(f"- {problem}" for problem in details[:5])]))
        if run:
            run.finish("not saved", line, error=str(exc), details=details)
        elif line:
            print(f"{SAVE_LABEL}\n{line}")
        return code


def _require_files(found: dict[str, list[str]]) -> None:
    if found["missing"]:
        raise WorkbenchError(f"{len(found['missing'])} files of the upload are missing "
                             f"({_listed_names(found['missing'])}): {SYNC_HINT}", details=found)


def _listed_digests(folder: Path) -> dict[str, str] | None:
    with suppress(WorkbenchError, OSError, ValueError, KeyError, TypeError):
        listed = read_json(folder / TRANSFER_LIST)["files"]
        return listed if isinstance(listed, dict) else None
    return None


def _require_save_terminal() -> None:
    if not sys.stdin or not sys.stdin.isatty():
        raise WorkbenchError("a person has to run this block in PowerShell and answer there; nothing was written",
                             EXIT_ONBOARDING)


def _save_cycle(run: _SaveRun, record: Project, by: str, cycle: str) -> str | None:
    draft = record.root.parent / DRAFTS_DIR / cycle
    work = Project(run.path.parent / cycle / "work")
    manifest = record.require_manifest()
    state = manifest["state"]
    lock = state.get("lock") or {}
    if lock.get("flag") in RECOVERY_PHASES and lock.get("cycle") == cycle:
        _require_save_terminal()
        run.say(f"An earlier run was stopped while it wrote {cycle}. This run finishes it.")
        return _write_cycle(run, record, work, by, cycle)
    if cycle_number(state["currentCycle"]) >= cycle_number(cycle):
        terminal = _terminal_publication_status(record, manifest)
        if terminal and terminal["state"] != "terminal-verified":
            raise WorkbenchError(f"{cycle} was written, but files of the project are missing or were changed since. Wait "
                                 "until OneDrive has finished and run the block again. If that doesn't help, follow the "
                                 "recovery steps in the operating guide", EXIT_PARTIAL)
        if not (draft / TRANSFER_LIST).is_file():
            raise WorkbenchError(f"{cycle} is already in the project, and there is no upload here to compare it with")
        try:
            line = _saved_cycle_line(record, draft, cycle)
        except (WorkbenchError, OSError, ValueError) as exc:
            raise WorkbenchError(f"{cycle} is already in the project, but the current upload could not be verified "
                                 "as the one saved. Keep it and check the project in Cowork") from exc
        run.say(f"{cycle} is already saved. Nothing was changed.")
        return line
    listed, list_digest = _require_upload(draft)
    entry = Project(draft).cycle_record(cycle) or {}
    _require_save_terminal()
    run.say(_all_here(draft, listed))
    _confirm_access(record.root, by, run.access, "block")
    if _require_upload(draft)[1] != list_digest:
        raise WorkbenchError("the upload changed while waiting for confirmation. Run the block again")
    free = _work_is_free(work)
    older = not free and not _from_upload(work, draft, cycle)
    isolated = not (all(entry.get(key) for key in ("buildId", "baseDigest", "baseFilesDigest"))
                    and _review_verified(draft, cycle))
    if older:
        _replace_upload(run, record, draft, work, by, cycle, isolated=isolated)
        run.say("A new upload is here. The unchanged private copy of the earlier one was deleted.")
    elif free:
        _import_upload(record, draft, work, by, isolated=isolated)
    if isolated:
        run.say(f"The draft is ready for an independent review in {work.root}.")
        raise WorkbenchError("the independent review of these files is missing. Review the cycle first")
    if not (older or free):
        run.say(f"An earlier run already copied this upload to {work.root}. This run goes on with it.")
        try:
            start_cycle(record, work, by, None, False, True, False)
        except WorkbenchError as exc:
            raise WorkbenchError(f"the working copy stays because it could not be resumed: {exc}",
                                 exc.code, exc.details) from exc
    try:
        summary, shown_snapshot, rendered, problem = _save_cycle_summary(record, work, cycle)
    except WorkbenchError as exc:
        if not _drop_copy(run, record, work, by, cycle):
            raise WorkbenchError(f"the working copy stays on the PC: {exc}", exc.code, exc.details) from exc
        raise _in_cowork(exc) from exc
    if problem:
        _drop_copy(run, record, work, by, cycle)
        raise WorkbenchError(f"{problem}. Correct the cycle in Cowork", details=summary)
    changed = [rel for group in summary["changedFiles"].values() for rel in group]
    closed = summary["autoResolved"]
    run.say(rendered, f"{_count(changed, 'project file changes', 'project files change')}.",
            *([f"The reviews of this cycle closed {_count(closed, 'finding', 'findings')}."] if closed else []),
            *(f"Warning: {REPORTED.sub('', warning)}" for warning in summary["warnings"] if not INTERNAL.search(warning)))
    run.keep(status="waiting for the answer", line=None, summary=summary)
    run.name_file()
    name = record.require_manifest()["project"]["name"]
    if not _ask(f"Save {cycle} in {name} as {by}?",
                "the question wasn't answered. Run the block again to go on with it"):
        _drop_copy(run, record, work, by, cycle)
        raise WorkbenchError("the answer was No. Correct the cycle in Cowork, or run the block again", EXIT_ONBOARDING)
    return _write_cycle(run, record, work, by, cycle, shown_snapshot=shown_snapshot)


def _from_upload(project: Project, draft: Path, cycle: str) -> bool:
    drafted = (project.cycle_record(cycle) or {}).get("drafted") or {}
    return drafted.get("from") == _upload_id(draft, Project(draft).cycle_record(cycle) or {})


def _all_here(folder: Path, listed: dict[str, str]) -> str:
    names = [Path(rel).name for rel in sorted(listed) if _relabeled(folder / rel)]
    return "Every uploaded file is here." + (
        f" The content of these files wasn't compared, because Microsoft 365 may change them: {', '.join(names)}."
        if names else "")


def _saved_cycle_line(record: Project, draft: Path, cycle: str) -> str:
    """Bind the exact inventory used for the line to the committed upload."""
    saved = record.cycle_record(cycle) or {}
    identity = (saved.get("drafted") or {}).get("from")
    listed, list_digest = _require_upload(draft)
    matches = identity == list_digest
    if saved.get("handoffDigest"):
        rel = f"11-Cycle-History/{cycle}/cycle.json"
        data = (draft / rel).read_bytes()
        entry = json.loads(data.decode("utf-8"))
        matches = (hashlib.sha256(data).hexdigest() == listed.get(rel) and isinstance(entry, dict)
                   and entry.get("id") == cycle and entry.get("handoffDigest") == identity
                   and _handoff_digest(entry, listed) == identity)
    if not matches or _digest(draft / TRANSFER_LIST) != list_digest:
        raise WorkbenchError("the current inventory does not match the saved upload")
    return _saved_line(cycle, listed)


def _save_cycle_summary(record: Project, work: Project, cycle: str) -> tuple[dict, str, str, str | None]:
    record, work = Project(record.root, record.mapping_evidence), Project(work.root)
    _check_work_belongs(record, work)
    with _local_writer(work):
        shown_snapshot = _snapshot(work, cycle)
        summary = _summarize_cycle(record, work)
        blockers = summary["openBlockingFindings"]
        problem = (f"{_count(blockers, 'blocking finding is', 'blocking findings are')} open ({', '.join(blockers)})"
                   if blockers else _commit_blocker(work, summary))
        rendered = f"{short_summary(work)}\n\n{open_points(work)}" if not problem else ""
        if shown_snapshot != _snapshot(work, cycle):
            raise WorkbenchError("the working copy changed while preparing the summary. Run the block again")
        return summary, shown_snapshot, rendered, problem


def _import_upload(record: Project, draft: Path, work: Project, by: str, *, isolated: bool = False) -> None:
    try:
        import_draft(record, draft, work, by, isolated=isolated)
    except WorkbenchError as exc:
        raise _in_cowork(exc) from exc


def _in_cowork(exc: WorkbenchError) -> WorkbenchError:
    """Refused content is corrected in Cowork; other refusals name their own next step."""
    return WorkbenchError(f"{exc}. Correct the cycle in Cowork", details=exc.details) if exc.code == EXIT_FAIL else exc


def _count(items: list, one: str, more: str) -> str:
    return f"{len(items)} {one if len(items) == 1 else more}"


def _write_cycle(run: _SaveRun, record: Project, work: Project, by: str, cycle: str, *,
                 shown_snapshot: str | None = None) -> str | None:
    """Write a confirmed cycle. The evidence of access may have expired since the first question."""
    _confirm_access(record.root, by, run.access, "block")
    try:
        result = commit_cycle(record, work, by, shown_snapshot=shown_snapshot)
    except WorkbenchError as exc:
        try:
            state = _recovery_state(record.manifest() or {})
        except OSError:
            if exc.details:
                raise
            state = None  # Without details, only the error itself says whether another run helps.
        if exc.code != EXIT_PARTIAL or state is None:
            raise exc
        run.say(str(exc))
        # Without details the write stopped before its first file.
        rel = exc.details["failed"][0]["path"] if exc.details else MANIFEST
        lock = record.require_manifest()["state"]["lock"]
        staged = work.root.parent / str(lock.get("publication")) / rel
        target = record.path(rel)
        # A file error before a write was announced leaves nothing open. An announced write is never repeated,
        # so another run only helps if the file arrived.
        between = isinstance(exc.__cause__, OSError) and (lock.get("progress") or {}).get("inFlight") is None
        if (rel != MANIFEST and not between and staged.is_file()
                and not (target.is_file() and _shared_digest(target) == _shared_digest(staged))):
            raise WorkbenchError(f"{cycle} is only partly written, and the block can't finish it because of {rel}. Change "
                                 "nothing in the project and follow the recovery steps in the operating guide",
                                 EXIT_PARTIAL, exc.details) from exc
        raise WorkbenchError(f"{cycle} is only partly written; run the block again to finish it", EXIT_PARTIAL,
                             exc.details) from exc
    warnings = result.get("warnings") or []
    run.say(f"{cycle} is saved in {record.root}.", *(f"Warning: {warning}" for warning in warnings))
    run.data["warnings"] = warnings
    draft = record.root.parent / DRAFTS_DIR / cycle
    cleanup = not warnings and not result.get("alreadyCommitted")
    folders = []
    if cleanup:
        try:
            folders = [work.root.parent, *_delete_leftovers(record, work)]
        except (WorkbenchError, OSError) as exc:
            warning = f"could not check for leftover folders in {work.root.parent}: {exc}"
            warnings.append(warning)
            run.say(f"Warning: {warning}")
    try:
        line = _saved_cycle_line(record, draft, cycle)
    except (WorkbenchError, OSError, ValueError) as exc:
        warning = (f"could not verify the current upload in {draft} as the one saved. Keep the draft and check the "
                   "project in Cowork")
        warnings.append(warning)
        run.data["uploadError"] = str(exc)
        run.say(f"Warning: {warning}.")
        line = None
    if cleanup and line:
        folders.insert(1, draft)
    if folders:
        run.say("Nobody needs these folders any more, so you can delete them:\n" + "\n".join(
            f"- {folder}" for folder in folders))
    return line


def _discard_command(record: Project, work: Project, by: str) -> str:
    access = record.mapping_evidence
    return (f"python {_ps(str(Path(__file__).resolve()))} cycle discard --record {_ps(str(record.root))} "
            f"--work {_ps(str(work.root))} --user {_ps(by)}"
            + (f" --mapping-evidence {_ps(str(access))}" if access and Path(access).is_file() else ""))


def _why_copy_stays(record: Project, work: Project, by: str, cycle: str, *, older_upload: bool = False) -> str | None:
    """Only discard untouched work that owns the lock, or an older upload staged by this operator without a lock."""
    marker = read_json(work.root / WORK_MARKER)
    state = record.require_manifest()["state"]
    lock = state["lock"]
    if _pending_cycle(work) != cycle:
        return "lock"
    owned = lock.get("heldBy") == by and lock.get("cycle") == cycle and lock.get("workId") == marker["workId"]
    entry = work.cycle_record(cycle) or {}
    isolated = (older_upload and not lock.get("heldBy") and not lock.get("workId") and not record.open_cycle()
                and marker.get("uploadStagedBy") == by and marker.get("cycle") == cycle
                and marker.get("baseCycle") == state["currentCycle"] and entry.get("lockHolder") == by
                and (entry.get("drafted") or {}).get("in") == "cowork")
    if lock.get("flag") or not (owned or isolated):
        return "lock"
    _check_work_belongs(record, work)
    return "changed" if marker.get("uploadSnapshot") != _snapshot(work, cycle) else None


def _replace_upload(run: _SaveRun, record: Project, draft: Path, work: Project, by: str, cycle: str, *,
                    isolated: bool) -> None:
    """Keep the old upload until a replacement has passed import and staging."""
    with _local_writer(record), _local_writer(work):
        if not work.exists(WORK_MARKER) or _why_copy_stays(record, work, by, cycle, older_upload=True) is not None:
            run.say(f"{work.root} holds work that isn't from this upload. To delete it, run:",
                    _discard_command(record, work, by))
            raise WorkbenchError("other work is in the private folder on the PC. Delete it with the printed command "
                                 "if nobody needs it, then run the block again", EXIT_UNCOMMITTED)
        try:
            marker = read_json(work.root / WORK_MARKER)
            _import_draft(record, draft, work, by, isolated=isolated, replace_work_id=marker["workId"])
        except WorkbenchError as exc:
            raise _in_cowork(exc) from exc


def _drop_copy(run: _SaveRun, record: Project, work: Project, by: str, cycle: str) -> bool:
    """Remove a working copy that holds nothing but the upload. Any other one stays, and the result is False."""
    try:
        with _local_writer(record), _local_writer(work):
            reason = _why_copy_stays(record, work, by, cycle)
            if reason == "lock":
                run.say(f"The working copy in {work.root} stays: it no longer owns this cycle's lock.")
                return False
            if reason:
                run.say(f"The working copy in {work.root} was changed after the upload, so it stays. To delete it, run:",
                        _discard_command(record, work, by))
                return False
            _discard_cycle(record, work, by)
        run.say("Nothing was saved, and the private working copy was deleted.")
    except (WorkbenchError, OSError) as exc:
        run.say(f"Nothing was saved. The private working copy stays, because it couldn't be deleted: {exc}",
                "Run the block again and answer No to delete it.")
    return True


def _delete_leftovers(record: Project, work: Project) -> list[Path]:
    """Delete what stopped runs of this cycle left beside the working copy. Return what couldn't be deleted."""
    own, kept = {"record": str(record.root.resolve()), "work": str(work.root.resolve()),
                 "recordId": _identity(record.require_manifest())["recordId"]}, []
    for folder in sorted(work.root.parent.iterdir()):
        if not re.match(r"tmp|previous-|wb-publish-", folder.name) or folder.is_symlink() or folder == work.root:
            continue
        with suppress(WorkbenchError, OSError, ValueError, AttributeError):
            left = read_json(folder / WORK_MARKER)
            if all(left.get(key) == value for key, value in own.items()) and _discard_folder(folder):
                kept.append(folder)
    return kept


def _save_project(run: _SaveRun, record: Project, by: str) -> str:
    folder, manifest = record.root.parent, record.require_manifest()
    listed = folder / TRANSFER_LIST
    passed, state = _digest(listed) if listed.is_file() else None, manifest["state"]
    known = run.old.get("status") == "saved" and str(run.old.get("line")).startswith("Project saved")
    if state["currentCycle"] != "C000" or (known and state.get("readiness") not in (None, "not-ready")
                                           and passed in (None, run.old["passedList"])):
        run.say("This project is already saved. Nothing was changed.")
        return run.old["line"] if known else _saved_line("C000", _listed_digests(folder))
    found = _compare_upload(folder, "Architecture/")
    _require_files(found)
    different = found["changed"] + found["unexpected"]
    if different and passed != run.old.get("passedList"):  # This command itself changes the project after the check.
        raise WorkbenchError(f"the project differs from the uploaded files ({_listed_names(different)}). Compare them "
                             "with the uploaded project in Cowork", details=found)
    _require_save_terminal()
    before_access = {rel: _shared_digest(folder / rel) for rel in different}
    run.say(_all_here(folder, _listed_digests(folder) or {}))
    _confirm_access(record.root, by, run.access, "block")
    shared = not manifest["project"].get("testRecord")

    def ready(*accepted: str, **options) -> dict:
        result = _evaluate_readiness(record, argparse.Namespace(**{"attest": [], "by": by, "write": True,
                                                                   "no_material_yet": False, **options}))
        open_checks = [check.get("note") or check["id"] for check in result["blocking"] if check["id"] not in accepted]
        if open_checks:
            raise WorkbenchError(f"the project isn't ready: {'; '.join(open_checks)}. Clarify it in Cowork, then run the "
                                 "block again", details=result)
        return result

    with _local_writer(record):
        listed_digests = _listed_digests(folder)
        found = _compare_upload(folder, "Architecture/")
        _require_files(found)
        after_access = {rel: _shared_digest(folder / rel) for rel in found["changed"] + found["unexpected"]}
        if listed_digests is None or _digest(listed) != passed or after_access != before_access:
            raise WorkbenchError("the upload changed while waiting for confirmation. Run the block again", details=found)
        source_data = (folder / "sources.json").read_bytes()
        if hashlib.sha256(source_data).hexdigest() != before_access.get("sources.json", listed_digests.get("sources.json")):
            raise WorkbenchError("sources.json is not from the checked upload. Run the block again")
        try:
            rows = json.loads(source_data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise WorkbenchError("sources.json isn't valid JSON. Correct it in Cowork") from exc
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise WorkbenchError("sources.json isn't a list of sources. Correct it in Cowork")
        run.keep(status="started", line=None, passedList=passed)
        ready("R9", attest=["R5=pass", "R6=pass"] if shared else [], write=shared)
        registered = {(item.get("title"), item.get("location")) for item in record.items("SRC")}
        missing = [row for row in rows if (row.get("title"), row.get("location")) not in registered]
        if missing and len(missing) < len(rows):
            raise WorkbenchError("some sources are already registered, but these aren't: "
                                 f"{', '.join(str(row.get('title')) for row in missing)}. Register them in Cowork")
        if missing:
            _guard_record(record, writing=True)
            _add_items(record, "SRC", missing)
        checked = lint_tree(record)
        if not checked["ok"]:
            raise WorkbenchError(f"the project has errors: {'; '.join(checked['problems'][:3])}", details=checked)
        result = ready(no_material_yet=not rows)
        _setup_saved(record)
    run.data["summary"] = result
    exceptions = [f"- {check['id']}: {check.get('note')}" for check in result.get("checks", [])
                  if check["result"] == "exception"]
    run.say(f"The project is saved in {record.root}. Sources: {len(rows)}. Readiness: {result['readiness']}.",
            *(["\n".join(["Accepted exceptions:", *exceptions])] if exceptions else []),
            f"Nobody needs {TRANSFER_LIST} and sources.json in {folder} any more, so you can delete them.")
    return _saved_line("C000", listed_digests)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="workbench.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", action="version", version=f"workbench.py {VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)

    def command(name: str, func, root: bool = True, **kwargs) -> argparse.ArgumentParser:
        p = sub.add_parser(name, **kwargs)
        if root:
            p.add_argument("--root", required=True, help="the Architecture folder (record or working copy)")
            if name != "init":
                p.add_argument("--mapping-evidence", type=Path, help="private current group mapping verification JSON")
        p.set_defaults(func=func)
        return p

    command("build-info", cmd_build_info, root=False,
            help="verify and print the content ID and thirteen role versions")
    p = command("research", cmd_research, help="check public product and capability terms locally, without searching")
    p.add_argument("--product", required=True)
    p.add_argument("--capability", required=True)
    p = command("mediated", cmd_mediated, root=False, help="check connector eligibility or compare sample bytes")
    actions = p.add_subparsers(dest="action", required=True)
    actions.add_parser("check", help="report missing guarantees without writing a record")
    compare = actions.add_parser("compare", help="compare separate files, not cloud identity or version")
    compare.add_argument("--source", type=Path, required=True)
    compare.add_argument("--download", type=Path, required=True)
    p = command("transfer", cmd_transfer, root=False, help="carry discovery from a read-only chat to a working copy")
    actions = p.add_subparsers(dest="action", required=True)
    pack = actions.add_parser("pack", help="check a chat's items against the record and write one private file")
    pack.add_argument("--root", required=True, help="the Architecture record; it is only read")
    pack.add_argument("--mapping-evidence", type=Path, help="private current group mapping verification JSON")
    pack.add_argument("--file", required=True, help="the items file (transfer.schema.json, $defs.items)")
    pack.add_argument("--out", type=Path, required=True, help="a new file in a private folder outside sync")
    show = actions.add_parser("show", help="list everything in a transfer file for one confirmation")
    show.add_argument("--file", required=True)
    apply = actions.add_parser("apply", help="after one named confirmation, add the whole set or nothing")
    apply.add_argument("--root", required=True, help="an open private working copy, never the record")
    apply.add_argument("--mapping-evidence", type=Path, help="private current group mapping verification JSON")
    apply.add_argument("--file", required=True)
    apply.add_argument("--digest", required=True, help="the digest that `show` listed")
    apply.add_argument("--confirmed-by", required=True, help="the person who confirmed the list")
    p = command("upload", cmd_upload, root=False, help="prepare files for the upload from Cowork, or check them on the PC")
    actions = p.add_subparsers(dest="action", required=True)
    prepare = actions.add_parser("prepare", help="write the list of files into a cycle folder or a new project")
    prepare.add_argument("--folder", type=Path, required=True, help="the private folder that will be uploaded")
    prepare.add_argument("--pc-path", help="the synced project folder on the person's PC, as the person sees it there")
    prepare.add_argument("--user", default="", help="the person who finishes the save on the PC")
    prepare.add_argument("--helper-path", help="workbench.py on the PC, if it isn't in the installed skill")
    check = actions.add_parser("check", help="compare an uploaded new project with its list; it only reads")
    check.add_argument("--folder", type=Path, required=True)
    p = command("confirm-access", cmd_confirm_access, root=False,
                help="ask the person in the terminal and write the private file for --mapping-evidence")
    p.add_argument("--root", type=Path, required=True, help="the project's Architecture folder on the PC")
    p.add_argument("--by", required=True, help="the person who answers")
    p.add_argument("--out", type=Path, required=True, help="a private file outside the project and outside sync")
    p = command("save", cmd_save, root=False,
                help="on the PC: check, confirm and save an uploaded cycle or new project in one run")
    p.add_argument("--root", type=Path, required=True, help="the project's Architecture folder on the PC")
    p.add_argument("--by", required=True, help="the person who saves and answers")
    p.add_argument("--cycle", help="the uploaded cycle; without it, the new project")
    p = command("init", cmd_init, help="create the project tree, manifest, registers, and C000")
    p.add_argument("--name", required=True)
    p.add_argument("--customer", required=True)
    p.add_argument("--initiative", required=True)
    p.add_argument("--classification", required=True)
    p.add_argument("--primary-owner", required=True)
    p.add_argument("--secondary-owner")
    p.add_argument("--slug")
    p.add_argument("--engagement-type", default="other", choices=["co-innovation", "MVP", "assessment", "other"])
    p.add_argument("--sharepoint-url")
    p.add_argument("--backend", choices=["sharepoint", "onedrive-sync", "local"])
    p.add_argument("--workspace")
    p.add_argument("--team-channel")
    p.add_argument("--code-repository")
    p.add_argument("--decider", action="append")
    p.add_argument("--reviewer", action="append")
    p.add_argument("--mcp", action="append")
    p.add_argument("--renderer", default="mermaid", choices=["mermaid", "drawio", "mermaid+drawio", "none"])
    p.add_argument("--next-meeting-date")
    p.add_argument("--next-meeting-title")
    p.add_argument("--no-material-yet", action="store_true")
    p.add_argument("--test-record", action="store_true",
                   help="a test record (for example in personal OneDrive): R5 becomes an exception and every "
                        "status page carries a test banner")

    p = command("destination", cmd_destination, help="open the selected record read-only and check its identity",
                epilog="Shared records: independently check the online folder and access. Supply a private JSON "
                       "object outside sync and work: operator (name), method (open-online or host-resolution), "
                       "access (read or write), syncCurrent (true), singleWriter (true for writes: nobody else "
                       "is editing), observedAt and validUntil (UTC timestamps, "
                       "at most one hour apart), localRoot (absolute path), sharepointRoot (canonical folder URL), "
                       "recordId and currentCycle. Refresh once it expires, after a save or on any change. Never include "
                       "credentials. Test records in a synced folder leave out method, access and sharepointRoot.")
    p.add_argument("--record-id", help="expected immutable record ID when known")
    p.add_argument("--sharepoint-url", help="resolved shared folder for the current mapping")
    p.add_argument("--access", choices=["read", "write"], default="read",
                   help="current operator's independently confirmed access; not a grant")
    command("diagnose", cmd_diagnose, help="inspect a record without writing or reinitializing it")
    p = command("meeting", cmd_meeting, help="reserve this meeting instance and outcome in the open working copy")
    p.add_argument("--date", help="date of the next meeting: yyyy-mm-dd or TBD; an existing pack keeps its pages")
    p.add_argument("--title", help="title of the next meeting")
    p.add_argument("--details", help="time, place and limits of the next meeting in one line; another date removes them")
    p = command("readiness", cmd_readiness, help="evaluate readiness checks R1–R12")
    p.add_argument("--attest", action="append", help="R5|R6|R7|R8=pass|fail|exception[:note]")
    p.add_argument("--by")
    p.add_argument("--no-material-yet", action="store_true")
    p.add_argument("--write", action="store_true")

    p = command("validate", cmd_validate, help="validate every state file against the schemas")
    p.add_argument("files", nargs="*")
    command("lint", cmd_lint, help="check IDs, links, required sections, and contract rules")
    p = command("next-id", cmd_next_id, help="the next free ID for a prefix")
    p.add_argument("prefix")
    p = command("add", cmd_add, help="add a validated item (or a list) to its register")
    p.add_argument("--prefix", required=True, choices=sorted(PREFIX_REGISTER))
    p.add_argument("--file", required=True, help="JSON file, or - for stdin")
    p = command("assess", cmd_assess, help="mode (§9.3), sparse context, maturity, allowed depth")
    p.add_argument("--handoff", action="store_true", help="persist mode after discovery, before design")
    p = command("depth", cmd_depth, help="set a topic's depth level or applicability")
    p.add_argument("--topic", required=True)
    p.add_argument("--level", choices=["L0", "L1", "L2", "L3", "L4"])
    p.add_argument("--applies", choices=["yes", "no"])
    p.add_argument("--basis", nargs="*")
    p.add_argument("--note")

    p = command("question", cmd_question,
                help="add, select, render, answer, and defer questions; the live-question budget and stop reason")
    p.add_argument("action", choices=["add", "start", "continue", "next", "card", "answer", "defer", "budget", "summary",
                                      "stop", "follow-up", "reopen"])
    p.add_argument("--access", choices=["unverified", "read-only", "local-write-candidate"], default="unverified",
                   help="summary: display the current destination check result; never grants access")
    p.add_argument("--upload-to", metavar="FOLDER",
                   help="summary: return the card to show directly before the files of a cycle are uploaded")
    p.add_argument("--round-size", type=int, help="start: technical questions per round (5-10, default 5)")
    p.add_argument("--decision", action="append", default=[], metavar="NAME",
                   help=f"start: a technology that the round is about ({', '.join(DECIDING_FACTS)}), or none; repeat it for each")
    p.add_argument("--known", action="append", default=[], metavar="CODE=ID",
                   help="start, next: a deciding fact that a source or an answer gives or makes pointless; repeat it for each")
    p.add_argument("--follow-up")
    p.add_argument("--id")
    p.add_argument("--file", default="-")
    p.add_argument("--limit", type=int, default=1, help="questions to return in `ask` (one at a time by default)")
    p.add_argument("--include-non-blocking", action="store_true",
                   help="next: the person asked to go through the open questions too")
    p.add_argument("--format", choices=["markdown", "text", "json", "native"], default="markdown",
                   help="card: native = the ask_user single-select request; text = the numbered fallback")
    p.add_argument("--mark-asked", action="store_true")
    p.add_argument("--person-requested", action="store_true",
                   help="card --mark-asked: the person asked for this non-blocking question")
    p.add_argument("--from-request", action="store_true",
                   help="answer: the person gave this answer in their own request, unprompted")
    p.add_argument("--response-source", choices=RESPONSE_SOURCES,
                   help="required for choices 2, 3, 4 and 6 and for CP6: who gave the answer; delegated stays a "
                        "proposal; scripted is a test agent, only in test records")
    p.add_argument("--reason", choices=STOP_REASONS, help="stop: why clarification stopped this cycle")
    p.add_argument("--choice", type=int, help="explicit choice 1–6; use --skip for an explicit Skip")
    p.add_argument("--skip", action="store_true", help="answer: persist an explicit native Skip on the pending card")
    p.add_argument("--text", help="answer: the person's own words; with --choice 5 the explanation; stop: a note")
    p.add_argument("--evidence", help="answer: the EVD ID of a statement in a file that answers the question")
    p.add_argument("--by", help="who answered (default: user)")
    p.add_argument("--classification", choices=FREE_TEXT_CLASSES)
    p.add_argument("--record-assumption", action="store_true")
    p.add_argument("--impact", choices=["low", "medium", "high"], default="medium")
    p.add_argument("--role")
    p.add_argument("--meeting")
    p.add_argument("--defer-owner", "--owner", dest="defer_owner")
    p.add_argument("--defer-until", "--until", dest="defer_until")
    p.add_argument("--render", action="store_true", help="re-render the verification backlog and status")

    p = command("option", cmd_option, help="record a technology decision, or a person's option selection (CP3)")
    p.add_argument("action", choices=["select", "recommendation", "text"])
    p.add_argument("--dp", help="the decision point; `text` shows all decisions without it")
    p.add_argument("--option")
    p.add_argument("--by", help="the person who answered the CP3 card")
    p.add_argument("--reason", help="technology only: `Why:`, `This would change it:` and, if needed, "
                                    "`Check before acceptance:`; the helper adds the facts")
    p.add_argument("--fact", action="append", help="with --reason: the ID of a deciding fact; replaces the recorded list")
    p.add_argument("--objection", help="with --reason: a person's own words against the decision")
    p.add_argument("--objection-by", help="the person who objects")
    p.add_argument("--write", action="store_true")
    p = command("adr", cmd_adr, help="accept a proposed ADR with a named decider (CP5)")
    p.add_argument("action", choices=["accept"])
    p.add_argument("--id", required=True)
    p.add_argument("--by", help="who accepts; leave it out if the helper kept an earlier yes")
    p.add_argument("--on", help="the day on which the person agreed: yyyy-mm-dd; today by default")

    p = sub.add_parser("route", help="finding type → skill (§18.4), or the route plan for open findings")
    p.add_argument("--root")
    p.add_argument("--mapping-evidence", type=Path, help="private current group mapping verification JSON")
    p.add_argument("--type")
    p.set_defaults(func=cmd_route)

    p = command("review", cmd_review, help="deterministic review checks and the review outcome")
    p.add_argument("action", choices=["checks", "outcome", "changes"])
    p.add_argument("--results", metavar="FILE|-", help="what the reviewer found for each entry of `read`")
    p.add_argument("--exclude", action="append", metavar="CHECK:REF=REASON",
                   help="document a new false-positive candidate on checks --write")
    p.add_argument("--write", action="store_true")
    p.add_argument("--scope", choices=["delta", "full", "affected", "requested"], default="delta")
    p.add_argument("--trigger")
    p.add_argument("--version", default=VERSION)
    p.add_argument("--no-longer-detected", nargs="*", metavar="F-ID[=REF,...]",
                   help="open findings the reviewer re-checked and no longer detects (D1)")
    p.add_argument("--rechecked", nargs="+", metavar="F-ID", help="earlier corrections verified on changed inputs")
    p.add_argument("--record", help="actual base for final-round checks if there is no working-copy marker")

    p = command("finding", cmd_finding,
                help="a person's disposition of a finding (CP6), or settle findings a re-review no longer detects")
    p.add_argument("action", choices=["dispose", "settle"])
    p.add_argument("--id")
    p.add_argument("--disposition")
    p.add_argument("--by")
    p.add_argument("--note")
    p.add_argument("--ref")
    p.add_argument("--owner")
    p.add_argument("--until")

    p = command("envelope", cmd_envelope, help="check a skill's result envelope")
    p.add_argument("action", choices=["check"])
    p.add_argument("file")
    p.add_argument("--record", action="store_true", help="store it in the cycle record and log the skill run")

    p = command("gate", cmd_gate, help="opt-in gates for spikes (CT-08) and demos (CT-09)")
    p.add_argument("kind", choices=["spike", "demo"])
    p.add_argument("--id", required=True)
    p.add_argument("--stage", choices=["request", "prototype", "publish"], default="request")

    p = command("approve", cmd_approve, help="record a checkpoint decision (CP1–CP8)")
    p.add_argument("--checkpoint", required=True, choices=CHECKPOINTS)
    p.add_argument("--by", required=True)
    p.add_argument("--decision", required=True)
    p.add_argument("--ref", action="append")
    p.add_argument("--basis", choices=APPROVAL_BASES, default="asked",
                   help="asked (default); explicit-request or prior-decision for CP1 only")
    p.add_argument("--quote", help="explicit-request: the person's own words")
    p.add_argument("--official-docs", action="store_true",
                   help=f"CP1: include or exclude the pages of {', '.join(OFFICIAL_HOSTS)} for the whole project")

    p = sub.add_parser("lock", help="the project lock in the record's manifest")
    p.add_argument("--mapping-evidence", type=Path, help="private current group mapping verification JSON")
    p.add_argument("action", choices=["acquire", "release", "status"])
    p.add_argument("--record", required=True)
    p.add_argument("--user", default="")
    p.add_argument("--take-over", action="store_true")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_lock)

    p = sub.add_parser("cycle", help="start, summarize, commit, discard, or import a cycle drafted in Cowork")
    p.add_argument("--mapping-evidence", type=Path, help="private current group mapping verification JSON")
    p.add_argument("action", choices=["start", "status", "summary", "delta", "commit", "discard", "import", "stage",
                                      "preflight", "provisional", "handoff", "reconcile"])
    p.add_argument("--backup", help="reconcile: trusted idle record backup after owner restoration")
    p.add_argument("--evidence", help="provisional: authorized EVD-### for the early brief")
    p.add_argument("--before-review", action="store_true",
                   help="preflight: check the draft before review; not a verified transfer")
    p.add_argument("--draft-only", action="store_true", help="start: report draft identity without writes or a lock")
    p.add_argument("--record", required=True)
    p.add_argument("--work", help="working copy (default: <record>-work next to the record)")
    p.add_argument("--draft", help="import: the folder where Cowork drafted the cycle (D2)")
    p.add_argument("--user", default="")
    p.add_argument("--trigger")
    p.add_argument("--enable", action="append", choices=list(OPTIONAL_WORK), default=[],
                   help="start: switch experiments (spike) or demos (demo) on for the project; repeatable")
    p.add_argument("--take-over", action="store_true")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--discard", action="store_true")
    p.add_argument("--confirmed-by", default="")
    p.set_defaults(func=cmd_cycle)

    p = command("diagrams", cmd_diagrams,
                help="draw the pictures of the current diagrams, or record rendered files")
    p.add_argument("action", choices=["draw", "sync", "record", "check"])
    p.add_argument("--source-digest")
    p.add_argument("--id")
    p.add_argument("--outputs", nargs="+")
    p.add_argument("--cycle")

    p = command("render", cmd_render, help="regenerate START-HERE, current status, the backlog, or the context summary")
    p.add_argument("what", choices=["start-here", "current-status", "backlog", "context-summary", "handoff", "all"])
    return parser


def _name_test_agent(args: argparse.Namespace) -> set[str]:
    """In a test project the helper names the test agent wherever a person acts, and returns the names that it replaced.
    The owner calls `reconcile`."""
    place = getattr(args, "record", None) or getattr(args, "root", None)
    if getattr(args, "action", None) == "reconcile":
        return set()
    try:
        if not _is_test_project(Project(place)):
            return set()
    except (WorkbenchError, OSError, KeyError, TypeError, AttributeError):
        return set()  # The command itself reports a missing or broken manifest.
    given = {getattr(args, key, None) for key in ("by", "user", "confirmed_by")}
    for key in ("by", "user", "confirmed_by", "owner", "defer_owner"):
        if getattr(args, key, None):
            setattr(args, key, TEST_AGENT)
    if getattr(args, "response_source", None) == "human":
        args.response_source = "scripted"
    return {name for name in given if is_named_person(name) and not _is_test_agent(name)}


def _remember(args: argparse.Namespace, names: set[str]) -> None:
    """Only the private working copy knows whom the test agent replaced, so that no page names this person (#513)."""
    private = args.command == "cycle" and not args.draft_only
    marker = Path(_work_dir(args) if private else getattr(args, "root", None) or "") / WORK_MARKER
    if names and marker.is_file() and not names <= (old := set((data := read_json(marker)).get("signedIn", []))):
        write_json(marker, {**data, "signedIn": sorted(names | old)})


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    replaced = _name_test_agent(args)
    try:
        read_only_render = args.command == "render" and getattr(args, "what", None) == "current-status"
        if getattr(args, "root", None) and not read_only_render and args.command not in (
                "confirm-access", "destination", "diagnose", "init", "readiness", "save"):
            project = _project(args)
            _guard_record(project, writing=(args.command, getattr(args, "action", None)) != ("transfer", "pack"))
        code = args.func(args)
        _remember(args, replaced)
        return code
    except WorkbenchError as exc:
        payload = {"error": str(exc)}
        if exc.details is not None:
            payload["details"] = exc.details
        print(json.dumps(payload, indent=2, ensure_ascii=False), file=sys.stderr)
        return exc.code


if __name__ == "__main__":
    sys.exit(main())
