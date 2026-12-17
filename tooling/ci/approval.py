"""Verify approval evidence, compare the approved design and apply agent-only resets."""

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


@contextmanager
def _directory(name, parent=None):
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

    @property
    def allowed(self):
        return self.rule in {"identical", "soft-wrap", "apostrophe", "quote-pair"}


class _Block(NamedTuple):
    location: tuple[int, int]
    text: str
    protected: bool


def _blocks(text):
    """Keep blank runs (including EOF) and carry literal context across them."""
    fence = None
    example = 0
    opaque = False
    lines = enumerate(text.split("\n"), 1)
    for blank, group in groupby(lines, key=lambda item: not item[1]):
        rows = list(group)
        protected = blank or bool(fence or example or opaque)
        for number, line in rows:
            if fence:
                if re.fullmatch(r" {0,3}" + fence + fence[0] + r"*[ \t]*", line):
                    fence = None
                continue
            opening = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
            if opening:
                fence = opening[1]
                protected = True
                continue
            # Don't attempt to parse embedded HTML, front matter or nested Markdown containers.
            if "<" in line or (number == 1 and line == "---") or "```" in line or "~~~" in line:
                opaque = True
                protected = True
            heading = re.match(r"^ {0,3}(#{1,6}) +(.+)", line)
            if heading and len(heading[1]) <= example:
                example = 0
            label = line.strip(" *_:")
            if re.search(r"\b(?:examples?|commands?|samples?|output|input|code)\b", label, re.I) and (
                    heading or line.rstrip(" *_").endswith(":") or " " not in label):
                example = example or (len(heading[1]) if heading else 6)
                protected = True
        yield _Block((rows[0][0], rows[-1][0]), "\n".join(line for _, line in rows), protected)


_QUOTES = re.compile(r'(?<!\S)(?:"[^"“”]+"|“[^"“”]+”)(?=$|[ \n.,!?;])')
_WORD = re.compile(r"""["“]?(?:[A-Za-z]+(?:['’][A-Za-z]+)*|[0-9]+)[.,!?;]?["”]?[.,!?;]?""")
_COMMAND = re.compile(r"^(?:Git|Python|Run|Execute|Invoke|Command)\b")
_PROSE_EQUIVALENTS = str.maketrans("\n’“”", " '\"\"")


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
    rules = []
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


def _file_changes(path, old, new):
    if isinstance(new, _Unreadable):
        yield Difference(path, _span(old), None, "Unreadable design file", "unsupported")
        return
    if old is None or new is None:
        if path in REQUIRED:
            rule, change = "missing", "Missing required design file"
        else:
            rule, change = "structure", "File added" if new else "File removed"
        yield Difference(path, _span(old), _span(new), change, rule)
        return
    if old.mode != new.mode:
        yield Difference(path, _span(old), _span(new), f"File mode {old.mode} → {new.mode}", "unsupported")
        new = new._replace(mode=old.mode)  # Still inspect content for known material changes.
    yield from compare_prose(old, new)


def compare_design(design, approved, candidate):
    """Compose every file decision in stable order, even when one comparison is uncertain."""
    _revision(design)
    paths = (*REQUIRED, *sorted((approved.keys() | candidate.keys()) - set(REQUIRED)))
    differences = tuple(diff for path in paths
                        for diff in _file_changes(path, approved.get(path), candidate.get(path)))
    resets = set()
    uncertain = False
    for diff in differences:
        if diff.allowed:
            continue
        if diff.rule == "scope":
            resets.add("clarify")
        elif diff.rule in ("material", "structure", "protected"):
            resets.add({"spec.md": "clarify", "tasks.md": "analyze"}.get(diff.path, "tasks"))
        else:
            uncertain = True
    if resets:
        first = next(gate for gate in _GATES if gate in resets)
        return Result("reopened", design, _ACTIONS[first], first, differences)
    if uncertain:
        return Result("review required", design, _REVIEW, None, differences)
    return Result("retained", design, "No new approval needed. Continue normal checks.", None, differences)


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
    return (f"- {_display(diff.path)} (old {_location(diff.old_location)} → new {_location(diff.new_location)}): "
            f"{_display(diff.rule)} — {_display(change)}\n")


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
    published: int
    direct_only: bool

    def notice(self):
        return (f"Approval: {self.repository}#{self.number} {self.feature} pass {self.round}\n"
                f"Question: {self.question}\nDesign: {self.design}")


