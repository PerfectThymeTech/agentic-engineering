# Validating mediated saves

From the repository root, use Python 3 (`python` on Windows). No credentials,
live project, skill installation or network calls are needed for local tests.

```text
python -m unittest discover -s cowork/architecture-workbench/tests -p test_mediated.py -v
python cowork/architecture-workbench/tools/workbench.py mediated check
python cowork/architecture-workbench/tools/lint-artifacts.py --skills
python -m unittest discover -s cowork/architecture-workbench/tests
git diff --check
```

The check is deliberately nonzero on an unverified surface: expect an
unsupported status and a specific next action, not a draft or write.
The local suite must demonstrate a full synthetic onboarding and update,
rejection of changed, partial or stale evidence and safe restart. Confirm
that no fixture can produce a verified cloud result. Existing direct
and draft examples must still pass. See [contract](contracts/mediated.md).

For a separately authorized sample, compare the generated file and a
distinct original download with `mediated compare --source FILE --download FILE`.
Repeat after changing one byte in a disposable local copy. Matching bytes
are not evidence of the file's identity or revision.

For the live assessment, select only the approved account, private project
and standard Opus 5.5 on submission and resume. Do not install skills or
change access. Confirm actual connector operations and evidence transport
before any record action. Stop if version binding, conditional writes,
durable resume or independent review is missing. Never infer a committed
cycle from a sample. A future authorized live proof must include human
confirmation of the exact summary and independent verification after restart.
