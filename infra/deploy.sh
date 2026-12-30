#!/usr/bin/env bash
# Deploys to a stage or to a preview place. The workflow azure.yml calls it.
#   deploy.sh sign_in                    signs in as the identity of the stage or the place
#   deploy.sh build <folder> <image>     builds the image of the app from a folder in SOURCE
#   deploy.sh base                       deploys the shared part of the stage
#   deploy.sh app <copy> <image>         deploys the app and checks it; <copy> is app or preview-1
#   deploy.sh empty <copy>               deletes everything in a preview place
# SOURCE is the checkout with the code to deploy, for a preview that of the pull request.
# This script and the settings for emptying always come from its own checkout, main.
set -euo pipefail

TERRAFORM="hashicorp/terraform:1.17.3@sha256:6d6999dfef9c3b8c2e2b34bd13cd8c5f856b17565933d505c62add4893891a0f"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
stage="${STAGE:-int}"
source="${SOURCE:-${here}/..}"
temp="$(mktemp -d)"
trap 'rm -rf "${temp}"' EXIT

setting() { jq -er "$1" "${here}/stages/${stage}.tfvars.json"; }

group_of() {
  if [[ "$1" == app ]]; then setting .resource_groups.app; else setting ".previews[${1#preview-} - 1].resource_group"; fi
}

result() { echo "result=$1" >>"${GITHUB_OUTPUT:-/dev/null}"; }

# GitHub reads lines such as "::add-mask::" in the log as commands. Code of a pull request
# can write such lines, so commands are off while it runs. Both outputs are one stream,
# because otherwise their order isn't certain.
untrusted() {
  local word code=0
  word="$(openssl rand -hex 16)"
  echo "::stop-commands::${word}"
  "$@" 2>&1 || code=$?
  printf '\n::%s::\n' "${word}"
  return "${code}"
}

