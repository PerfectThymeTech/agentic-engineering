"""Verify approval evidence, compare the approved design and apply agent-only resets."""

import argparse
import json
import os
import re
import stat
import subprocess
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from itertools import groupby, zip_longest
from pathlib import Path
from typing import NamedTuple


class ReviewRequired(ValueError):
    """The evidence is insufficient to rely on an existing approval."""

    def __init__(self, reason, design=None, history=None):
        super().__init__(reason)
        self.design = design
        self.history = history


def _require(condition, reason):
    if not condition:
        raise ReviewRequired(reason)


def _git(*args):
    try:
        return subprocess.run(["git", "--no-replace-objects", "--literal-pathspecs", *args],
                              capture_output=True, check=True, timeout=15).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        raise ReviewRequired("Git history or object unavailable") from exc


def _revision(value):
    _require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value), "Expected a full commit SHA")
    return value


def _commit(value):
    _require(_git("cat-file", "-t", _revision(value)) == b"commit\n", "Expected a commit object")
    _require(_git("rev-parse", "--is-shallow-repository") == b"false\n", "Incomplete Git history")
    return value


def _feature_issue(feature):
    match = re.fullmatch(r"specs/([0-9]{3,})-[a-z0-9]+(?:-[a-z0-9]+)*", feature)
    _require(match and int(match[1]) > 0, "Invalid feature path")
    return int(match[1])


REQUIRED = ("spec.md", "plan.md", "tasks.md", "data-model.md")


class Artifact(NamedTuple):
    path: str
    mode: str
    bytes: bytes


class _Unreadable(NamedTuple):
    path: str


class Boundary(NamedTuple):
    kind: str
    event_id: str
    push_id: str
    repository_id: int
    ref: str
    before: str
    head: str
    time: str


class Coverage(NamedTuple):
    source: str
    interval: tuple[str, str]
    guarantee: str


class Approval(NamedTuple):
    C: str
    approved_by: str
    approval_request: str
    approval_reply: str


class History(NamedTuple):
    revisions: tuple[str, ...]
    first_material: dict[tuple[str, str], tuple[str, "Difference"]]
    uncertain: tuple[tuple[str, "Difference"], ...] = ()
    task_versions: tuple[bytes, ...] = ()


def _check_name(name):
    _require(name not in ("", ".", "..", ".git") and name.isprintable() and "\\" not in name,
             "Unsafe design path")


def _artifact(path, mode, data):
    if b"\0" in data:
        return _Unreadable(path)
    try:
        data.decode("utf-8")  # Validate without normalizing line endings or replacing bytes.
    except UnicodeDecodeError:
        return _Unreadable(path)
    return Artifact(path, mode, data)


def _committed(feature, revision):
    paths = [f"{feature}/{name}" for name in (*REQUIRED, "contracts")]
    tree = _git("ls-tree", "-rz", "--full-tree", _commit(revision), "--", *paths)
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        meta, name = entry.decode("utf-8").split("\t", 1)
        mode, kind, oid = meta.split()
        _require(name.startswith(feature + "/"), "Design path outside feature")
        path = name[len(feature) + 1:]
        _require(path in REQUIRED or path.startswith("contracts/"), "Invalid design path")
        for part in path.split("/"):
            _check_name(part)
        if kind != "blob" or mode not in ("100644", "100755"):
            yield _Unreadable(path)
            continue
        yield _artifact(path, mode, _git("cat-file", "blob", _revision(oid)))


NATIVE_WINDOWS = os.name == "nt"
_WINDOWS = ("Approval verification can't read the working tree safely on native Windows; "
            "run it from WSL, Linux or macOS")


@contextmanager
def _directory(name, parent=None):
    _require(not NATIVE_WINDOWS, _WINDOWS)
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


