# Research: Azure workflows

Checked on 30 December 2026. It continues the
[outline in #476](../476-azure-baseline/research.md#step-2-the-workflows). Nothing was tested in
Azure.

## What changes against the outline

| Outline | Now | Why |
| --- | --- | --- |
| Three workflows and two programs | One workflow, two scripts | The first test needs less |
| A program refuses Terraform that starts programs, and a folder limits its providers | Terraform runs in a container | It may start programs, but finds nothing there (Q5) |
| The state of a place is in Azure and deleted after the round | It is a file that ends with the round | Emptying looks at Azure, not at the state. One uncertain point less: access to the storage |
| Build and publish are two jobs | One job | The build runs inside Docker, and the sign-in to GitHub's registry comes after it |
| `int` stops before deletions | It lists them | Made-up data only (Q2) |
| One own entry in the deployment list | GitHub's own entry | It names the newest commit of `main`. The job runs only if that is the deployed one |

## Checked facts

| Fact | How |
| --- | --- |
| A run started by `workflow_run` can read the caches of `main`, but not write them | [GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching#cache-access-for-low-trust-workflow-triggers) |
| It has the workflow file and the branch name of `main`. Environments compare this name with their rule, so *only `main`* works | [GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) |
| It adds no check to the pull request | Seen here: the runs of *SDD triage sweep* that started this way until 24 December belong to `main` |
| A proof from GitHub names the workflow file and its branch (`workflow_ref`), whoever requests it inside the job | [GitHub](https://docs.github.com/en/actions/reference/security/oidc#custom-claims-provided-by-github) |
| Terraform's Azure provider takes a ready-made proof (`ARM_OIDC_TOKEN`) | [HashiCorp](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/guides/service_principal_oidc). **Tested** with an invented proof: the provider hands it to Microsoft's sign-in, which refuses it |
| `queue: max` keeps all waiting jobs | In use in `sdd-conflicts.yml`. actionlint doesn't know it yet and needs an exception |
| `deployment: false` in an environment is valid | actionlint accepts it. Without it, each preview would appear in the deployment list with a wrong commit |
| A file `backend_override.tf` with `backend "local" {}` keeps the state of the app layer on the machine | **Tested** with Terraform 1.17.3 |
| `az acr import` accepts a user and password for other registries, and works for a closed registry | [Microsoft](https://learn.microsoft.com/azure/container-registry/container-registry-import-images) |
| `az containerapp job logs show` exists, but as a preview in an extension | [Microsoft](https://learn.microsoft.com/cli/azure/containerapp/job/logs) |

## For the first test in Azure

In this order, because each step needs the one before:

1. **Check of the stage:** does it find what is missing? Which error comes that it didn't
   announce?
2. **`int`, by hand:** does GitHub reach the storage for the state? Does `az acr import` accept
   GitHub's short-lived password? Are the roles and their condition enough? Is a proof that is
   valid for a few minutes enough for each Terraform command?
3. **Check of the app in `int`:** does the app reach its storage right after a deployment?
4. **Preview:** the same with the narrow roles. Then without the network rules for the ranges
   `100.100.…`; if that works, they go.
5. **Emptying:** does it finish, how long does it take, and can the same names be used again
   at once?
6. **Start by an agent:** does CI, and so the preview, start without a click after a push by
   Copilot? Does `pull_requests[0].head.sha` in the event name the newest commit? The API shows it
   for old runs, too. If the list is empty, no preview starts.
7. **Time:** how long does a round take from the push to the comment?

## Remaining risks

- **A sign-in of the place can stay valid for a while after the round.** Bad code could
  disturb the next round in the same place. It can't leave the place.
- **Code of a pull request sees one proof from GitHub at a time.** It is made for Azure and for
  the environment `preview-1`, and is valid for a few minutes. Nothing except this place may
  trust it.
- **Images stay** in GitHub's and Azure's registry. Deleting old ones comes later.
- **`int` and a preview can run at the same time.** If the merge changes the shared part of the
  place, that round can fail. The next one runs again.
- **A new round starts after each green CI,** also if the newest commit didn't change the app.
  Whether that costs too much time is a question for the first test.
