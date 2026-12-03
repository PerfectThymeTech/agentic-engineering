#!/usr/bin/env bash
# Create or update the repository's Copilot Automations from
# tooling/repo/automations/*.json. Automations aren't stored in Git, so these
# files are the source of truth that template users can replay. Safe to re-run.
#
# Usage: tooling/repo/sync-automations.sh [owner/repo]
# Requires: gh authenticated as a user with write access. Automations are
# available for private and internal repositories with the cloud agent enabled.
# Uses the Automations REST API (public preview).
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
repo="${1:-$(gh repo view --json nameWithOwner --jq .nameWithOwner)}"
api="agents/repos/$repo/automations"

existing="$(gh api "$api" --paginate)"

for file in "$here"/automations/*.json; do
    name="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["name"])' "$file")"
    id="$(printf '%s' "$existing" | python3 -c '
import json, sys
name = sys.argv[1]
for item in json.load(sys.stdin).get("automations", []):
    if item["name"] == name:
        print(item["id"])
        break
' "$name")"
    if [ -n "$id" ]; then
        # "type" is fixed at creation, and "enabled" is left as configured in the UI.
        python3 -c '
import json, sys
body = json.load(open(sys.argv[1], encoding="utf-8"))
body.pop("type", None)
body.pop("enabled", None)
json.dump(body, sys.stdout)
' "$file" | gh api -X PATCH "$api/$id" --input - >/dev/null
        echo "updated  $name ($id)"
    else
        gh api -X POST "$api" --input "$file" --jq '"created  \(.name) (\(.id))"'
    fi
done
