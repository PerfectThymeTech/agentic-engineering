"""Bounded CI repair decisions (#252): read-only evidence and repair questions.

Nothing here grants a repair, edits the ledger, completes convergence or merges. Pull request
comments and run data are untrusted: they are validated as data and rendered as plain text.
A missing fact, a transient failure or a disputed review is a named stop, never a defect.

Command line (the agent's entry point, run from the repository root on the pull request's head):
send one JSON object on stdin with `operation` (`question`, `decide`, `preflight` or `publish`),
`pr`, `feature_dir`, `identity`, `evidence` and `scope`; `preflight` and `publish` add `route`, and
`publish` adds `results`, `generated` and `headline`. Each evidence item names only its defect,
task, outcome, failed `run` and `job` and the local reproduction: the workflow, latest attempt, job,
step, conclusion and tested revisions are read from GitHub at every operation, never taken from the
request. It reads the pull request, its changed files, comments and runs itself and prints one JSON
object: the result, or `{"stop": reason}` (exit 2).
Environment: GITHUB_REPOSITORY, BLOCKED_USERS, gh credentials, and GITHUB_RUN_ID and
GITHUB_RUN_ATTEMPT for the implementing run.
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime
from functools import cache
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable
from urllib.parse import quote

import auto_continue
import ci_recovery as recovery
import sdd_gates

SHA_RE = re.compile(r"[0-9a-f]{40}")
REPO_RE = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
FEATURE_RE = re.compile(r"[0-9]{3,}-[a-z0-9]+(?:-[a-z0-9]+)*")
DEFECT_RE = re.compile(r"D[1-9][0-9]{0,3}")
TASK_RE = re.compile(r"T[0-9]{3,4}")
OUTCOME_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+){0,15}")
# Names from run data: no markup, mentions, links, code spans, separators or line breaks.
NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._()/-]{0,99}")
WORKFLOW_RE = re.compile(r"\.github/workflows/[A-Za-z0-9_.-]{1,80}\.ya?ml")
PATH_RE = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+){0,15}")
TEST_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_.]{0,199}")
MARKER_RE = re.compile(
    r"\A<!-- sdd-repair-question v1 task=(T[0-9]{3,4}) supersedes=([0-9,]*) replaces=([0-9,]*) -->\n")
REVIEW_CHECKS = frozenset({"SDD gates", "SDD review triage", "SDD spec review"})
REVIEW_WORKFLOWS = frozenset({"sdd-gates.yml", "sdd-review-triage.lock.yml", "sdd-spec-review.lock.yml"})
ESCAPES = {ord(c): f"&#{ord(c)};" for c in "\\[]`@#/*_~|!"}
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


class Stop(ValueError):
    """A named investigation stop. It never authorizes a change."""


@dataclass(frozen=True)
class Target:
    """Question.target: the pull request revision a question and its answers are bound to."""
    repo: str
    number: int
    head: str
    base: str
    tested: str


@dataclass(frozen=True)
class Failure:
    id: str
    outcome: str
    workflow: str
    check: str
    step: str
    run: int
    attempt: int
    job: int
    test: str


@dataclass(frozen=True)
class Obligation:
    feature: str  # Obligation.identity: feature, issue, approval and comparison ordinal
    issue: int
    approval: str
    ordinal: int
    task: str  # Obligation.failures: one task's reproduced defects
    failures: tuple[Failure, ...]
    paths: tuple[str, ...]  # Obligation.scope: permitted edits, required checks and remaining blockers
    checks: tuple[str, ...]
    blockers: tuple[str, ...]
    episode: int = 1  # the ledger's repair episode: entries into `repair-required` so far


@dataclass(frozen=True)
class Disproval:
    """A defect a later hosted attempt passed on the same inputs: it retires without a grant."""
    id: str
    run: int
    attempt: int
    job: int

    def record(self) -> str:
        return f"repair disproved: {self.id} by run {self.run} attempt {self.attempt}"


@dataclass(frozen=True)
class Question:
    """Question.id is the original comment ID of a verified, unedited question for this target."""
    id: int
    url: str
    created_at: str
    task: str
    defects: tuple[str, ...]
    target: Target
    supersedes: tuple[int, ...]
    replaces: tuple[int, ...]


@dataclass(frozen=True)
class Ask:
    body: str


@dataclass(frozen=True)
class Reuse:
    question: Question


def _time(value: object) -> datetime | None:
    try:
        return datetime.strptime(value, TIME_FORMAT) if isinstance(value, str) else None
    except ValueError:
        return None


def _plain(text: str) -> str:
    """Agent-written text as inert Markdown: no mentions, links, code, tables or line breaks."""
    return html.escape(" ".join(text.split()), quote=False).translate(ESCAPES)


def _missing(field: str, where: str) -> Stop:
    return Stop(f"missing evidence{where}: {field}")


def _number(item: dict, field: str, where: str) -> int:
    value = item.get(field)
    if type(value) is not int or value <= 0:
        raise _missing(field, where)
    return value


def _sha(item: dict, field: str, where: str) -> str:
    value = item.get(field)
    if not isinstance(value, str) or not SHA_RE.fullmatch(value):
        raise _missing(field, where)
    return value


def _name(item: dict, field: str, pattern: re.Pattern, where: str) -> str:
    value = item.get(field)
    if not isinstance(value, str) or not value:
        raise _missing(field, where)
    if not pattern.fullmatch(value):
        raise Stop(f"untrusted {field}{where}")
    return value


def _target(target: Target) -> None:
    if (not isinstance(target, Target) or not isinstance(target.repo, str) or not REPO_RE.fullmatch(target.repo)
            or type(target.number) is not int or target.number <= 0
            or not all(isinstance(sha, str) and SHA_RE.fullmatch(sha)
                       for sha in (target.head, target.base, target.tested))):
        raise Stop("missing evidence: pull request target")


def _failure(item: object, target: Target, tasks: frozenset[str]) -> tuple[str, Failure]:
    if not isinstance(item, dict):
        raise _missing("defect", "")
    defect = item.get("id")
    if not isinstance(defect, str) or not DEFECT_RE.fullmatch(defect):
        raise _missing("defect ID", "")
    where = f" for {defect}"
    task = item.get("task")
    if not isinstance(task, str) or not TASK_RE.fullmatch(task):
        raise _missing("task", where)
    outcome = _name(item, "outcome", OUTCOME_RE, where)
    workflow = _name(item, "workflow", WORKFLOW_RE, where)
    check = _name(item, "check", NAME_RE, where)
    step = _name(item, "step", NAME_RE, where)
    run, attempt, latest, job = (_number(item, field, where) for field in ("run", "attempt", "latest_attempt", "job"))
    head, base, tested = (_sha(item, field, where) for field in ("head", "base", "tested"))
    conclusion, runner = item.get("conclusion"), item.get("runner")
    if not isinstance(conclusion, str) or type(runner) is not bool:
        raise _missing("conclusion", where)
    reproduction = item.get("reproduction")
    if not isinstance(reproduction, dict) or type(reproduction.get("failed")) is not bool:
        raise _missing("reproduction", where)
    test = _name(reproduction, "test", TEST_RE, where)

    if check in REVIEW_CHECKS or workflow.rsplit("/", 1)[-1] in REVIEW_WORKFLOWS:
        raise Stop(f"review gate, not a code defect{where}: settle the review decision separately")
    if conclusion != "failure" or not runner:
        raise Stop(f"transient or infrastructure failure{where}: retry the check instead of repairing")
    if (head, base, tested) != (target.head, target.base, target.tested) or attempt != latest:
        raise Stop(f"stale evidence{where}: recheck on the current head and the latest attempt")
    if not reproduction["failed"]:
        raise Stop(f"{defect} is not reproduced: show the failing test first")
    if task not in tasks:
        raise Stop(f"{defect} is outside the approved tasks")
    return task, Failure(defect, outcome, workflow, check, step, run, attempt, job, test)


def obligation(identity: dict, evidence: list, scope: dict, target: Target, ledger: dict,
               tasks: Iterable[str]) -> Obligation:
    """A confirmed, in-scope repair obligation on the post-bookkeeping head, or a named stop."""
    _target(target)
    feature, issue = identity.get("feature"), identity.get("issue")
    if not isinstance(feature, str) or not FEATURE_RE.fullmatch(feature) or type(issue) is not int or issue <= 0:
        raise _missing("feature identity", "")
    approval = _sha(identity, "approval", "")
    ordinal = _number(identity, "ordinal", "")
    approved = frozenset(task for task in tasks if isinstance(task, str) and TASK_RE.fullmatch(task))

    data = ledger["data"]
    if data.get("feature") != feature or data.get("issue") != str(issue):
        raise Stop("the ledger belongs to another feature")
    problem = auto_continue.repair_problem(ledger)
    if "malformed" in problem:
        raise Stop(problem)
    if data.get("repair", "none") != "repair-required":
        raise Stop("record the repair obligation in the ledger first, then recheck on the new head")
    if data.get("approval") != "approved":
        raise Stop("implementation isn't approved")
    episode = sum(1 for entry in ledger["history"] if EPISODE_RE.fullmatch(entry))

    if not isinstance(evidence, list) or not evidence:
        raise Stop("no defect to repair")
    found = [_failure(item, target, approved) for item in evidence]
    failures = tuple(sorted((failure for _, failure in found), key=lambda f: int(f.id[1:])))
    if len({f.id for f in failures}) != len(failures):
        raise Stop("duplicate defect ID")
    if len({f.outcome for f in failures}) != len(failures):
        raise Stop("duplicate defect outcome")
    if len({task for task, _ in found}) != 1:
        raise Stop("defects span several tasks: ask one question per task")

    if not isinstance(scope, dict):
        raise Stop("missing scope")
    paths, checks, blockers = scope.get("paths"), scope.get("checks"), scope.get("blockers")
    if not isinstance(paths, list) or not paths or not isinstance(checks, list) or not checks:
        raise Stop("missing scope: name the permitted paths and required checks")
    for path in paths:
        if (not isinstance(path, str) or not PATH_RE.fullmatch(path)
                or any(part in (".", "..") for part in path.split("/"))):
            raise Stop("untrusted path in scope")
    for check in checks:
        if not isinstance(check, str) or not NAME_RE.fullmatch(check):
            raise Stop("untrusted check name in scope")
    if not isinstance(blockers, list) or not all(isinstance(b, str) and 0 < len(b) <= 500 for b in blockers):
        raise Stop("missing scope: remaining blockers")
    return Obligation(feature, issue, approval, ordinal, found[0][0], failures,
                      tuple(paths), tuple(checks), tuple(blockers), episode)


EPISODE_RE = re.compile(r"repair: \S+ → repair-required")
MERGE_TITLE_RE = re.compile(r"sdd-ci-merge-([0-9a-f]{40})")


def hosted(api, item: object, pr: dict) -> dict | Disproval:
    """Obligation.failures as GitHub reports them, or the later attempt that disproves the defect.

    The request names the failed run and job; the workflow, latest attempt, the same job in that
    attempt, its failed step, conclusion, runner and the tested head, base and merge come from
    GitHub. Hosted facts in the request are ignored, never trusted."""
    if not isinstance(item, dict):
        raise _missing("defect", "")
    defect = item.get("id")
    if not isinstance(defect, str) or not DEFECT_RE.fullmatch(defect):
        raise _missing("defect ID", "")
    where = f" for {defect}"
    run_id, job_id = _number(item, "run", where), _number(item, "job", where)
    head, base = pr["head"]["sha"], pr["base"]["sha"]
    try:
        job = api.request([f"repos/{api.repo}/actions/jobs/{job_id}"])
        run = api.request([f"repos/{api.repo}/actions/runs/{run_id}"])
        if job["id"] != job_id or job["run_id"] != run_id or run["id"] != run_id:
            raise Stop(f"missing evidence{where}: job {job_id} isn't part of run {run_id}")
        if (run["head_sha"] != head or job["head_sha"] != head or run["head_branch"] != pr["head"]["ref"]
                or run["head_repository"]["id"] != pr["head"]["repo"]["id"]
                or pr["number"] not in [link["number"] for link in run["pull_requests"]]):
            raise Stop(f"stale evidence{where}: the run didn't test this pull request's current head")
        if run["status"] != "completed" or job["status"] != "completed":
            raise Stop(f"transient or infrastructure failure{where}: the run hasn't completed")
        if job["conclusion"] != "failure":
            raise Stop(f"transient or infrastructure failure{where}: the named job didn't fail")
        latest = run["run_attempt"]
        if type(latest) is not int or latest < job["run_attempt"]:
            raise Stop(f"missing evidence{where}: latest attempt")
        same = [row for row in api.pages(f"actions/runs/{run_id}/attempts/{latest}/jobs", "jobs")
                if row["name"] == job["name"]]
        if len(same) != 1:
            raise Stop(f"missing evidence{where}: the job in the latest attempt")
        current = same[0]
        if (current["run_id"] != run_id or current["run_attempt"] != latest or current["head_sha"] != head
                or current["status"] != "completed" or type(current["id"]) is not int):
            raise Stop(f"missing evidence{where}: the job in the latest attempt")
        tested = head
        title = MERGE_TITLE_RE.fullmatch(run.get("display_title") or "")
        if title:
            tested = title[1]
            commit = api.request([f"repos/{api.repo}/git/commits/{tested}"])
            if commit["sha"] != tested or [parent["sha"] for parent in commit["parents"]] != [base, head]:
                raise Stop(f"stale evidence{where}: the tested merge isn't the current base and head")
        steps = [step["name"] for step in current["steps"] if step["conclusion"] == "failure"]
        path = run["path"]
    except (KeyError, TypeError, AttributeError, IndexError, recovery.Ineligible, recovery.Unavailable):
        raise Stop(f"missing evidence{where}: unreadable hosted run or job") from None
    if latest > job["run_attempt"] and current["conclusion"] == "success":
        return Disproval(defect, run_id, latest, current["id"])
    facts = {"workflow": path, "check": current["name"], "step": steps[0] if steps else "", "attempt": latest,
             "latest_attempt": latest, "job": current["id"], "conclusion": current["conclusion"],
             "runner": bool(current.get("runner_id")), "head": head, "base": base, "tested": tested}
    return {**item, **facts}


def hosted_evidence(api, evidence: object, pr: dict) -> tuple[list[dict], tuple[Disproval, ...]]:
    """Every named defect read afresh from GitHub: the confirmed failures and the disproved defects."""
    if not isinstance(evidence, list) or not evidence:
        raise Stop("no defect to repair")
    read = [hosted(api, item, pr) for item in evidence]
    return ([item for item in read if isinstance(item, dict)],
            tuple(item for item in read if isinstance(item, Disproval)))


def _ids(values: Iterable[int]) -> str:
    return ",".join(str(value) for value in values)


def _parse_ids(text: str) -> tuple[int, ...] | None:
    if not text:
        return ()
    parts = text.split(",")
    if not all(part.isdecimal() and not part.startswith("0") for part in parts):
        return None
    ids = tuple(int(part) for part in parts)
    return ids if list(ids) == sorted(set(ids)) else None


def render_question(ob: Obligation, target: Target, *, supersedes: Iterable[int] = (),
                    replaces: Iterable[int] = ()) -> str:
    """The question's complete body. Any change to it makes earlier answers stale."""
    supersedes, replaces = tuple(sorted(supersedes)), tuple(sorted(replaces))
    defects = ", ".join(f.id for f in ob.failures)
    lines = [
        f"<!-- sdd-repair-question v1 task={ob.task} supersedes={_ids(supersedes)} replaces={_ids(replaces)} -->",
        f"### Repair decision for {ob.task} on #{target.number}",
        "",
        f"Feature `{ob.feature}` · issue #{ob.issue} · approval `{ob.approval}` · comparison pass {ob.ordinal}"
        f" · repair episode {ob.episode}",
        f"Head `{target.head}` · base `{target.base}` · tested `{target.tested}`",
        "",
        "| Defect | Unmet outcome | Failing check | Run · attempt · job | Failing test |",
        "| --- | --- | --- | --- | --- |",
    ]
    for f in ob.failures:
        lines.append(f"| {f.id} | `{f.outcome}` | `{f.workflow}` · `{f.check}` · `{f.step}` "
                     f"| {f.run} · {f.attempt} · {f.job} | `{f.test}` |")
    lines += [
        "",
        "**Allowed changes:** " + ", ".join(f"`{path}`" for path in ob.paths),
        "**Required checks:** " + ", ".join(f"`{check}`" for check in ob.checks),
        "**Still blocking completion or merge:** " + ("; ".join(map(_plain, ob.blockers)) or "none recorded"),
    ]
    if supersedes:
        lines.append(f"**Supersedes questions:** comments {_ids(supersedes)}. Their answers no longer apply.")
    if replaces:
        lines.append(f"**Replaces conflicting replies:** comments {_ids(replaces)}. "
                     "Answering this question replaces all of them.")
    lines += [
        "",
        "Answer with one unquoted line, using this comment's ID from its link:",
        f"- `@copilot repair <this comment's ID>: {defects}` authorizes the named defects; omitted ones stay blocked.",
        "- `@copilot decline <this comment's ID>` refuses the repair.",
        "",
        "An answer authorizes only these repairs: no other change, readiness or merge. "
        "`continue` and `approve` are not answers.",
    ]
    return "\n".join(lines) + "\n"