def _request(feature, repository, number, revision, published, round_number):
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
    # Accept the compact request and the linked Markdown form already published on this PR.
    compact = f"Approve the spec, plan, tasks, data model and contracts at {design}?"
    linked = f"Do you approve the spec, plan, tasks, data model and all feature contracts at {design} for implementation?"
    prompts = re.findall(r"^\*\*Question:\*\* (.*)$", body, re.M)
    _require(re.findall(r"^#{1,2} Q\d+:.*$", body, re.M) == ["## Q1: Approve implementation"]
             and len(prompts) == 1 and set(re.findall(r"\b[0-9a-f]{40}\b", body)) == {design},
             "Expected one approval question naming its design parent")
    direct_only = body.lstrip().startswith(published_identity + "\n\n")
    if direct_only:
        instruction = " To approve, name the full question commit in your reply, not the design revision."
        _require(prompts[0] == linked + instruction,
                 "Invalid revision-specific approval request")
    else:
        _require(body.strip() == f"{identity}\n\n## Q1: Approve implementation\n\n**Question:** {compact}",
                 "Approval request identity or scope mismatch")
    return Request(repository, number, feature, round_number, revision, design, published, direct_only)


def _history(feature, repository, number, head):
    gates, questions = f"{feature}/gates.md", f"{feature}/questions.md"
    # Walk only changes to the two records, on the originating PR, never the squash.
    history = _git("log", "--first-parent", "--format=%H %ct", head, "--", gates, questions)
    entries = [line.split() for line in history.decode().splitlines()]
    _require(entries, "Missing approval history")
    current, _ = _record(head, gates)
    _require(current["approval"] == "approved", "No active approval")
    refs = ("approval_request", "approval_reply", "approved_by")
    request = _revision(current["approval_request"])
    issue = str(_feature_issue(feature))
    round_number = int(current["analyze_passes"])
    _require(round_number > 0 and re.fullmatch("[1-9][0-9]*", current["approval_reply"]),
             "Invalid approval pass or reply ID")
    recorded = None
    pending = False
    for revision, timestamp in entries:
        state, _ = _record(revision, gates)
        _require(state["feature"] == feature.split("/")[1] and state["issue"] == issue
                 and state["clarify"] == "passed" and state["plan"] == state["tasks"] == "done"
                 and state["analyze"] == "passed" and state["analyze_passes"] == str(round_number),
                 "Feature or analysis round changed")
        if state["approval"] == "approved":
            _require(not pending and all(state[key] == current[key] for key in refs),
                     "Approval was withdrawn or replaced")
            question, _ = _record(revision, questions)
            _require(question == {"feature": state["feature"], "gate": "analyze", "round": str(round_number),
                                  "status": "answered"}, "Approval question superseded")
            recorded = int(timestamp)
        else:
            _require(state["approval"] == "pending" and state["awaiting"] == "human"
                     and not any(state.get(key) for key in refs), "Invalid approval transition")
            pending = True
            if revision != request:
                _require(not _git("diff", "--name-only", request, revision, "--", questions),
                         "Question changed before approval")
        if revision == request:
            _require(pending and recorded is not None and state["approval"] == "pending",
                     "Missing approval transition")
            return _request(feature, repository, number, request, int(timestamp), round_number), current, recorded
    raise ReviewRequired("Request not found on originating PR")


def _created(comment):
    created = datetime.strptime(comment["created_at"], "%Y-%m-%dT%H:%M:%SZ")
    return created.replace(tzinfo=timezone.utc).timestamp()


