"""Read-only ordinary checkpoint consistency checks. Only the host can verify a caller."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

if __package__:
    from . import gates
else:
    sys.dont_write_bytecode = True
    import gates


class Stop(Exception):
    def __init__(self, reason, actor="maintainer"):
        super().__init__(reason)
        self.actor = actor


def require(condition, reason, actor="maintainer"):
    if not condition:
        raise Stop(reason, actor)


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "Remove duplicate observation keys")
    return data


def fields(data, names, label):
    require(isinstance(data, dict) and data.keys() == set(names.split()),
            f"Refresh missing or unexpected {label} fields")


def positive(*values):
    return all(type(value) is int and value > 0 for value in values)


def revision(value):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{40}", value), "Supply a full Git revision")
    return value


def observations():
    require(not sys.stdin.isatty(), "Supply an observation snapshot on stdin", "agent")
    raw = sys.stdin.buffer.read(1_048_577)
    require(0 < len(raw) <= 1_048_576, "Supply a bounded observation snapshot")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    if isinstance(data, dict) and "readings" in data:
        readings = data.pop("readings")
        require(isinstance(readings, dict) and readings.keys() <= {"context", "usage", "observed"}
                and all(type(n) is int and n >= 0 for n in readings.values()), "Invalid advisory readings")
    fields(data, "version complete approval session action checkpoint advertised policy", "snapshot")
    require(type(data["version"]) is int and data["version"] == 1 and data["complete"] is True,
            "Refresh all observation pages using schema 1")
    return data


def trusted_git():
    """Select Git from absolute PATH entries outside the inspected checkout, so checkout code never runs as Git."""
    checkout = Path.cwd().resolve()

    def outside(path):
        return checkout != path and checkout not in path.parents

    search = os.pathsep.join(entry for entry in os.environ.get("PATH", "").split(os.pathsep)
                             if os.path.isabs(entry) and outside(Path(entry).resolve()))
    found = shutil.which("git", path=search)
    require(found is not None and outside(Path(found).resolve()),
            "Run Git from outside the inspected checkout; inspect only")
    return found, search


def read_git(*args, **env):
    # Never resolve a supplied endpoint or run a checkout's hooks, filesystem monitor or executables.
    executable, search = trusted_git()
    result = subprocess.run(
        [executable, "--no-optional-locks", "--no-replace-objects", "-c", "core.fsmonitor=false",
         "-c", "core.hooksPath=/dev/null", *args],
        env={"PATH": search, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
             "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0", **env},
        capture_output=True, check=True, timeout=5)
    return result.stdout


def git(*args, **env):
    return read_git(*args, **env).decode("utf-8").rstrip("\n")


FACTS = ("local", "head", "base", "confirmed", "unproven", "pending", "unfinished")


def observe(report, source, **facts):
    """Record facts with their source and the time this check observed them; never a supplied time."""
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    for key, value in facts.items():
        report[key] = value
        report["observed"][key] = dict(source=source, at=stamp)


def check_writer(session, approval):
    fields(session, "caller active latest_attempt workflow status scope holds triage takeover", "session")
    writer = session["caller"]
    fields(writer, "session run attempt job runner launch repository pr ref start", "caller")
    identifiers = ("run", "attempt", "job", "runner", "pr", "start")
    require(isinstance(writer["session"], str) and writer["session"].strip()
            and positive(*(writer[k] for k in identifiers), session["latest_attempt"])
            and session["latest_attempt"] == writer["attempt"]
            and session["workflow"] == "dynamic/copilot-swe-agent/copilot"
            and session["status"] == "in_progress"
            and writer["repository"] == approval["repository"] and writer["pr"] == approval["pr"],
            "Reconcile the caller with the sole active Copilot job and latest attempt")
    revision(writer["launch"])
    return writer


def check_timer(writer, saving=False):
    start, _ = gates.session_start(os.environ)
    limit = os.environ.get(gates.SESSION_LIMIT_ENV, str(gates.DEFAULT_SESSION_MINUTES))
    now = time.time()
    require(start == str(writer["start"]) and writer["start"] <= now and limit.isdecimal()
            and 0 < int(limit) <= gates.DEFAULT_SESSION_MINUTES, "Verify the cloud setup timer")
    budget = gates.session_budget({gates.SESSION_START_ENV: start, gates.SESSION_LIMIT_ENV: limit}, now)
    require(budget["limited"] and now < writer["start"] + int(limit) * 60
            and (saving or not budget["stop"]), "Preserve the shutdown reserve and session limit", "agent")


def check_refs(action, writer, advertised, checkpoint, report):
    names = "event task head base local prerequisites required validation"
    fields(action, names + (" pre_save" if "pre_save" in action else ""), "action")
    fields(checkpoint, "tip transitions", "checkpoint")
    require(action["event"] == report["event"], "Match the requested event")
    if report["event"] == "status":
        require(action["task"] is None, "Status cannot select a task")
    else:
        require(isinstance(action["task"], str) and re.fullmatch(r"T[0-9]+", action["task"]),
                "Supply a valid task identifier")
    head, base = action["head"], action["base"]
    for tip in (head, base):
        fields(tip, "repository ref sha", "revision")
        ref = tip["ref"]
        require(tip["repository"] == writer["repository"] and isinstance(ref, str)
                and ref.startswith("refs/heads/"), "Verify both repository branch refs")
        tracking = "refs/remotes/origin/" + ref.removeprefix("refs/heads/")
        require(git("show-ref", "--verify", "--hash", tracking) == revision(tip["sha"])
                and git("cat-file", "-t", tip["sha"]) == "commit",
                "Refresh the synced remote refs", "agent")
    require(head["ref"] != base["ref"] and head["ref"] == writer["ref"] == git("symbolic-ref", "HEAD")
            and advertised == {tip["ref"]: tip["sha"] for tip in (head, base)}
            and checkpoint["tip"] == head["sha"], "Reconcile the advertised branch and checkpoint tips")
    require(report["local"] == action["local"], "Refresh the local revision", "agent")
    require(git("rev-parse", "--is-shallow-repository") == "false"
            and git("merge-base", head["sha"], base["sha"]) == base["sha"],
            "Fetch complete history and integrate the observed base", "agent")


def check_validation(action):
    required, results = action["required"], action["validation"]
    require(isinstance(required, list) and isinstance(results, list) and 0 < len(required) == len(results),
            "Refresh all applicable validation results", "agent")
    seen = set()
    for expected, result in zip(required, results):
        names = "origin workflow run attempt job check sha"
        fields(expected, names, "required check")
        fields(result, names + " latest_attempt result", "validation")
        for record in (expected, result):
            require(positive(*(record[k] for k in ("workflow", "run", "attempt", "job", "check"))),
                    "Verify validation identifiers")
        require(expected["origin"] == "github-actions" and expected["check"] not in seen
                and positive(result["latest_attempt"])
                and result == dict(expected, latest_attempt=expected["attempt"], result="success"),
                "Verify each required check and its latest successful attempt")
        seen.add(expected["check"])
        tested = revision(expected["sha"])
        if tested != action["head"]["sha"]:
            require(exact_merge(tested, action["base"]["sha"], action["head"]["sha"]),
                    "Revalidate the exact head or ordered test merge")


def parents(sha):
    try:
        return git("show", "-s", "--format=%P", revision(sha)).split()
    except subprocess.CalledProcessError:
        return None


def merged_tree(base, commit):
    """Tree of the clean merge of commit into base, or None on conflict.

    A scratch repository borrows the objects, so nothing is written to the checkout and none of its
    configuration, attributes or merge drivers can shape the expected content.
    """
    objects = Path(git("rev-parse", "--git-path", "objects")).resolve()
    with tempfile.TemporaryDirectory() as scratch:
        git("init", "-q", "--bare", "--template=", scratch)
        (Path(scratch) / "objects/info/alternates").write_text(f"{objects}\n", encoding="utf-8")
        try:
            return git("merge-tree", "--write-tree", "--no-messages", revision(base), revision(commit), GIT_DIR=scratch)
        except subprocess.CalledProcessError as exc:
            if exc.returncode == 1:
                return None
            raise


def exact_merge(sha, base, commit):
    """Whether sha merges commit into base with exactly the content that merge produces."""
    return parents(sha) == [base, commit] and git("rev-parse", sha + "^{tree}") == merged_tree(base, commit)


def tested(records, commit, base):
    """Whether successful latest-attempt results bind the task's introducing commit; never the current head's."""
    if records is None:
        return False
    require(isinstance(records, list), "Verify transition validation records")
    seen, proven = set(), bool(records)
    for record in records:
        fields(record, "origin workflow run attempt latest_attempt job check sha base result", "transition validation")
        require(positive(*(record[k] for k in ("workflow", "run", "attempt", "latest_attempt", "job", "check")))
                and record["origin"] == "github-actions" and record["check"] not in seen
                and isinstance(record["result"], str), "Verify transition validation records")
        seen.add(record["check"])
        tested_base = revision(record["base"])
        proven = proven and (record["result"] == "success" and record["attempt"] == record["latest_attempt"]
                             and parents(tested_base) is not None
                             and git("merge-base", tested_base, base) == tested_base
                             and (git("merge-base", tested_base, commit) == tested_base
                                  if record["sha"] == commit else exact_merge(record["sha"], tested_base, commit)))
    return proven


def ledger(text):
    front = gates.FRONT_RE.match(text)
    require(front, "Restore the gate ledger")
    data = {}
    for line in front[1].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = gates.LINE_RE.fullmatch(line)
        require(match and match[1] not in data, "Resolve ambiguous ledger fields")
        data[match[1]] = match[2]
    require(data.get("kind", "sdd") == "sdd" and not gates._validate(data), "Verify the SDD ledger")
    history = gates.HISTORY_ENTRY_RE.findall(text[front.end():].partition("## History")[2])
    return data, [entry for entry in history if "approved for implementation" in entry]


def has_approval_source(entry, permalink):
    """Match a bare permalink, a parenthesized link destination, or an autolink."""
    return bool(re.search(rf"(?<![^\s(<]){re.escape(permalink)}(?=$|[\s)>])", entry))


LINE_BREAKS = re.compile(r"[\r\x0b\x0c\x1c-\x1e\x85\u2028\u2029]")


def task_lines(text):
    """LF or CRLF lines only: a boundary that str.splitlines() alone sees would hide a task from other parsers."""
    body = text.replace("\r\n", "\n").rstrip("\r\n")
    require(not LINE_BREAKS.search(body), "Use only LF or CRLF line breaks in tasks.md")
    return body.split("\n")


def tasks(text):
    states = {}
    phase = ""
    for line in task_lines(text):
        heading = gates.SECTION_RE.match(line)
        if heading:
            phase = heading[1]
        match = gates.TASK_RE.match(line)
        if match:
            task = match[2]
            require(task not in states and phase, "Resolve duplicate or unphased tasks")
            states[task] = (phase, match[1] != " ")
    return states


def scope(states):
    opened = [task for task, (_, done) in states.items() if not done]
    return [task for task in opened if states[task][0] == states[opened[0]][0]][:gates.MAX_SESSION_TASKS]


def check_approval(approval, feature):
    fields(approval, "repository pr feature source author role edited reviewed transition round", "approval")
    require(approval["feature"] == str(feature) and positive(approval["pr"], approval["round"])
            and re.fullmatch(r"[\w.-]+/[\w.-]+", approval["repository"])
            and re.fullmatch(r"[a-zA-Z0-9-]+", approval["author"])
            and approval["role"] in ("write", "maintain", "admin") and approval["edited"] is False,
            "Verify the original human approval and access")
    prefix = f"https://github.com/{approval['repository']}/pull/{approval['pr']}#issuecomment-"
    require(re.fullmatch(re.escape(prefix) + "[1-9][0-9]*", approval["source"]),
            "Supply the original approval permalink")
    reviewed, transition = revision(approval["reviewed"]), revision(approval["transition"])
    parent = git("rev-parse", transition + "^")
    prior, rounds = ledger(git("show", f"{parent}:{feature}/gates.md"))
    require(prior.get("approval") == "pending" and len(rounds) + 1 == approval["round"]
            and git("merge-base", reviewed, parent) == reviewed,
            "Locate the actual approval transition after review")


CONVERGENCE_RE = re.compile(r"## Phase [1-9][0-9]*: Convergence")


def task_intent(text):
    return re.sub(r"(?m)^([ \t]*- )\[[xX]\] (?=T\d+\b)", r"\1[ ] ", text)


def blocks(text):
    """Each task's unticked line with its indented lines, and the other non-blank lines (sdd_gates rule)."""
    found, other, current = {}, [], None
    for line in task_lines(task_intent(text)):
        line = line.rstrip()
        task = gates.TASK_RE.match(line)
        if task:
            require(task[2] not in found, "Resolve duplicate or unphased tasks")
            current = found[task[2]] = [line]
        elif not line:
            continue
        elif current is not None and line[0].isspace():
            current.append(line)
        else:
            current = None
            other.append(line)
    return found, other