def question_chain(comments: list, ob: Obligation, target: Target, writer: dict, *,
                   server: str = "https://github.com") -> tuple[list[Question], tuple[int, ...], tuple]:
    """Verified questions for this obligation and target, oldest first; stale ones by ID; and rejected ones.

    Only the implementing writer's unedited comments on this pull request count. Another task's
    question is unrelated and stays untouched."""
    _target(target)
    prefix = f"{server}/{target.repo}/pull/{target.number}#issuecomment-"
    questions, matches, issues = [], set(), []
    for comment in comments:
        body = comment.get("body") if isinstance(comment, dict) else None
        if not isinstance(body, str):
            continue
        text = body.replace("\r\n", "\n")
        marker = MARKER_RE.match(text)
        if not marker:
            continue
        cid, user = comment.get("id"), comment.get("user")
        if type(cid) is not int or cid <= 0 or not isinstance(user, dict):
            issues.append((0, "malformed question comment"))
            continue
        if (user.get("login"), user.get("id"), user.get("type")) != (writer["login"], writer["id"], writer["type"]):
            issues.append((cid, "question not posted by the implementing writer"))
            continue
        created = comment.get("created_at")
        if not _time(created) or comment.get("updated_at") != created:
            issues.append((cid, "edited or undated question"))
            continue
        if comment.get("html_url") != f"{prefix}{cid}":
            issues.append((cid, "question belongs to another pull request"))
            continue
        if marker.group(1) != ob.task:
            continue
        supersedes, replaces = _parse_ids(marker.group(2)), _parse_ids(marker.group(3))
        if supersedes is None or replaces is None:
            issues.append((cid, "malformed question marker"))
            continue
        question = Question(cid, comment["html_url"], created, ob.task, tuple(f.id for f in ob.failures),
                            target, supersedes, replaces)
        questions.append((question, question_scope(text)))
        expected = render_question(ob, target, supersedes=supersedes, replaces=replaces)
        if text.rstrip("\n") == expected.rstrip("\n"):
            matches.add(cid)
    chain = current_question_chain(questions)
    chain = [question for question in chain if question.id in matches] if chain and chain[-1].id in matches else []
    stale = {question.id for question, _ in questions} - {question.id for question in chain}
    return chain, tuple(sorted(stale)), tuple(issues)


