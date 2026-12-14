#!/usr/bin/env python3
"""Refresh a pull request's SDD status block from its ledger (sdd-gates.yml).

The block sits between `<!-- sdd-status:start -->` and `<!-- sdd-status:end -->`
in the pull request description, and it's what people read on GitHub Mobile.
Agents refresh it with /speckit-agentic-pr, but a cloud agent session can end
without doing so. This rewrites only the text between the markers, and only
when it changed; a description without the markers is left alone.

Usage: status_block.py --number N --ledger-dir DIR
Environment: GH_TOKEN, GITHUB_REPOSITORY, optional GITHUB_SERVER_URL.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import auto_continue  # noqa: E402  (tooling/ci, next to this script)
import sdd_gates  # noqa: E402

GATES = Path(".specify/extensions/agentic/scripts/python/gates.py")
START, END = "<!-- sdd-status:start -->", "<!-- sdd-status:end -->"
BLOCK_RE = re.compile(r"^" + re.escape(START) + r"\r?\n.*?^" + re.escape(END) + r"(?=\r?$)", re.M | re.S)
FRONT_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?", re.S)
QUESTION_RE = re.compile(r"## (Q\d+):[ \t]*(\S.*?)\s*")
QUESTION_FIELD_RE = re.compile(r"\*\*(Question|Recommended):\*\*(.*)", re.S)
TEST_PATH = re.compile(r"(?:^|/)(?:tests?/|test_[^/]+$|[^/]+[._](?:test|spec)\.[^/]+$)", re.I)
QUESTION_ESCAPES = {ord(c): f"&#{ord(c)};" for c in r"\[]`@#/*_~"}
PRIORITY_CHECKS = ("SDD gates", "Harness checks", "Project checks", "Dependency review")
MAX_CHECK_LINKS = 4
FEATURE_FILES = ["spec.md", "plan.md", "tasks.md", "gates.md", "questions.md"]
ASSESSMENT_FILES = ["intake.md", "research.md", "problem.md", "concept.md", "decision.md", "gates.md",
                    "questions.md"]


def open_questions(ledger_dir: Path) -> tuple[dict[str, str], list[tuple[str, str]]]:
    """Return the active gate and round with their (Qn, summary) pairs."""
    path = ledger_dir / "questions.md"
    if not path.exists():
        return {}, []
    text = path.read_text(encoding="utf-8")
    front = FRONT_RE.match(text)
    if not (front and re.search(r"^status:\s*open\s*$", front.group(1), re.M)):
        return {}, []
    metadata = dict(re.findall(r"^(gate|round):[ \t]*(\w+)[ \t]*$", front.group(1), re.M))
    # The template includes a sample question inside an HTML comment.
    markdown = re.sub(r"<!--.*?-->|<!--.*\Z", "", text[front.end():], flags=re.S)
    questions = []
    for section in re.split(r"(?=^#{1,2}[ \t])", markdown, flags=re.M):
        heading, _, body = section.partition("\n")
        match = QUESTION_RE.fullmatch(heading)
        if not match:
            continue
        number, topic = match.groups()
        fields = {}
        for paragraph in re.split(r"\n[ \t]*\n", body.strip()):
            field = QUESTION_FIELD_RE.match(paragraph)
            if field:
                name, value = field.groups()
                fields[name] = " ".join(line.strip() for line in value.splitlines()).strip()
        summary = fields.get("Question") or topic
        if fields.get("Recommended"):
            summary += f" (recommended: {fields['Recommended']})"
        # A question is text, not an issue command, mention or Markdown link.
        plain = html.escape(summary, quote=False).translate(QUESTION_ESCAPES)
        questions.append((number, plain))
    return metadata, questions


def changed_paths(base: str, head: str) -> list[str] | None:
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", base):
        print("Change scope unavailable: missing or invalid base revision.", file=sys.stderr)
        return None
    try:
        # Count both sides of a rename, including moves into the spec directory.
        paths = subprocess.check_output(["git", "diff", "--name-only", "-z", "--no-renames", f"{base}...{head}"],
                                        text=True, encoding="utf-8", errors="replace")
    except subprocess.CalledProcessError as error:
        print(f"Change scope unavailable: git diff exited {error.returncode}.", file=sys.stderr)
        return None
    return [path for path in paths.split("\0") if path]


def change_scope(ledger_dir: Path, paths: list[str] | None) -> str:
    if paths is None:
        return "unavailable"
    if not paths:
        return "No changed paths"
    other = [path for path in paths if not path.startswith(f"specs/{ledger_dir.name}/")]
    if not other:
        return f"Feature artifacts only ({len(paths)})"
    tests = sum(bool(TEST_PATH.search(path)) for path in other)
    artifacts = len(paths) - len(other)
    return (f"{artifacts} feature artifact{'s' if artifacts != 1 else ''} · "
            f"{tests} test path{'s' if tests != 1 else ''} · "
            f"{len(other) - tests} other path{'s' if len(other) - tests != 1 else ''}")


def review_action(pr_url: str) -> str:
    unresolved = os.environ.get("UNRESOLVED_THREADS", "")
    escalated = os.environ.get("ESCALATED_THREADS", "")
    discussion = f"[review discussion]({pr_url})" if pr_url else "review discussion"
    if not (unresolved.isdecimal() and escalated.isdecimal()):
        return f"Reviewers: check the {discussion} (counts unavailable)"
    if int(escalated):
        return f"Maintainer: decide {escalated} escalated of {unresolved} unresolved · {discussion}"
    if int(unresolved):
        return f"Review triage: {unresolved} unresolved · {discussion}"
    return "Reviewers: review this revision"


def feature_summary(ledger_dir: Path, snapshot: dict, paths: list[str] | None, note: str, pr_url: str,
                    *, metadata: dict[str, str] | None = None, question_count: int = 0) -> str:
    phase = snapshot["phase"]
    if phase == "implement" and snapshot.get("implement") == "done":
        phase = "converge"
    stage = phase.capitalize()
    if phase in ("clarify", "analyze", "converge", "review"):
        unit = "pass" if phase in ("analyze", "converge") else "round"
        counter = "passes" if unit == "pass" else "rounds"
        count = snapshot.get(f"{phase}_{counter}", "0")
        if metadata and metadata.get("gate") == phase:
            count = metadata.get("round", count)
        if str(count).isdecimal() and str(count) != "0":
            stage += f" · {unit} {count}"
    total = snapshot.get("tasks_total", 0)
    progress = f"{snapshot['tasks_done']}/{total}" if total else "No tasks listed"
    if question_count:
        action = f"Answer {question_count} open question" + ("s" if question_count != 1 else "")
    elif phase == "approval":
        action = "Maintainer: approve or request changes"
    elif snapshot.get("awaiting") == "human":
        action = "Maintainer: see the open decision"
    elif phase == "review":
        action = review_action(pr_url)
    elif note.startswith(auto_continue.CONTINUES_MARK):
        action = "Agent continues automatically"
    elif snapshot.get("paused") or note.startswith("⏹️"):
        action = "Comment `@copilot continue`"
    else:
        action = "Agent continues the current stage"
    return "\n".join([f"- **Stage:** {stage}", f"- **Tasks:** {progress}", f"- **Next:** {action}",
                      f"- **Changes:** {change_scope(ledger_dir, paths)}"])


def check_evidence(server: str, repo: str, head: str) -> str:
    """Link observed runs, not conclusions that can change on a rerun."""
    base = f"{server}/{repo}"
    revision_link = f"Revision: [`{head[:7]}`]({base}/commit/{head})"
    unavailable = f"{revision_link} · Checks unavailable"
    try:
        page = json.loads(gh("api", f"repos/{repo}/commits/{head}/check-runs?per_page=100"))
    except (subprocess.CalledProcessError, json.JSONDecodeError, UnicodeDecodeError) as error:
        print(f"Check evidence unavailable: {type(error).__name__}.", file=sys.stderr)
        return unavailable
    runs = page.get("check_runs") if isinstance(page, dict) else None
    if not isinstance(runs, list):
        print("Check evidence unavailable: invalid check-run response.", file=sys.stderr)
        return unavailable
    if not runs:
        return f"{unavailable} (no runs returned)"

    # Never use details_url: apps can send readers to arbitrary destinations.
    allowed = re.compile(re.escape(base) + rf"/(?:actions/runs/[0-9]+(?:/job/[0-9]+)?|runs/[0-9]+|"
                         rf"commit/{head}/checks/[0-9]+)", re.I)
    links: dict[str, tuple[int, str]] = {}
    for run in runs:
        if not isinstance(run, dict) or run.get("head_sha") != head:
            continue
        url, name = run.get("html_url"), run.get("name")
        if not isinstance(url, str) or not allowed.fullmatch(url):
            continue
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,39}", name):
            name = "Check " + url.rsplit("/", 1)[-1]
        # Several suites can report the same job. Prefer the newest check ID.
        identifier = run.get("id")
        candidate = (identifier if isinstance(identifier, int) else 0, url)
        if name not in links or candidate > links[name]:
            links[name] = candidate
    if not links:
        return f"{unavailable} (no matching links)"
    names = [name for name in PRIORITY_CHECKS if name in links]
    names.extend(sorted(links.keys() - set(PRIORITY_CHECKS)))
    shown = names[:MAX_CHECK_LINKS]
    partial = len(shown) != len(runs) or page.get("total_count") != len(runs)
    label = "Checks (partial)" if partial else "Checks"
    return f"{revision_link} · {label}: " + " · ".join(f"[{name}]({links[name][1]})" for name in shown)


def render(status_md: str, ledger_dir: Path, blob_base: str, *, snapshot: dict | None = None,
           paths: list[str] | None = None, note: str = "", pr_url: str = "", evidence: str = "") -> str:
    """The whole block, markers included. Links are absolute: relative links in a
    pull request description resolve against the pull request's page."""
    files = ASSESSMENT_FILES if (ledger_dir / "intake.md").exists() else FEATURE_FILES
    links = [f"[{name[:-3]}]({blob_base}/{quote(ledger_dir.as_posix(), safe='/:')}/{name})"
             for name in files if (ledger_dir / name).exists()]
    metadata, questions = open_questions(ledger_dir)
    lines = [START, "<!-- SDD gates rewrites this block from the ledger on every run. -->", "### SDD status", ""]
    feature = snapshot is not None and snapshot["kind"] == "sdd"
    if feature:
        lines.append(feature_summary(ledger_dir, snapshot, paths, note, pr_url,
                                     metadata=metadata, question_count=len(questions)))
        if evidence:
            lines += ["", evidence]
    else:
        lines.append(status_md.strip())
    if links:
        lines += ["", "Artifacts: " + " · ".join(links)]
    if questions:
        lines += [""] + [f"- **{number}**: {summary}" for number, summary in questions]
        lines += ["", "Answer in one pull request comment, for example `@copilot Q1: B, Q2: yes`."]
    if feature:
        lines += ["", "<details>", "<summary>Gate details</summary>", "", status_md.strip(), "", "</details>", ""]
    return "\n".join([*lines, END])