def _working_files(parent, prefix=""):
    names = sorted(os.listdir(parent)) if prefix else REQUIRED
    for name in names:
        _check_name(name)
        path = prefix + name
        try:
            info = os.stat(name, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            if prefix:
                raise
            continue  # Let the inventory report which required path is absent.
        if prefix and stat.S_ISDIR(info.st_mode):
            with _directory(name, parent) as child:
                yield from _working_files(child, path + "/")
            continue
        if not stat.S_ISREG(info.st_mode):
            yield _Unreadable(path)
            continue
        # Check the opened object too: a replacement must not redirect or block a read.
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        with os.fdopen(fd, "rb") as source:
            _require(os.path.samestat(info, os.fstat(fd)), "Design file changed while opening")
            mode = "100755" if info.st_mode & stat.S_IXUSR else "100644"
            yield _artifact(path, mode, source.read())


def _working(feature):
    with _directory("specs") as specs, _directory(feature.split("/")[1], specs) as root:
        yield from _working_files(root)
        if "contracts" in os.listdir(root):
            with _directory("contracts", root) as contracts:
                yield from _working_files(contracts, "contracts/")


def _snapshot(feature, revision):
    try:
        _feature_issue(feature)
        files = _working(feature) if revision is None else _committed(feature, revision)
        result = {}
        for artifact in files:
            _require(artifact.path not in result, "Duplicate design path")
            result[artifact.path] = artifact
        return result
    except ReviewRequired:
        raise
    except (OSError, TypeError, ValueError, RecursionError) as exc:
        raise ReviewRequired("Unreadable or malformed design input") from exc


def inventory(feature, revision=None):
    """Snapshot one design. None includes untracked files; PR and queue callers pass their exact commit."""
    result = _snapshot(feature, revision)
    _require(all(isinstance(file, Artifact) for file in result.values()), "Unreadable design file")
    for name in REQUIRED:
        _require(name in result, f"Missing required design file: {name}")
    return result


class Difference(NamedTuple):
    path: str
    old_location: tuple[int, int] | None
    new_location: tuple[int, int] | None
    change: str
    rule: str
    revision: str | None = None

    @property
    def allowed(self):
        return self.rule in {"identical", "soft-wrap", "apostrophe", "quote-pair", "task-tick", "convergence"}


class _Block(NamedTuple):
    location: tuple[int, int]
    text: str
    protected: bool


# Shell, command and language names introduce literal content just like an "Example" label.
_LITERAL_LABEL = (r"\b(?:examples?|commands?|samples?|output|input|code|powershell|pwsh|bash|zsh|sh|shell|cmd"
                  r"|cli|terminal|console|scripts?|sql|ya?ml|json|toml|xml|python|javascript|typescript)\b")
_FENCE_OPEN = re.compile(r" {0,3}(`{3,})(?!`)[^`]*$| {0,3}(~{3,})[^\n]*$")
_HTML_ENDS = {tag: re.compile(rf"</{tag}>" if tag != "!--" else "--!?>", re.I)
              for tag in ("!--", "pre", "script", "style", "textarea")}
_HTML_OPEN = re.compile(r" {0,3}<(!--|(?:pre|script|style|textarea)(?=>))", re.I)
_INLINE_CODE = re.compile(r"(?<![\\`])(`+)(?!`).+?(?<!`)\1(?!`)")


def _blocks(text):
    """Keep blank runs (including EOF) and carry literal context across them."""
    fence = None
    example = 0
    front_matter = False
    html_end = None
    opaque = False
    lines = enumerate(text.split("\n"), 1)
    for blank, group in groupby(lines, key=lambda item: not item[1]):
        rows = list(group)
        protected = blank or bool(fence or example or front_matter or html_end or opaque)
        for number, line in rows:
            if opaque:
                continue
            if fence:
                if re.fullmatch(r" {0,3}" + fence + fence[0] + r"*[ \t]*", line):
                    fence = None
                continue
            if front_matter:
                if line in ("---", "..."):
                    front_matter = False
                continue
            if number == 1 and line == "---":
                front_matter = protected = True
                continue
            if html_end or (opening := _HTML_OPEN.match(line)):
                protected = True
                start = 0
                if html_end is None:
                    html_end = _HTML_ENDS[opening[1].lower()]
                    start = opening.end()
                if closing := html_end.search(line, start):
                    # Browsers end a comment at "--!>" but CommonMark doesn't: keep the rest literal.
                    opaque = bool(line[closing.end():].strip()) or closing[0] == "--!>"
                    html_end = None
                continue
            if opening := _FENCE_OPEN.match(line):
                fence = opening[1] or opening[2]
                protected = True
                continue
            # Unsupported markup stays opaque; inline code cannot open a block.
            outside_code = _INLINE_CODE.sub("`code`", line)
            if any(marker in outside_code for marker in ("<", "```", "~~~")):
                opaque = protected = True
                continue
            heading = re.match(r"^ {0,3}(#{1,6}) +(.+)", line)
            if heading and len(heading[1]) <= example:
                example = 0
            label = line.strip(" *_:")
            if re.search(_LITERAL_LABEL, label, re.I) and (
                    heading or line.rstrip(" *_").endswith(":") or " " not in label):
                example = example or (len(heading[1]) if heading else 6)
                protected = True
        yield _Block((rows[0][0], rows[-1][0]), "\n".join(line for _, line in rows), protected)


_QUOTES = re.compile(r'(?<!\S)(?:"[^"“”]+"|“[^"“”]+”)(?=$|[ \n.,!?;])')
_WORD = re.compile(r"""["“]?(?:[A-Za-z]+(?:['’][A-Za-z]+)*|[0-9]+)[.,!?;]?["”]?[.,!?;]?""")
_COMMAND = re.compile(r"^(?:Git|Python|Run|Execute|Invoke|Command)\b")
_PROSE_EQUIVALENTS = str.maketrans("\n’“”", " '\"\"")
_SUBJECT = re.compile(r"(?:I|We|You|He|She|It|They|The|A|An|This|That|These|Those) ")
_QUESTION = re.compile(r"(?:Do|Does|Did|Can|Will|Are|Is) (?:I|we|you|he|she|it|they|the) ")


def _sentence_prose(text):
    # A capital and a period alone also describe bare commands. Require a
    # positive subject cue in every sentence, not a list of known verbs.
    for sentence in re.split(r"(?<=[.!?]) ", text):
        if not re.search(r'[.!?]"?$', sentence):
            return False
        if not _SUBJECT.match(sentence) and not (sentence.endswith("?") and _QUESTION.match(sentence)):
            return False
    return True


def _plain(text):
    """Recognize a narrow prose grammar, never strip whitespace or Markdown syntax."""
    words = text.replace("\n", " ").split(" ")
    if not all(_WORD.fullmatch(word) for word in words):
        return None
    # Require sentence case for multiword paragraphs, not an arbitrary command and arguments.
    if len(words) > 1 and not (text[0].isupper() or text[0] in '"“'):
        return None
    if _COMMAND.match(text) or re.search(r"[A-Za-z][A-Z]", text) or re.search(r"(?m)^\d+\.(?: |$)", text):
        return None
    # Allow calendar durations in prose, but never wrap between a number and its unit.
    if re.search(r"\d\n|\d (?!(?:day|week|month|year)s?\b)", text):
        return None
    pairs = list(_QUOTES.finditer(text))
    if len(pairs) * 2 != sum(text.count(c) for c in '"“”'):
        return None
    for pair in pairs:
        inside = pair[0][1:-1]
        if not inside[0].isalpha() or not inside[-1].isalpha():
            return None
    return pairs


_STATEMENT = re.compile(r"(?:select|insert|update|delete|create|drop|alter)\b", re.I)
_LITERAL_CUE = re.compile(
    rf"{_LITERAL_LABEL}|\b(?:flags?|fields?|paths?|values?|identifiers?|literals?|arguments?|"
    r"invoke|execute|run|git|npm|curl|docker|kubectl|sudo|make|pip|node)\b", re.I)


def _quoted_prose(text, pairs):
    """Only multiword quotes outside statements; a single quoted word may be an identifier or literal."""
    return all(" " in pair[0][1:-1] for pair in pairs) and not (
        _STATEMENT.match(text) or re.search(r"\bselect\b.*\bfrom\b", text, re.I) or text.endswith(";"))


def _changed_words(old, new):
    """Identify the changed span without quoting the surrounding paragraph."""
    left, right = old.split(), new.split()
    start = 0
    while start < min(len(left), len(right)) and left[start] == right[start]:
        start += 1
    while min(len(left), len(right)) > start and left[-1] == right[-1]:
        left.pop()
        right.pop()
    return f"{' '.join(left[start:]) or '∅'} → {' '.join(right[start:]) or '∅'}"


def _paragraph_changes(old, new):
    before, after = _plain(old), _plain(new)
    if before is None or after is None:
        if old.translate(_PROSE_EQUIVALENTS) == new.translate(_PROSE_EQUIVALENTS):
            return [("ambiguous", "Cannot establish ordinary prose on both sides")]
        return [("protected", "Protected or ambiguous content changed")]
    left, right = old.translate(_PROSE_EQUIVALENTS), new.translate(_PROSE_EQUIVALENTS)
    if left != right:
        return [("material", _changed_words(left, right))]
    if not _sentence_prose(left):
        return [("ambiguous", "Cannot distinguish ordinary prose from an imperative or fragment")]
    rules = []
    if len(before) != len(after) or (before and _LITERAL_CUE.search(left)):
        return [("ambiguous", "Quoted command or literal context requires review")]
    if any(a[0][0] != b[0][0] for a, b in zip(before, after)) and not _quoted_prose(left, before):
        return [("ambiguous", "Quoted span is not unambiguous multiword prose")]
    if any((a == "\n") != (b == "\n") for a, b in zip(old, new)):
        rules.append(("soft-wrap", "Interword space ↔ soft newline"))
    if any(a != b and a in "'’" for a, b in zip(old, new)):
        rules.append(("apostrophe", "Straight ↔ curly apostrophe within a word"))
    for a, b in zip(before, after):
        if a[0][1:-1] != b[0][1:-1]:
            return [("ambiguous", "Quoted span changed")]
        if a[0][0] != b[0][0]:
            rules.append(("quote-pair", "Straight ↔ curly double quotes"))
    return rules


def compare_prose(old: Artifact, new: Artifact) -> tuple[Difference, ...]:
    """Compare one path in order; task and contract syntax never enters the prose grammar."""
    _require(old.path == new.path and old.mode == new.mode, "Design path or mode changed")
    if old.bytes == new.bytes:
        return ()
    left, right = (artifact.bytes.decode("utf-8").replace("\r\n", "\n") for artifact in (old, new))
    if left == right:
        lines = (1, left.count("\n") + 1)
        return (Difference(old.path, lines, lines, "LF ↔ CRLF", "identical"),)
    changes = []
    for a, b in zip_longest(_blocks(left), _blocks(right)):
        if not a or not b:
            changes.append(Difference(old.path, a and a.location, b and b.location,
                                      "Block removed" if a else "Block added", "structure"))
        elif a.text != b.text:
            if a.protected or b.protected or old.path not in ("spec.md", "plan.md", "data-model.md"):
                rules = [("protected", "Literal content or structure changed")]
            else:
                rules = _paragraph_changes(a.text, b.text)
            changes.extend(Difference(old.path, a.location, b.location, change, rule) for rule, change in rules)
    return tuple(changes)


_TASK = re.compile(r"- \[([ xX])\] T([0-9]{3,9}) (\S.*)")
_TASK_CHECKBOX = re.compile(r"^(\s*[-*] )\[[ xX]\] ")
_TASK_ID = re.compile(r"^\s*[-*] (T\d+)\b")
# The gate's task line with its box: only the marker may differ for a tick, never the bullet, ID or text.
_TASK_TICK = re.compile(r"(\s*[-*] )\[([ xX])\] ((T\d+)\b.*)")
_PHASE = re.compile(r"## Phase ([1-9][0-9]{0,8}): .+")
_SOURCE = re.compile(r"(?:FR|SC)-[0-9]{3}")
_FOLLOWUP = re.compile(rf"(Complete|Correct|Test) ({_SOURCE.pattern}): .+")


def _validate_task_ids(text, source):
    ids = set()
    for line in text.splitlines():
        line = _TASK_CHECKBOX.sub(r"\1", line)
        if task := _TASK_ID.match(line):
            _require(task[1] not in ids, f"Duplicate {source} task ID")
            ids.add(task[1])


def _text(artifact):
    return artifact.bytes.decode("utf-8").replace("\r\n", "\n")


def _literal_lines(text):
    return {i for block in _blocks(text) if block.protected
            for i in range(block.location[0] - 1, block.location[1])}


def _continuations(lines, index):
    """Reject partial extraction, including another indented paragraph after a blank."""
    parts = []
    gap = False
    for line in lines[index + 1:]:
        if not line:
            gap = True
        elif line[0].isspace():
            _require(not gap and line.startswith("  "), "Ambiguous continuation")
            parts.append(line[2:])
        else:
            _require(gap or line.startswith(("- ", "#")), "Ambiguous list boundary")
            break
    return parts


def _obligation(spec, source):
    lines = spec.split("\n")
    labels = [i for i, line in enumerate(lines) if re.match(rf"^\s*[-*+] +(?:\*\*)?{source}\b", line)]
    _require(len(labels) == 1, "Expected one approved obligation")
    index = labels[0]
    match = re.fullmatch(rf"- (?:\*\*{source}\*\*|{source}): (.+)", lines[index])
    _require(match and index not in _literal_lines(spec), "Unsupported obligation label or context")
    obligation = " ".join([match[1], *_continuations(lines, index)])
    _require(obligation.endswith(".") and _plain(obligation) is not None, "Incomplete or structured obligation")
    return obligation


class TaskPlan:
    """Only the approved files can supply an instruction or its verification clause."""

    def __init__(self, approved):
        self.spec = _text(approved["spec.md"])
        self.text = _text(approved["tasks.md"])
        self.lines = self.text.split("\n")
        self.tasks = {}
        self.obligations = {}
        self.phase = 0
        _validate_task_ids(self.text, "approved")
        literal = self.literal = _literal_lines(self.text)
        ids = set()
        for i, line in enumerate(self.lines):
            if i in literal:
                continue
            if heading := _PHASE.fullmatch(line):
                self.phase = max(self.phase, int(heading[1]))
            if task := _TASK.fullmatch(line):
                number = int(task[2])
                _require(number not in ids, "Duplicate approved task ID")
                ids.add(number)
                self.tasks[i] = task
        self.maximum = max(ids, default=0)
        # gates.py also counts indented, incomplete and example lines. Never reuse one of their IDs.
        self.ledger_count = sum(1 for line in self.text.splitlines() if re.match(r"^\s*- \[[ xX]\] T\d+\b", line))

    def _linked_obligation(self, source):
        obligation = _obligation(self.spec, source)
        linked = [(i, task[3]) for i, task in self.tasks.items() if source in _SOURCE.findall(task[3])]
        _require(len(linked) == 1, "Expected one linked approved task")
        i, instruction = linked[0]
        _require(_SOURCE.findall(instruction) == [source]
                 and re.search(rf"(?:^| )(?:\({source}\)|per {source})\.?$", instruction),
                 "Ambiguous task reference")
        attached = _continuations(self.lines, i)
        _require(len(attached) == 1 and re.fullmatch(r"Check: \S.*(?:; expect | reports )[A-Za-z0-9].*", attached[0])
                 and attached[0].count("Check:") == 1 and not _SOURCE.search(attached[0]),
                 "Expected one attached check with an explicit outcome")
        return f"{obligation} {attached[0]}"

    def followup(self, number, verb, source):
        _require(self.ledger_count == len(self.tasks), "Ambiguous approved task IDs")
        _require(verb in ("Complete", "Correct", "Test") and _SOURCE.fullmatch(source)
                 and self.maximum < number <= 999999999, "Invalid follow-up instruction")
        if source not in self.obligations:
            self.obligations[source] = self._linked_obligation(source)
        return f"- [ ] T{number:03d} {verb} {source}: {self.obligations[source]}"

    def compare(self, text):
        """Compare the approved prefix positionally, including every continuation and separator."""
        changes, sections, _ = self._compare(text)
        return changes, sections

    def _compare(self, text):
        """Like compare, plus each appended task's number with its line and whether it is marked complete."""
        _validate_task_ids(text, "candidate")
        lines = text.split("\n")
        changes = []
        appended = {}
        literal = self.literal | _literal_lines(text)
        for i, (old, new) in enumerate(zip_longest(self.lines, lines[:len(self.lines)]), 1):
            if old == new:
                continue
            task = _TASK_TICK.fullmatch(old) if i - 1 not in literal else None
            updated = _TASK_TICK.fullmatch(new) if task and new is not None else None
            if updated and (task[1], task[3]) == (updated[1], updated[3]):
                changes.append(Difference("tasks.md", (i, i), (i, i), f"{task[4]} completion marker", "task-tick"))
            else:
                changes.append(Difference("tasks.md", (i, i), (i, i) if new is not None else None,
                                          "Approved task text, order or structure changed", "material"))
        if len(lines) <= len(self.lines):
            return changes, (), appended

        # The final empty split field of a newline-terminated plan becomes the separator.
        i = len(self.lines) + int(not self.text.endswith("\n"))
        end = len(lines) - int(text.endswith("\n"))
        literal = _literal_lines(text)
        sections = []
        number = self.maximum
        try:
            _require(self.phase and self.tasks and i < end, "Expected a new convergence section")
            while i < end:
                header = f"## Phase {self.phase + len(sections) + 1}: Convergence"
                _require(not lines[i - 1] and lines[i:i + 2] == [header, ""] and i not in literal,
                         "Expected the next convergence phase at EOF")
                i += 2
                instructions = []
                while i < end and lines[i]:
                    task = _TASK.fullmatch(lines[i])
                    number += 1
                    _require(i not in literal and task and task[2] == f"{number:03d}", "Expected the next task ID")
                    request = _FOLLOWUP.fullmatch(task[3])
                    if not request:
                        # A recognized next task without the fixed wording is a proven unsupported addition.
                        # Its words are never interpreted, so whether it expands scope is a human decision.
                        changes.append(Difference("tasks.md", None, (i + 1, i + 1),
                                                  f"T{task[2]} added without a fixed follow-up", "material"))
                        changes.append(Difference("tasks.md", None, (i + 1, i + 1),
                                                  f"Scope of T{task[2]} needs a human decision; reopen "
                                                  "clarification if it expands the approved scope", "ambiguous"))
                        appended[number] = (i + 1, task[1] != " ")
                        instructions.append(lines[i].replace(f"[{task[1]}]", "[ ]", 1))
                        i += 1
                        continue
                    expected = self.followup(number, request[1], request[2])
                    actual = lines[i].replace(f"[{task[1]}]", "[ ]", 1)
                    rule = "convergence"
                    change = f"T{task[2]} {request[1]} {request[2]} with approved check"
                    if actual != expected:
                        same_obligation = actual.partition(" Check:")[0] == expected.partition(" Check:")[0]
                        rule = "material" if same_obligation else "scope"
                        change = "Altered verification clause" if same_obligation else "Changed follow-up obligation"
                    changes.append(Difference("tasks.md", None, (i + 1, i + 1), change, rule))
                    appended[number] = (i + 1, task[1] != " ")
                    instructions.append(expected)
                    i += 1
                _require(instructions and i != end - 1, "Expected a nonempty phase without trailing text")
                sections.append(tuple(instructions))
                i += 1
        except ReviewRequired as exc:
            line = min(i + 1, len(lines))
            changes.append(Difference("tasks.md", None, (line, line), str(exc), "unsupported"))
        return changes, tuple(sections), appended


def _task_changes(approved, new, history):
    try:
        plan = TaskPlan(approved)
        edits, current, appended = plan._compare(_text(new))
    except (ReviewRequired, UnicodeError):
        yield Difference("tasks.md", None, _span(new), "Ambiguous task identity or incomplete history", "unsupported")
        return
    later = []
    opened = set()
    complete = True
    try:
        # Each previous section must still be an exact prefix, modulo real completion markers.
        previous = ()
        for data in history:
            earlier, sections, tasks = plan._compare(data.decode("utf-8").replace("\r\n", "\n"))
            problems = [diff for diff in earlier if not diff.allowed]
            if problems:
                later, complete = [diff for diff in problems if diff not in edits], False
                break
            if sections[:len(previous)] != previous or current[:len(sections)] != sections:
                later = [Difference("tasks.md", None, _span(new), "Earlier convergence work changed", "material")]
                complete = False
                break
            opened.update(number for number, (_, done) in tasks.items() if not done)
            previous = sections
    except (ReviewRequired, UnicodeError):
        later = [Difference("tasks.md", None, _span(new), "Ambiguous task identity or incomplete history",
                            "unsupported")]
        complete = False
    # An appended task is new open work: only an earlier revision with it open proves a later tick.
    claimed = {(line, line) for number, (line, done) in appended.items() if done and number not in opened}
    for diff in edits:
        if complete and diff.rule == "convergence" and diff.new_location in claimed:
            diff = diff._replace(change=f"{diff.change.split(' ', 1)[0]} added already complete", rule="material")
        yield diff
    if not edits and approved["tasks.md"].bytes != new.bytes:
        yield Difference("tasks.md", _span(new), _span(new), "LF ↔ CRLF", "identical")
    yield from later


class Result(NamedTuple):
    decision: str
    D: str | None
    next_action: str
    earliest_gate: str | None
    differences: tuple[Difference, ...]
    unavailable_reason: str = "No verified approval evidence"


_GATES = ("clarify", "plan", "tasks", "analyze", "approval", "implement", "converge")
_ACTIONS = {
    "clarify": "Revisit the specification and obtain fresh approval after analysis.",
    "tasks": "Regenerate tasks for the changed design and obtain fresh approval after analysis.",
    "analyze": "Repeat analysis of the changed tasks and obtain fresh approval.",
}
_REVIEW = "Can the original approval and all changes be verified? Otherwise request fresh approval."


def _span(artifact):
    return (1, max(1, len(artifact.bytes.splitlines()))) if artifact else None


def _file_changes(path, approved, new, task_history):
    old = approved.get(path)
    if isinstance(new, _Unreadable):
        yield Difference(path, _span(old), None, "Unreadable design file", "unsupported")
        return
    if old is None or new is None:
        # Inventories raise on failed reads, so an absent entry beside a file present at D is a proven deletion.
        if path in REQUIRED and old is not None and new is None:
            rule, change = "material", "Required design file removed"
        elif path in REQUIRED:
            rule, change = "missing", "Missing required design file"
        else:
            rule, change = "structure", "File added" if new else "File removed"
        yield Difference(path, _span(old), _span(new), change, rule)
        return
    if old.mode != new.mode:
        yield Difference(path, _span(old), _span(new), f"File mode {old.mode} → {new.mode}", "unsupported")
        new = new._replace(mode=old.mode)  # Still inspect content for known material changes.
    if path == "tasks.md":
        yield from _task_changes(approved, new, task_history)
    else:
        yield from compare_prose(old, new)


def compare_design(design, approved, candidate, *, task_history=()):
    """Compose every file decision in stable order, even when one comparison is uncertain."""
    _revision(design)
    paths = (*REQUIRED, *sorted((approved.keys() | candidate.keys()) - set(REQUIRED)))
    differences = tuple(diff for path in paths
                        for diff in _file_changes(path, approved, candidate.get(path), task_history))
    return _decision(design, differences)


def _decision(design, differences):
    resets = set()
    uncertain = None
    for diff in differences:
        if diff.allowed:
            continue
        if diff.rule == "scope":
            resets.add("clarify")
        elif diff.rule in ("material", "structure", "protected"):
            resets.add({"spec.md": "clarify", "tasks.md": "analyze"}.get(diff.path, "tasks"))
        else:
            uncertain = uncertain or diff
    if resets:
        first = next(gate for gate in _GATES if gate in resets)
        if uncertain:
            # Keep the earliest proven reset and still stop for the uncertain change.
            reason = f"{uncertain.path} — {uncertain.change}"
            return Result("reopened", design, f"{_ACTIONS[first]} Review required: {reason}.", first,
                          differences, reason)
        return Result("reopened", design, _ACTIONS[first], first, differences)
    if uncertain:
        return Result("review required", design, _REVIEW, None, differences)
    return Result("retained", design, "No new approval needed. Continue normal checks.", None, differences)


def _with_review(result, reason):
    """Keep the reset and name the missing proof first, ahead of any uncertain comparison."""
    action = _ACTIONS[result.earliest_gate]
    return result._replace(next_action=f"{action} Review required: {reason}.{result.next_action.removeprefix(action)}",
                           unavailable_reason=reason)


def _same_evidence(current, historical):
    """Coalesce only the same recorded change; a word-level prose change keeps its identity when reflowed."""
    if current == historical:
        return True
    return (current._replace(new_location=None) == historical._replace(new_location=None)
            and historical.rule == "material" and historical.path in ("spec.md", "plan.md", "data-model.md")
            and " → " in historical.change)


def _apply_history(result, history):
    if not history.first_material and not history.uncertain:
        return result
    differences = list(result.differences)
    for revision, historical in history.first_material.values():
        # Keep each historical change with its own SHA and lines; never attach that SHA to a different change.
        matching = next((index for index, diff in enumerate(differences)
                         if diff.path == historical.path
                         and (diff.rule == "missing" or _same_evidence(diff, historical))), None)
        if matching is not None:
            differences[matching] = historical._replace(revision=revision)
        else:
            differences.append(historical._replace(revision=revision))
    for revision, uncertain in history.uncertain:
        if not any(diff.path == uncertain.path and diff.rule == uncertain.rule for diff in differences):
            differences.append(uncertain._replace(revision=revision))
    combined = _decision(result.D, tuple(differences))
    if history.uncertain and not combined.earliest_gate:
        return combined._replace(unavailable_reason=history.uncertain[0][1].change)
    return combined


def _display(text):
    """One bounded field for both the Actions log and Markdown summary."""
    chars = []
    for char in text[:160]:
        if not char.isprintable():
            chars.append(" ")
        elif char in r"\[]`@#*_~&<>:|%$!":
            chars.append(f"&#{ord(char)};")
        else:
            chars.append(char)
    plain = re.sub(r"(?i)(www)\.", r"\1&#46;", "".join(chars))
    return plain + ("…" if len(text) > 160 else "")


def _location(lines):
    if lines is None:
        return "absent"
    first, last = lines
    _require(type(first) is int and type(last) is int and 1 <= first <= last, "Invalid line range")
    return f"L{first}" if first == last else f"L{first}-L{last}"


def _detail(diff):
    change = diff.change
    if diff.rule == "material":
        # Only quote short limits or intent markers from the document, never arbitrary source text.
        marker = r"(?:∅|[0-9]{1,9}|not|never|no|must|may|should|can|cannot)[.,!?;]?"
        if not re.fullmatch(rf"{marker} → {marker}", change, re.I):
            change = "Prose changed; inspect the indicated lines"
    revision = ""
    if diff.revision is not None:
        label = "first material" if diff.rule in {"material", "scope", "structure", "protected"} else "uncertain"
        revision = f" · {label} at {_revision(diff.revision)}"
    return (f"- {_display(diff.path)} (old {_location(diff.old_location)} → new {_location(diff.new_location)}): "
            f"{_display(diff.rule)} — {_display(change)}{revision}\n")


def render_report(result: Result, *, repository: str, candidate=None, validation="not evaluated") -> str:
    """Render a decision without inferring anything about validation or changing approval."""
    _require(result.decision in ("retained", "reopened", "review required", "not approved"),
             "Unknown approval decision")
    _require(re.fullmatch(r"[\w.-]{1,100}/[\w.-]{1,100}", repository, re.ASCII)
             and not {".", ".."}.intersection(repository.split("/")), "Invalid repository")
    if result.D is None:
        _require(result.decision != "retained", "Cannot retain without a verified revision")
        revision = f"unavailable ({_display(result.unavailable_reason)})"
    else:
        design = _revision(result.D)
        base = f"https://github.com/{repository}"
        revision = f"[{design}]({base}/tree/{design})"
        if candidate is not None:
            revision += f" · [Compare revisions]({base}/compare/{design}..{_revision(candidate)})"

    heading = (f"Approval: {result.decision}\n\nApproved revision: {revision}\n\n"
               f"Next action: {_display(result.next_action)}\n\n")
    if result.earliest_gate:
        heading += f"Earliest gate: {_display(result.earliest_gate)}\n\n"
    footer = f"\nCurrent validation: {_display(validation)}"
    # Reserve room for the omitted count and validation even on a very large diff.
    remaining = 16384 - len((heading + footer).encode()) - 80
    details = []
    for index, diff in enumerate(result.differences):
        line = _detail(diff)
        remaining -= len(line.encode())
        if remaining < 0:
            details.append(f"- … {len(result.differences) - index} more differences\n")
            break
        details.append(line)
    return heading + "".join(details) + footer


def _record(commit, path):
    entry = _git("ls-tree", "-z", commit, "--", path)
    _require(entry.startswith(b"100644 blob "), "Expected a regular approval record")
    return _parse_record(_git("cat-file", "blob", f"{commit}:{path}"))


def _parse_record(data):
    text = data.decode("utf-8").replace("\r\n", "\n")
    front, separator, body = text.partition("\n---\n")
    _require(front.startswith("---\n") and separator, "Missing approval record header")
    fields = {}
    for line in front[4:].split("\n"):
        if not line.strip() or line.startswith("#"):
            continue
        key, colon, value = line.partition(":")
        _require(colon and re.fullmatch(r"\w+", key) and key not in fields, "Invalid or duplicate approval field")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        fields[key] = value
    return fields, body


class Request(NamedTuple):
    repository: str
    number: int
    feature: str
    round: int
    question: str
    design: str
    direct_only: bool

    @property
    def issue(self):
        return _feature_issue(self.feature)

    def notice(self):
        return (f"Approval: {self.repository}#{self.number} {self.feature} pass {self.round}\n"
                f"Question: {self.question}\nDesign: {self.design}")


def _request(feature, repository, number, revision, round_number):
    parents = _git("show", "-s", "--format=%P", revision).decode().split()
    _require(len(parents) == 1, "Approval question needs one design parent")
    design = _revision(parents[0])
    gates, questions = f"{feature}/gates.md", f"{feature}/questions.md"
    changed = _git("diff", "--no-renames", "--name-only", "-z", design, revision, "--")
    _require(changed.split(b"\0") == [gates.encode(), questions.encode(), b""],
             "Question commit changed more than the question and ledger")
    previous, _ = _record(design, gates)
    _require(previous["approval"] == "pending" and int(previous.get("analyze_passes", 0)) < round_number,
             "Not the first publication of this approval round")
    fields, body = _record(revision, questions)
    _require(fields == {"feature": feature.split("/")[1], "gate": "analyze", "round": str(round_number),
                        "status": "open"}, "Question is not open for this feature and pass")
    issue = _feature_issue(feature)
    identity = f"PR {repository}#{number}, issue #{issue}, {feature}, pass {round_number}"
    link = f"https://github.com/{repository}"
    published_identity = (f"# Implementation approval after analysis pass {round_number}\n\n"
                          f"[{repository} PR #{number}]({link}/pull/{number})\n"
                          f"· Issue #{issue} · `{feature}/`\n\n"
                          f"**Design revision D:** [{design}]({link}/tree/{design}/{feature})")
    # Match the whole request. Extra prose can qualify the scope of an otherwise valid question.
    compact = f"Approve the spec, plan, tasks, data model and contracts at {design}?"
    linked = f"Do you approve the spec, plan, tasks, data model and all feature contracts at {design} for implementation?"
    direct_only = body.lstrip().startswith(published_identity + "\n\n")
    if direct_only:
        instruction = " To approve, name the full question commit in your reply, not the design revision."
        _require(body.strip() == f"{published_identity}\n\n## Q1: Approve implementation\n\n**Question:** {linked}{instruction}",
                 "Invalid revision-specific approval request")
    else:
        _require(body.strip() == f"{identity}\n\n## Q1: Approve implementation\n\n**Question:** {compact}",
                 "Approval request identity or scope mismatch")
    return Request(repository, number, feature, round_number, revision, design, direct_only)


def pending_request(feature, repository, number, head):
    """Resolve the still-open publication, not an unrelated later push."""
    issue = _feature_issue(feature)
    gates, questions = f"{feature}/gates.md", f"{feature}/questions.md"
    history = _git("log", "--first-parent", "--format=%H", _commit(head), "--", gates, questions)
    current, _ = _record(head, gates)
    round_number = int(current["analyze_passes"])
    for revision in history.decode().splitlines():
        state, _ = _record(revision, gates)
        _require(round_number > 0 and state["analyze_passes"] == str(round_number)
                 and state["feature"] == feature.split("/")[1] and state["issue"] == str(issue)
                 and state["clarify"] == state["analyze"] == "passed" and state["plan"] == state["tasks"] == "done"
                 and state["approval"] == "pending" and state["awaiting"] == "human"
                 and not any(state.get(key) for key in ("approval_request", "approval_reply", "approved_by")),
                 "Not awaiting a published approval")
        if _git("diff", "--name-only", revision + "^", revision, "--", questions):
            request = _request(feature, repository, number, revision, round_number)
            approved = inventory(feature, request.design)
            for candidate in _history_revisions(request.question, head)[1:]:
                _require(approved == inventory(feature, candidate), "Design changed after approval request")
            return request
    raise ReviewRequired("No published approval request")


def _historical_inventory(feature, revision):
    return _snapshot(feature, revision)


def _history_revisions(request, head):
    _require(_git("merge-base", request, head).strip() == request.encode(),
             "Approval request is not an ancestor of the PR head")
    first_parent = _git("rev-list", "--first-parent", "--reverse", f"{request}..{head}").decode().splitlines()
    revisions = (request, *first_parent)
    _require(revisions[-1] == head and len(revisions) == len(set(revisions)),
             "Incomplete or ambiguous originating PR history")
    previous = request
    for revision in first_parent:
        parents = _git("show", "-s", "--format=%P", revision).decode().split()
        _require(parents and parents[0] == previous, "Incomplete first-parent approval history")
        previous = revision
    return revisions


def _design_history(feature, design, revisions):
    approved = inventory(feature, design)
    task_versions = []
    first_material = {}
    uncertain = []
    for revision in revisions:
        try:
            snapshot = _historical_inventory(feature, revision)
        except ReviewRequired as exc:
            uncertain.append((revision, Difference(feature, None, None,
                                                   f"History unavailable at {revision}: {exc}", "unsupported")))
            continue
        result = compare_design(design, approved, snapshot, task_history=task_versions)
        for difference in result.differences:
            if difference.allowed:
                continue
            if difference.rule in {"scope", "material", "structure", "protected"}:
                # A later scope expansion can reopen an earlier gate than an initial task edit.
                first_material.setdefault((difference.path, difference.rule), (revision, difference))
            else:
                uncertain.append((revision, difference))
        tasks = snapshot.get("tasks.md")
        if isinstance(tasks, Artifact) and (not task_versions or tasks.bytes != task_versions[-1]):
            task_versions.append(tasks.bytes)
    return History(revisions, first_material, tuple(uncertain), tuple(task_versions))


def _history(feature, repository, number, head):
    gates, questions = f"{feature}/gates.md", f"{feature}/questions.md"
    history = _git("log", "--first-parent", "--format=%x00%H", "--name-only", head,
                   "--", gates, questions)
    current, _ = _record(head, gates)
    _require(current["approval"] == "approved", "No active approval")
    refs = ("approval_request", "approval_reply", "approved_by")
    request = _revision(current["approval_request"])
    issue = str(_feature_issue(feature))
    round_number = int(current["analyze_passes"])
    _require(round_number > 0 and re.fullmatch("[1-9][0-9]*", current["approval_reply"]),
             "Invalid approval pass or reply ID")
    recording = None
    pending = False
    for entry in history.decode().split("\0")[1:]:
        revision, *paths = entry.split()
        if gates not in paths and questions not in paths:
            continue
        state, _ = _record(revision, gates)
        _require(state["feature"] == feature.split("/")[1] and state["issue"] == issue
                 and state["clarify"] == "passed" and state["plan"] == state["tasks"] == "done"
                 and state["analyze"] == "passed" and state["analyze_passes"] == str(round_number),
                 "Feature or analysis round changed")
        if state["approval"] == "approved":
            _require(not pending and all(state[key] == current[key] for key in refs),
                     "Approval was withdrawn or replaced")
            question, _ = _record(revision, questions)
            answered = question == {"feature": state["feature"], "gate": "analyze", "round": str(round_number),
                                    "status": "answered"}
            _require(answered or (question["feature"] == state["feature"]
                                  and question["gate"] in ("implement", "converge")),
                     "Approval question superseded")
            # Walking backwards leaves the oldest approved child as the transition C.
            if answered:
                recording = revision
        else:
            _require(recording is not None, "Missing answered approval at recording")
            _require(state["approval"] == "pending" and state["awaiting"] == "human"
                     and not any(state.get(key) for key in refs), "Invalid approval transition")
            pending = True
            if revision != request:
                _require(not _git("diff", "--name-only", request, revision, "--", questions),
                         "Question changed before approval")
        if revision == request:
            _require(pending and recording is not None and state["approval"] == "pending",
                     "Missing approval transition")
            asked = _request(feature, repository, number, request, round_number)
            parents = _git("show", "-s", "--format=%P", recording).decode().split()
            _require(len(parents) == 1, "Recording commit needs one first parent")
            parent, _ = _record(parents[0], gates)
            _require(parent["approval"] == "pending" and parent["awaiting"] == "human"
                     and not any(parent.get(key) for key in refs)
                     and parent["analyze_passes"] == str(round_number),
                     "Recording C is not the first approval transition")
            approval_record = Approval(recording, current["approved_by"], request,
                                       current["approval_reply"])
            revisions = _history_revisions(request, _commit(head))
            _require(recording in revisions, "Recording commit is outside the approval window")
            return asked, current, approval_record, _design_history(feature, asked.design, revisions)
    raise ReviewRequired("Request not found on originating PR")


def _comment_time(comment, field="created_at"):
    value = datetime.strptime(comment[field], "%Y-%m-%dT%H:%M:%SZ")
    return value.replace(tzinfo=timezone.utc).timestamp()


_NOTICE = re.compile(r"Approval: ([\w.-]+/[\w.-]+)#([1-9][0-9]*) "
                     r"((?:specs/)?(?:[0-9]{3,}-)?[a-z0-9-]+) pass ([1-9][0-9]*)\n"
                     r"Question: ([0-9a-f]{40})\nDesign: ([0-9a-f]{40})")
_NOTIFIER = {"login": "github-actions[bot]", "type": "Bot", "id": 41898282}
_MENTION = re.compile(r"(?i:@copilot)(?:\+[a-z0-9.-]+:[a-z]+)? (.+)", re.S | re.ASCII)
_EVENT_PAGE_LIMIT = 3


def intact_notice(comment, request):
    """Use the same provenance and whole-paragraph check for notification and verification."""
    user = comment.get("user") or {}
    body = comment.get("body") or ""
    return (all(user.get(k) == v for k, v in _NOTIFIER.items()) and bool(comment.get("created_at"))
            and comment["created_at"] == comment.get("updated_at")
            and body.count("Approval: ") == 1 and request.notice() in body.split("\n\n"))


def _event_pages(repository, snapshot):
    if snapshot is not None:
        pages = snapshot["event_pages"]
    else:
        pages = []
        for page in range(1, _EVENT_PAGE_LIMIT + 1):
            events = _api(f"repos/{repository}/events?per_page=100&page={page}")
            _require(isinstance(events, list), "Malformed repository event page")
            pages.append(events)
            if len(events) < 100:
                break
    _require(isinstance(pages, list) and all(isinstance(page, list) for page in pages)
             and 0 < len(pages) <= _EVENT_PAGE_LIMIT, "Incomplete repository event history")
    events = [event for page in pages for event in page]
    ids = [str(event.get("id", "")) for event in events if isinstance(event, dict)]
    _require(len(ids) == len(events) and all(re.fullmatch(r"[1-9][0-9]*", value) for value in ids)
             and len(ids) == len(set(ids)), "Malformed or duplicate repository events")
    push_ids = [str(event["payload"].get("push_id", "")) for event in events
                if event.get("type") == "PushEvent" and isinstance(event.get("payload"), dict)]
    _require(all(re.fullmatch(r"[1-9][0-9]*", value) for value in push_ids)
             and len(push_ids) == len(set(push_ids)), "Malformed or replayed push events")
    return events


def _push_boundary(events, kind, before, head, repository_id, ref, created_at, updated_at):
    matches = []
    for event in events:
        if event.get("type") != "PushEvent":
            continue
        payload = event.get("payload")
        repo = event.get("repo")
        if not isinstance(payload, dict) or not isinstance(repo, dict):
            continue
        if (repo.get("id") != repository_id or payload.get("ref") != ref
                or payload.get("head") != head):
            continue
        event_id, push_id = str(event.get("id", "")), str(payload.get("push_id", ""))
        _require(re.fullmatch(r"[1-9][0-9]*", event_id) and
                 re.fullmatch(r"[1-9][0-9]*", push_id), "Malformed push event identity")
        time = event.get("created_at")
        _comment_time({"created_at": time})
        _require(created_at <= time <= updated_at and payload.get("before") == before,
                 "Push event does not match the PR transition")
        matches.append(Boundary(kind, event_id, push_id, repository_id, ref, before, head, time))
    _require(len(matches) == 1, f"Missing or ambiguous {kind} push boundary")
    return matches[0]


def _verified_boundaries(events, request, approval, pr):
    repository_id = pr["head"]["repo"]["id"]
    ref = f"refs/heads/{pr['head']['ref']}"
    published = _push_boundary(events, "publication", request.design, request.question,
                               repository_id, ref, pr["created_at"], pr["updated_at"])
    parents = _git("show", "-s", "--format=%P", approval.C).decode().split()
    _require(len(parents) == 1, "Recording commit needs one first parent")
    recorded = _push_boundary(events, "recording", parents[0], approval.C,
                              repository_id, ref, pr["created_at"], pr["updated_at"])
    _require(published.event_id != recorded.event_id and published.push_id != recorded.push_id
             and _comment_time({"created_at": published.time}) < _comment_time({"created_at": recorded.time}),
             "Push boundaries are replayed or out of order")
    _verified_chain(events, request, published, recorded)
    return published, recorded


def _verified_chain(events, request, published, recorded):
    """Every same-ref push between the boundaries must advance the originating history one link at a time."""
    inconsistent = "Inconsistent push history between publication and recording"
    revisions = _history_revisions(request.question, recorded.head)
    position = {sha: index for index, sha in enumerate(revisions)}
    _require(recorded.before in position, inconsistent)
    start, end = (_comment_time({"created_at": b.time}) for b in (published, recorded))
    links = {}
    for event in events:
        payload, repo = event.get("payload"), event.get("repo")
        if (event.get("type") != "PushEvent" or str(event.get("id", "")) in {published.event_id, recorded.event_id}
                or not isinstance(payload, dict) or not isinstance(repo, dict)
                or repo.get("id") != recorded.repository_id or payload.get("ref") != recorded.ref):
            continue
        time = _comment_time({"created_at": event.get("created_at")})
        if not start <= time <= end:
            continue
        before, head = payload.get("before"), payload.get("head")
        _require(before in position and head in position and before not in links
                 and position[before] < position[head] <= position[recorded.before], inconsistent)
        links[before] = (head, time)
    current, time = published.head, start
    while current != recorded.before:
        _require(current in links, "Incomplete push history between publication and recording")
        current, later = links.pop(current)
        _require(time <= later, inconsistent)
        time = later
    _require(not links and time <= end, inconsistent)


def _verify_coverage(coverage, boundaries):
    """The repository events feed supplies positive records, never a completeness guarantee."""
    if not isinstance(coverage, Coverage):
        raise ReviewRequired("No authenticated complete-coverage source is available")
    _require(coverage.source == "github-repository-events"
             and isinstance(coverage.interval, tuple) and len(coverage.interval) == 2
             and coverage.interval == (boundaries[0].time, boundaries[1].time)
             and isinstance(coverage.guarantee, str) and coverage.guarantee,
             "Mismatched decision-window coverage")
    raise ReviewRequired("GitHub repository events do not prove complete push coverage")


def _writer(comment, permissions):
    """Only a human with confirmed write access decides; unavailable evidence is never a denial."""
    user = comment["user"]
    if user["type"] != "User":
        return False
    access = permissions.get(user["login"])
    _require(isinstance(access, dict), "Commenter permission unavailable")
    _require(all(user[k] == access["user"][k] for k in ("id", "login", "type")), "Commenter identity mismatch")
    roles = {access.get("permission"), access.get("role_name")}
    writer = bool(roles & {"write", "maintain", "admin"})
    non_writer = bool(roles & {"none", "read", "triage"})
    _require(writer != non_writer, "Commenter permission unavailable or inconsistent")
    return writer


_DECISION = re.compile(r"(approve|Q1: B)(?: ([0-9a-f]{40}))?|Q1: A")


def _notice_request(match, active, head):
    repository, number, name, round_number, question, design = match.groups()
    feature = name if name.startswith("specs/") else f"specs/{name}"
    _require(repository == active.repository and int(number) == active.number,
             "Competing notice belongs to another PR")
    candidate = pending_request(feature, repository, active.number, question)
    _require(candidate.question == question and candidate.round == int(round_number)
             and candidate.design == design and candidate.feature == active.feature
             and _git("merge-base", question, _commit(head)).strip() == question.encode(),
             "Competing notice does not identify a published request")
    return candidate


def _later_question(request, recorded, comment, revision, head, events, pr):
    """A named work question needs its own verified publication after C, still open when the answer was made."""
    _require(comment["created_at"] == comment["updated_at"], "Edited later answer")
    path = f"{request.feature}/questions.md"
    revisions = _history_revisions(recorded.head, _commit(head))
    _require(revision in revisions[1:], "Unverified later question")
    index = revisions.index(revision)
    parent = revisions[index - 1]
    _require(_git("diff", "--name-only", parent, revision, "--", path), "Unverified later question")
    fields, body = _record(revision, path)
    _require(fields.get("feature") == request.feature.split("/")[1] and fields.get("status") == "open"
             and fields.get("gate") in ("implement", "converge") and re.fullmatch(r"[1-9]\d*", fields.get("round", ""))
             and len(re.findall(r"^## Q1: .+", body, re.M)) == 1, "Unverified later work question")
    repository_id, ref = pr["head"]["repo"]["id"], f"refs/heads/{pr['head']['ref']}"
    boundary = _push_boundary(events, "question", parent, revision, repository_id, ref,
                              pr["created_at"], pr["updated_at"])
    _require(recorded.time < boundary.time < comment["created_at"], "Unverified later question timing")
    # Later bookkeeping, such as recording the answer, keeps the linkage if it reached the PR after the answer.
    position = next((later for later in range(index + 1, len(revisions))
                     if _git("diff", "--name-only", revisions[later - 1], revisions[later], "--", path)), None)
    if position is None:
        return
    pushes = []
    for event in events:
        payload, repo = event.get("payload"), event.get("repo")
        if (event.get("type") != "PushEvent" or not isinstance(payload, dict) or not isinstance(repo, dict)
                or repo.get("id") != repository_id or payload.get("ref") != ref
                or payload.get("before") not in revisions or payload.get("head") not in revisions):
            continue
        if revisions.index(payload["before"]) < position <= revisions.index(payload["head"]):
            time = event.get("created_at")
            _comment_time({"created_at": time})
            _require(pr["created_at"] <= time <= pr["updated_at"], "Push event does not match the PR transition")
            pushes.append(time)
    _require(len(pushes) == 1, "Unverified later question timing")
    _require(comment["created_at"] < pushes[0], "Stale later work answer")


def _verify_comments(request, ledger, published, recorded, comments, permission, permissions=None, head=None,
                     events=(), pr=None):
    if permissions is None:
        permissions = {permission["user"]["login"]: permission}
    issue_url = f"https://api.github.com/repos/{request.repository}/issues/{request.number}"
    published_time = _comment_time({"created_at": published.time})
    recorded_time = _comment_time({"created_at": recorded.time}) if recorded else None
    seen = set()
    notices = []
    others = []
    commands = []
    for comment in comments:
        cid = comment["id"]
        _require(type(cid) is int and cid > 0 and cid not in seen and comment["issue_url"] == issue_url,
                 "Duplicate or misplaced PR comment")
        seen.add(cid)
        user, body = comment["user"], comment["body"]
        if user["login"] == "github-actions[bot]" and request.notice() in body:
            if intact_notice(comment, request):
                notices.append(_comment_time(comment))
            else:
                others.append((_comment_time(comment), None))
        elif user["login"] == _NOTIFIER["login"] and "Approval: " in body:
            candidates = [match for match in map(_NOTICE.fullmatch, body.split("\n\n")) if match]
            intact = (all(user[k] == v for k, v in _NOTIFIER.items())
                      and comment["created_at"] == comment["updated_at"] and body.count("Approval: ") == 1)
            competing = None
            if intact and len(candidates) == 1:
                try:
                    competing = _notice_request(candidates[0], request, head)
                except ReviewRequired:
                    pass
            others.append((_comment_time(comment), competing))
        # The GitHub model picker qualifies the mention, not the command.
        command = _MENTION.fullmatch(body)
        if command:
            commands.append((comment, command[1]))

    direct = f"approve {request.question}"
    answers = []
    for comment, text in commands:
        created = _comment_time(comment)
        if created < published_time:
            if (re.match(r"(?:reject|withdraw|revoke|request changes)\b", text, re.I)
                    and _comment_time(comment, "updated_at") >= published_time
                    and _writer(comment, permissions)):
                raise ReviewRequired("Disputed approval: withdrawal edited after publication")
            continue
        if recorded_time is None or created <= recorded_time:
            decision = _DECISION.fullmatch(text)
            answer = decision and decision[1] != "Q1: B" and decision[2] in (None, request.question)
            # An unedited standalone decision naming a proven earlier competing request settles only that request.
            if (decision and decision[2] and decision[2] != request.question
                    and comment["created_at"] == comment["updated_at"]
                    and any(other is not None and other.question == decision[2] and time < created
                            for time, other in others)):
                continue
            dispute = not answer and re.match(r"(?:approve|Q1: B|reject|withdraw|revoke|request changes)\b", text, re.I)
        else:
            # A later timestamp alone does not bind a generic answer to a different question.
            answer = text == direct
            dispute = not answer and (
                re.match(r"(?:reject|withdraw|revoke|request changes|Q1: [AB])\b", text, re.I)
                or text == "approve" or (text.startswith("approve ") and request.question in text))
        if not (answer or dispute) or not _writer(comment, permissions):
            continue
        if recorded_time is not None and created > recorded_time:
            later = re.fullmatch(r"Q1: [AB] ([0-9a-f]{40})", text)
            if later and later[1] != request.question:
                _later_question(request, recorded, comment, later[1], head, events, pr)
                continue
        _require(not dispute, "Disputed approval")
        answers.append((comment, text))

    linked = [(reply, command) for reply, command in answers if command == direct
              or (not request.direct_only and any(time < _comment_time(reply) for time in notices))]
    _require(len(linked) == 1, "Missing or ambiguous approval reply")
    reply, text = linked[0]
    _require(str(reply["id"]) == ledger["approval_reply"], "Approval reply ID mismatch")
    author = reply["user"]
    _require(author["type"] == "User" and type(author["id"]) is int and author["id"] > 0
             and type(permission["user"]["id"]) is int
             and author["login"] == ledger["approved_by"] and author["login"]
             and all(author[k] == permission["user"][k] for k in ("id", "login", "type")),
             "Approval author mismatch")
    roles = {permission.get("permission"), permission.get("role_name")}
    _require(roles & {"write", "maintain", "admin"} and not roles & {"none", "read", "triage"},
             "Approval requires confirmed write access")
    replied = _comment_time(reply)
    _require(reply["created_at"] == reply["updated_at"] and published_time < replied
             and (recorded_time is None or replied < recorded_time),
             "Edited or mistimed approval reply")
    if text in ("approve", "Q1: A"):
        _require(not request.direct_only and len(notices) == 1 and published_time < notices[0] < replied,
                 "Short reply requires a unique preceding approval notice")
        # Another request still unanswered at the reply makes a short answer ambiguous, even after a history
        # rollback. A writer's answer settles a competing request only when it names that request's question,
        # or when it is a short answer and that request was the only unsettled notice at the time.
        _require(_settled(others, notices, commands, replied, permissions),
                 "Short reply could answer another approval request; approve the full question commit")


def _settled(others, notices, commands, replied, permissions):
    pending = [(time, request) for time, request in others if time < replied]
    if any(request is None for _, request in pending):
        return False
    answers = []
    for comment, command in commands:
        decision = _DECISION.fullmatch(command)
        if (not decision or comment["created_at"] != comment["updated_at"]
                or (decision[1] == "Q1: B" and not decision[2])):
            continue
        created = _comment_time(comment)
        if created < replied and _writer(comment, permissions):
            answers.append((created, decision[2]))
    for created, named in sorted(answers, key=lambda item: item[0]):
        open_before = [item for item in pending if item[0] < created]
        if named:
            pending = [item for item in pending if not (item[0] < created and item[1].question == named)]
        elif len(open_before) == 1 and not any(time < created for time in notices):
            pending.remove(open_before[0])
    return not pending


def _check_pr(feature, repository, number, head, pr):
    issue = _feature_issue(feature)
    _require(pr["head"]["repo"]["full_name"] == repository
             and type(pr["head"]["repo"]["id"]) is int and pr["head"]["repo"]["id"] > 0
             and isinstance(pr["head"]["ref"], str) and pr["head"]["ref"],
             "Approval retention isn't supported for fork pull requests; a maintainer reviews them by hand")
    _comment_time({"created_at": pr["created_at"]})
    _comment_time({"created_at": pr["updated_at"]})
    _require(type(number) is int and number > 0 and pr["number"] == number
             and re.fullmatch(r"[\w.-]+/[\w.-]+", repository, re.ASCII) and pr["head"]["sha"] == head
             and re.search(rf"(?im)^(?:- )?(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+#{issue}\b", pr["body"]),
             "Incomplete evidence or mismatched PR, issue or head")


def _verified_history(feature, *, repository, number, head, pr, comments, events, coverage,
                      permission, permissions=None):
    """Resolve D and subsequent task revisions using authenticated, fully paginated reads."""
    design = None
    history = None
    try:
        _check_pr(feature, repository, number, head, pr)
        request, ledger, recorded, history = _history(feature, repository, number, _commit(head))
        design = request.design
        published, recording = _verified_boundaries(events, request, recorded, pr)
        _verify_comments(request, ledger, published, recording, comments, permission, permissions, head, events, pr)
        _verify_coverage(coverage, (published, recording))
        return request.design, history
    except ReviewRequired as exc:
        if exc.design is None:
            exc.design = design
        if exc.history is None:
            exc.history = history
        raise
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError) as exc:
        raise ReviewRequired("Malformed approval evidence", design, history) from exc