def question_scope(text: str) -> str:
    """The complete question content apart from the generated supersession and conflict notices."""
    notices = ("**Supersedes questions:** comments ", "**Replaces conflicting replies:** comments ")
    return "\n".join(line for line in text.rstrip("\n").split("\n")[1:] if not line.startswith(notices))


def current_question_chain(questions: list[tuple[Question, str]]) -> list[Question]:
    """Retain only the newest contiguous scope and never revive explicitly superseded questions."""
    ordered = sorted(questions, key=lambda item: (_time(item[0].created_at), item[0].id), reverse=True)
    if not ordered:
        return []
    current_scope = ordered[0][1]
    superseded, chain = set(), []
    for question, scope in ordered:
        if scope != current_scope:
            break
        if question.id not in superseded:
            chain.append(question)
        superseded.update(question.supersedes)
    return chain[::-1]


def plan_question(ob: Obligation, target: Target, chain: list[Question], stale: tuple[int, ...]) -> Ask | Reuse:
    """Reuse the current question, or ask one that explicitly supersedes stale questions."""
    if chain:
        return Reuse(chain[-1])
    return Ask(render_question(ob, target, supersedes=stale))


# --- Replies ---------------------------------------------------------------------

INSTRUCTION_RE = re.compile(r"@copilot[ \t]+(repair|decline)[ \t]+([0-9]{1,15})[ \t]*(?::[ \t]*(.*))?", re.I)
MENTION_RE = re.compile(r"@copilot[ \t]+(?:repair|decline)\b", re.I)


@dataclass(frozen=True)
class Reply:
    """Decision.source (the original comment and its author) and Decision.selection."""
    id: int
    url: str
    login: str
    user: int
    created_at: str
    question: int
    action: str
    selection: tuple[str, ...]


@dataclass(frozen=True)
class Decision:
    """`granted` and `declined` name the current question; `conflict` lists every reply to replace."""
    state: str
    question: int
    selection: tuple[str, ...] = ()
    sources: tuple[Reply, ...] = ()
    replaces: tuple[int, ...] = ()
    issues: tuple[tuple[int, str], ...] = ()


