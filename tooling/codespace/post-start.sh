#!/usr/bin/env bash
# Runs every time the codespace starts (postStartCommand). Replaces the
# default desktop password, then starts or resumes the remote-controlled
# Copilot CLI session in tmux so you can pick it up in GitHub Mobile.
# Set COPILOT_REMOTE_AUTOSTART=false (for example, as a Codespaces secret)
# to start the session yourself. Guide: docs/phone-sign-in.md
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

bash "$here/copilot-remote.sh" set-desktop-password \
  || echo "warning: couldn't set the desktop password." >&2

if [[ "${COPILOT_REMOTE_AUTOSTART:-true}" != "false" ]]; then
  bash "$here/copilot-remote.sh" start --detach \
    || echo "warning: couldn't start the Copilot CLI session. Run: tooling/codespace/copilot-remote.sh" >&2
fi
