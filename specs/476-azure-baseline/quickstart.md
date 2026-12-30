# Quickstart: check the Azure baseline

No Azure access and no secret is needed. You need Terraform in the version from
`infra/base/versions.tf` and Python 3.

```bash
terraform fmt -check -recursive infra
cmp infra/base/stage.tf infra/app/stage.tf
for layer in base app; do
  terraform -chdir=infra/$layer init -backend=false
  terraform -chdir=infra/$layer validate
  for stage in int dev tst prd; do
    terraform -chdir=infra/$layer test -var-file=../stages/$stage.tfvars.json
  done
done
python3 -m unittest discover -s infra/example
```

| Check | Expected result |
| --- | --- |
| All commands | Exit code 0, no sign-in, less than five minutes |
| Change `network.mode` in a settings file without the matching settings | The test stops with a sentence that names the setting |
| Pull request that doesn't touch `infra/`, after the merge | No run of *Azure baseline check* |
| Pull request that touches `infra/` | One run of *Azure baseline check* |
| Read `docs/azure.md` | You can write the request to the platform team from its table |