class _HTMLExamples(HTMLParser):
    def __init__(self, ignored_starts: set[int]) -> None:
        super().__init__(convert_charrefs=False)
        self.ignored_starts = ignored_starts
        self.tags: list[str] = []
        self.start = 0
        self.lines: set[int] = set()

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in ("pre", "code", "blockquote"):
            if not self.tags:
                number = self.getpos()[0]
                if number in self.ignored_starts:
                    return
                self.start = number
            self.tags.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if self.tags and self.tags[-1] == tag:
            self.tags.pop()
            if not self.tags:
                self.lines.update(range(self.start, self.getpos()[0] + 1))

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        self.handle_starttag(tag, attrs)


def _span_lines(lines: list[str]) -> set[int]:
    """A Markdown code span can cross lines, but not a blank paragraph break."""
    ignored: set[int] = set()
    runs: list[tuple[int, int, int]] = []
    for number, line in enumerate([*lines, ""], 1):
        if line.strip():
            for match in re.finditer(r"(\\*)(`+)", line):
                width = len(match[2])
                runs.append((number, width, width - (len(match[1]) % 2)))
            continue
        last = {width: index for index, (_, width, _) in enumerate(runs)}
        opening = start = 0
        for index, (row, width, unescaped) in enumerate(runs):
            if opening:
                if width == opening:
                    ignored.update(range(start, row + 1))
                    opening = 0
            elif unescaped and last.get(unescaped, -1) > index:
                opening, start = unescaped, row
        runs.clear()
    return ignored


def _instructions(body: str) -> list[str]:
    """Unquoted lines outside code blocks that address a repair question."""
    found, fence = [], ""
    in_comment = quoted = False
    lines = body.replace("\r\n", "\n").split("\n")
    markup = list(lines)
    ignored_starts = set()
    for index, line in enumerate(lines):
        start = line.lstrip(" ")
        stripped = start.rstrip()
        indented = len(line) - len(start) > 3 or start.startswith("\t")
        if fence:
            if not indented and stripped.startswith(fence) and not stripped.strip(fence[0]):
                fence = ""
            markup[index] = ""
            continue
        if not stripped:
            if not in_comment:
                quoted = False
        elif stripped.startswith(">"):
            quoted = True
        if in_comment:
            close = line.find("-->")
            if close != -1:
                in_comment = bool(re.search(r"<!--(?:(?!-->).)*$", line[close + 3:]))
            continue
        if indented or quoted:
            ignored_starts.add(index + 1)
            continue
        opening = auto_continue.FENCE_RE.match(line)
        if opening:
            fence = opening.group(1)
            markup[index] = ""
        elif "<!--" in line:
            in_comment = bool(re.search(r"<!--(?:(?!-->).)*$", line))
        elif MENTION_RE.search(line):
            found.append((index + 1, stripped))
    if not found:
        return []
    examples = _HTMLExamples(ignored_starts)
    try:
        examples.feed("\n".join(markup))
        examples.close()
    except AssertionError:  # HTMLParser rejects some malformed declarations.
        return []
    spans = _span_lines(markup)
    return [text for number, text in found
            if number not in spans and number not in examples.lines
            and not (examples.tags and number >= examples.start)]


def _reply(comment: object, prefix: str, can_write) -> Reply | tuple[int, str] | None:
    """A verified instruction, a rejected one (comment ID and reason), or None when there is none."""
    body = comment.get("body") if isinstance(comment, dict) else None
    if not isinstance(body, str) or MARKER_RE.match(body.replace("\r\n", "\n")):
        return None
    found = _instructions(body)
    if not found:
        return None
    cid, user = comment.get("id"), comment.get("user")
    if type(cid) is not int or cid <= 0 or not isinstance(user, dict):
        return 0, "malformed reply"
    login, uid = user.get("login"), user.get("id")
    if (user.get("type") != "User" or not isinstance(login, str) or login.lower().endswith("[bot]")
            or type(uid) is not int or not can_write(login)):
        return cid, "not from a maintainer with write access"
    created = comment.get("created_at")
    if not _time(created) or comment.get("updated_at") != created:
        return cid, "edited or undated reply"
    if comment.get("html_url") != f"{prefix}{cid}":
        return cid, "reply belongs to another pull request"
    if len(found) != 1:
        return cid, "several instructions in one reply"
    match = INSTRUCTION_RE.fullmatch(found[0])
    if not match:
        return cid, "malformed instruction"
    action, question, rest = match.group(1).lower(), int(match.group(2)), match.group(3)
    if action == "decline":
        if rest is not None:
            return cid, "a refusal names no defects"
        return Reply(cid, comment["html_url"], login, uid, created, question, action, ())
    if not rest or not rest.strip():
        return cid, "empty selection"
    selection = [part.strip() for part in rest.split(",")]
    if not all(DEFECT_RE.fullmatch(part) for part in selection):
        return cid, "malformed defect ID"
    if len(set(selection)) != len(selection):
        return cid, "duplicate defect ID"
    return Reply(cid, comment["html_url"], login, uid, created, question, action,
                 tuple(sorted(selection, key=lambda defect: int(defect[1:]))))


def decide(chain: list[Question], comments: list, target: Target, can_write, *,
           server: str = "https://github.com") -> Decision:
    """The maintainers' current decision on the latest question, never inferred from silence.

    A conflict stays blocked until a fresh question lists every earlier reply and gets its own answer."""
    _target(target)
    if not chain:
        return Decision("waiting", 0)
    prefix = f"{server}/{target.repo}/pull/{target.number}#issuecomment-"
    questions = {question.id: question for question in chain}
    current = chain[-1]
    valid, issues = [], []
    for comment in comments:
        reply = _reply(comment, prefix, can_write)
        if reply is None:
            continue
        if isinstance(reply, tuple):
            issues.append(reply)
            continue
        question = questions.get(reply.question)
        if question is None:
            issues.append((reply.id, "not an answer to a current question"))
        elif _time(reply.created_at) <= _time(question.created_at):
            issues.append((reply.id, "posted before its question"))
        elif not set(reply.selection) <= set(question.defects):
            issues.append((reply.id, "unknown defect ID"))
        else:
            valid.append(reply)
    every = tuple(sorted(reply.id for reply in valid))
    earlier = tuple(sorted(reply.id for reply in valid if reply.question != current.id))
    if earlier != current.replaces:
        return Decision("conflict", current.id, replaces=every, issues=tuple(issues))
    answers = sorted((reply for reply in valid if reply.question == current.id),
                     key=lambda reply: (_time(reply.created_at), reply.id))
    if not answers:
        return Decision("waiting", current.id, issues=tuple(issues))
    choices = {(reply.action, reply.selection) for reply in answers}
    if len(choices) > 1:
        return Decision("conflict", current.id, replaces=every, issues=tuple(issues))
    action, selection = choices.pop()
    return Decision("granted" if action == "repair" else "declined", current.id, selection, tuple(answers),
                    issues=tuple(issues))


def replacement(ob: Obligation, target: Target, chain: list[Question], decision: Decision) -> Ask:
    """A fresh question that names every conflicting reply and replaces them all when answered."""
    if decision.state != "conflict" or not chain or decision.question != chain[-1].id or not decision.replaces:
        raise Stop("no conflict to replace")
    return Ask(render_question(ob, target, supersedes=chain[-1].supersedes, replaces=decision.replaces))


# --- Writer and preflight ---------------------------------------------------------

