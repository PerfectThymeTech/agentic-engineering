#!/usr/bin/env python3
"""Evaluate SDD gates for a pull request (used by .github/workflows/sdd-gates.yml).

Rules:
  * A pull request that changes behavior (any file outside the non-behavioral
    paths below) must own exactly one feature directory under specs/, unless
    it carries the ``sdd:exempt`` label. The directory must be new on the
    branch, or its ledger issue must be one the pull request closes, so an
    old, already-merged feature can't vouch for unrelated changes.
  * Each feature directory touched must have a valid gates.md. Draft pull
    requests only need a valid ledger; ready pull requests need every gate
    passed (``gates.py check --require merge``).
  * The mandatory invocation checks spec, plan and task drift since the
    recorded approval. Only isolated tests use --approval-stdin to run
    the staged verifier; its presence never changes the mandatory checks.
  * Ready pull requests (exempt ones included) need every review thread
    resolved and no review triage in progress. The SDD review triage resolves
    the threads it applies or rejects; escalated threads wait for a human.
  * Ready feature pull requests need a completed Copilot code review that
    covers their final material revision (code_review.py). In the merge queue
    this is the pull request's own head, not the queue's commit.
  * An idea assessment pull request owns exactly one directory under
    .specify/assessments/ and contains evidence only: no feature specs and no
    behavior changes. An existing assessment can only be continued by a PR
    that references its issue (``Refs #N``). Ready assessment PRs need the
    assessment ledger merge-ready (stages done, verdict accepted by a human).

Environment: BASE_SHA, HEAD_SHA, IS_DRAFT ("true"/"false"), EXEMPT
("true"/"false"), PR_BODY, UNRESOLVED_THREADS, ESCALATED_THREADS,
TRIAGE_RUNNING ("true"/"false"), optional CHANGED_FILES (a file listing the
pull request's own changed paths, one per line, used instead of
``git diff BASE_SHA...HEAD_SHA``; the merge queue sets it), APPROVAL_HISTORY
(the pull request's own head, set only in the merge queue), COPILOT_REVIEWS (a
JSON Lines file with all reviews of the pull request) and BASE_REF (its base
branch), optional GITHUB_STEP_SUMMARY and GITHUB_OUTPUT.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from functools import cache
from pathlib import Path
from typing import Callable, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))

LEDGER_CLI = ".specify/extensions/agentic/scripts/python/gates.py"
GATES = Path(__file__).resolve().parents[2] / LEDGER_CLI
CLOSING_RE = re.compile(r"(?i)\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+#(\d+)")
REFERENCE_RE = re.compile(r"(?i)\b(?:refs?|references|part of|close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+#(\d+)")
ASSESSMENTS = ".specify/assessments"

NON_BEHAVIORAL = [
    "docs/*",
    "specs/*",
    ".github/*",
    ".specify/*",
    ".vscode/*",
    "tooling/*",
    "*.md",
    ".gitignore",
    ".gitattributes",
    ".editorconfig",
    "LICENSE",
]


def is_behavioral(path: str) -> bool:
    return not any(fnmatch.fnmatch(path, pattern) for pattern in NON_BEHAVIORAL)


def feature_dirs(paths: list[str]) -> list[str]:
    dirs = set()
    for path in paths:
        parts = path.split("/")
        if len(parts) > 2 and parts[0] == "specs" and Path("specs", parts[1]).is_dir():
            dirs.add(f"specs/{parts[1]}")
    return sorted(dirs)


def assessment_dirs(paths: list[str]) -> list[str]:
    dirs = set()
    for path in paths:
        parts = path.split("/")
        if (len(parts) > 3 and f"{parts[0]}/{parts[1]}" == ASSESSMENTS
                and Path(ASSESSMENTS, parts[2]).is_dir()):
            dirs.add(f"{ASSESSMENTS}/{parts[2]}")
    return sorted(dirs)


def changed_files(base: str, head: str) -> list[str]:
    out = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...{head}"],
        check=True, capture_output=True, text=True, encoding="utf-8",
    ).stdout
    return [line for line in out.splitlines() if line.strip()]


def listed_files(path: str) -> list[str]:
    return [line.strip() for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def closing_issues(body: str) -> set[int]:
    return {int(n) for n in CLOSING_RE.findall(body or "")}


def referenced_issues(body: str) -> set[int]:
    return {int(n) for n in REFERENCE_RE.findall(body or "")}


def existed_at(base: str) -> Callable[[str], bool]:
    def check(feature_dir: str) -> bool:
        proc = subprocess.run(["git", "cat-file", "-e", f"{base}:{feature_dir}/gates.md"],
                              capture_output=True)
        return proc.returncode == 0
    return check


@cache
def _archived_helper() -> bytes:
    """Old workflows export only tooling/ci from the fetched default branch."""
    directory = Path(__file__).resolve().parent
    if directory != Path(os.environ["RUNNER_TEMP"]).resolve() / "harness/tooling/ci":
        raise RuntimeError("Missing trusted ledger helper; update the SDD gates workflow")
    sys.dont_write_bytecode = True  # a later step must find no cache that could shadow the verified source
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    branch = event["repository"]["default_branch"]
    ref = f"refs/remotes/origin/{branch}"

    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", *args], timeout=15)

    def tree(commit):
        return git("rev-parse", "--verify", f"{commit}^{{commit}}:tooling/ci").decode().strip()

    git("check-ref-format", ref)
    revision = git("rev-parse", "--verify", f"{ref}^{{commit}}").decode().strip()
    mismatch = RuntimeError("Extracted gate scripts do not match the trusted default branch")
    # Old workflows extract the event commit's tooling/ci when the pull request changes it, so every script
    # they run (triage_sweep.py and its imports too) must come from a tree identical to the trusted one.
    fork = git("merge-base", revision, "HEAD").decode().strip()
    if (git("diff-tree", "-r", "--name-only", fork, "HEAD", "--", "tooling/ci").strip()
            and tree(os.environ.get("GITHUB_SHA") or "-") != tree(revision)):
        raise mismatch
    trusted = {}
    for entry in git("ls-tree", "-r", "-z", f"{revision}:tooling/ci").decode().split("\0")[:-1]:
        meta, name = entry.split("\t", 1)
        mode, kind, blob = meta.split(" ")
        if mode != "100644" and mode != "100755" or kind != "blob":
            raise mismatch
        trusted[name] = blob
    found = []
    for path in sorted(directory.rglob("*")):
        name = path.relative_to(directory).as_posix()
        if path.is_symlink():
            raise mismatch
        if "__pycache__" in path.relative_to(directory).parts:
            raise mismatch  # unverified bytecode can be imported instead of the hashed source
        if path.is_file():
            found.append(name)
        elif not path.is_dir() or not any(key.startswith(name + "/") for key in trusted):
            raise mismatch
    if sorted(trusted) != found:
        raise mismatch
    hashes = git("hash-object", "--no-filters", "--", *(str(directory / name) for name in found)).decode().split()
    if hashes != [trusted[name] for name in found]:
        raise mismatch
    return git("cat-file", "blob", f"{revision}:{LEDGER_CLI}")


def legacy_harness() -> bool:
    """Whether an old workflow runs this tooling/ci extracted alone, without the ledger helper."""
    runner = os.environ.get("RUNNER_TEMP")
    return (bool(runner) and not GATES.is_file()
            and Path(__file__).resolve().parent == Path(runner).resolve() / "harness/tooling/ci")


def verify_harness() -> None:
    """Entry points call this before importing any other sibling module from an extracted harness."""
    if legacy_harness():
        _archived_helper()


@contextmanager
def ledger_script(path: Path):
    if path.is_file():
        yield path
        return
    with tempfile.TemporaryDirectory() as tmp:
        trusted = Path(tmp) / LEDGER_CLI
        trusted.parent.mkdir(parents=True)
        trusted.write_bytes(_archived_helper())
        yield trusted


def run_gates(*args: str) -> tuple[int, str]:
    env = {key: value for key, value in os.environ.items()
           if key not in {"EVIDENCE", "GH_TOKEN", "GITHUB_TOKEN", "GITHUB_OUTPUT", "GITHUB_STEP_SUMMARY"}}
    with ledger_script(GATES) as script:
        proc = subprocess.run([sys.executable, "-I", str(script), *args], capture_output=True, text=True,
                              encoding="utf-8", env={**env, "PYTHONIOENCODING": "utf-8"}, stdin=subprocess.DEVNULL)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


APPROVED_ARTIFACTS = ("spec.md", "plan.md", "tasks.md")
CHECKBOX_RE = re.compile(r"^(\s*[-*] )\[[ xX]\] ")
TASK_RE = re.compile(r"^\s*[-*] (T\d+)\b")


def _git(*args: str) -> Optional[str]:
    proc = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8")
    return proc.stdout if proc.returncode == 0 else None


def _approval(ledger_text: str) -> str:
    front = re.match(r"\A---\r?\n(.*?)\r?\n---", ledger_text, re.DOTALL)
    if front:
        # Like gates.py, use the last value and remove one matching pair of quotes.
        for line in reversed(front.group(1).splitlines()):
            if line.startswith("approval:"):
                value = line.partition(":")[2].strip()
                if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                    return value[1:-1]
                return value
    return ""


def approved_commit(feature_dir: str, history: str = "HEAD") -> str:
    """The commit in `history` that last set the ledger's approval to `approved`,
    or '' when git history isn't available or approval never happened."""
    log = _git("log", "--format=%H", history, "--", f"{feature_dir}/gates.md")
    approved = ""
    for sha in (log or "").split():
        value = _approval(_git("show", f"{sha}:{feature_dir}/gates.md") or "")
        if value == "approved":
            approved = sha
        elif approved:
            # The oldest commit in the newest approved stretch is the baseline.
            break
    return approved