def appended(earlier, text):
    """Earlier lines stay exact apart from ticks; only new convergence phases of tasks may follow them."""
    old, new = (task_lines(task_intent(body)) for body in (earlier, text))
    tail = [line.rstrip() for line in new[len(old):] if line.strip()]
    found, other = blocks("\n".join(tail))
    phases = [i for i, line in enumerate(tail) if CONVERGENCE_RE.fullmatch(line)]
    require(new[:len(old)] == old and len(other) == len(phases) and (not tail or phases[:1] == [0])
            and all(i + 1 < len(tail) and gates.TASK_RE.match(tail[i + 1]) for i in phases),
            "Reconcile changed task wording or verification lines")
    require(not set(found) & set(blocks(earlier)[0]), "Resolve duplicate or unphased tasks")
    return list(found)


def check_advance(feature, sha, parents, base, changed, reopened=False, added=False):
    if len(parents) == 2:
        require(not changed and not added and git("merge-base", parents[1], base) == parents[1],
                "Reconcile a merge outside the observed base history")
        # Ordinary rules may resolve conflicts, so a conflicted integration is neither accepted nor invalid.
        expected = merged_tree(parents[0], parents[1])
        require(expected is not None, "Await maintainer reconciliation of the conflicted base integration")
        require(git("rev-parse", sha + "^{tree}") == expected,
                "Reconcile a base integration that differs from its clean merge")
        return
    require(len(parents) == 1, "Reconcile unexpected checkpoint parents")
    paths = git("diff", "--name-only", "--no-renames", "-z", parents[0], sha, "--").split("\0")[:-1]
    metadata = {f"{feature}/gates.md", f"{feature}/questions.md"}
    if reopened:
        require(set(paths) == {f"{feature}/gates.md", f"{feature}/tasks.md"},
                "Verify a separate task reopening and ledger entry")
    elif changed:
        require(set(paths) - metadata - {f"{feature}/tasks.md"}, "Verify the work accompanying the task tick")
    elif added:
        require(f"{feature}/tasks.md" in paths
                and set(paths) <= metadata | {f"{feature}/tasks.md", f"{feature}/research.md"},
                "Verify appended tasks with only their convergence record")
    else:
        require(paths and set(paths) <= metadata, "Reconcile an unexplained branch advance")