# Publication routes whose documented behavior refuses to publish over a different branch head.
ROUTES = {
    "graphql-create-commit-on-branch":
        "https://docs.github.com/en/graphql/reference/input-objects#createcommitonbranchinput",
}
MAX_GAP_PASSES = 5  # gates.py MAX_CONVERGE_GAP_PASSES: five nonconverging passes need a human decision
CONSUMED_RE = re.compile(r"repair consumed: question ([0-9]+) (D[0-9]+(?:,D[0-9]+)*) by run ([0-9]+) "
                         r"attempt ([0-9]+) from ([0-9a-f]{40})")


@dataclass(frozen=True)
class Observation:
    """Fresh, complete reads of the pull request and everything that could write to it."""
    pr: dict
    runs: tuple[dict, ...]
    comments: tuple[dict, ...]
    requests: tuple[dict, ...]  # trusted @copilot requests, which may start another session
    triage: tuple[dict, ...]  # unfinished review triage runs that may touch this pull request
    unique: bool  # the branch belongs to this pull request alone


@dataclass(frozen=True)
class Writer:
    """Writer.identity (the only active implementing run and attempt) and Writer.capability."""
    run: int
    attempt: int
    branch: str
    route: str
    reference: str


@dataclass(frozen=True)
class Grant:
    """Permission for this evaluation only: the named defects, by this writer, from this head."""
    question: int
    selection: tuple[str, ...]
    writer: Writer
    head: str


def observe(api, number: int) -> Observation:
    """Read every page afresh; an incomplete or changing read is a stop, not an empty result."""
    try:
        pr = api.request([f"repos/{api.repo}/pulls/{number}"])
        if not isinstance(pr, dict) or pr.get("number") != number:
            raise Stop("missing evidence: pull request")
        branch = quote(pr["head"]["ref"], safe="")
        runs = api.pages(f"actions/runs?event=dynamic&branch={branch}", "workflow_runs")
        owners = api.pages(f"pulls?state=all&head={api.repo.split('/')[0]}:{branch}")
        comments = api.pages(f"issues/{number}/comments")
        trusted = auto_continue.comment_trust(cache(api.can_write))
        requests = [c for c in comments if "@copilot" in (c.get("body") or "").lower() and trusted(c)]
        path = f"actions/workflows/{api.sweep.TRIAGE_WORKFLOW}/runs?created=%3E%3D{quote(pr['created_at'])}"
        triage = []
        for run in api.pages(path, "workflow_runs"):
            title = api.sweep.RUN_TITLE.search(run.get("display_title") or "")
            if run.get("status") != "completed" and (
                    not title or int(title[1]) == number
                    or any(link.get("number") == number for link in run.get("pull_requests") or [])):
                triage.append(run)
    except recovery.Ineligible as error:
        raise Stop(f"incomplete observation: {error}") from None
    except (KeyError, TypeError, AttributeError, ValueError):
        raise Stop("missing evidence: malformed GitHub data") from None
    return Observation(pr, tuple(runs), tuple(comments), tuple(requests), tuple(triage),
                       [owner.get("number") for owner in owners] == [number])


def writer(observation: Observation, caller: dict | None, route: str | None) -> Writer:
    """Prove the caller is the only active implementing run and that its route rejects a moved head.

    Call before the first edit and again on resume; either gap stops before any edit."""
    if (not isinstance(caller, dict) or type(caller.get("run")) is not int or caller["run"] <= 0
            or type(caller.get("attempt")) is not int or caller["attempt"] <= 0):
        raise Stop("writer identity unproven: no native implementing run; stop before editing")
    reference = ROUTES.get(route) if isinstance(route, str) else None
    if not reference:
        raise Stop("publication capability unproven: the route can't reject a changed head; stop before editing")
    if observation.triage:
        raise Stop("concurrent work: review triage may be active")
    pr = observation.pr
    try:
        agent = recovery.attributed_agent(pr, list(observation.runs), list(observation.requests),
                                          observation.unique, observe_running=True)
    except recovery.Pending as error:
        raise Stop(f"concurrent work: {error}") from None
    except recovery.Ineligible as error:
        raise Stop(f"unverifiable writer: {error}") from None
    except (KeyError, TypeError, AttributeError):
        raise Stop("unverifiable writer: malformed run data") from None
    if (agent.get("id"), agent.get("run_attempt"), agent.get("status")) != (caller["run"], caller["attempt"],
                                                                          "in_progress"):
        raise Stop("unverifiable writer: the caller isn't the only active implementing run and attempt")
    return Writer(agent["id"], caller["attempt"], pr["head"]["ref"], route, reference)


def preflight(ob: Obligation, target: Target, decision: Decision, writer: Writer, observation: Observation,
              ledger: dict, *, approved: str, drift: Iterable[str]) -> Grant:
    """Recheck everything a write depends on, before each write, on resume and before publication."""
    pr = observation.pr
    if pr.get("state") != "open" or pr.get("merged"):
        raise Stop("the pull request isn't open")
    if (pr["head"]["sha"], pr["base"]["sha"]) != (target.head, target.base):
        raise Stop("stale head or base: ask again on the current revision")
    if decision.state != "granted" or not decision.sources or not decision.selection:
        raise Stop(f"no current repair decision ({decision.state})")
    if approved != ob.approval:
        raise Stop("the original approval changed: verify it again")
    if tuple(drift):
        raise Stop("design drift: reopen the affected gates before any repair")
    data = ledger["data"]
    problem = auto_continue.repair_problem(ledger)
    if "malformed" in problem:
        raise Stop(problem)
    if data.get("repair", "none") != "repair-required":
        raise Stop("no outstanding repair obligation")
    if data.get("approval") != "approved" or data.get("analyze") != "passed":
        raise Stop("the design gates aren't passed")
    if ledger["questions_open"]:
        raise Stop("another human decision is open")
    gaps = data.get("converge_gap_passes", "0")
    if not gaps.isdecimal() or int(gaps) >= MAX_GAP_PASSES:
        raise Stop("limit reached: five nonconverging passes need a human decision")
    for entry in ledger["history"]:
        used = CONSUMED_RE.fullmatch(entry)
        if used and int(used[1]) == decision.question:
            raise Stop("this decision was already used: reconcile what landed")
    # Only the session the decision started may use it; a later run can't inherit the grant.
    replied = _time(decision.sources[0].created_at)
    later = sorted((run for run in observation.runs if run.get("path") == auto_continue.AGENT_PATH
                    and (_time(run.get("created_at")) or replied) > replied),
                   key=lambda run: (_time(run["created_at"]), run["id"]))
    if not later or later[0].get("id") != writer.run:
        raise Stop("a later run can't inherit the grant: ask again")
    return Grant(decision.question, decision.selection, writer, target.head)


# --- Result: the actual change and its publication ---------------------------------

GENERATED_ROOTS = (".specify/", ".github/skills/")
# Ledger fields a repair may change; approval, gates, counters and history stay as they were.
LEDGER_KEYS = frozenset({"repair", "implement", "converge", "awaiting", "updated"})
TASK_LINE_RE = re.compile(r"(\s*- \[)([ xX])(\] (T[0-9]+)\b.*)")
CREATE_COMMIT = ("mutation($input: CreateCommitOnBranchInput!) "
                 "{ createCommitOnBranch(input: $input) { commit { oid } } }")


@dataclass(frozen=True)
class Change:
    path: str
    content: bytes | None  # None deletes the path