def _lines(text: str) -> list[str]:
    """Lines without line-ending, trailing-space, or leading and trailing blank-line
    differences. Blank lines inside the text count (fenced examples)."""
    return [line.rstrip() for line in (text or "").replace("\r\n", "\n").strip("\n").split("\n")]


def _task_blocks(text: str) -> tuple[dict[str, list[str]], list[str]]:
    """Each task's lines by task ID (its line and the indented lines under it, with
    checkboxes removed), and the other non-blank lines."""
    blocks: dict[str, list[str]] = {}
    other: list[str] = []
    current: Optional[list[str]] = None
    for line in _lines(text):
        line = CHECKBOX_RE.sub(r"\1", line)
        task = TASK_RE.match(line)
        if task:
            current = blocks.setdefault(task.group(1), [])
            current.append(line)
        elif not line:
            continue
        elif current is not None and line[0].isspace():
            current.append(line)
        else:
            current = None
            other.append(line)
    return blocks, other


def approval_drift(feature_dir: str, history: str = "HEAD") -> list[str]:
    """The approved artifacts in the working tree that changed since approval
    while the ledger still says `approved`. `history` is the commit whose history
    records the approval: the pull request's head in the merge queue, where a
    squash commit replaces that history. Requirement, plan, or task changes reopen analyze and
    approval (docs/process.md), so an agent can't skip re-approval. Ticking a
    task and adding a task (converge does both) don't count."""
    ledger = Path(feature_dir) / "gates.md"
    if not ledger.exists() or _approval(ledger.read_text(encoding="utf-8")) != "approved":
        return []
    sha = approved_commit(feature_dir, history)
    if not sha:
        return []
    changed = []
    for name in APPROVED_ARTIFACTS:
        then = _git("show", f"{sha}:{feature_dir}/{name}")
        path = Path(feature_dir) / name
        now = path.read_text(encoding="utf-8") if path.exists() else None
        if then is None and now is None:
            continue
        if then is None or now is None:
            changed.append(name)
            continue
        if name == "tasks.md":
            (then_tasks, then_other), (now_tasks, now_other) = _task_blocks(then), _task_blocks(now)
            if (any(now_tasks.get(task) != block for task, block in then_tasks.items())
                    or any(line not in now_other for line in then_other)):
                changed.append(name)
        elif _lines(then) != _lines(now):
            changed.append(name)
    if not changed:
        return []
    shown = ", ".join(f"`{name}`" for name in changed)
    return [f"{shown} changed after the implementation was approved (`{sha[:7]}`). Requirement, plan, or task "
            "changes reopen analyze and approval: set `analyze=in-progress approval=pending implement=pending "
            "converge=pending` in the ledger, run `/speckit-analyze`, ask for approval again, then implement and "
            "converge the changed design."]


