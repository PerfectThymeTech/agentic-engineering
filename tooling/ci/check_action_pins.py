#!/usr/bin/env python3
"""Fail if a GitHub Actions `uses:` reference isn't pinned to an immutable ref.

Allowed forms:
  owner/repo[/path]@<40-hex commit SHA> # vX.Y.Z   (the version comment is required)
  ./local/action                                    (same repository)
  docker://image@sha256:<64-hex digest>

Scans .github/workflows/*.yml|yaml (including the compiled agentic workflow
locks, *.lock.yml), the agentic workflow sources (.github/workflows/*.md,
whose frontmatter can contain steps), and .github/actions/**/action.yml|yaml.
Usage: check_action_pins.py [paths...]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# A `uses` key in block style; the key itself may be quoted (`"uses": ...`).
USES_RE = re.compile(r"""^\s*(?:-\s+)?(["']?)uses\1:\s*["']?([^"'\s#]+)["']?\s*(#.*)?$""")
# Any other `uses` key, for example in a flow mapping (`- {uses: ...}`). Those forms aren't parsed,
# so they fail closed instead of passing unchecked.
USES_KEY_RE = re.compile(r"""(?:^|[\s{,])(?:uses|"uses"|'uses')\s*:""")
BLOCK_PLAIN_END = re.compile(r":(?=\s|$)|(?<=\s)#")
FLOW_PLAIN_END = re.compile(r":(?=[\s\[\]{},]|$)|(?<=\s)#|[\[\]{},]")
NODE_PROPERTY = re.compile(r"[&!][^\s\[\]{},]+")
QUOTE_END = {'"': re.compile(r'(?:[^"\\]|\\.)*"'), "'": re.compile(r"(?:[^']|'')*'(?!')")}
BLOCK_SCALAR_RE = re.compile(
    r"""^ *(?:- +)*(?:(?P<key>[\w.-]+|''|"uses"|'uses') *:[ \t]+|(?P<item>-) +)"""
    r"""[|>](?P<modifiers>[+-]?[1-9]?|[1-9][+-])[ \t]*$"""
)
SHA_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[^@\s]+)?@[0-9a-f]{40}$")
DOCKER_RE = re.compile(r"^docker://[^@\s]+@sha256:[0-9a-f]{64}$")
VERSION_COMMENT_RE = re.compile(r"^#\s*v?\d+(?:\.\d+)*\S*")


def yaml_syntax(line: str, quote: str | None, flow_depth: int) -> tuple[str, str | None, int]:
    """Mask quoted scalar text and remove comments, retaining quoted `uses` keys."""
    parts = []
    offset = 0
    after_quote = False
    while offset < len(line):
        char = line[offset]
        if quote or char in "\"'":
            start = offset if quote else offset + 1
            quote = quote or char
            end = QUOTE_END[quote].match(line, start)
            if end is None:
                # In block style an indented line can be a plain scalar continuation.
                # Do not let an ambiguous quote suppress checks on later block lines.
                if not flow_depth:
                    return line, None, flow_depth
                break
            parts.append(f"{quote}uses{quote}" if start and line[start:end.end() - 1] == "uses" else "''")
            offset = end.end()
            quote = None
            after_quote = True
            continue
        if char == "#" and (offset == 0 or line[offset - 1].isspace()):
            break
        following = line[offset + 1:offset + 2]
        separated = not following or following.isspace()
        if char in "[{":
            flow_depth += 1
        elif flow_depth and char in "]}":
            flow_depth -= 1
        elif prop := NODE_PROPERTY.match(line, offset):
            parts.append(prop[0])
            offset = prop.end()
            after_quote = False
            continue
        elif not (char.isspace() or (flow_depth and char == ",")
                  or (char in "-?:" and separated)
                  or (char == ":" and flow_depth and (after_quote or following in "[]{},"))):
            # Quotes and braces inside a plain (unquoted) block value are text.
            plain_end = (FLOW_PLAIN_END if flow_depth else BLOCK_PLAIN_END).search(line, offset + 1)
            stop = plain_end.start() if plain_end else len(line)
            parts.append(line[offset:stop])
            offset = stop
            after_quote = False
            continue
        if not char.isspace():
            after_quote = False
        parts.append(char)
        offset += 1
    return "".join(parts), quote, flow_depth


def problems_in(text: str) -> list[tuple[int, str, str]]:
    found = []
    quote = None
    flow_depth = 0
    scalar_indent = 0
    for lineno, line in enumerate(text.splitlines(), start=1):
        if scalar_indent:
            if not line.strip() or len(line) - len(line.lstrip(" ")) >= scalar_indent:
                continue
            scalar_indent = 0

        match = USES_RE.match(line) if quote is None else None
        in_block = quote is None and not flow_depth
        syntax, quote, flow_depth = yaml_syntax(line, quote, flow_depth)
        if in_block and (header := BLOCK_SCALAR_RE.fullmatch(syntax)):
            # For `- run: |`, indentation is relative to `run`, not the dash.
            base = header.start("key" if header["key"] else "item")
            scalar_indent = base + int(header["modifiers"].strip("+-") or 1)
        if not match:
            if USES_KEY_RE.search(syntax):
                found.append((lineno, line.strip(), "write `uses:` as a block mapping key on its own line"))
            continue
        ref, comment = match.group(2), (match.group(3) or "").strip()
        if ref.startswith("./"):
            continue
        if DOCKER_RE.match(ref):
            continue
        if not SHA_RE.match(ref):
            found.append((lineno, ref, "pin to a full 40-character commit SHA"))
        elif not VERSION_COMMENT_RE.match(comment):
            found.append((lineno, ref, "add a trailing version comment, for example `# v1.2.3`"))
    return found


def default_files(root: Path) -> list[Path]:
    files = []
    for pattern in (".github/workflows/*.yml", ".github/workflows/*.yaml", ".github/workflows/*.md",
                    ".github/actions/**/action.yml", ".github/actions/**/action.yaml"):
        files.extend(sorted(root.glob(pattern)))
    return files


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    files = [Path(p) for p in argv] or default_files(Path("."))
    failures = 0
    for path in files:
        for lineno, ref, hint in problems_in(path.read_text(encoding="utf-8")):
            print(f"::error file={path.as_posix()},line={lineno}::{ref}: {hint}")
            failures += 1
    if failures:
        print(f"{failures} unpinned action reference(s). Resolve the SHA with: "
              "gh api repos/<owner>/<repo>/commits/<tag> --jq .sha")
        return 1
    print(f"OK: all action references in {len(files)} file(s) are pinned to commit SHAs.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
