#!/usr/bin/env bash
# Checks the Azure baseline and its scripts with stand-ins: no sign-in, nothing reaches Azure.
# Run it from anywhere. It needs Terraform in the version of base/versions.tf and
# Python 3.
set -euo pipefail
cd "$(dirname "$0")"

terraform fmt -check -diff -recursive .
if command -v shellcheck >/dev/null; then shellcheck ./*.sh; fi

if ! cmp base/stage.tf app/stage.tf; then
  echo "base/stage.tf and app/stage.tf must be identical: copy your change to the other layer." >&2
  exit 1
fi

for layer in base app; do
  # `-backend=false` leaves out Terraform's state in Azure.
  terraform -chdir="${layer}" init -backend=false -lockfile=readonly
  terraform -chdir="${layer}" validate
  for stage in int dev tst prd; do
    echo "== ${layer} with the settings of ${stage}"
    python3 - "stages/${stage}.tfvars.json" "${stage}" <<'PY'
import json
from pathlib import Path
import sys

filename, stage = sys.argv[1:]
try:
    settings = json.loads(Path(filename).read_text(encoding="utf-8"))
except (OSError, ValueError) as error:
    sys.exit(f"{filename}: cannot read settings: {error}")
if not isinstance(settings, dict) or settings.get("stage") != stage:
    sys.exit(f"{filename}: stage must be the same as the file name, {stage}.")
PY
    terraform -chdir="${layer}" test -var-file="../stages/${stage}.tfvars.json"
  done
done

python3 -m unittest discover -s example
python3 -m unittest discover -s . -p test_scripts.py