APPROVAL_READS = {"comments": "PR comment", "events": "repository event", "pull": "live PR",
                  "recheck": "final PR comment", "snapshot": "evidence snapshot"}


def collect_approval(paths, history, snapshot):
    """Verify the isolated reader's inputs without falling back to authenticated reads."""
    import approval

    dirs = feature_dirs(paths)
    if not isinstance(snapshot, dict) or not snapshot or len(dirs) != 1 or assessment_dirs(paths):
        return {}
    try:
        approval._require("complete" not in snapshot and snapshot.get("coverage") is None,
                          "Caller-supplied completeness evidence is not trusted")
        ledger, _ = approval._record(approval._commit(history), f"{dirs[0]}/gates.md")
        if ledger.get("approval") != "approved":
            return {}
        repository, number = os.environ["GITHUB_REPOSITORY"], int(os.environ["PR"])
    except (KeyError, ValueError) as exc:
        print(f"Approval evidence unavailable: {exc if isinstance(exc, approval.ReviewRequired) else 'invalid input'}",
              file=sys.stderr)
        return {}
    if "unavailable" in snapshot:
        # The reader names only which read failed; drift still comes from local PR history.
        read = snapshot["unavailable"]
        label = APPROVAL_READS.get(read) if isinstance(read, str) and set(snapshot) == {"unavailable"} else None
        reason = (f"Authenticated GitHub {label} read failed or timed out" if isinstance(label, str)
                  else "Invalid approval evidence")
        print(f"Approval evidence unavailable: {reason}", file=sys.stderr)
        return dict(repository=repository, number=number, head=history, unavailable=reason)
    try:
        return approval.collect(dirs[0], repository, number, history, snapshot=snapshot)
    except (KeyError, ValueError) as exc:
        # A failed read leaves approval unproven; the evaluator still reports drift proven by local PR history.
        reason = str(exc) if isinstance(exc, approval.ReviewRequired) else "Invalid approval evidence"
        print(f"Approval evidence unavailable: {reason}", file=sys.stderr)
        return dict(repository=repository, number=number, head=history, unavailable=reason)


