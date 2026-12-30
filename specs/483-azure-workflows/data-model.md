# Data model: Azure workflows

No application data. This names what a round leaves behind, and who may do what.

## A round

| State | Next |
| --- | --- |
| Waiting | Running, when the place is free. Ends without a report if a newer commit is green or the pull request is closed |
| Running | One of the results below. Ends without a report if a newer commit is green |

| Result | When | Work for the agent |
| --- | --- | --- |
| **Passed** | Deployed, and the check of the app ended with success | No |
| **Failed** | The image can't be built, Terraform refuses the plan, the deployment fails, or the check fails | **Yes** |
| **Not testable here** | Only the shared part, settings or scripts in `infra/` changed | No |
| **Not run** | A GitHub environment, the sign-in, emptying (before or after the round) or the image import failed | No, a person looks at the log |

If a pull request changes the app and the shared part, the round runs with the shared part of
`main`. The guide says so.

## What is stored where

| What | Where | Until |
| --- | --- | --- |
| Terraform's state of `int` | Storage account of the stage, container `state`, one file per layer | Always |
| Terraform's state of a round | File on GitHub's machine | End of the job |
| Image | GitHub's registry, with the commit as tag; a copy in the registry of `int` | Not deleted yet |
| Result | One comment in the pull request, replaced by each round | Always |
| What runs in `int` | GitHub's deployment list | Always |

## Who may do what

| Identity | Used by | Rights |
| --- | --- | --- |
| Stage `int` | Job `deploy` for `main`, only from `main` | As in the guide, unchanged |
| Preview place | Job `deploy` for a pull request, only from `main` | As in the guide, **without** the storage for its state |
| Terraform of a pull request | The container in `deploy` | Its files, and one short-lived proof for the sign-in of the place |
| GitHub's token in `image` | After the build | Write packages |
| GitHub's token in `report` | No code of the pull request | Write comments |
| GitHub's token elsewhere | - | Read |
| A person | `check_stage.py` | Their own sign-in; reads only |

**What protects Azure:** the GitHub environments accept only `main`, the identity of a place can
do nothing outside it, and code of a pull request runs only inside containers. A green CI proves nothing about safety, because a pull request
can change its own CI.

## Data that is deleted

Integrity: Emptying uses one resource group, the one of the place in the settings of `main`. The settings already refuse a group that is also used for the shared part or the app of `int`, and the identity of the place has no rights in any other group. So a mistake can't reach the data of `int`.

Transition: There is nothing to move. Nobody has deployed the baseline, and each round starts with an empty place.