def pending_commit(feature, action, states, task):
    local, head = action["local"], action["head"]["sha"]
    require(git("show", "-s", "--format=%P", local) == head,
            "Reconcile the local commit with the unchanged remote parent")
    check_advance(feature, local, [head], action["base"]["sha"], [task])
    require(not git("diff", "--no-ext-diff", "--no-textconv", "--name-only", head, local, "--",
                    *(f"{feature}/{name}.md" for name in ("spec", "plan", "questions"))),
            "Resolve pending changes to the approved design or decisions")
    before = git("show", f"{head}:{feature}/gates.md")
    after = git("show", f"{local}:{feature}/gates.md")
    prior_data, approvals = ledger(before)
    current_data, decisions = ledger(after)
    prior_data.pop("updated", None)
    current_data.pop("updated", None)
    old_history = before.partition("## History")[2]
    new_history = after.partition("## History")[2]
    require(prior_data == current_data and approvals == decisions
            and (new_history == old_history or new_history.startswith(old_history + "\n")),
            "Reconcile pending ledger changes")
    prior = git("show", f"{head}:{feature}/tasks.md")
    current = git("show", f"{local}:{feature}/tasks.md")
    require(task_intent(current) == task_intent(prior)
            and tasks(current) == {**states, task: (states[task][0], True)},
            "Verify exactly one approved task tick with its work")
    checks = action.get("pre_save")
    require(isinstance(checks, list) and checks, "Verify local tests for the pending commit", "agent")
    seen = set()
    for check in checks:
        fields(check, "workflow name task sha result", "pre-save check")
        key = check["workflow"], check["name"]
        require(positive(check["workflow"]) and isinstance(check["name"], str) and check["name"].strip()
                and key not in seen and check["task"] == task and check["sha"] == local
                and check["result"] == "success", "Revalidate the exact pending task and commit", "agent")
        seen.add(key)
    return local