def waiting_round(ledger_dir: Path, label: str, ledger: dict[str, str]) -> str:
    """Identifies the question round a ledger waits on, so each new round notifies once:
    the phase, the ledger's round counters, and questions.md's gate and round."""
    # Unkeyed `get` returns only stored values. Preserve the keyed defaults for sparse ledgers.
    assessment = ledger.get("kind") == "assess"
    parts = [label, ledger.get("clarify_rounds", "0").strip(),
             ledger.get("analyze_passes", "" if assessment else "0").strip(),
             ledger.get("approval", "pending").strip(),
             ledger.get("verdict", "pending" if assessment else "").strip()]
    questions = ledger_dir / "questions.md"
    front = re.match(r"\A---\r?\n(.*?)\r?\n---", questions.read_text(encoding="utf-8"), re.DOTALL) \
        if questions.exists() else None
    for key in ("gate", "round"):
        found = re.search(rf"^{key}:\s*(\S+)", front.group(1), re.MULTILINE) if front else None
        parts.append(found.group(1) if found else "")
    return "|".join(parts)


def review_problems(draft: bool, unresolved: int, escalated: int, triage_running: bool) -> list[str]:
    if draft:
        return []
    problems = []
    if triage_running:
        problems.append(
            "Review triage is in progress (`sdd:review-triage` label). If no triage run is active, "
            "remove the label and add `sdd:re-triage`."
        )
    if unresolved:
        waiting = unresolved - escalated
        parts = []
        if escalated:
            parts.append(f"{escalated} escalated to a human: reply in the thread with "
                         "`triage: apply` or `triage: reject <reason>`")
        if waiting:
            parts.append(f"{waiting} waiting for triage: the SDD review triage handles them, or add `sdd:re-triage`")
        problems.append(f"{unresolved} unresolved review thread(s) ({'; '.join(parts)}).")
    return problems


