# Implementation Plan: Azure baseline, guide and Terraform, switched off

**Branch**: `marvinbuss-azure-baseline-design` | **Date**: 2026-12-30 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/476-azure-baseline/spec.md`

## Summary

One folder `infra/` with two small Terraform layers, one settings file per stage, a
very small example app and tests with mocked services. One guide, `docs/azure.md`.
One workflow checks the folder when it changes. Nothing signs in to Azure.

Rationale: Two layers, because the shared part of a stage changes rarely and only from `main`, while the app can exist several times on it. All permissions are in the base layer, so code from a pull request never needs the right to grant one. Everything else follows from the [findings](research.md).

## Technical Context

**Language/Version**: Terraform, pinned to one version; Python 3 (standard library
only) for the example app

**Primary Dependencies**: Terraform providers `azurerm` and `azapi`, pinned to exact
versions with lock files. `azapi` is only used for subnets (FR-004)

**Storage**: Terraform's state in Azure storage, later. The example app stores one
value in blob storage

**Testing**: `terraform test` with mocked providers; Python `unittest`

**Lint**: `terraform fmt -check`, `terraform validate`, actionlint (already in
*Harness checks*)

**Target Platform**: Azure Container Apps; CI on GitHub's Linux machines

**Constraints**: No sign-in, no secret, nothing for repositories without Azure

**Scale/Scope**: About 12 resources in the base layer without previews, at most 5 in
the app layer

Evidence: {"track": "high-risk", "reason": "intentChanged, interface, access, security", "required": ["spec", "ledger", "scope", "expected outcome", "acceptance scenarios", "plan", "rationale", "checks", "research", "data model", "quickstart", "contract", "compatibility", "impact", "rollout", "success and failure checks", "recovery", "tasks", "current scope"]}

## Constitution Check

*Checked before the research and again after the design.*

| Principle | Result |
| --- | --- |
| Specification Before Code | Issue #476 and this directory |
| Humans Own Intent and Decisions | A person answered all questions; no code before the approval |
| Test-First, Verifiable Acceptance | Each task starts with its test. What only Azure can prove is named as untested |
| One Issue, One Feature, One Branch, One Pull Request | Step 2 is #483. `.github/` and `REVIEW.md` change here because they are part of the feature |
| Separation of Duties | The usual reviews |
| Secure by Default | No stored password anywhere, pinned versions, smallest permissions |
| Simplicity and Traceability | Two layers, no modules, no own language. Rejected alternatives are below |

No violation.

## Project Structure

```text
docs/
└── azure.md                       # the guide
infra/
├── base/                          # once per stage
│   ├── versions.tf                # pinned versions, state in Azure
│   ├── stage.tf                   # settings, their checks, calculated names
│   ├── network.tf                 # three kinds of networks, security groups
│   ├── main.tf                    # environment, registry, logs, identity of the app
│   ├── previews.tf                # environment, rules and permissions for places
│   └── tests/
├── app/                           # once per copy
│   ├── versions.tf
│   ├── stage.tf                   # identical to the one in base/
│   ├── main.tf                    # app, check job, storage, private endpoint
│   └── tests/
├── stages/                        # int, dev, tst, prd
└── example/                       # Dockerfile, app.py, check.py, test_example.py
.github/workflows/
└── azure-check.yml                # only when infra/ changes
```

**Structure Decision**: One folder at the top, so that a project without Azure can
delete it together with the guide and the check.

## Design

- **Settings**: the [contract](contracts/settings.md). Each rule in it is a
  `validation` or `precondition` with a sentence that names the setting.
- **Network**: one `azapi` resource per new subnet, with security group and route
  table in the same request. With `existing-subnets`, the base layer creates none,
  and the guide lists the rules that the platform team has to set.
- **Environment**: internal unless `public` is `true`. It scales to zero. The settings
  refuse `public` together with previews, which could reach the app over the internet.
- **Fewer subnets**: with an empty `previews`, there are no places. Without
  `private_endpoints`, the storage of the example is reachable from outside, but only
  with a sign-in; the settings refuse that for `prd`.
- **Registry**: `Basic`, or `Premium` with a private endpoint in the subnet for them
  and without public access.
- **Previews**: one environment, subnet and pair of identities per entry in
  `previews`. Rules and permissions as in the [data model](data-model.md). The base layer
  reads the role from `preview_role_id` and stops if it allows more than the design.
- **App**: the image comes in by digest. The check is a job in the same environment
  that starts by hand, uses the same image and ends with success or failure.
- **CI**: `azure-check.yml` starts on pull requests and on `main` with
  `paths: infra/**`. Its own file isn't in the list, because an upgrade of the template
  brings it to repositories without `infra/`. It has only `contents: read`.

GitHub can't require a check that doesn't always run. So this one is visible in the
pull request but doesn't block the merge by itself. The guide shows how a project
that uses Azure adds the commands to its `Project checks`, which is required.

Dependabot isn't set up for `infra/`, because every repository would get its pull
requests (FR-011). The guide has the entries that a project with Azure copies.

Diagram: One Mermaid flowchart in `docs/azure.md`, as the spec's visual decision says.

Diagram index: The guide's row in the documentation table of `README.md`.

## High-risk evidence

Impact: New files, plus a section in `REVIEW.md`, a pointer in `docs/setup.md`, a row in `README.md` and an entry in `CHANGELOG.md`. A project that copies the baseline takes over its permissions and network rules, so a mistake there spreads. The complete permissions of a place are therefore checked as one list in a test.

Rollout: With the next release of the template. Existing repositories get the files with the upgrade and can delete them. Nothing starts until step 2 and the variable `AZURE` exist.

Success and failure checks: The check is green for all four settings files and all three kinds of networks. A test fails if a place gets another permission, a rule for previews disappears, or the two `stage.tf` differ. A pull request outside `infra/` shows no new run.

Recovery: Revert the merge or delete `infra/`, `docs/azure.md` and `azure-check.yml`. Nothing in Azure or in the settings of the repository has to be undone.

Checks: The commands in [quickstart.md](quickstart.md), run by `azure-check.yml`; *Harness checks* for the workflow file; `python3 .specify/extensions/agentic/scripts/python/gates.py check` for this directory.

## Rejected alternatives

| Alternative | Why not |
| --- | --- |
| Previews in the container environment of `int` | Saves about 22 USD a month, but unread code could call the apps of `int` and a connected company network |
| A new environment for each pull request | Needs a new network and new permissions each time |
| Going back to `main` instead of emptying the place | Leaves things behind ([research](research.md)) |
| Ready-made modules (Azure Verified Modules) | Many settings that nobody here needs; harder to read as an example. A project can still use them |
| One layer | The app of a pull request would then contain network and permissions |
| Bicep | Decided in the issue |
| Check as a job in `ci.yml` | Visible in every repository, also without Azure |
| Own program that reads Terraform code | Easy to trick; Terraform's own limits are stronger |

## Complexity Tracking

Nothing to justify.