def verified_design(feature, **evidence):
    return _verified_history(feature, **evidence)[0]


def _unverified_history(feature, *, repository, number, head, unavailable):
    """A failed evidence read leaves approval unproven, but local PR history can still prove drift."""
    _require(isinstance(unavailable, str) and unavailable, "Incomplete or malformed approval inputs")
    design = history = None
    try:
        request, _, _, history = _history(feature, repository, number, _commit(head))
        design = request.design
    except (ReviewRequired, KeyError, TypeError, ValueError, AttributeError, OverflowError):
        pass
    raise ReviewRequired(unavailable, design, history)


class LedgerSnapshot(NamedTuple):
    device: int
    inode: int
    mode: int
    changed_ns: int
    data: bytes


def ledger_snapshot(feature):
    """Read the opened object, not a path that could be redirected between checks."""
    issue = _feature_issue(feature)
    try:
        with _directory("specs") as specs, _directory(feature.split("/")[1], specs) as root:
            fd = os.open("gates.md", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=root)
            with os.fdopen(fd, "rb") as source:
                info = os.fstat(fd)
                _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "Unsafe ledger file")
                data = source.read()
                fields, _ = _parse_record(data)
        _require(fields["feature"] == feature.split("/")[1] and fields["issue"] == str(issue)
                 and fields.get("kind", "sdd") == "sdd", "Mismatched feature ledger")
        return LedgerSnapshot(info.st_dev, info.st_ino, info.st_mode, info.st_ctime_ns, data)
    except (OSError, UnicodeError, KeyError) as exc:
        raise ReviewRequired("Unreadable feature ledger") from exc