REVIEWS_NOT_LOADED = ("Copilot code review required: this branch's workflow didn't load the pull request's reviews. "
                      "Update the branch from the default branch.")


def review_required(reviews_file: str, base_branch: str, head: str) -> str:
    """Why the head still needs a Copilot code review, or an empty string."""
    import code_review  # here: it imports ci_recovery, whose status_block imports this module

    try:
        reviews = [json.loads(line) for line in Path(reviews_file).read_text(encoding="utf-8").splitlines()]
    except (OSError, ValueError):
        return REVIEWS_NOT_LOADED
    if not base_branch or not all(isinstance(review, dict) for review in reviews):
        return REVIEWS_NOT_LOADED
    result = code_review.coverage(reviews, code_review.base_ref(base_branch), head)
    if result.covered:
        return ""
    return (f"Copilot code review required: {result.reason}. Re-request a review from Copilot unless one is already "
            "running; this check refreshes when it finishes.")


def evaluate(paths: list[str], draft: bool, exempt: bool,
             closes: Optional[set[int]] = None,
             existed_before: Optional[Callable[[str], bool]] = None,
             unresolved: int = 0, escalated: int = 0, triage_running: bool = False,
             references: Optional[set[int]] = None, approval_history: str = "HEAD",
             uncovered: Callable[[], str] = lambda: REVIEWS_NOT_LOADED, *, candidate=None, evidence=None,
             checkout_head: str | None = None) -> dict:
    result = {"ok": True, "messages": [], "features": [], "assessments": [], "phase": "", "label": "",
              "phase_labels": [], "needs_input": escalated > 0, "awaiting_human": False, "waiting_round": "",
              "issue": "", "status_md": "", "ledger_dir": ""}
    behavioral = [p for p in paths if is_behavioral(p)]
    dirs = feature_dirs(paths)
    assessments = assessment_dirs(paths)
    result["features"] = dirs
    result["assessments"] = assessments
    references = (references or set()) | (closes or set())

    def fail(message: str) -> None:
        result["ok"] = False
        result["messages"].append(message)

    for problem in review_problems(draft, unresolved, escalated, triage_running):
        fail(problem)

    if exempt:
        result["messages"].append("`sdd:exempt`: spec requirements are skipped for this pull request.")
        if dirs or assessments:
            result["messages"].append("Note: the pull request is exempt but still changes "
                                      + ", ".join(dirs + assessments) + ".")
        return result

    if assessments:
        if len(assessments) > 1:
            fail("One pull request must own exactly one assessment directory; found "
                 + ", ".join(assessments) + ".")
        if dirs:
            fail("An assessment pull request can't also change feature specs ("
                 + ", ".join(dirs) + "). A `go` verdict opens a separate feature issue after merge.")
        outside_assessment = [p for p in paths if not p.startswith(f"{assessments[0]}/")]
        if outside_assessment:
            shown = ", ".join(f"`{p}`" for p in outside_assessment[:10])
            fail(f"An assessment pull request may change only its owned assessment directory, "
                 f"but it changes {shown}.")
        ledgers, kind, allowed = assessments, "assessment", references
    elif not dirs:
        if behavioral:
            shown = ", ".join(f"`{p}`" for p in behavioral[:10])
            fail(f"Behavior changes without a feature spec: {shown}. Link an issue and run "
                 "`/speckit-agentic-start <issue>`, or add the `sdd:exempt` label with a reason.")
        else:
            result["messages"].append("No behavior changes and no feature directory: nothing to gate.")
        return result
    else:
        if len(dirs) > 1:
            fail("One pull request must own exactly one feature directory; found " + ", ".join(dirs) + ".")
        ledgers, kind, allowed = dirs, "feature", closes
        if not draft and (problem := uncovered()):
            fail(problem)

    # Finish the approval decision before any ledger helper, even on drafts.
    if len(ledgers) != 1 or (assessments and dirs):
        return result
    original = None
    claim = {}
    feature = ledgers[0]

    def verify_snapshot():
        if checkout_head is not None and approval._git("rev-parse", "HEAD").decode().strip() != checkout_head:
            raise approval.ReviewRequired("Checkout no longer matches the event revision")
        if original is not None and approval.ledger_snapshot(feature) != original:
            raise approval.ReviewRequired("Ledger changed during gate evaluation")

    def checked_gates(command, *args):
        response = run_gates(command, "--feature-dir", feature, *args)
        verify_snapshot()
        return response

    def check_ledger():
        require = "any" if draft else "merge"
        code, output = checked_gates("check", "--require", require)
        result["messages"].append(f"```text\n{output}\n```")
        if code != 0:
            result["ok"] = False
        if not (Path(feature) / "gates.md").exists():
            fail(f"Missing ledger for `{feature}`.")
            return
        _, status_md = checked_gates("status")
        code, fields = checked_gates("get")
        if code != 0:
            fail(f"Cannot read gate metadata for `{feature}`: {fields}")
            return
        ledger = json.loads(fields)
        if original is not None and ledger != claim:
            raise approval.ReviewRequired("Helper disagrees with the original ledger")
        result.update(ledger_dir=feature, status_md=status_md + "\n")
        issue = ledger.get("issue", "").strip()
        if issue.isdigit():
            result["issue"] = issue
        code, phase_json = checked_gates("phase")
        if code == 0:
            phase = json.loads(phase_json)
            result.update(phase=phase["phase"], label=phase["label"],
                          phase_labels=phase.get("phase_labels", []), awaiting_human=phase["needs_input"],
                          needs_input=result["needs_input"] or phase["needs_input"])
            if phase["needs_input"]:
                result["waiting_round"] = waiting_round(Path(feature), phase["label"], ledger)
        needs_owner = kind == "assessment" or (
            bool(behavioral) and existed_before is not None and existed_before(feature)
        )
        if needs_owner and allowed is not None:
            owner = int(issue) if issue.isdigit() else None
            if owner not in allowed:
                keyword = "Refs" if kind == "assessment" else "Closes"
                fail(f"`{feature}` belongs to issue #{owner if owner else '?'}, which this pull request "
                     f"doesn't reference. Add `{keyword} #{owner}` if this PR continues that {kind}, "
                     f"or open a new issue for the change.")

    if candidate is None and evidence is None and checkout_head is None:
        if kind == "feature":
            for problem in approval_drift(feature, approval_history):
                fail(problem)
        check_ledger()
        if draft and result["ok"]:
            result["messages"].append(
                "Draft pull request: only ledger validity is enforced. Mark it ready to enforce every gate."
            )
        return result

    import approval

    try:
        if kind == "feature":
            original = approval.original_ledger(feature, candidate)
            claim = approval._parse_record(original.data)[0]
            decision = approval.evaluate(feature, candidate=candidate, approval_history=approval_history,
                                         **(evidence or {}))
            result["approval"] = decision
            if decision.decision not in ("retained", "not approved") or (
                    decision.decision == "not approved" and claim.get("approval") == "approved"):
                result["ok"] = False
        verify_snapshot()
        check_ledger()
        verify_snapshot()
    except approval.ReviewRequired as exc:
        # Never publish phase, issue, or notification outputs supplied by a disputed helper.
        result.update(ok=False, ledger_dir="", issue="", phase="", label="", phase_labels=[],
                      waiting_round="", awaiting_human=False, needs_input=True, status_md="",
                      approval=approval.Result("review required", None, approval._REVIEW, None, (), str(exc)))
    if draft and result["ok"]:
        result["messages"].append(
            "Draft pull request: ledger validity and claimed approval checked. Mark it ready to enforce every gate."
        )
    return result


