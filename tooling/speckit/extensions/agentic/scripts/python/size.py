"""Measure a complete task plan without changing session progress or gate state."""

import argparse
import json
import re
from pathlib import Path

if __package__:
    from .gates import SECTION_RE, TASK_RE
else:
    from gates import SECTION_RE, TASK_RE


LIMITS = {"total": 40, "story_phases": 4, "largest": 15}
STORY = re.compile(r"\b(?:US|User\s+Stor(?:y|ies)\s+)[0-9]+\b", re.I)
SHARED = re.compile(r"^(?:Phase\s+\d+\s*[:–—-]\s*)?"
                    r"(?:Setup|Foundation(?:s|al)?|Polish|Convergence|Cross-cutting|Shared)\b", re.I)
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
TASK_LIKE = re.compile(r"^\s*[-+*]\s*\[(?:[ x]\](?:\s|$)|[^]]*\]\s*T\d)", re.I)


def visible_lines(lines):
    """Skip examples and HTML comments, retaining original heading locations."""
    fence = ""
    comment = False
    for number, line in enumerate(lines, 1):
        if fence:
            marker = line.strip()
            if marker.startswith(fence) and not marker.strip(fence[0]):
                fence = ""
            continue
        if not comment and (opening := FENCE.match(line)):
            fence = opening[1]
            continue

        parts = []
        while line:
            if comment:
                _, end, line = line.partition("-->")
                comment = not end
            else:
                text, start, line = line.partition("<!--")
                parts.append(text)
                comment = bool(start)
        yield number, "".join(parts)
    if fence or comment:
        raise ValueError("unclosed code fence" if fence else "unclosed HTML comment")


def is_story(title, number):
    if SHARED.match(title):
        return False
    if STORY.search(title):
        return True
    if re.search(r"\b(?:User\s+Stor(?:y|ies)|US)\b", title, re.I):
        raise ValueError(f"line {number}: unclear story heading; use User Story 1 or US1")
    return False


def measure(lines):
    """Count each nonempty section occurrence, including all completed tasks."""
    seen = set()
    heading = None
    stories = largest = 0
    largest_phases = []
    for number, line in visible_lines(lines):
        section = SECTION_RE.match(line)
        if section:
            heading = {"title": section[1], "line": number}
            count = 0
            continue
        task = TASK_RE.match(line)
        if not task:
            if TASK_LIKE.match(line):
                raise ValueError(f"line {number}: malformed task; expected - [ ] T001 description")
            continue
        if heading is None:
            raise ValueError(f"line {number}: task outside a ## phase")
        task_id = task[2]
        if task_id in seen:
            raise ValueError(f"line {number}: duplicate task {task_id}")
        seen.add(task_id)
        if count == 0:
            stories += is_story(heading["title"], heading["line"])
        count += 1
        if count > largest:
            largest = count
            largest_phases = [heading]
        elif count == largest:
            largest_phases.append(heading)

    if not seen:
        raise ValueError("no tasks found; expected - [ ] T001 description under a ## phase")
    counts = {"total": len(seen), "story_phases": stories, "largest": largest}
    return {**counts, "largest_phases": largest_phases,
            "exceeded": [key for key, limit in LIMITS.items() if counts[key] > limit]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    command = commands.add_parser("measure", help="measure all tasks in a feature")
    command.add_argument("--feature-dir", type=Path, required=True)
    args = parser.parse_args()
    path = args.feature_dir / "tasks.md"
    try:
        with path.open(encoding="utf-8-sig") as tasks:
            result = measure(tasks)
    except (OSError, ValueError) as exc:
        parser.error(f"tasks.md: {exc}")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
