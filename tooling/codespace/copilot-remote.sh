#!/usr/bin/env bash
# Run the Copilot CLI in a codespace so you can steer it from GitHub Mobile
# (remote control) and sign in to web apps yourself on the browser desktop
# (noVNC) while Copilot tests them with Playwright. Guide: docs/phone-sign-in.md
#
# Usage: tooling/codespace/copilot-remote.sh [command] [--detach]
#
#   start             Start the session in tmux, or resume it, then attach
#                     this terminal (default). --detach: don't attach.
#   attach            Attach this terminal to the session. Detach with
#                     Ctrl+B, then D. The session keeps running.
#   status            Show the session, the desktop, and the desktop URL.
#   stop              Stop the session. `start` resumes the same conversation.
#   new               Stop the session and start a new conversation.
#   desktop-url       Print the browser desktop (noVNC) URL. Fails if the
#                     desktop isn't running.
#   desktop-password  Print the desktop password if it was generated.
#   set-desktop-password
#                     Apply DESKTOP_VNC_PASSWORD (a Codespaces secret), or a
#                     generated password, to the desktop. Runs at start.
#   reset-browser     Delete the browser profile, which signs you out of
#                     every site Copilot's browser was signed in to.
#
# Environment:
#   COPILOT_REMOTE_ARGS   Extra `copilot` options for the session, for
#                         example "--allow-tool=playwright".
#   DESKTOP_VNC_PASSWORD  Desktop password. Only the first 8 characters count.
set -euo pipefail

readonly SESSION="copilot"
readonly NOVNC_PORT="${NOVNC_PORT:-6080}"
readonly VNC_PASSWD_FILE="/usr/local/etc/vscode-dev-containers/vnc-passwd"

SCRIPT_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"
REPO_ROOT="$(cd "$(dirname "$SCRIPT_PATH")/../.." && pwd)"
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/agentic-codespace"
DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/agentic-codespace"
readonly SCRIPT_PATH REPO_ROOT STATE_DIR DATA_DIR
readonly SESSION_ID_FILE="$STATE_DIR/copilot-session-id"
readonly GENERATED_PASSWORD_FILE="$STATE_DIR/desktop-password"
readonly MCP_CONFIG_FILE="$STATE_DIR/mcp-config.json"
readonly MCP_DIR="$DATA_DIR/playwright-mcp"
readonly PROFILE_DIR="$DATA_DIR/browser-profile"

info() { printf '%s\n' "$*"; }
warn() { printf 'warning: %s\n' "$*" >&2; }
die() { printf 'error: %s\n' "$*" >&2; exit 1; }

desktop_url() {
  local query="vnc.html?autoconnect=true&resize=scale&reconnect=true"
  if [[ -n "${CODESPACE_NAME:-}" && -n "${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-}" ]]; then
    printf 'https://%s-%s.%s/%s\n' "$CODESPACE_NAME" "$NOVNC_PORT" \
      "$GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN" "$query"
  else
    printf 'http://localhost:%s/%s\n' "$NOVNC_PORT" "$query"
  fi
}

session_running() { tmux has-session -t "=$SESSION" 2>/dev/null; }

session_id() {
  mkdir -p "$STATE_DIR"
  if [[ ! -s "$SESSION_ID_FILE" ]]; then
    python3 -c 'import uuid; print(uuid.uuid4())' > "$SESSION_ID_FILE"
  fi
  cat "$SESSION_ID_FILE"
}

# Xtigervnc args show whether the desktop asks for a password.
desktop_state() {
  local args
  args="$(pgrep -a -x Xtigervnc 2>/dev/null || true)"
  if [[ -z "$args" ]]; then
    echo "not running"
  elif [[ "$args" == *"SecurityTypes None"* ]]; then
    echo "running WITHOUT a password"
  else
    echo "running, password protected"
  fi
}

