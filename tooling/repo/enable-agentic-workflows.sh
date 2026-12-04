#!/usr/bin/env bash
# Turn the SDD agentic workflows on (or off) for a repository. Safe to re-run.
#
# Usage: tooling/repo/enable-agentic-workflows.sh [--delete-automations] [--off] [owner/repo]
#
# Turning on:
#   1. Checks that the required secrets exist: COPILOT_GITHUB_TOKEN and
#      GH_AW_AGENT_TOKEN (docs/setup.md#secrets-for-the-agentic-workflows).
#   2. Checks that the compiled workflows are on the default branch.
#   3. Cutover: disables the Copilot Automations that these workflows replace
#      (SDD intake, Assess intake, SDD spec-conformance review, SDD review
#      triage, SDD daily dashboard), so both never handle the same event. With
#      --delete-automations, deletes them instead.
#   4. Sets the repository variable AGENTIC_WORKFLOWS to `on`. Every agentic
#      workflow checks it before doing anything.
# --off sets AGENTIC_WORKFLOWS to `off` (a kill switch) and changes nothing else.
#
# Requires: gh, authenticated as a repository admin (secrets are listed, not read).
set -euo pipefail

delete=false
off=false
repo=""
for arg in "$@"; do
    case "$arg" in
        --delete-automations) delete=true ;;
        --off) off=true ;;
        -*) echo "unknown option: $arg" >&2; exit 2 ;;
        *) repo="$arg" ;;
    esac
done
repo="${repo:-$(gh repo view --json nameWithOwner --jq .nameWithOwner)}"

if [ "$off" = true ]; then
    gh variable set AGENTIC_WORKFLOWS --repo "$repo" --body off
    echo "AGENTIC_WORKFLOWS=off: the agentic workflows on $repo skip every event."
    exit 0
fi

echo "== Secrets"
secrets="$(gh secret list --repo "$repo" --json name --jq '.[].name')"
missing=()
for name in COPILOT_GITHUB_TOKEN GH_AW_AGENT_TOKEN; do
    if grep -qx "$name" <<<"$secrets"; then
        echo "  $name: set"
    else
        missing+=("$name")
    fi
done
if [ "${#missing[@]}" -gt 0 ]; then
    echo "Missing repository secret(s): ${missing[*]}." >&2
    echo "Create them as described in docs/setup.md#secrets-for-the-agentic-workflows, then run this again." >&2
    exit 1
fi
echo "  (Secret values can't be read here. If they still hold the PLACEHOLDER values,"
echo "  every workflow stops with 'Repository secret(s) not set up'. Replace them first.)"

echo "== Workflows on the default branch"
branch="$(gh repo view "$repo" --json defaultBranchRef --jq .defaultBranchRef.name)"
for wf in sdd-intake assess-intake sdd-spec-review sdd-review-triage sdd-dashboard; do
    if ! gh api "repos/$repo/contents/.github/workflows/$wf.lock.yml?ref=$branch" --silent 2>/dev/null; then
        echo "  .github/workflows/$wf.lock.yml isn't on $branch yet. Merge the agentic workflows first." >&2
        exit 1
    fi
    echo "  $wf.lock.yml"
done

echo "== Cutover: Copilot Automations replaced by these workflows"
api="agents/repos/$repo/automations"
if listing="$(gh api "$api" --paginate 2>/dev/null)"; then
    for name in "SDD intake" "Assess intake" "SDD spec-conformance review" "SDD review triage" "SDD daily dashboard"; do
        read -r id enabled < <(printf '%s' "$listing" | python3 -c '
import json, sys
name = sys.argv[1]
for item in json.load(sys.stdin).get("automations", []):
    if item["name"] == name:
        enabled = item.get("enabled", not item.get("disabled", False))
        print(item["id"], "true" if enabled else "false")
        break
else:
    print("", "false")
' "$name")
        if [ -z "$id" ]; then
            echo "  $name: not present"
            continue
        fi
        if [ "$name" = "SDD daily dashboard" ] && [ "$enabled" = true ]; then
            # Keep the daily digest running in its new home.
            gh variable set SDD_DASHBOARD --repo "$repo" --body on
            echo "  SDD_DASHBOARD=on (the Automation was enabled)"
        fi
        if [ "$delete" = true ]; then
            gh api -X DELETE "$api/$id" --silent
            echo "  $name: deleted"
        else
            gh api -X PATCH "$api/$id" -F enabled=false --silent
            echo "  $name: disabled"
        fi
    done
else
    echo "  Automations aren't available for $repo; nothing to cut over."
fi

echo "== Turn on"
gh variable set AGENTIC_WORKFLOWS --repo "$repo" --body on
echo "  AGENTIC_WORKFLOWS=on"
echo
echo "Done. Optional: set the repository variable SDD_DASHBOARD to 'on' for the daily dashboard."
if [ "$delete" = false ]; then
    echo "The Automations are disabled, not deleted. Once the workflows have run well, delete them with --delete-automations."
fi
