# Validate batch acknowledgments

Run from the repository root on Linux with Python 3, Git and the existing
workflow tools. These are acceptance checks for implementation, not a
claim that the new fixtures already exist. Use recorded events, simulated
GitHub responses and a temporary Git repository; no live comments, tokens,
model calls or branch pushes are needed.

```sh
python3 -m unittest -v tooling.tests.test_triage_decisions tooling.tests.test_gates.TriageWorkflowTest
python3 -m unittest -v tooling.tests.test_pr_state.StatusBlockTest
```

Check the [publication contract](contracts/publication.md) against the
fixture trace, including the workflow step and actual write boundaries:

1. Run grouped `resolve` and six inline `apply` rechecks separately. For
   each expect six attributed replies, six subsequent resolutions, six
   verified fixes, zero model requests and zero branch pushes. A reasoned
   rejection adds a dismissal only. Remove one prior verdict but keep a
   green job: five replies precede normal verification of only the sixth.
2. For inline work, confirm the index binding before the first thread write.
   Interrupt after saving it, refresh the index and retry. Missing, altered
   or wrong-head bindings must block without rewriting the original head.
   With an intact binding, recheck the author's access and original decision.
   Stop before and after a reply, lose its response, then fail resolution.
   Check pending state and gate counts. Replay automatically and manually
   on the same head: exactly one confirmed reply and resolution per open
   thread in total. An additional replay makes no thread writes.
3. Change head, decision, access, unselected context or writer between
   writes. Confirm no stale write and no transfer of credit. Check forged
   evidence, closed threads, ties, partial reads, 30+1 overflow and a second
   writer against the same index and merge blockers.
4. Replay the [#216 collision](research.md#which-changes-belong-in-git)
   with two edits to the same ledger lines. Show the control conflict,
   then no attempted triage push, an intact author edit and visible stale
   work. Test an ordinary model round with no changes and a genuine fix
   with a required ledger entry in the same commit.

After focused tests, use the gh-aw version pinned by `.github/workflows/ci.yml`:

```sh
gh aw compile --validate --no-check-update
python3 tooling/ci/check_action_pins.py
python3 -m unittest discover -s tooling/tests -v
git diff --check
```

Inspect the generated workflow for unchanged permissions, activation,
guard ordering and cleanup. Record results in ledger history or the PR.