# The path of a folder in SOURCE. A pull request could make it a link to other files of this
# machine, for example to the sign-in of az, and a container would then get those.
folder() {
  local root path
  root="$(realpath -e "${source}")" path="$(realpath -e "${source}/$1")"
  [[ "${path}" == "${root}"/* ]] || { echo "$1 must not be a link to another place." >&2; return 1; }
  echo "${path}"
}

# Terraform may start programs. In this container, they find the files, the names of the
# identity, and one proof for its sign-in: no token of GitHub and no right to request more.
container() {
  local files
  files="$(folder infra)" || return # "set -e" is off inside untrusted
  docker run --rm --user "$(id -u):$(id -g)" --env HOME=/tmp --volume "${files}:/infra" "${mounts[@]}" --workdir "/infra/${layer}" \
    --env ARM_USE_OIDC=true --env ARM_OIDC_TOKEN --env ARM_CLIENT_ID --env ARM_TENANT_ID --env ARM_SUBSCRIPTION_ID \
    "${TERRAFORM}" "$@"
}

# GitHub's proof for the sign-in. It is valid for a few minutes, so each command gets a new one.
get_proof() {
  ARM_OIDC_TOKEN="$(curl --fail --silent --show-error --retry 3 --header "Authorization: bearer ${ACTIONS_ID_TOKEN_REQUEST_TOKEN}" \
    "${ACTIONS_ID_TOKEN_REQUEST_URL}&audience=api://AzureADTokenExchange" | jq -er .value)"
  echo "::add-mask::${ARM_OIDC_TOKEN}"
  export ARM_OIDC_TOKEN
}

terraform() {
  get_proof
  untrusted container "$@"
}

sign_in() {
  get_proof
  az login --service-principal --username "${ARM_CLIENT_ID}" --tenant "${ARM_TENANT_ID}" --federated-token "${ARM_OIDC_TOKEN}" --output none
  az account set --subscription "${ARM_SUBSCRIPTION_ID}"
}

# plan <layer> <copy> <more arguments>: plans into a file and lists the changes. Exactly
# this file is applied later.
plan() {
  layer="$1"
  local copy="$2" state=()
  shift 2
  mounts=()
  if [[ "${copy}" == app ]]; then
    state=("-backend-config=storage_account_name=$(setting .state_account)" -backend-config=container_name=state "-backend-config=key=${layer}.tfstate")
  else
    printf 'terraform {\n  backend "local" {}\n}\n' >"${temp}/local.tf" # the state ends with the round
    mounts=(--volume "${temp}/local.tf:/infra/${layer}/backend_override.tf:ro")
  fi
  terraform init -input=false -lockfile=readonly "${state[@]}"
  terraform plan -input=false -out=tfplan "-var-file=../stages/${stage}.tfvars.json" "$@"
  container show -json tfplan >"${temp}/plan.json" 2>/dev/null
  {
    printf '### What changes in %s: %s\n\n' "${copy}" "${layer}"
    jq -r '.resource_changes[]? | .address as $address | .change.actions
      | select(. != ["no-op"] and . != ["read"])
      | (if length > 1 then "**replace**" elif . == ["delete"] then "**delete**" else .[0] end) + ": `\($address)`"
      | "- " + .' "${temp}/plan.json"
  } >>"${GITHUB_STEP_SUMMARY:-/dev/stdout}"
}

base() {
  az storage container create --account-name "$(setting .state_account)" --name state --auth-mode login --output none
  plan base app
  terraform apply -input=false tfplan
  terraform output preview_client_ids
}

app() {
  local copy="$1" image="$2" registry
  result failed
  plan app "${copy}" -var "copy=${copy}" -var "image_digest=${image#*@}"
  registry="$(jq -r '.planned_values.outputs.registry.value // ""' "${temp}/plan.json")"
  [[ "${registry}" =~ ^[a-z0-9]{5,50}$ ]] || { echo "The plan names no registry." >&2; return 1; }
  result "not run"
  az acr import --name "${registry}" --source "${image}" --repository app --username "${GITHUB_ACTOR}" --password "${GITHUB_TOKEN}"
  result failed
  terraform apply -input=false tfplan
  check "${copy}"
  result passed
}

# The check is a job next to the app (infra/app/main.tf).
check() {
  local target job execution status
  target="$(group_of "$1")"
  job="caj-$(setting .name)-${stage}-$1"
  execution="$(az containerapp job start --resource-group "${target}" --name "${job}" --query name --output tsv)"
  for _ in {1..60}; do
    status="$(az containerapp job execution show --resource-group "${target}" --name "${job}" \
      --job-execution-name "${execution}" --query properties.status --output tsv)"
    case "${status}" in Succeeded) return 0 ;; Failed | Stopped | Degraded) break ;; esac
    sleep 10
  done
  echo "The check of the app ended with: ${status}. The logs of the check and of the app:"
  untrusted az containerapp job logs show --resource-group "${target}" --name "${job}" --execution "${execution}" \
    --container check --format text --tail 100 || true
  untrusted az containerapp logs show --resource-group "${target}" --name "ca-${job#caj-}" --format text --tail 100 || true
  return 1
}

# Looks at Azure and not at Terraform's state: code of a pull request can remove
# something from the state without deleting it. If it fails, a person has to look: "not run".
empty() {
  local target left
  [[ "$1" == preview-* ]] || { echo "Only a preview place can be emptied." >&2; return 1; }
  result "not run"
  target="$(group_of "$1")"
  for attempt in {1..6}; do
    left="$(az resource list --resource-group "${target}" --query '[].id' --output tsv)"
    if [[ -z "${left}" ]]; then result ""; return 0; fi
    if ((attempt == 6)); then break; fi
    mapfile -t left <<<"${left}"
    az resource delete --ids "${left[@]}" --output none || true
    sleep 20
  done
  echo "The place $1 can't be emptied. These resources are left in ${target}:" "${left[@]}" >&2
  return 1
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  case "${1:-}" in
    build) context="$(folder "$2")"; untrusted docker build --tag "$3" "${context}" ;;
    sign_in | base | app | empty) "$@" ;;
    *) sed -n '2,/^set/s/^# \{0,1\}//p' "$0" >&2; exit 2 ;;
  esac
fi