@dataclass(frozen=True)
class Publication:
    """Result.publication: `landed` with the new head, `rejected` (nothing landed) or `uncertain`."""
    state: str
    head: str = ""


def consumption(grant: Grant) -> str:
    """The ledger entry committed with the repair; once present, the decision can't be used again."""
    return (f"repair consumed: question {grant.question} {','.join(grant.selection)} "
            f"by run {grant.writer.run} attempt {grant.writer.attempt} from {grant.head}")


def _text(content: bytes | None) -> str:
    try:
        return content.decode("utf-8") if isinstance(content, bytes) else ""
    except UnicodeDecodeError:
        raise Stop("malformed change: not UTF-8") from None


def _tasks(before: str, after: str, task: str) -> None:
    old, new = before.replace("\r\n", "\n").split("\n"), after.replace("\r\n", "\n").split("\n")
    if len(old) != len(new):
        raise Stop("task list changed beyond the repaired task's checkbox")
    for line, changed in zip(old, new):
        if line == changed:
            continue
        a, b = TASK_LINE_RE.fullmatch(line), TASK_LINE_RE.fullmatch(changed)
        if not (a and b and (a[1], a[3]) == (b[1], b[3]) and a[4] == task):
            raise Stop("task list changed beyond the repaired task's checkbox")


def _appended(before: str, after: str) -> list[str]:
    """The History entries `after` appends to `before`; anything else outside the front matter is a rewrite."""
    old, new = before.replace("\r\n", "\n"), after.replace("\r\n", "\n")
    old_front, new_front = auto_continue.FRONT_RE.match(old), auto_continue.FRONT_RE.match(new)
    if not old_front or not new_front:
        raise Stop("ledger front matter missing")
    pinned = [line for line in old_front.group(1).split("\n") if line.split(":", 1)[0] not in LEDGER_KEYS]
    if pinned != [line for line in new_front.group(1).split("\n") if line.split(":", 1)[0] not in LEDGER_KEYS]:
        raise Stop("ledger front matter changed beyond the repair fields")
    old_body, new_body = old[old_front.end():].rstrip("\n"), new[new_front.end():].rstrip("\n")
    sections = re.findall(r"^## (.+)$", old_body, re.M)
    if not sections or sections[-1].strip() != "History" or not new_body.startswith(old_body):
        raise Stop("ledger changed outside appended history")
    tail = new_body[len(old_body):]
    if old_body.endswith("## History") and tail.startswith("\n\n"):
        tail = tail[1:]
    if not re.fullmatch(r"(?:\n- \d{4}-\d{2}-\d{2} — [^\n]+)*", tail):
        raise Stop("ledger changed outside appended history")
    return [line.split(" — ", 1)[1].strip() for line in tail.split("\n")[1:]]


def _ledger(ob: Obligation, grant: Grant, before: str, after: str) -> None:
    old, new = auto_continue.parse_ledger(before), auto_continue.parse_ledger(after)
    changed = {key for key in {*old["data"], *new["data"]} if old["data"].get(key) != new["data"].get(key)}
    if changed - LEDGER_KEYS:
        raise Stop(f"ledger authority changed: {', '.join(sorted(changed - LEDGER_KEYS))}")
    if new["data"].get("converge") == "converged":
        raise Stop("ledger can't claim convergence while verification is due")
    if new["history"][:len(old["history"])] != old["history"]:
        raise Stop("ledger history rewritten")
    appended = _appended(before, after)
    record = consumption(grant)
    if appended.count(record) != 1 or record in old["history"]:
        raise Stop("consumption record missing: log it once, with the repair")
    previous, state = old["data"].get("repair", "none"), new["data"].get("repair", "none")
    transitions = [entry for entry in appended if auto_continue.REPAIR_RECORD_RE.fullmatch(entry)]
    others = [entry for entry in appended if entry != record and entry not in transitions
              and re.match(r"(?:repair|full pass record)\b", entry)]
    if others or transitions != ([f"repair: {previous} → {state}"] if state != previous else []):
        raise Stop("ledger: a repair commit records one consumption and at most its single repair transition")
    if previous != "repair-required" or state not in ("repair-required", "verification-due"):
        raise Stop("ledger: a repair commit can only move `repair-required` to `verification-due`")
    problem = auto_continue.repair_problem(new)
    if "malformed" in problem:
        raise Stop(f"ledger: {problem}")
    validator = recovery._trusted_gates()
    if validator is None:
        raise Stop("the trusted ledger validator is unavailable: stop before publishing")
    history = after.replace("\r\n", "\n")
    outstanding = validator.repair_evidence_problem(validator.history_entries(history))
    if any(defect not in _outstanding(new["history"]) for defect in grant.selection):
        raise Stop("ledger: the authorized defects aren't outstanding in this repair episode")
    if outstanding and "missing:" not in outstanding:
        raise Stop(f"ledger: {outstanding}")
    expected = "repair-required" if outstanding else "verification-due"
    if state != expected:
        raise Stop(f"ledger repair must be {expected} after this repair")
    problems = validator.repair_history_problems(new["data"], history)
    if problems:
        raise Stop(f"ledger: {problems[0]}")


def _outstanding(history: list[str]) -> set[str]:
    """The defects the current repair episode recorded as outstanding."""
    start = max((i for i, entry in enumerate(history) if re.fullmatch(r"repair: \S+ → repair-required", entry)),
                default=len(history))
    return {defect for entry in history[start + 1:]
            if (match := re.fullmatch(r"repair outstanding: (D[0-9]+(?:,D[0-9]+)*)", entry))
            for defect in match.group(1).split(",")}


def _run(item: object, outcome: str) -> bool:
    return (isinstance(item, dict) and isinstance(item.get("test"), str) and bool(TEST_RE.fullmatch(item["test"]))
            and item.get("outcome") == outcome)


def _evidence(ob: Obligation, grant: Grant, evidence: object) -> None:
    if not isinstance(evidence, dict) or set(evidence) != set(grant.selection):
        raise Stop("evidence must cover exactly the authorized defects")
    failures = {f.id: f for f in ob.failures}
    for defect in grant.selection:
        item = evidence[defect] if isinstance(evidence[defect], dict) else {}
        before, after = item.get("before"), item.get("after")
        if not _run(before, "failure") or before["test"] != failures[defect].test:
            raise Stop(f"{defect}: show the matching failure first")
        if not _run(after, "success") or after["test"] != before["test"]:
            raise Stop(f"{defect}: the same test must pass after the fix")
        if not _run(item.get("control"), "failure"):
            raise Stop(f"{defect}: weak test: a negative control must still fail")


