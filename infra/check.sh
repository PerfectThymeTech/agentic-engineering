#!/usr/bin/env bash
# Checks the Azure baseline with mocked services: no sign-in, nothing reaches Azure.
# Run it from anywhere. It needs Terraform in the version of base/versions.tf and
# Python 3.
set -euo pipefail
cd "$(dirname "$0")"

terraform fmt -check -diff -recursive .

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
    if ! grep -Eq "^  \"stage\": \"${stage}\",?$" "stages/${stage}.tfvars.json"; then
      echo "stages/${stage}.tfvars.json: stage must be the same as the file name, ${stage}." >&2
      exit 1
    fi
    terraform -chdir="${layer}" test -var-file="../stages/${stage}.tfvars.json"
  done
done

python3 -m unittest discover -s example