def continuation_note(repo: str, number: str, ledger_dir: Path, head_sha: str) -> str:
    """The status line about automatic continuation (SDD_AUTO_CONTINUE), or ''. It uses the triage
    sweep's own decision (auto_continue.decide) and trust rule, so it shows when continuation stopped."""
    mode = os.environ.get("SDD_AUTO_CONTINUE")
    # Without the blocklist (an older sdd-gates.yml), trust can't match the sweep's: keep manual guidance.
    if not auto_continue.enabled(mode) or "BLOCKED_USERS" not in os.environ:
        return ""
    read = lambda name: (ledger_dir / name).read_text(encoding="utf-8") if (ledger_dir / name).exists() else ""
    ledger = auto_continue.parse_ledger(read("gates.md"), read("tasks.md"), read("questions.md"))
    if auto_continue.waiting_reason(ledger):
        return ""
    pr = json.loads(gh("api", f"repos/{repo}/pulls/{number}"))
    if auto_continue.pr_skip_reason(repo, pr) or pr["head"].get("sha") != head_sha:
        return ""
    if auto_continue.ledger_dir(repo, int(number)) != ledger_dir.as_posix():
        return ""
    comments = json.loads(gh("api", "--paginate", "--slurp", f"repos/{repo}/issues/{number}/comments?per_page=100") or "[]")
    trusted = auto_continue.comment_trust(auto_continue.write_checker(repo, os.environ["BLOCKED_USERS"]))
    earlier = auto_continue.relays([c for page in comments for c in page], trusted)
    # Copilot's runs for the branch: needs `actions: read` (sdd-gates.yml).
    runs = auto_continue.branch_runs(repo, pr["head"]["ref"])
    decision = auto_continue.decide(ledger, runs, earlier, datetime.now(timezone.utc))
    return auto_continue.status_note(mode, ledger, earlier, decision)


