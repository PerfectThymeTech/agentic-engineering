#!/usr/bin/env bash
# Runs once when the codespace is created (postCreateCommand). Installs the
# pinned Playwright MCP server and its Chromium outside the repository, and
# turns on remote control for new Copilot CLI sessions.
# Guide: docs/phone-sign-in.md
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mcp_dir="${XDG_DATA_HOME:-$HOME/.local/share}/agentic-codespace/playwright-mcp"

echo "Installing Playwright MCP into $mcp_dir"
mkdir -p "$mcp_dir"
cp "$here/playwright-mcp/package.json" "$here/playwright-mcp/package-lock.json" "$mcp_dir/"
npm ci --prefix "$mcp_dir" --no-audit --no-fund

# Headed Chromium only (no headless shell), at the revision this Playwright
# version expects, plus the system libraries it needs.
"$mcp_dir/node_modules/.bin/playwright" install --with-deps --no-shell chromium

if command -v copilot >/dev/null 2>&1; then
  # `copilot config` can't change remoteSessions, so edit settings.json.
  settings="${COPILOT_HOME:-$HOME/.copilot}/settings.json"
  if python3 - "$settings" <<'PY'
import json, os, sys
path = sys.argv[1]
os.makedirs(os.path.dirname(path), exist_ok=True)
try:
    with open(path, encoding="utf-8") as handle:
        settings = json.load(handle)
except FileNotFoundError:
    settings = {}
settings["remoteSessions"] = True
with open(path, "w", encoding="utf-8") as handle:
    json.dump(settings, handle, indent=2)
    handle.write("\n")
PY
  then
    echo "Remote control is on by default for new Copilot CLI sessions ($settings)."
  else
    echo "warning: couldn't turn on remote control by default. In the session, run /remote on." >&2
  fi
fi

echo "Done. Start the session with: tooling/codespace/copilot-remote.sh"
