# Quickstart: Validate the devices guide rules pointer

## Prerequisites

- Repository checkout with `docs/devices.md` and `.github/copilot-instructions.md`.
- Python 3 for the inline standard-library validation below.

## Validate the link

From the repository root, run:

```bash
python3 - <<'PY'
from pathlib import Path

guide = Path("docs/devices.md").read_text(encoding="utf-8")
rules = Path(".github/copilot-instructions.md").read_text(encoding="utf-8")
url = "../.github/copilot-instructions.md#sdd-agents-rules"

assert guide.count(url) == 1, "expected exactly one relative link to the rules section"
assert "## SDD agents' rules" in rules, "rules heading is missing"
assert (Path("docs") / url.split("#", 1)[0]).resolve().is_file(), "relative link target is missing"
PY
```

Expected result: the command exits successfully, confirming the link appears exactly once and its file and heading exist.

## Review the rendered result

Open `docs/devices.md` in GitHub and confirm the single pointer follows the introduction, before “What each client can do”. Follow it and confirm GitHub opens the SDD agents' rules section.

## Repository checks

Run the existing CI workflow and SDD gates. The repository does not currently configure a Markdown-specific linter or link checker.