def _working_ledger(feature):
    return _parse_record(ledger_snapshot(feature).data)[0]


def original_ledger(feature, candidate):
    snapshot = ledger_snapshot(feature)
    if candidate is not None:
        path = f"{feature}/gates.md"
        entry = _git("ls-tree", "-z", _commit(candidate), "--", path)
        _require(entry.startswith(b"100644 blob ") and not snapshot.mode & 0o111
                 and snapshot.data == _git("cat-file", "blob", f"{candidate}:{path}"),
                 "Ledger does not match the candidate commit")
    return snapshot


def _check_withdrawal(feature, current, head):
    """A pending ledger after an approval must reopen analysis or record a strictly later analysis pass."""
    path = f"{feature}/gates.md"
    for revision in _git("log", "--first-parent", "--format=%H", _commit(head), "--", path).decode().split():
        if not _git("ls-tree", "-z", revision, "--", path):
            continue  # A deleted ledger proves nothing; keep looking for the last recorded approval.
        earlier, _ = _record(revision, path)
        if earlier.get("approval") == "approved":
            passes = [str(value) for value in (earlier.get("analyze_passes"), current.get("analyze_passes"))]
            later = (all(re.fullmatch(r"0|[1-9][0-9]*", value, re.ASCII) for value in passes)
                     and int(passes[1]) > int(passes[0]))
            _require(current.get("analyze") in ("pending", "in-progress")
                     or current.get("analyze") == "passed" and later,
                     "Approval removed without reopening analysis")
            return


