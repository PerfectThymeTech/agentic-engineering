# Implementation Plan: Azure workflows, switched off

**Branch**: `marvinbuss-azure-workflows-design` | **Date**: 2026-12-30 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/483-azure-workflows/spec.md`

## Summary

One workflow, `azure.yml`, starts after CI. For a pull request it runs one round in the
preview place and reports there. For `main` it deploys `int`. Both use one script,
`infra/deploy.sh`. A second script, `infra/check_stage.py`, tells a person what is missing.

Rationale: Everything here is a guess until the first test in Azure. So the best design is the one with the fewest parts that still reaches this test. Unread code runs in a container with almost nothing in it, so own programs that inspect it are left out.

## What the first test needs

| Part of #483 | First test? | Why |
| --- | --- | --- |
| Check of a stage | **Yes** | It comes before everything else, and it is the list for the platform team |
| `int` after each merge | **Yes** | It creates the shared part, also the environment of the preview place |
| One round in a preview place, with its report | **Yes** | It is the goal, and it has the most open questions |
| Four results | **Yes** | They cost four sentences |
| Image used by digest | **Yes** | Nothing runs without an image. Its tag is the commit, so a later stage finds it |
| `int` stops before it deletes something | No | Only made-up data. A click would stop each repair during the first test (Q2) |
| An issue if `int` fails | No | GitHub marks the run red. Which failures an agent can repair isn't known yet |
| `dev` after `int` | No | The same job again. Its first run would only repeat the mistakes of `int` |
| `tst` and `prd`: start by hand, stored plan, approval | No | Needs a stage that works, and decisions by the people who approve |
| Signed images | No | They protect `tst` and `prd` |
| Several places at once | No | The settings already allow it. One place shows whether waiting is a problem |

**What comes later,** in #493 after the first test: `dev`, `tst` and `prd` are further
jobs in `azure.yml` that call the same `infra/deploy.sh`. Nothing built now is thrown away
for it:

- **Plan and approval.** The script plans into a file and applies exactly this file. The two
  halves can later run in two jobs, with the approval between them.
- **Which commit is healthy.** The job for `int` uses a GitHub environment, so the deployment
  list fills from the first day. `tst` can ask it.
- **Which image.** Each image has its commit as tag. A signature is one more step after the
  build, and one before the import.
- **More places.** The name of the place is a parameter of the script.

## Technical Context

**Language/Version**: GitHub Actions, Bash, Python 3 (standard library only), Terraform in
the pinned version of `infra/`

**Primary Dependencies**: Terraform's official image, pinned by digest; Azure CLI, Docker and
`jq` of GitHub's Linux machine

**Storage**: Terraform's state of `int` in the storage account from the settings. None in
Azure for previews

**Testing**: Python `unittest` with stand-ins for `az` and `terraform`; `terraform test` as
before

**Lint**: actionlint and ShellCheck

**Target Platform**: GitHub's Linux machines; Azure Container Apps; Azure Cloud Shell for the
check of a stage

**Constraints**: No sign-in to Azure in this feature, no secret, off by default

**Scale/Scope**: See the [table of sizes](#project-structure)

Evidence: {"track": "high-risk", "reason": "intentChanged, interface, data, access, security, destructive", "required": ["spec", "ledger", "scope", "expected outcome", "acceptance scenarios", "plan", "rationale", "checks", "research", "data model", "quickstart", "contract", "compatibility", "integrity", "transition", "impact", "rollout", "success and failure checks", "recovery", "tasks", "current scope"]}

## Constitution Check

*Checked before the research and again after the design.*

| Principle | Result |
| --- | --- |
| Specification Before Code | Issue #483 and this directory |
| Humans Own Intent and Decisions | A person answered P483a and approves the design; no code before |
| Test-First, Verifiable Acceptance | Each task starts with its test. What only Azure or a merged workflow can prove is named |
| One Issue, One Feature, One Branch, One Pull Request | The later part becomes its own issue. `.github/` changes here because it is part of the feature |
| Separation of Duties | The usual reviews |
| Secure by Default | Short-lived sign-in, least rights per job, environments only for `main` |
| Simplicity and Traceability | One workflow, two scripts. Rejected alternatives are below |

No violation.

## Project Structure

| File | Task | Lines, about |
| --- | --- | --- |
| `.github/workflows/azure.yml` | Decide, build, deploy, report | 195 |
| `infra/deploy.sh` | Sign in; empty a place; plan, import, apply and check a copy | 165 |
| `infra/check_stage.py` | What is missing in Azure? Reads only | 115 |
| `infra/test_scripts.py` | Tests of both scripts with stand-ins, one with the real container | 265 |
| `infra/base/`, `infra/app/`, `infra/check.sh`, `.github/actionlint.yaml` | Remove the state of the places; outputs; run the new tests; allow `queue: max` | -10 |
| `docs/azure.md`, `docs/versioning.md`, `CHANGELOG.md` | Turn on, read the result, what is untested | 90 |

**Structure Decision**: The workflow is in `.github/`, so an upgrade brings it. The scripts
are in `infra/`, because they belong to the Terraform that a project makes its own.

## Design

### Start

- `azure.yml` starts with `workflow_run` after CI, and by hand for `int`. GitHub takes the
  file from `main`, so a pull request can't change it.
- It goes on if `AZURE` is `on`, the run was green, came from `.github/workflows/ci.yml`, and
  its branch is in this repository. For `main`, the commit must still be the newest.
- **Runs replace each other** through `concurrency` of the workflow: one group per branch,
  where a newer commit cancels the older run, and one for `int`, where a running deployment
  ends first.
- **Which pull requests:** those that change `infra/app/` or the folder of the app, which is
  named once at the top of the workflow (`APP: infra/example`). If only other files in
  `infra/` change, the result is *not testable here*. Otherwise, nothing happens.

### Jobs and their rights

| Job | Code of the pull request | Rights |
| --- | --- | --- |
| `start` | No | Read. Finds the pull request; stops if an environment accepts more than `main` |
| `image` | Builds it, inside Docker | Write packages |
| `deploy`, for a pull request | Terraform, inside a container; the app in Azure | Sign in as the preview place, read |
| `deploy`, for `main` | - | Sign in as `int`, read |
| `report` | No | Write one comment |

- **`start`** checks every Azure environment that exists in GitHub, and the one that this run
  needs must exist. So `int` can run before `preview-1` is prepared.
- **`image`** says which step failed: a failed build is *failed*, a failed upload *not run*.
- **`deploy`** gets its GitHub environment only from the event of the CI run: a pull request
  can never get `int`. For previews, it has its own waiting line, `queue: max`, and ends after 45 minutes. When its turn
  comes, it first looks whether the pull request is still open.
- **`report`** gets only the name of the result, never text from the log. So a pull request
  can't put words into a comment of the workflow. It accepts exactly the four names and treats
  everything else as *not run*. The link leads to the log.

### `infra/deploy.sh`

- `empty <copy>`: list everything in the resource group of the place, delete it, repeat up to
  five times. If something is left, fail.
- `app <copy> <image>`: plan into a file, write the list of changes into the summary, import
  the image, apply this file, start the check, wait, show its log. The registry comes from the
  plan and must have the form of a registry name.
- `base`: the same for the shared part, without image and check.

In a preview, the script and the settings for emptying come from `main`, the Terraform and its
settings from the pull request. The state is a file on the machine and ends with the round.

### Terraform runs in a container

The Terraform of a pull request may start any program. So each Terraform command runs with
`docker run` in Terraform's official image. The container gets:

- the files, and a file from `main` that keeps the state local,
- the three values of the place, which are no secrets,
- one proof from GitHub for the sign-in, made for this command, for Azure only, and valid for a
  few minutes.

While it runs, GitHub ignores commands in its output (`::stop-commands::`), so a program can't
give the runner orders. It doesn't get GitHub's token or the right to request more proofs. A folder that is a link to another
place of the machine is refused, because the container would get those files. With that right, a program
could get a proof that names `azure.yml` on `main`, and sign images with it later. Everything
else stays outside, with the script from `main`: emptying, importing, checking the app, naming
the result.

`int` uses the same way, although its code is reviewed. One way is less to test than two.

A filter for programs would be own code that is easy to trick (Q5).

### `infra/check_stage.py`

`python3 infra/check_stage.py int --identity <object ID>`, for example in Azure Cloud Shell.
It asks `az` and prints one line per point: resource groups, registered services, storage for
the state, the network or given subnets with their delegation, DNS zones, the narrow role, the
roles of the stage's identity. It ends with what it can't see: free address ranges, size and
rules of given subnets, rules of the company, outgoing traffic, and whether GitHub reaches the
storage. Azure reports most of these clearly itself (Q9).

### The agent

The guide has one line for *This project's working rules*: after a push that changes the app
and a green CI, wait up to 20 minutes for the comment for this commit; repair only *failed*
(Q3). It costs time in the session, so the guide offers it only for projects that want the
result before the pull request is ready.

Diagram: The flowchart in `docs/azure.md` stays; the text above it says what exists now.

Diagram index: The guide's row in the documentation table of `README.md` exists already.

## High-risk evidence

Impact: One new workflow for all repositories, off by default. New files in `infra/`, which an upgrade doesn't bring. The baseline loses one container and one permission per place. A mistake in the conditions could start runs in repositories without Azure, so `AZURE` is part of the first job, and all others need it.

Rollout: With the next release of the template, off. A project turns it on in the order of the guide: check of the stage, environment `int`, first deployment by hand, environment `preview-1`, first pull request.

Success and failure checks: The tests of the scripts pass, and actionlint accepts the workflow. After the merge, a CI run is followed by one skipped run and no new check. In Azure, later: the questions in [research.md](research.md#for-the-first-test-in-azure).

Recovery: Set `AZURE` to `off`. A running round ends or is cancelled. What is left in a place is deleted by hand in its resource group, which holds nothing else. For `int`, revert the merge; the next run deploys the state before.

Checks: The commands in [quickstart.md](quickstart.md); *Azure baseline* and *Harness checks* run them.

## Rejected alternatives

| Alternative | Why not |
| --- | --- |
| Three workflows, as in the first outline | One file shows the whole way. More stages can still be split later |
| Start with `pull_request` | Shows a skipped check in each pull request, and a pull request could change its own waiting line |
| A program that reads plans | `jq` lists the changes in a few lines. The container protects better than a filter |
| Terraform directly on GitHub's machine | A program could request proofs in the name of `azure.yml` on `main` |
| Terraform's state of a preview in Azure | Needs a container, a permission and network access from GitHub, only to be deleted after minutes |
| Text of the log in the comment | Unread code could write into a comment that other workflows trust |
| Push directly into the Azure registry | Doesn't work with a registry that is closed to the internet |
| The agent signs in to Azure | Decided by the user: sessions would change the same place without coordination |

## Complexity Tracking

Nothing to justify.
