# Quickstart: check the Azure workflows

No Azure access and no secret is needed. You need Terraform in the version from
`infra/base/versions.tf`, Python 3, Bash and Go. One test needs Docker; without it, only CI runs
this test.

```bash
bash infra/check.sh
go run github.com/rhysd/actionlint/cmd/actionlint@v1.7.12 .github/workflows/azure.yml
```

| Check | Expected result |
| --- | --- |
| Both commands | Exit code 0, no sign-in |
| Merge with `AZURE` unset | One skipped run of *Azure* after CI, no new check in pull requests |
| Read *Turn it on* in `docs/azure.md` | You know each step for the first test, and who does it |