def evaluate(feature, *, candidate=None, approval_history=None, **evidence):
    """Read only. Use PR history for evidence, never the candidate tree as the baseline."""
    design = None
    history = None
    try:
        _feature_issue(feature)
        path = f"{feature}/gates.md"
        current = _working_ledger(feature) if candidate is None else _record(_revision(candidate), path)[0]
        if current.get("approval") == "pending":
            # The originating PR history, not the candidate's own ledger, shows whether approval was active.
            head = evidence.get("head") or approval_history or candidate or "HEAD"
            if head == "HEAD":
                head = _git("rev-parse", "--verify", "HEAD^{commit}").decode().strip()
            _check_withdrawal(feature, current, _revision(head))
            return Result("not approved", None, "Request approval through analysis.", None, (),
                          "No current approval")
        _require(current.get("approval") == "approved", "Unknown approval state")
        missing_proof = None
        try:
            if "unavailable" in evidence:
                _unverified_history(feature, **evidence)
            design, history = _verified_history(feature, **evidence)
        except ReviewRequired as exc:
            # Failure to prove retention must not erase independently established drift.
            if not exc.design or exc.history is None:
                raise
            design, history, missing_proof = exc.design, exc.history, str(exc)
        recorded, _ = _record(evidence["head"], path)
        keys = ("feature", "issue", "clarify", "plan", "tasks", "analyze", "analyze_passes",
                "approved_by", "approval_request", "approval_reply")
        _require(all(current.get(key) == recorded[key] for key in keys), "Candidate approval record changed")
        result = compare_design(design, inventory(feature, design), _snapshot(feature, candidate),
                                task_history=history.task_versions)
        result = _apply_history(result, history)
        if not missing_proof:
            return result
        if result.earliest_gate:
            return _with_review(result, missing_proof)
        return Result("review required", design, f"{missing_proof}. {_REVIEW}", None,
                      result.differences, missing_proof)
    except ReviewRequired as exc:
        design = exc.design or design
        reason = str(exc)
        history = exc.history or history
    except (TypeError, KeyError, UnicodeError):
        reason = "Incomplete or malformed approval inputs"
    action = f"{reason}. {_REVIEW}" if design else _REVIEW
    result = Result("review required", design, action, None, (), reason)
    if history is not None:
        combined = _apply_history(result, history)
        if combined.earliest_gate:
            return _with_review(combined, reason)
        result = result._replace(differences=combined.differences)
    return result