def check_delta(ob: Obligation, grant: Grant, *, before: dict, changes: Iterable[Change], evidence: dict,
                generated: dict[str, str]) -> tuple[Change, ...]:
    """Result.delta: the whole change is the authorized fix, its regressions, records and generated copies."""
    changes = tuple(changes)
    tasks_path, gates_path = f"specs/{ob.feature}/tasks.md", f"specs/{ob.feature}/gates.md"
    if len({change.path for change in changes if isinstance(change, Change)}) != len(changes):
        raise Stop("malformed change: duplicate or unknown entries")
    for change in changes:
        if (not isinstance(change.path, str) or not PATH_RE.fullmatch(change.path)
                or any(part in (".", "..") for part in change.path.split("/"))
                or not (change.content is None or isinstance(change.content, bytes))):
            raise Stop("malformed change")
        if change.path not in ob.paths and change.path not in (tasks_path, gates_path):
            raise Stop(f"unauthorized change: {change.path}")
        if change.path.startswith(GENERATED_ROOTS):
            expected = generated.get(change.path)
            if expected is None:
                raise Stop(f"unexplained generated change: {change.path}")
            if change.content is None or hashlib.sha256(change.content).hexdigest() != expected:
                raise Stop(f"stale generated digest: {change.path}")
    files = {change.path: change.content for change in changes}
    _tasks(before["tasks"], _text(files[tasks_path]) if tasks_path in files else before["tasks"], ob.task)
    if not files.get(gates_path):
        raise Stop("consumption record missing: log it once, with the repair")
    _ledger(ob, grant, before["gates"], _text(files[gates_path]))
    _evidence(ob, grant, evidence)
    return tuple(sorted(changes, key=lambda change: change.path))


def publish(send, ob: Obligation, grant: Grant, target: Target, changes: tuple[Change, ...],
            headline: str) -> Publication:
    """Publish once through the proven route, expecting the starting head. Never retried."""
    if grant.writer.route != "graphql-create-commit-on-branch" or grant.writer.route not in ROUTES:
        raise Stop("publication route unproven: stop before publishing")
    if grant.head != target.head:
        raise Stop("stale grant: the target moved")
    if not isinstance(headline, str) or not headline.strip() or "\n" in headline or "\r" in headline or len(headline) > 120:
        raise Stop("malformed commit headline")
    record = consumption(grant)
    ledger = next((change for change in changes if change.path == f"specs/{ob.feature}/gates.md"), None)
    if ledger is None or record not in _text(ledger.content):
        raise Stop("consumption record missing from the published change")
    payload = {"query": CREATE_COMMIT, "variables": {"input": {
        "branch": {"repositoryNameWithOwner": target.repo, "branchName": grant.writer.branch},
        "expectedHeadOid": grant.head,
        "message": {"headline": headline, "body": f"{record}\n\nRefs #{ob.issue}"},
        "fileChanges": {
            "additions": [{"path": change.path, "contents": base64.b64encode(change.content).decode("ascii")}
                          for change in changes if change.content is not None],
            "deletions": [{"path": change.path} for change in changes if change.content is None],
        },
    }}}
    try:
        response = send(payload)
    except Exception:  # any transport failure leaves the outcome unknown
        return Publication("uncertain")
    if not isinstance(response, dict):
        return Publication("uncertain")
    commit = ((response.get("data") or {}).get("createCommitOnBranch") or {}).get("commit")
    oid = commit.get("oid") if isinstance(commit, dict) else None
    if not response.get("errors") and isinstance(oid, str) and SHA_RE.fullmatch(oid):
        return Publication("landed", oid)
    if response.get("errors") and not oid:
        return Publication("rejected")
    return Publication("uncertain")


def reconcile(publication: Publication, grant: Grant, observed_head: str, ledger: str) -> str:
    """Treat a repair as landed only when the observed head carries its consumption record."""
    recorded = consumption(grant) in auto_continue.parse_ledger(ledger if isinstance(ledger, str) else "")["history"]
    if publication.state == "rejected":
        raise Stop("publication rejected: nothing was consumed; reconcile and ask again, never retry")
    if publication.state == "landed":
        if observed_head == publication.head and recorded:
            return "landed"
        raise Stop("unverified publication: reconcile manually")
    if observed_head == grant.head:
        raise Stop("uncertain publication: nothing landed, but the grant can't be reused; ask again")
    if isinstance(observed_head, str) and SHA_RE.fullmatch(observed_head) and recorded:
        return "landed"
    raise Stop("unverified publication: reconcile manually")


# --- Command line -------------------------------------------------------------------

# Questions count only from the implementing Copilot agent (status_block shows the same ones).
AGENT_LOGINS = frozenset({"Copilot", "copilot-swe-agent[bot]"})
# Gitignored, next to gates.py's runtime files: a publication attempt is never repeated.
RUNTIME = Path(".specify/extensions/agentic/.runtime")
OPERATIONS = ("question", "decide", "preflight", "publish")
TASK_ID_RE = re.compile(r"^\s*- \[[ xX]\] (T[0-9]{3,4})\b", re.M)


def _git(*args: str) -> bytes:
    try:
        return subprocess.run(["git", *args], check=True, capture_output=True).stdout
    except (OSError, subprocess.CalledProcessError):
        raise Stop(f"git {args[0]} unavailable") from None


def _committed(path: str) -> str:
    """A file as committed at HEAD (the published head), never the working tree."""
    try:
        return subprocess.run(["git", "show", f"HEAD:{path}"], check=True, capture_output=True).stdout.decode("utf-8")
    except subprocess.CalledProcessError:
        return ""
    except (OSError, UnicodeDecodeError):
        raise Stop(f"unreadable {path}") from None


def _working_changes() -> tuple[Change, ...]:
    """Every staged, unstaged and untracked change against HEAD, renames as an addition and a deletion."""
    fields = _git("status", "--porcelain=v1", "-z", "--untracked-files=all").split(b"\0")
    paths, index = [], 0
    while index < len(fields) and fields[index]:
        entry = fields[index].decode("utf-8")
        paths.append(entry[3:])
        if entry[0] in "RC":
            index += 1
            paths.append(fields[index].decode("utf-8"))
        index += 1
    return tuple(Change(path, Path(path).read_bytes() if Path(path).is_file() else None) for path in sorted(set(paths)))


def _author(comments: list) -> dict | None:
    """The one agent identity that posted repair questions here, if any."""
    authors = set()
    for comment in comments:
        user = comment.get("user") if isinstance(comment, dict) else None
        body = comment.get("body") if isinstance(comment, dict) else None
        if (isinstance(body, str) and MARKER_RE.match(body.replace("\r\n", "\n")) and isinstance(user, dict)
                and user.get("type") == "Bot" and user.get("login") in AGENT_LOGINS and type(user.get("id")) is int):
            authors.add((user["login"], user["id"], "Bot"))
    if len(authors) > 1:
        raise Stop("ambiguous question author: reconcile manually")
    return dict(zip(("login", "id", "type"), authors.pop())) if authors else None


def _decision(decision: Decision) -> dict:
    return {"state": decision.state, "question": decision.question, "selection": list(decision.selection),
            "replies": [reply.id for reply in decision.sources], "replaces": list(decision.replaces),
            "ignored": [list(issue) for issue in decision.issues]}


