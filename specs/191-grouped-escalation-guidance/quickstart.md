# Verify escalation guidance

From the repository root, use Python 3 and the existing standard-library
tests. Mock GitHub I/O, including the final post. No live comments, tokens
or workflow dispatches are needed. After implementation run:

```sh
python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py -v
python3 -m unittest discover -s tooling/tests -p test_gates.py -k NotifyTest -v
python3 -m unittest discover -s tooling/tests -p test_gates.py -k TriageSweepTest -v
```

Compare the captured waiting comments with the [contract](contracts/notice.md):

1. Use the fixed PR and three undecided threads with a published current
   view. Check the direct comment link precedes one list and that a reader
   can choose two IDs without selecting the third. No live code is copied.
2. Make one thread a verified handoff, then publish the corresponding
   view in the fixture. Check the original authors, labels and recheck
   instructions. Entries waiting on triage must not become new requests.
3. Change the head or an unselected thread after publication, remove or
   duplicate the index, or supply a claim or competing responses. Expect
   inline help, no grouped offer and one post. Repeat with failed reads,
   untrusted content and count-only input. Repeat the same waiting round
   with the prior marker: expect no second post.

For full validation use the Harness checks environment in
`.github/workflows/ci.yml` (including its dependency-review fixture, Go
and pinned `ACTIONLINT_REF`):

```sh
python3 -m unittest discover -s tooling/tests -v
python3 tooling/ci/check_action_pins.py
go run "github.com/rhysd/actionlint/cmd/actionlint@${ACTIONLINT_REF}" -color .github/workflows/sdd-gates.yml
git diff --check
```

Expect passing checks and no whitespace errors. Confirm that the only
workflow change is the existing blocked-user input on the notification
step and that `docs/process.md` matches all three examples.