def apply_reset(feature, result):
    """Only the working-tree agent calls this; no transition here can grant approval."""
    if result.decision in ("retained", "not approved"):
        return
    current = _working_ledger(feature)
    _require(current.get("approval") == "approved", "Approval is no longer active")
    if result.decision == "review required":
        updates = ["awaiting=human"]
        problem = next((diff for diff in result.differences if not diff.allowed), None)
        reason = f"{problem.path} — {problem.rule}" if problem else result.unavailable_reason
        message = f"Approval review required ({_display(reason)}): {_REVIEW}"
    else:
        first = result.earliest_gate
        _require(result.decision == "reopened" and first in _ACTIONS, "Invalid approval reset")
        request = _revision(current.get("approval_request"))
        _require(_git("show", "-s", "--format=%P", request).decode().strip() == _revision(result.D),
                 "Approval changed before reset")
        updates = [f"{gate}=pending" for gate in _GATES[_GATES.index(first):]]
        updates.extend(("approved_by=", "approval_request=", "approval_reply=", "awaiting=agent"))
        if first == "clarify":
            updates.append("converge_gap_passes=0")
        message = f"Design changed since {result.D}; reopened {first} and downstream gates."
    gates = Path(__file__).resolve().parents[2] / ".specify/extensions/agentic/scripts/python/gates.py"
    try:
        for command, args in (("set", updates), ("log", [message])):
            subprocess.run([sys.executable, str(gates), command, "--feature-dir", feature, *args],
                           check=True, capture_output=True, timeout=15)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ReviewRequired("Could not record approval reset; inspect the ledger before continuing") from exc


