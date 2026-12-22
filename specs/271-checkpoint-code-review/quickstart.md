# Quickstart: Checkpoint code review

Everything here is offline. Run it from the repository root.

```bash
python3 -m unittest discover -s tooling/tests -v
gh aw compile --validate --no-check-update   # gh-aw v1.4.8; then: git diff --exit-code
```

| Scenario | Expected result |
| --- | --- |
| Initial review | One readiness request; the readiness guard drops the spec-review fallback's if one is pending or a review exists |
| Initial review without a native request | The spec-review fallback requests one |
| Five bookkeeping pushes, then a triage round | Two automatic requests in total |
| Duplicate finish or recovery events | `pending` or `covered`; no second request |
| Merge of `main`, or ledger counters and appended History only | SDD gates: covered |
| Late material edit, or an edit hidden in a merge commit | SDD gates fails and names the reviewed commit and files |
| Failed or dismissed Copilot review | Not coverage |
| Fourth automatic checkpoint | No request, one notice; a person's request still works |
| Clean review after red or cancelled SDD gates runs | Each such run rerun once, one per sweep, no push |
| Older clean review, newer Copilot change request | SDD gates fails until a Copilot approval or a dismissal |
| Checkpoint during a Copilot change request: unchanged, ledger-only or uncomparable head | `blocked`; no request, slot or notice; SDD gates still fails |
| Checkpoint during a Copilot change request after a material repair | One request, subject to `pending`, `covered` and the budget; SDD gates fails until a Copilot approval or a dismissal |
| Later error review after a clean one | The clean one still covers an unchanged head |
| Ledger-only triage round on an uncovered head | `bookkeeping`; no request; SDD gates still fails |
| Push by someone else before triage requests | `moved`; no request |
| Triage finish and CI recovery at the same time | One at a time in `sdd-code-review-pr-<N>`; at most one request or notice |
| Clean review on a ready fork pull request | Its failed SDD gates run reruns if it is proven to be its own; no triage, wait or recovery |
| Copilot change request after SDD gates passed, also on a fork | The newest run reruns once and fails; later sweeps rerun nothing |
| That change request is dismissed | The failed run reruns once |
| Change request on a fork whose run may belong to another pull request | No rerun; the log asks a person to rerun it |
| Head moved after CI recovery verified it | `moved`; no request or notice |
| Automatic request whose review of this head failed | `attempted`; not repeated, not coverage |

The live proof is a separate, authorized step: see
[Rollout and revert](plan.md#rollout-and-revert).
