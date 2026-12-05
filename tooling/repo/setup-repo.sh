#!/usr/bin/env bash
# Configure a GitHub repository for the agentic SDD process. Safe to re-run.
#
# Usage: tooling/repo/setup-repo.sh [owner/repo]
#
# Applies: labels, merge settings, Actions workflow permissions (and, for public
# repositories, approval for outside collaborators' workflow runs), Copilot
# code review settings, and the default-branch ruleset (when the plan allows
# it). Prints the settings that can only be changed in the web UI.
# Requires: gh (authenticated as a repository admin).
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
repo="${1:-$(gh repo view --json nameWithOwner --jq .nameWithOwner)}"
manual=()

warn() { echo "  ! $*" >&2; }

echo "Configuring $repo"

echo "== Labels"
while IFS='|' read -r name color description; do
    case "$name" in ''|'#'*) continue ;; esac
    gh label create "$name" --repo "$repo" --color "$color" --description "$description" --force >/dev/null
    echo "  $name"
done < "$here/labels.txt"

echo "== Merge settings (squash only, delete merged branches)"
gh repo edit "$repo" \
    --enable-squash-merge --enable-merge-commit=false --enable-rebase-merge=false \
    --delete-branch-on-merge --allow-update-branch >/dev/null
gh api -X PATCH "repos/$repo" \
    -f squash_merge_commit_title=PR_TITLE -f squash_merge_commit_message=PR_BODY >/dev/null

echo "== Actions: read-only default token; allow workflows to open pull requests"
gh api -X PUT "repos/$repo/actions/permissions/workflow" \
    -f default_workflow_permissions=read -F can_approve_pull_request_reviews=true

echo "== Actions: require approval for workflow runs from all outside collaborators"
if gh api -X PUT "repos/$repo/actions/permissions/fork-pr-contributor-approval" \
    -f approval_policy=all_external_contributors >/dev/null 2>&1; then
    echo "  set"
else
    echo "  skipped (applies to public repositories only)"
fi

echo "== Copilot code review: use repository instructions"
if ! gh api -X PATCH "repos/$repo/copilot/code-review/settings" -F custom_instructions_enabled=true >/dev/null 2>&1; then
    warn "could not update Copilot code review settings (needs Copilot code review on this repository)"
    manual+=("Settings > Copilot > Code review: turn on 'Use custom instructions when reviewing pull requests'.")
fi

echo "== Default-branch ruleset"
ruleset_file="$here/rulesets/main.json"
ruleset_name="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["name"])' "$ruleset_file")"
if existing="$(gh api "repos/$repo/rulesets" 2>/dev/null)"; then
    id="$(printf '%s' "$existing" | python3 -c 'import json,sys; n=sys.argv[1]; print(next((str(r["id"]) for r in json.load(sys.stdin) if r["name"]==n), ""))' "$ruleset_name")"
    if [ -n "$id" ]; then
        gh api -X PUT "repos/$repo/rulesets/$id" --input "$ruleset_file" >/dev/null
        echo "  updated '$ruleset_name' ($id)"
    else
        gh api -X POST "repos/$repo/rulesets" --input "$ruleset_file" >/dev/null
        echo "  created '$ruleset_name'"
    fi
else
    warn "rulesets are not available for this repository on its current plan"
    manual+=("Rulesets need a public repository or GitHub Pro/Team for private ones. After upgrading, re-run this script to require the 'SDD gates', 'Harness checks', and 'Project checks' checks, resolved review threads, squash merges, and automatic Copilot code review on the default branch.")
    manual+=("Until then, request Copilot code review on each pull request (Reviewers > Copilot, or: gh pr edit <n> --add-reviewer @copilot). The SDD spec-conformance review workflow also requests it.")
fi

manual+=("Settings > Copilot > Cloud agent: turn off 'Require approval for workflow runs' on Copilot pull requests so the 'SDD gates' and 'CI' checks run without a manual click. Keep it on if outside collaborators can trigger the agent. Copilot code review's events stay held either way; the SDD triage sweep starts review triage for them.")
manual+=("Settings > Copilot > Cloud agent > Internet access: add any package registries that your stack needs to the firewall allowlist.")
manual+=("Secrets: create COPILOT_GITHUB_TOKEN and GH_AW_AGENT_TOKEN (fine-grained PATs, see docs/setup.md#secrets-for-the-agentic-workflows), then run tooling/repo/enable-agentic-workflows.sh to turn the agentic workflows on. Set the variable SDD_DASHBOARD=on for the daily dashboard.")
manual+=("GitHub Mobile: turn on notifications for Copilot sessions, and save the issue filter 'is:open label:sdd:needs-input' to see what is waiting on you.")

echo
echo "== Manual steps (web UI only)"
for step in "${manual[@]}"; do
    echo "  - $step"
done
