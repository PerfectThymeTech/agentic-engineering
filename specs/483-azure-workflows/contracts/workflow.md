# Contract: what a project sets, and what it gets

## Settings in GitHub

| Setting | Value | If it is missing |
| --- | --- | --- |
| Repository variable `AZURE` | `on` | Everything is skipped |
| Environment `int`, only for `main` | Variables `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | The run stops and names it |
| Environment `preview-1`, only for `main` | The same three, for the identity of the place | *Not run* |

None of the values is a secret. The first deployment of `int` prints the client ID for
`preview-1`.

## Comment in the pull request

One comment by `github-actions[bot]`. The first line is stable, so an agent can look for it:

```markdown
**Azure preview: failed** for 0123456
```

The words after the colon are `passed`, `failed`, `not testable here` or `not run`. The commit
has seven characters. Below is one sentence that says what to do, and a link to the log.

## Scripts

| Command | Exit code 0 |
| --- | --- |
| `infra/deploy.sh empty <copy>` | The place is empty |
| `infra/deploy.sh app <copy> <image>` | Deployed, and the check passed |
| `infra/deploy.sh base` | The shared part is deployed |
| `python3 infra/check_stage.py <stage> [--identity <object ID>]` | Nothing is missing that it can see |

Compatibility: All of this is new, and nothing depends on it yet. The baseline of #476 loses the storage container and the permission for the state of a place. Nobody has deployed it, and Terraform would remove both in the next run. Projects that already copied `infra/` compare it with the new version, as the guide describes.