def _verify_comments(request, ledger, recorded, comments, permission):
    issue_url = f"https://api.github.com/repos/{request.repository}/issues/{request.number}"
    seen = set()
    notices = []
    answers = []
    for comment in comments:
        cid = comment["id"]
        _require(type(cid) is int and cid > 0 and cid not in seen and comment["issue_url"] == issue_url,
                 "Duplicate or misplaced PR comment")
        seen.add(cid)
        user, body = comment["user"], comment["body"]
        if user["login"] == "github-actions[bot]" and request.notice() in body:
            _require(user["type"] == "Bot" and user["id"] == 41898282
                     and comment["created_at"] == comment["updated_at"]
                     and body.count("Approval: ") == 1 and request.notice() in body.split("\n\n"),
                     "Ambiguous or edited approval notice")
            notices.append(_created(comment))
        # The GitHub model picker qualifies the mention, not the command.
        command = re.fullmatch(r"@copilot(?:\+[a-z0-9.-]+:[a-z]+)? (.+)", body, re.S)
        if not command or _created(comment) < request.published:
            continue
        text = command[1]
        if text == f"approve {request.question}" or text in ("approve", "Q1: A"):
            answers.append((comment, text))
        elif re.match(r"(?:approve|Q1: B|reject|withdraw|revoke|request changes)\b", text, re.I):
            raise ReviewRequired("Disputed approval")

    direct = f"approve {request.question}"
    linked = [(reply, command) for reply, command in answers if command == direct
              or (not request.direct_only and any(time < _created(reply) for time in notices))]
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
    _require(reply["created_at"] == reply["updated_at"] and request.published < _created(reply) <= recorded,
             "Edited or mistimed approval reply")
    if text in ("approve", "Q1: A"):
        _require(not request.direct_only and len(notices) == 1 and request.published < notices[0] < _created(reply),
                 "Short reply requires a unique preceding approval notice")


def verified_design(feature, *, repository, number, head, pr, comments, complete, permission):
    """Return D only for a recorded approval. Callers supply authenticated, fully paginated reads."""
    try:
        issue = _feature_issue(feature)
        _require(complete is True and type(number) is int and number > 0 and pr["number"] == number
                 and re.fullmatch(r"[\w.-]+/[\w.-]+", repository, re.ASCII)
                 and pr["head"]["repo"]["full_name"] == repository and pr["head"]["sha"] == head
                 and re.search(rf"(?im)^(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+#{issue}\b", pr["body"]),
                 "Incomplete evidence or mismatched PR, issue or head")
        request, ledger, recorded = _history(feature, repository, number, _commit(head))
        _verify_comments(request, ledger, recorded, comments, permission)
        return request.design
    except ReviewRequired:
        raise
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError) as exc:
        raise ReviewRequired("Malformed approval evidence") from exc


def _working_ledger(feature):
    issue = _feature_issue(feature)
    try:
        with _directory("specs") as specs, _directory(feature.split("/")[1], specs) as root:
            fd = os.open("gates.md", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=root)
            with os.fdopen(fd, "rb") as source:
                info = os.fstat(fd)
                _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "Unsafe ledger file")
                fields, _ = _parse_record(source.read())
        _require(fields["feature"] == feature.split("/")[1] and fields["issue"] == str(issue)
                 and fields.get("kind", "sdd") == "sdd", "Mismatched feature ledger")
        return fields
    except (OSError, UnicodeError, KeyError) as exc:
        raise ReviewRequired("Unreadable feature ledger") from exc


def evaluate(feature, *, candidate=None, **evidence):
    """Read only. Use PR history for evidence, never the candidate tree as the baseline."""
    design = None
    try:
        _feature_issue(feature)
        path = f"{feature}/gates.md"
        current = _working_ledger(feature) if candidate is None else _record(_revision(candidate), path)[0]
        if current.get("approval") == "pending":
            return Result("not approved", None, "Request approval through analysis.", None, (),
                          "No current approval")
        _require(current.get("approval") == "approved", "Unknown approval state")
        design = verified_design(feature, **evidence)
        recorded, _ = _record(evidence["head"], path)
        keys = ("feature", "issue", "clarify", "plan", "tasks", "analyze", "analyze_passes",
                "approved_by", "approval_request", "approval_reply")
        _require(all(current.get(key) == recorded[key] for key in keys), "Candidate approval record changed")
        return compare_design(design, inventory(feature, design), _snapshot(feature, candidate))
    except ReviewRequired as exc:
        reason = str(exc)
    except (TypeError, KeyError, UnicodeError):
        reason = "Incomplete or malformed approval inputs"
    action = f"{reason}. {_REVIEW}" if design else _REVIEW
    return Result("review required", design, action, None, (), reason)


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