def credit(report, checkpoint, expected, closed, current, base, baseline=(), partial=False):
    """Split closed tasks by introducing-commit validation; a partial history credits only its own prefix.

    A partial credit never replaces the stop that ended the history, so it reports nothing it can't prove.
    A baseline task, ticked before this approval, has no transition under it and stays unproven.
    """
    try:
        transitions = checkpoint["transitions"]
        require(isinstance(transitions, list)
                and (len(transitions) >= len(expected) if partial else len(transitions) == len(expected)),
                "Verify every task transition")
        proofs = {}
        for record, wanted in zip(transitions, expected):
            fields(record, "task commit result" + (" validation" if wanted["result"] == "success" else ""),
                   "transition")
            require({key: record[key] for key in wanted} == wanted,
                    "Verify the tested commit for every task transition")
            if wanted["result"] == "success":
                proofs[wanted["task"], wanted["commit"]] = tested(record["validation"], wanted["commit"], base)
    except (Stop, ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
        if partial:
            return
        raise
    # Remote inclusion alone is not a tested completion; it stays reportable as unproven.
    included = [task for task in current if task in closed or (task in baseline and current[task][1])]
    proven = [task for task in included if task in closed and proofs[task, closed[task]]]
    observe(report, "first-parent history to the observed head with introducing-commit validation",
            confirmed=proven, unproven=[task for task in included if task not in proven])


def history(feature, approval, writer, action, checkpoint, report):
    """Replay only first-parent ticks, never a merge parent's task state."""
    transition = approval["transition"]
    head = action["head"]["sha"]
    lines = git("rev-list", "--first-parent", "--parents", "--max-count=257", head,
                "^" + transition + "^").splitlines()
    commits = [line.split() for line in lines]
    require(0 < len(commits) <= 256 and commits[-1][0] == transition
            and any(row[0] == writer["launch"] for row in commits),
            "Reconcile complete approval and launch history")
    reviewed = approval["reviewed"]
    earlier = git("show", f"{reviewed}:{feature}/tasks.md")
    previous = tasks(earlier)
    baseline = [task for task, (_, done) in previous.items() if done]
    expected = []
    closed = {}
    launch_scope = None
    progress = []
    last_ledger = ""
    for sha, *parents in reversed(commits):
        try:
            require(not git("diff", "--no-ext-diff", "--no-textconv", "--name-only", reviewed, sha, "--",
                            f"{feature}/spec.md", f"{feature}/plan.md"), "Reapprove changed design artifacts")
            record = git("show", f"{sha}:{feature}/gates.md")
            data, approvals = ledger(record)
            require(data.get("feature") == feature.name
                    and data.get("issue") == str(int(feature.name.split("-")[0]))
                    and data.get("approval") == "approved"
                    and data.get("approved_by", "").lstrip("@") == approval["author"]
                    and len(approvals) == approval["round"] and has_approval_source(approvals[-1], approval["source"]),
                    "Reconcile the approved ledger, round and human decision")
            text = git("show", f"{sha}:{feature}/tasks.md")
            added = appended(earlier, text)
            require(not added or sha != transition, "Reapprove tasks added before approval was recorded")
            current = tasks(text)
            require(all(current[key][0] == previous[key][0] for key in previous)
                    and not any(current[key][1] for key in added),
                    "Reconcile changed task wording or verification lines")
            changed = [key for key in previous if current[key] != previous[key]]
            reopened = [key for key in changed if not current[key][1]]
            require(not added or (data.get("converge") == "in-progress" and (reopened or not changed)),
                    "Verify open tasks appended by convergence")
            check_advance(feature, sha, parents, action["base"]["sha"], changed, bool(reopened), bool(added))
        except (Stop, ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
            # Any refusal of a base integration keeps only the tested prefix before it, never what follows.
            if len(parents) == 2:
                credit(report, checkpoint, expected, closed, previous, action["base"]["sha"], baseline, partial=True)
            raise
        if reopened:
            old = last_ledger.partition("## History")[2]
            new = record.partition("## History")[2]
            require(reopened == changed and data.get("converge") == "in-progress" and new.startswith(old + "\n"),
                    "Reconcile unexplained task reversals")
            entries = gates.HISTORY_ENTRY_RE.findall(new[len(old):])
            for task in reopened:
                require(task in closed and any(re.match(rf"(?:convergence: )?reopened {task}: \S", entry)
                                              for entry in entries),
                        "Verify the explicit reopening and unmet outcome")
                del closed[task]
                expected.append(dict(task=task, commit=sha, result="reopened"))
        elif changed:
            require(sha != transition and len(changed) == 1 and changed == scope(previous)[:1],
                    "Reconcile out-of-order or batched task ticks")
            closed[changed[0]] = sha
            expected.append(dict(task=changed[0], commit=sha, result="success"))
        if launch_scope is None:
            progress.append((sum(done for _, done in current.values()), int(data.get("converge_passes", "0"))))
        if sha == writer["launch"]:
            launch_scope = scope(current)
        previous = current
        earlier = text
        last_ledger = record
    credit(report, checkpoint, expected, closed, current, action["base"]["sha"], baseline)
    required = dict(clarify="passed", plan="done", tasks="done", analyze="passed",
                    awaiting="agent", implement="in-progress")
    require(all(data.get(k) == v for k, v in required.items())
            and data.get("converge") in ("pending", "in-progress")
            and int(data["converge_gap_passes"]) < gates.MAX_CONVERGE_GAP_PASSES,
            "Resolve human gates or the convergence limit")
    questions = feature / "questions.md"
    if questions.exists():
        front = gates.FRONT_RE.match(questions.read_text(encoding="utf-8"))
        require(front and re.findall(r"^status:\s*(\S+)", front[1], re.M) == ["answered"],
                "Resolve open human decisions")
    return current, launch_scope, progress, closed


def check_policy(policy, approval, writer, history_progress):
    fields(policy, "refusals exhausted relays automatic conflicts", "policy")
    require(policy["refusals"] == policy["exhausted"] == policy["conflicts"] == [],
            "Resolve policy refusals, exhausted limits or conflicts")
    relays = policy["relays"]
    require(isinstance(relays, list) and len(relays) <= 8 and type(policy["automatic"]) is bool,
            "Verify automatic requests against the approval limit")
    seen, starts = set(), set()
    progress = None
    cursor = 0
    for relay in relays:
        fields(relay, "approval after tasks passes run", "relay")
        run = relay["run"]
        require(positive(relay["approval"], relay["after"])
                and (run is None or (positive(run) and run not in starts and run != relay["after"]))
                and relay["approval"] == approval["round"] and relay["after"] not in seen
                and all(type(relay[k]) is int and relay[k] >= 0 for k in ("tasks", "passes"))
                and (progress is None or relay["tasks"] > progress[0] or relay["passes"] > progress[1]),
                "Reconcile duplicate requests or stalled progress")
        seen.add(relay["after"])
        if run is not None:
            starts.add(run)
        progress = relay["tasks"], relay["passes"]
        require(progress in history_progress[cursor:], "Verify relay progress against the approval history")
        cursor = history_progress.index(progress, cursor) + 1
    require(policy["automatic"] == (writer["run"] in starts)
            and (not policy["automatic"] or (relays[-1]["run"] == writer["run"]
                                             and progress == history_progress[-1])),
            "Verify the current restart request")


def feature_path(directory):
    feature = directory.absolute().relative_to(Path.cwd())
    require(re.fullmatch(r"specs/[0-9]{3,}-[a-z0-9-]+", str(feature))
            and feature.resolve() == directory.absolute(),
            "Use the repository's feature directory")
    path = feature / "gates.md"
    require(not path.is_symlink() and path.is_file(), "Restore a regular gate ledger")
    data, _ = ledger(path.read_text(encoding="utf-8"))
    require(data.get("feature") == feature.name, "Match the ledger to the feature")
    return feature


def inspect(feature, report, requested, commit):
    require(git("rev-parse", "--show-toplevel") == str(Path.cwd()), "Run from the repository root")
    observe(report, "local Git", local=revision(git("rev-parse", "HEAD")),
            unfinished=bool(git("status", "--porcelain", "--untracked-files=all", "--ignore-submodules=none")))
    for name in ("tasks.md", "spec.md", "plan.md", "questions.md"):
        path = feature / name
        require(not path.is_symlink() and (path.is_file() or name == "questions.md"),
                "Restore regular feature files")
    data = observations()
    approval, session, action = data["approval"], data["session"], data["action"]
    check_approval(approval, feature)
    writer = check_writer(session, approval)
    check_refs(action, writer, data["advertised"], data["checkpoint"], report)
    observe(report, "remote-tracking refs matching the host snapshot",
            head=action["head"]["sha"], base=action["base"]["sha"])
    states, frozen, progress, closed = history(feature, approval, writer, action, data["checkpoint"], report)
    remaining = [key for key in frozen if not states[key][1]]
    confirming = report["event"] == "confirm"
    if report["local"] == report["head"]:
        observe(report, "local Git", pending=[])
    elif confirming and git("merge-base", report["local"], report["head"]) == report["local"]:
        observe(report, "local Git", pending=[])
    elif not report["unfinished"]:
        require(remaining and remaining[0] == scope(states)[0], "Reconcile pending work with the launch scope")
        observe(report, "local Git", pending=[pending_commit(feature, action, states, remaining[0])])
    saving = report["event"] == "save"
    require(session["active"] == [writer]
            and positive(*(session["active"][0][k] for k in ("run", "attempt", "job", "runner", "pr", "start"))),
            "Reconcile the sole active writer before acting")
    require(session["holds"] == session["takeover"] == session["triage"] == [],
            "Resolve holds, takeover or triage before acting")
    require(not report["unfinished"], "Reconcile unfinished work before acting", "agent")
    check_policy(data["policy"], approval, writer, progress)
    if confirming:
        require(closed.get(action["task"]) == commit,
                "Reconcile the requested commit and task with the remote before any retry")
        require(not report["pending"] and session["scope"] == frozen
                and action["prerequisites"] == list(states)[:list(states).index(action["task"])],
                "Reconcile scope, dependencies and pending work before continuing")
        # Inclusion is not a work decision. Post-push checks still gate the next resume.
        if action["required"] != [] or action["validation"] != []:
            check_validation(action)
        advanced = report["head"] != commit or report["local"] != report["head"]
        report.update(result="confirmed", actor="maintainer" if advanced else "agent",
                      reason="Reconcile the advanced tip before further work" if advanced
                      else "Remote task inclusion verified; refresh before further work")
        return
    check_validation(action)
    if report["event"] == "status":
        require(not report["unproven"], "Verify tests on the introducing commit of each completed task")
        report.update(reason="Inspection only; no work or publication authorized", actor="agent")
        return
    require(not report["unproven"], "Verify tests on the introducing commit of each completed task")
    require(bool(report["pending"]) == saving, "Reconcile pending work before acting", "agent")
    require(requested is None or requested == action["task"], "Recheck the requested task")
    available = scope(states) if saving else gates.task_progress(feature)["scope"]
    require(session["scope"] == frozen and remaining and available[:len(remaining)] == remaining
            and action["task"] == remaining[0], "Refresh the bounded launch scope", "agent")
    require(action["prerequisites"] == list(states)[:list(states).index(remaining[0])],
            "Reconcile the preceding task dependencies")
    check_timer(writer, saving)
    if saving:
        report.update(result="preservable", actor="agent", reason="Independent publisher verification required")
        return
    report.update(result="consistent", task=remaining[0], scope=remaining, actor="agent",
                  reason="Independent host verification still required")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("event", choices=["resume", "before", "save", "confirm", "status"])
    parser.add_argument("--task", action="append")
    parser.add_argument("--commit", action="append")
    parser.add_argument("--feature-dir", type=Path, required=True)
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()
    if args.event in ("before", "save"):
        if not args.task or len(args.task) != 1 or not re.fullmatch(r"T[0-9]+", args.task[0]):
            parser.error(f"{args.event} requires one --task Tnnn")
    elif args.task:
        parser.error("--task is only valid for before or save")
    if args.event == "confirm":
        if not args.commit or len(args.commit) != 1 or not re.fullmatch("[0-9a-f]{40}", args.commit[0]):
            parser.error("confirm requires one --commit full SHA")
    elif args.commit:
        parser.error("--commit is only valid for confirm")
    report = dict(event=args.event, result="stop", actor="maintainer", task=None, scope=[],
                  confirmed=None, unproven=None, pending=None, unfinished=None, local=None, head=None, base=None, observed={})
    try:
        feature = feature_path(args.feature_dir)
        if args.event == "status":
            report["result"] = "report"
        inspect(feature, report, args.task[0] if args.task else None, args.commit[0] if args.commit else None)
    except Stop as exc:
        report.update(reason=str(exc), actor=exc.actor)
    except (ValueError, KeyError, TypeError, RuntimeError, OSError, subprocess.SubprocessError):
        report.update(reason="Refresh malformed observations or incomplete Git history")
    report["unknown"] = [key for key in FACTS if report[key] is None]
    # A missing fact has no observation time: name the blocker reached before it could be observed.
    report["unavailable"] = {key: "Not observed: " + report.get("reason", "inspection ended")
                             for key in report["unknown"]}
    if args.format == "json":
        print(json.dumps(report))
    else:
        print(" ".join(f"{key}={json.dumps(value, separators=(',', ':')) if isinstance(value, dict) else value}"
                       for key, value in report.items()))
    return 1 if report["result"] == "stop" else 0


if __name__ == "__main__":
    sys.exit(main())