def run(request: dict, api, *, server: str, environ: dict) -> dict:
    """One operation on fresh observations. Agent input supplies only its own evidence and scope."""
    operation = request.get("operation")
    if operation not in OPERATIONS:
        raise Stop("unknown operation")
    number, feature_dir = request.get("pr"), request.get("feature_dir")
    if type(number) is not int or number <= 0:
        raise _missing("pull request number", "")
    if not isinstance(feature_dir, str) or not re.fullmatch(rf"specs/{FEATURE_RE.pattern}", feature_dir):
        raise _missing("feature directory", "")
    pr = api.request([f"repos/{api.repo}/pulls/{number}"])
    if (not isinstance(pr, dict) or pr.get("number") != number or pr.get("state") != "open"
            or (pr["head"].get("repo") or {}).get("full_name") != api.repo):
        raise Stop("not an open pull request in this repository")
    head, base = pr["head"]["sha"], pr["base"]["sha"]
    try:
        owned = recovery.feature_directory(api.pages(f"pulls/{number}/files"), pr["changed_files"])
    except (recovery.Ineligible, recovery.Unavailable) as error:
        raise Stop(f"feature ownership unproven: {error}") from None
    if f"specs/{owned}" != feature_dir:
        raise Stop("the pull request owns another feature: repair only its own feature")
    if _git("rev-parse", "HEAD").decode("ascii").strip() != head:
        raise Stop("stale checkout: check out the pull request's current head first")
    dirty = bool(_git("status", "--porcelain=v1", "--untracked-files=all").strip())
    if operation in ("question", "decide") and dirty:
        raise Stop("uncommitted changes: no edit may precede a verified decision")
    files = {name: _committed(f"{feature_dir}/{name}") for name in ("gates.md", "tasks.md", "questions.md")}
    ledger = auto_continue.parse_ledger(files["gates.md"], files["tasks.md"], files["questions.md"])
    approved, drift = sdd_gates.approved_commit(feature_dir), sdd_gates.approval_drift(feature_dir)
    identity = request.get("identity") if isinstance(request.get("identity"), dict) else {}
    if identity.get("feature") != feature_dir.split("/", 1)[1] or not approved or identity.get("approval") != approved:
        raise Stop("the original approval doesn't match: verify it again")
    if drift:
        raise Stop("design drift: reopen the affected gates before any repair")
    failures, retired = hosted_evidence(api, request.get("evidence"), pr)
    if not failures:
        if operation == "question":
            return {"action": "retire", "retired": [item.record() for item in retired]}
        raise Stop("no defect to repair: later attempts disproved every defect; log the disproval records")
    tested = {item["tested"] for item in failures}
    if len(tested) != 1:
        raise Stop("stale evidence: the failures tested different revisions; ask one question per revision")
    target = Target(api.repo, number, head, base, tested.pop())
    ob = obligation(identity, failures, request.get("scope"), target, ledger, TASK_ID_RE.findall(files["tasks.md"]))
    disproved = {"retired": [item.record() for item in retired]} if retired else {}
    comments = api.pages(f"issues/{number}/comments")
    author = _author(comments)
    chain, stale, _ = question_chain(comments, ob, target, author, server=server) if author else ([], (), ())
    decision = decide(chain, comments, target, api.can_write, server=server) if chain else Decision("waiting", 0)

    if operation == "question":
        if decision.state == "conflict":
            return {"action": "post", "reason": "conflicting replies", "decision": _decision(decision),
                    "body": replacement(ob, target, chain, decision).body, **disproved}
        plan = plan_question(ob, target, chain, stale)
        if isinstance(plan, Reuse):
            return {"action": "reuse", "question": plan.question.id, "url": plan.question.url,
                    "decision": _decision(decision), **disproved}
        return {"action": "post", "supersedes": list(stale), "body": plan.body, **disproved}
    if not chain:
        raise Stop("no current question: run the question step and post it first")
    if operation == "decide":
        result = {"decision": _decision(decision), **disproved}
        if decision.state == "conflict":
            result["replacement"] = replacement(ob, target, chain, decision).body
        return result

    marker = RUNTIME / f"repair-{number}-{decision.question}.attempted"
    if marker.exists():
        raise Stop("a publication of this decision was already attempted: reconcile, never retry")
    if operation == "preflight" and dirty:
        raise Stop("uncommitted changes: no edit may precede a verified decision")
    if decision.state != "granted":
        raise Stop(f"no current repair decision ({decision.state})")
    run_id, attempt = environ.get("GITHUB_RUN_ID", ""), environ.get("GITHUB_RUN_ATTEMPT", "")
    caller = {"run": int(run_id), "attempt": int(attempt)} if run_id.isdecimal() and attempt.isdecimal() else None
    observation = observe(api, number)
    fresh_comments = list(observation.comments)
    fresh_author = _author(fresh_comments)
    fresh_chain, _, _ = (question_chain(fresh_comments, ob, target, fresh_author, server=server)
                         if fresh_author else ([], (), ()))
    fresh_decision = decide(fresh_chain, fresh_comments, target, api.can_write, server=server)
    if (fresh_author, fresh_chain, fresh_decision) != (author, chain, decision):
        raise Stop("the repair decision changed during verification: recheck the original comments and permissions")
    grant = preflight(ob, target, fresh_decision, writer(observation, caller, request.get("route")), observation,
                      ledger, approved=approved, drift=drift)
    result = {"task": ob.task, "selection": list(grant.selection), "paths": list(ob.paths),
              "checks": list(ob.checks), "consumption": consumption(grant)}
    if operation == "preflight":
        return result
    gates = f"{feature_dir}/gates.md"
    changes = check_delta(ob, grant, before={"tasks": files["tasks.md"], "gates": files["gates.md"]},
                          changes=_working_changes(), evidence=request.get("results"),
                          generated=request.get("generated") if isinstance(request.get("generated"), dict) else {})

    def send(payload: dict) -> dict:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            json.dump(payload, handle)
        try:
            RUNTIME.mkdir(parents=True, exist_ok=True)
            marker.write_text(f"{grant.head}\n", encoding="utf-8")
            return api.request(["graphql", "--input", handle.name])
        finally:
            os.unlink(handle.name)

    if hosted_evidence(api, request.get("evidence"), pr) != (failures, retired):
        raise Stop("the hosted failures changed: ask again on the current evidence")
    publication = publish(send, ob, grant, target, changes, request.get("headline"))
    observed = api.request([f"repos/{api.repo}/pulls/{number}"])["head"]["sha"]
    content = api.request([f"repos/{api.repo}/contents/{quote(gates)}?ref={observed}"])
    try:
        text = base64.b64decode(content["content"]).decode("utf-8") if isinstance(content, dict) else ""
    except (KeyError, TypeError, ValueError):
        text = ""
    return {**result, "publication": reconcile(publication, grant, observed, text), "head": observed}


def _unique(pairs: list) -> dict:
    keys = [key for key, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate key")
    return dict(pairs)


def main() -> int:
    env = os.environ
    try:
        request = json.loads(sys.stdin.read(), object_pairs_hook=_unique)
        if not isinstance(request, dict):
            raise Stop("malformed request")
        repo = env.get("GITHUB_REPOSITORY", "")
        if not REPO_RE.fullmatch(repo) or "BLOCKED_USERS" not in env:
            raise Stop("missing environment: GITHUB_REPOSITORY and BLOCKED_USERS (the triage trust rule)")
        import ci_recovery_github
        import triage_sweep

        def transport(args: list[str], *, timeout: float) -> str:
            return subprocess.run(["gh", *args], check=True, capture_output=True, text=True, encoding="utf-8",
                                  timeout=timeout).stdout

        api = ci_recovery_github.GitHub(repo, transport, triage_sweep, blocked_users=env["BLOCKED_USERS"])
        result = run(request, api, server=env.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/"),
                     environ=env)
    except Stop as stop:
        print(json.dumps({"stop": str(stop)}))
        return 2
    except (recovery.Ineligible, recovery.Unavailable, recovery.Pending) as error:
        print(json.dumps({"stop": f"incomplete observation: {error}"}))
        return 2
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        print(json.dumps({"stop": "malformed request or GitHub data"}))
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())