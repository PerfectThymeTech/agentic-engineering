# Quickstart: Checkpoint code review

Everything here is offline. Run it from the repository root.

```bash
python3 -m unittest discover -s tooling/tests -v
gh aw compile --validate --no-check-update   # gh-aw v1.4.8; then: git diff --exit-code
```

| Scenario | Expected result |
| --- | --- |
| Initial review | One readiness request; the spec-review fallback adds none |
| Five bookkeeping pushes, then a triage round | Two automatic requests in total |
| Duplicate finish or recovery events | `pending` or `covered`; no second request |
| Merge of `main`, or ledger counters and appended History only | SDD gates: covered |
| Late material edit, or an edit hidden in a merge commit | SDD gates fails and names the reviewed commit and files |
| Failed or dismissed Copilot review | Not coverage |
| Fourth automatic checkpoint | No request, one notice; a person's request still works |
| Clean review after red or cancelled SDD gates runs | Each such run rerun once, one per sweep, no push |

The live proof is a separate, authorized step: see
[Rollout and revert](plan.md#rollout-and-revert).