set_desktop_password() {
  if ! command -v vncpasswd >/dev/null 2>&1; then
    warn "The browser desktop (desktop-lite) isn't installed; skipping the desktop password."
    return 0
  fi
  mkdir -p "$STATE_DIR"
  local password="${DESKTOP_VNC_PASSWORD:-}"
  if [[ -n "$password" ]]; then
    rm -f "$GENERATED_PASSWORD_FILE"
  else
    if [[ ! -s "$GENERATED_PASSWORD_FILE" ]]; then
      (umask 077 && python3 -c 'import secrets, string
alphabet = string.ascii_letters + string.digits
print("".join(secrets.choice(alphabet) for _ in range(8)))' > "$GENERATED_PASSWORD_FILE")
    fi
    password="$(cat "$GENERATED_PASSWORD_FILE")"
  fi
  if [[ "${#password}" -gt 8 ]]; then
    warn "VNC uses only the first 8 characters of DESKTOP_VNC_PASSWORD."
  fi
  local hashed
  hashed="$(mktemp)"
  printf '%s\n' "$password" | vncpasswd -f > "$hashed"
  # The desktop reads this file when the VNC server starts...
  sudo install -m 600 -o "$(id -u)" -g "$(id -g)" "$hashed" "$VNC_PASSWD_FILE"
  # ...and tigervncserver copies it to a temporary file that the running
  # server rereads on every connection, so update that copy too.
  local attempt running_file=""
  for attempt in $(seq 1 30); do
    pgrep -x Xtigervnc >/dev/null 2>&1 && break
    [[ "$attempt" -eq 30 ]] || sleep 1
  done
  running_file="$(pgrep -a -x Xtigervnc 2>/dev/null \
    | sed -n 's/.* -PasswordFile \([^ ]*\).*/\1/p' | head -n 1)"
  if [[ -n "$running_file" ]]; then
    sudo install -m 600 -o "$(id -u)" -g "$(id -g)" "$hashed" "$running_file"
  fi
  rm -f "$hashed"
  if [[ "$(desktop_state)" == "running WITHOUT a password" ]]; then
    warn "The desktop is running without a password. Check that VNC_PASSWORD is set in containerEnv (.devcontainer/devcontainer.json) and rebuild the codespace."
  fi
}

password_source() {
  if [[ -n "${DESKTOP_VNC_PASSWORD:-}" ]]; then
    echo "your DESKTOP_VNC_PASSWORD Codespaces secret"
  elif [[ -s "$GENERATED_PASSWORD_FILE" ]]; then
    echo "generated; show it with: tooling/codespace/copilot-remote.sh desktop-password"
  else
    echo "not set yet; run: tooling/codespace/copilot-remote.sh set-desktop-password"
  fi
}

write_mcp_config() {
  [[ -f "$MCP_DIR/node_modules/@playwright/mcp/cli.js" ]] \
    || die "Playwright MCP isn't installed. Run: bash tooling/codespace/post-create.sh"
  local node_bin
  node_bin="$(command -v node)" || die "node isn't on PATH."
  mkdir -p "$STATE_DIR" "$PROFILE_DIR"
  NODE_BIN="$node_bin" MCP_CLI="$MCP_DIR/node_modules/@playwright/mcp/cli.js" \
    BROWSER_PROFILE="$PROFILE_DIR" BROWSER_OUTPUT="$STATE_DIR/playwright-output" \
    python3 - "$MCP_CONFIG_FILE" <<'PY'
import json, os, sys
config = {
    "mcpServers": {
        "playwright": {
            "type": "local",
            "command": os.environ["NODE_BIN"],
            "args": [
                os.environ["MCP_CLI"],
                "--browser", "chromium",
                "--user-data-dir", os.environ["BROWSER_PROFILE"],
                "--output-dir", os.environ["BROWSER_OUTPUT"],
            ],
            "env": {"DISPLAY": os.environ.get("DISPLAY") or ":1"},
            "tools": ["*"],
        }
    }
}
with open(sys.argv[1], "w", encoding="utf-8") as handle:
    json.dump(config, handle, indent=2)
    handle.write("\n")
PY
}

# Runs inside tmux. Resumes the saved session ID, or creates a session with it.
run_copilot() {
  cd "$REPO_ROOT"
  export DISPLAY="${DISPLAY:-:1}"
  # Copilot doesn't need the desktop password; keep it out of its tools' env.
  unset DESKTOP_VNC_PASSWORD
  local -a extra=()
  if [[ -n "${COPILOT_REMOTE_ARGS:-}" ]]; then
    read -r -a extra <<< "$COPILOT_REMOTE_ARGS"
  fi
  exec copilot --session-id "$(session_id)" \
    --additional-mcp-config "@$MCP_CONFIG_FILE" "${extra[@]}"
}

start_session() {
  local detach="$1"
  command -v tmux >/dev/null 2>&1 || die "tmux isn't installed. Rebuild the codespace."
  command -v copilot >/dev/null 2>&1 || die "The Copilot CLI isn't installed. Rebuild the codespace."
  if ! session_running; then
    write_mcp_config
    session_id > /dev/null
    tmux new-session -d -s "$SESSION" -x 200 -y 50 -c "$REPO_ROOT" \
      bash "$SCRIPT_PATH" __run
    info "Started the Copilot CLI session in tmux (session \"$SESSION\")."
  fi
  info "Desktop URL: $(desktop_url)"
  info "Desktop password: $(password_source)"
  if [[ "$detach" == "false" && -t 0 && -t 1 ]]; then
    attach_session
  else
    info "Attach with: tooling/codespace/copilot-remote.sh attach"
  fi
}

attach_session() {
  session_running || die "No session is running. Start one with: tooling/codespace/copilot-remote.sh start"
  if [[ -n "${TMUX:-}" ]]; then
    exec tmux switch-client -t "=$SESSION"
  fi
  exec tmux attach-session -t "=$SESSION"
}

stop_session() {
  if session_running; then
    tmux kill-session -t "=$SESSION"
    info "Stopped the Copilot CLI session. \`start\` resumes it."
  else
    info "No session is running."
  fi
}

show_status() {
  if session_running; then
    info "Copilot session: running (tmux session \"$SESSION\")"
  else
    info "Copilot session: not running"
  fi
  if [[ -s "$SESSION_ID_FILE" ]]; then
    info "Session ID:      $(cat "$SESSION_ID_FILE")"
  fi
  info "Desktop:         $(desktop_state)"
  info "Desktop URL:     $(desktop_url)"
  info "Password:        $(password_source)"
  info "Browser profile: $PROFILE_DIR"
}

reset_browser() {
  if pgrep -f -- "$PROFILE_DIR" >/dev/null 2>&1; then
    die "The browser or its MCP server is still running. Stop the session first: tooling/codespace/copilot-remote.sh stop"
  fi
  rm -rf "$PROFILE_DIR"
  info "Deleted the browser profile. Sites will ask you to sign in again."
}

main() {
  local command="${1:-start}"
  local detach="false"
  if [[ "${2:-}" == "--detach" || "${1:-}" == "--detach" ]]; then
    detach="true"
    [[ "${1:-}" == "--detach" ]] && command="start"
  fi
  case "$command" in
    start) start_session "$detach" ;;
    attach) attach_session ;;
    status) show_status ;;
    stop) stop_session ;;
    new)
      stop_session
      rm -f "$SESSION_ID_FILE"
      start_session "$detach"
      ;;
    desktop-url)
      pgrep -x Xtigervnc >/dev/null 2>&1 \
        || die "The browser desktop isn't running here, so nobody can sign in interactively. See docs/phone-sign-in.md."
      desktop_url
      ;;
    desktop-password)
      if [[ -n "${DESKTOP_VNC_PASSWORD:-}" ]]; then
        info "The desktop uses your DESKTOP_VNC_PASSWORD Codespaces secret."
      elif [[ -s "$GENERATED_PASSWORD_FILE" ]]; then
        cat "$GENERATED_PASSWORD_FILE"
      else
        die "No password yet. Run: tooling/codespace/copilot-remote.sh set-desktop-password"
      fi
      ;;
    set-desktop-password) set_desktop_password ;;
    reset-browser) reset_browser ;;
    __run) run_copilot ;;
    -h | --help | help) sed -n '2,/^set -euo/{/^set -euo/d;s/^# \{0,1\}//;p}' "$SCRIPT_PATH" ;;
    *) die "Unknown command: $command (see --help)" ;;
  esac
}

main "$@"