def _api(path, *options):
    try:
        response = subprocess.run(["gh", "api", path, *options], check=True, capture_output=True, timeout=30)
        return json.loads(response.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        raise ReviewRequired("Authenticated GitHub read failed or timed out") from exc


def _permission(root, name, snapshot):
    if not re.fullmatch(r"[a-zA-Z0-9-]{1,39}", name):
        return None
    try:
        access = (snapshot["permissions"].get(name) if snapshot is not None else
                  _api(f"{root}/collaborators/{name}/permission"))
    except ReviewRequired:
        return None
    if not isinstance(access, dict) or not isinstance(access.get("user"), dict):
        return None
    user = access["user"]
    if (user.get("login") != name or user.get("type") != "User" or type(user.get("id")) is not int
            or user["id"] <= 0 or not isinstance(access.get("permission"), str)
            or not isinstance(access.get("role_name"), (str, type(None)))):
        return None
    return {"permission": access["permission"], "role_name": access.get("role_name"),
            "user": {k: user[k] for k in ("id", "login", "type")}}


def _project(item):
    comment = {k: item[k] for k in ("id", "created_at", "updated_at", "issue_url")}
    comment["user"] = {k: item["user"][k] for k in ("id", "login", "type")}
    relevant = _MENTION.fullmatch(item["body"]) or comment["user"]["login"] == "github-actions[bot]"
    comment["body"] = item["body"] if relevant else ""
    return comment


def collect(feature, repository, number, head, reply_id=None, *, snapshot=None):
    """Read GitHub directly for agents or consume only the workflow reader's snapshot in CI."""
    _feature_issue(feature)
    _require(re.fullmatch(r"[\w.-]+/[\w.-]+", repository, re.ASCII)
             and not {".", ".."}.intersection(repository.split("/")) and number > 0, "Invalid repository or PR")
    root = f"repos/{repository}"
    pull = f"{root}/pulls/{number}"
    ledger_pending = reply_id is not None
    try:
        if reply_id is None:
            ledger, _ = _record(_commit(head), f"{feature}/gates.md")
            reply_id = int(ledger["approval_reply"])
        pr = snapshot["pr"] if snapshot is not None else _api(pull)
        _check_pr(feature, repository, number, head, pr)
        _require(type(pr["comments"]) is int and 0 < pr["comments"] <= 5000, "Invalid or excessive comment count")
        pages = (snapshot["pages"] if snapshot is not None else
                 _api(f"{root}/issues/{number}/comments?per_page=100", "--paginate", "--slurp"))
        _require(isinstance(pages, list) and all(isinstance(page, list) for page in pages)
                 and sum(map(len, pages)) == pr["comments"], "Incomplete PR comment history")
        events = _event_pages(repository, snapshot)
        comments = [_project(item) for page in pages for item in page]
        replies = [c for c in comments if c["id"] == reply_id]
        _require(len(replies) == 1, "Missing or duplicate recorded reply")
        login = replies[0]["user"]["login"]
        _require(re.fullmatch(r"[a-zA-Z0-9-]{1,39}", login), "Invalid approval author")
        logins = [login, *(c["user"]["login"] for c in comments
                           if c["user"]["type"] == "User" and _MENTION.fullmatch(c["body"]))]
        permissions = {name: _permission(root, name, snapshot) for name in dict.fromkeys(logins)}
        permission = permissions[login]
        live = snapshot["live"] if snapshot is not None else _api(pull)
        _check_pr(feature, repository, number, head, live)
        _require(live["comments"] == len(comments) and all(live[k] == pr[k] for k in ("updated_at", "created_at", "body"))
                 and live["head"]["ref"] == pr["head"]["ref"]
                 and live["head"]["repo"]["id"] == pr["head"]["repo"]["id"],
                 "PR changed during approval verification")
        # The verified inventory is the one still present after every other read, not one with the same count.
        recheck = (snapshot["recheck"] if snapshot is not None else
                   _api(f"{root}/issues/{number}/comments?per_page=100", "--paginate", "--slurp"))
        _require(isinstance(recheck, list) and all(isinstance(page, list) for page in recheck)
                 and [_project(item) for page in recheck for item in page] == comments,
                 "PR comments changed during approval verification")
        if permission is None and ledger_pending:
            raise ReviewRequired("Approval author permission unavailable")
        return dict(repository=repository, number=number, head=head, permission=permission,
                    permissions=permissions, events=events, coverage=None,
                    pr={"number": number, "body": live["body"], "created_at": live["created_at"],
                        "updated_at": live["updated_at"],
                        "head": {"sha": head, "ref": live["head"]["ref"],
                                 "repo": {"full_name": repository, "id": live["head"]["repo"]["id"]}}},
                    comments=comments)
    except ReviewRequired:
        raise
    except (KeyError, ValueError, TypeError, AttributeError) as exc:
        raise ReviewRequired("Malformed GitHub evidence or approval references") from exc


def verify_reply(feature, reply_id, evidence):
    """Check a proposed transition without writing or granting approval."""
    request = pending_request(feature, evidence["repository"], evidence["number"], evidence["head"])
    _require(not _git("diff", "--name-only", request.question, "--", f"{feature}/questions.md"),
             "Question changed before approval")
    pr = evidence["pr"]
    published = _push_boundary(evidence["events"], "publication", request.design, request.question,
                               pr["head"]["repo"]["id"], f"refs/heads/{pr['head']['ref']}",
                               pr["created_at"], pr["updated_at"])
    login = evidence["permission"]["user"]["login"]
    _verify_comments(request, {"approval_reply": str(reply_id), "approved_by": login},
                     published, None, evidence["comments"], evidence["permission"],
                     evidence.get("permissions"), evidence["head"])
    approved = inventory(feature, request.design)
    _require(approved == inventory(feature, evidence["head"]) == inventory(feature),
             "Design changed before recording approval")
    print(f"Verified reply {reply_id} by {login} for question {request.question}, design {request.design}")


def feature_id(path, sep=os.sep):
    """Feature IDs are repository paths, so keep them in POSIX form on every platform."""
    return os.path.relpath(path).replace(sep, "/")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feature-dir", required=True)
    parser.add_argument("--pr", type=int, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--verify-reply", type=int)
    args = parser.parse_args(argv)
    feature = feature_id(args.feature_dir)
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    try:
        if not repository:
            repository = subprocess.check_output(["gh", "repo", "view", "--json", "nameWithOwner", "--jq",
                                                  ".nameWithOwner"], text=True, stderr=subprocess.PIPE,
                                                 timeout=15).strip()
        head = _git("rev-parse", "HEAD").decode().strip()
        if args.verify_reply is not None:
            verify_reply(feature, args.verify_reply, collect(feature, repository, args.pr, head, args.verify_reply))
            return 0
        evidence = {}
        if _working_ledger(feature).get("approval") == "approved":
            try:
                evidence = collect(feature, repository, args.pr, head)
            except ReviewRequired as exc:
                evidence = dict(repository=repository, number=args.pr, head=head, unavailable=str(exc))
        result = evaluate(feature, **evidence)
    except (OSError, subprocess.SubprocessError, KeyError, ValueError, TypeError) as exc:
        reason = str(exc) if isinstance(exc, ReviewRequired) else "Unable to verify approval evidence"
        result = Result("review required", None, _REVIEW, None, (), reason)
    try:
        print(render_report(result, repository=repository))
        if args.apply:
            apply_reset(feature, result)
    except ReviewRequired as exc:
        print(f"Approval: review required. {_display(str(exc))}. {_REVIEW}")
        return 1
    return int(result.decision != "retained")


if __name__ == "__main__":
    sys.exit(main())