def status_region(body: str) -> re.Match | None:
    if body.count(START) != 1 or body.count(END) != 1:
        return None
    return BLOCK_RE.search(body)


def replace_block(body: str, block: str) -> str | None:
    """The description with `block` in place of the current one, or None when it
    has no markers or already shows `block`."""
    region = status_region(body or "")
    if not region or region.group().replace("\r\n", "\n") == block:
        return None
    return body[:region.start()] + block + body[region.end():]


def gh(*args: str, input_text: str | None = None) -> str:
    # Binary stdin preserves the author's line endings even on Windows.
    return subprocess.run(["gh", *args], check=True, capture_output=True,
                          input=input_text.encode("utf-8") if input_text is not None else None).stdout.decode("utf-8")


def gate_status(ledger_dir: Path, *args: str) -> str:
    return subprocess.run([sys.executable, str(GATES), "status", "--feature-dir", str(ledger_dir), *args],
                          check=True, capture_output=True, text=True, encoding="utf-8",
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"}).stdout


def matches_issue(body: str, snapshot: dict) -> bool:
    issue = snapshot.get("issue", "")
    if not issue.isdecimal():
        return False
    authored = BLOCK_RE.sub("", body)
    closes = sdd_gates.closing_issues(authored)
    if snapshot["kind"] == "assess":
        return not closes and int(issue) in sdd_gates.referenced_issues(authored)
    return closes == {int(issue)}


def revision(pr: dict) -> tuple:
    head, base = pr.get("head") or {}, pr.get("base") or {}
    return (pr.get("state"), pr.get("title"), pr.get("body"), pr.get("updated_at"),
            (head.get("repo") or {}).get("full_name"), head.get("sha"), base.get("sha"), base.get("ref"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--number", required=True)
    parser.add_argument("--ledger-dir", required=True)
    args = parser.parse_args(argv)
    repo = os.environ["GITHUB_REPOSITORY"]
    ledger_dir = Path(args.ledger_dir)
    head_sha = subprocess.check_output(["git", "rev-parse", "--verify", "HEAD"],
                                       text=True, encoding="utf-8").strip()
    endpoint = f"repos/{repo}/pulls/{args.number}"
    pr = json.loads(gh("api", endpoint))
    head = pr.get("head") or {}
    if head.get("sha") != head_sha:
        print(f"Skipping status refresh for #{args.number}: the pull request head changed.")
        return 0
    if pr.get("state") != "open" or (head.get("repo") or {}).get("full_name") != repo:
        print(f"Skipping #{args.number}: not an open pull request in this repository.")
        return 0
    body = pr.get("body") or ""
    snapshot = json.loads(gate_status(ledger_dir, "--format", "json"))
    if not status_region(body) or not matches_issue(body, snapshot):
        print(f"Skipping #{args.number}: missing or ambiguous status markers or issue association.")
        return 0
    note = continuation_note(repo, args.number, ledger_dir, head_sha)
    status_md = auto_continue.apply_note(gate_status(ledger_dir), note)
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
    paths, evidence = None, ""
    if snapshot["kind"] == "sdd":
        paths = changed_paths(pr["base"].get("sha", ""), head_sha)
        evidence = check_evidence(server, repo, head_sha)
    block = render(status_md, ledger_dir, f"{server}/{repo}/blob/{head_sha}", snapshot=snapshot,
                   paths=paths, note=note, pr_url=f"{server}/{repo}/pull/{args.number}", evidence=evidence)
    if not status_region(block) or sdd_gates.closing_issues(block):
        print(f"Skipping #{args.number}: the generated block contains conflicting metadata.")
        return 0
    updated = replace_block(body, block)
    if updated is None:
        print("The status block is current.")
        return 0
    # GitHub's PR edit API has no expected-body parameter. Recheck immediately
    # before publishing; never replay an old proposal over a detected edit.
    if revision(json.loads(gh("api", endpoint))) != revision(pr):
        print(f"Skipping #{args.number}: the pull request changed during refresh.")
        return 0
    gh("api", "--method", "PATCH", endpoint, "-F", "body=@-", input_text=updated)
    print(f"Refreshed the status block of #{args.number} from {ledger_dir.as_posix()}/gates.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