def main() -> int:
    if sys.argv[1:] not in ([], ["--approval-stdin"]):
        print("usage: sdd_gates.py [--approval-stdin]", file=sys.stderr)
        return 2
    staged = sys.argv[1:] == ["--approval-stdin"]
    if not GATES.is_file():
        _archived_helper()  # before any sibling module is imported from the extracted directory
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    base, head = os.environ["BASE_SHA"], os.environ["HEAD_SHA"]
    draft = os.environ.get("IS_DRAFT", "false").lower() == "true"
    exempt = os.environ.get("EXEMPT", "false").lower() == "true"
    closes = closing_issues(os.environ.get("PR_BODY", ""))
    listed = os.environ.get("CHANGED_FILES", "")
    paths = listed_files(listed) if listed else changed_files(base, head)
    own_head = os.environ.get("APPROVAL_HISTORY")
    history = own_head or (head if staged else "HEAD")
    evidence = None
    if staged and not exempt:
        evidence = collect_approval(paths, history, json.load(sys.stdin))
    result = evaluate(paths, draft, exempt, closes, existed_at(base),
                      unresolved=int(os.environ.get("UNRESOLVED_THREADS") or 0),
                      escalated=int(os.environ.get("ESCALATED_THREADS") or 0),
                      triage_running=os.environ.get("TRIAGE_RUNNING", "false").lower() == "true",
                      references=referenced_issues(os.environ.get("PR_BODY", "")),
                      approval_history=history,
                      uncovered=lambda: review_required(os.environ.get("COPILOT_REVIEWS", ""),
                                                        os.environ.get("BASE_REF", ""), own_head or head),
                      candidate=head if staged else None, evidence=evidence, checkout_head=head if staged else None)

    summary = ["## SDD gates", ""]
    if "approval" in result:
        import approval

        summary += [approval.render_report(result["approval"], repository=os.environ["GITHUB_REPOSITORY"],
                                           candidate=head, validation="See the independent gate results below."), ""]
    summary += ["✅ Passed" if result["ok"] else "❌ Failed", ""]
    if result["status_md"]:
        summary += [result["status_md"], ""]
    summary += [m + "\n" for m in result["messages"]]
    text = "\n".join(summary)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(text + "\n")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
            fh.write(f"phase={result['phase']}\nlabel={result['label']}\n")
            fh.write(f"phase_labels={' '.join(result['phase_labels'])}\n")
            fh.write(f"needs_input={'true' if result['needs_input'] else 'false'}\n")
            fh.write(f"awaiting_human={'true' if result['awaiting_human'] else 'false'}\n")
            fh.write(f"waiting_round={result['waiting_round']}\n")
            fh.write(f"issue={result['issue']}\n")
            fh.write(f"ledger_dir={result['ledger_dir']}\n")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
