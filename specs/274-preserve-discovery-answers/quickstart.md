# Offline validation

Use Python 3 from the repository root. All records are synthetic and live in a
temporary folder outside sync. "Synced" cases point the `OneDrive` environment
variable at a temporary folder. Do not install skills or open a real record.

```powershell
$wb = 'cowork\architecture-workbench'
python -m unittest discover -s "$wb\tests" -p test_discovery_answers.py -v
python -m unittest discover -s "$wb\tests" -p test_research_saves.py -v
python -m unittest discover -s "$wb\tests"
python "$wb\tests\run-golden.py" list
$golden = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
python "$wb\tests\run-golden.py" prepare sparse-first-call --to $golden --stage onboarded
python "$wb\tools\validate-schemas.py" --self-check
python "$wb\tools\lint-artifacts.py" --skills
$out = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
python "$wb\tools\package-skills.py" --layout both --out $out
```

| Exercise | Expected result |
| --- | --- |
| Answer two rounds as a person, with one Skip, one deferral, one partial, one delegated and one scripted response. Prepare the brief. | Each current answer appears once with full attribution. The delegated and scripted ones are labelled proposals and still open. Nothing else is unblocked. |
| Confirm a proposal as a person, then refresh. | It moves to the answers. Authored text has the same bytes. |
| On a test record, give a scripted CP6 choice 2 for a blocking finding, show the same card again and answer it as a person. | The scripted response leaves the card open, the finding unchanged and no approval. The person answers the same card without a reopen, and only that answer records a disposition. |
| Change an answer without refreshing. | The brief is reported as out of date before a save. |
| Answer with markup, a link, a generated-block marker and an instruction. | Plain text in the brief; block boundaries are intact. |
| Read a record with older answers. | "Response source unknown"; no file is rewritten. |
| Prepare source and research cards, including untitled, private, token-bearing and malformed addresses. | Safe title and address appear before the choices in every format. Unsafe addresses never appear and cannot be included. |
| Open a test record by its own location, another location, another ID and a local-only location. Open a real record in personal storage. | Only the first succeeds, labelled as a test. The others name the mismatch. |
| Start in a synced folder with no confirmation, No, an expired Yes, another person, record or location, and a valid Yes. | Only the valid Yes starts. Every file is unchanged after a refusal. |
| Repeat with a lock owner, pending verification and recovery. | Existing rules apply even with a valid Yes. |
| Complete a save, then start again within the hour. | The question is asked again before the next cycle. |
| Start a test record outside sync. | No confirmation is needed. |
| Pack, show and apply a set with sources, findings, a new question, answers, a proposal and open items. | The summary lists every finding with its source and every answer with its status. One confirmation. All fields match. No decision, review or save approval exists. |
| Alter, truncate, repeat, contradict, age or redirect a set, or fail a file replacement. | The working copy is unchanged and the reason is stated. |
| Compare save choices for a writable folder, a link, a read-only copy and file tools. | Each is named separately. The synced desktop handoff is recommended. No upload is called a save. |
| Combine an empty task folder with a connector that created matching files, manifest last. | The connector is not reported as unavailable, the folder is not reported as writable and a cycle save stays unsupported. |

Extract all 13 role archives and the single fallback into separate folders.
Run `python scripts\workbench.py build-info` in each and compare the build ID,
schema fingerprint and role versions. Run the full journey with one helper
from each layout: answer, brief, transfer, review, named save and reopening
as a second participant. Interrupt one save and confirm the existing recovery.

Record results in the ledger. List the live-only observations from
[research](research.md#limits-that-only-a-live-session-can-settle) as
unverified.
