# Synthetic validation

Use Python 3 from the repository root and a fresh temporary package output
outside the checkout. Do not install skills or use a real shared folder.

```powershell
$wb = 'cowork\architecture-workbench'
python -m unittest discover -s "$wb\tests" -p test_research_saves.py -v
python -m unittest discover -s "$wb\tests"
python "$wb\tools\validate-schemas.py" --self-check
python "$wb\tools\lint-artifacts.py" --skills
$out = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
python "$wb\tools\package-skills.py" --layout both --out $out
```

1. Check the tests open an exact synthetic destination and reject mismatches.
   Start a real discovery cycle with one sentence and no manufactured
   components. Record authorized public evidence and leave tenant behavior
   unverified. Confirm no sensitive fixture terms in proposed public queries.
2. Answer five technical questions, resume at the boundary, continue, then
   stop. Check the pending card, counts, owner and evidence after reopening.
   Repeat with a ten-question round, an early stop and an empty queue.
3. Prepare the provisional brief, use synthetic review receipts without
   supplying a fake diagram, preflight the single handoff, import it, show
   the summary and perform the named synthetic local commit. Check bytes and
   manifest order. Reopen as a second operator in a fresh session. Alter a
   target item in a separate run: the final marker must not advance.
4. Check 13 role archives and a single-skill fallback. Extract each into
   a separate temporary directory. Run `python scripts\workbench.py build-info`
   there; compare build IDs, role versions, research references and schema
   bundle. The combined transport archive is not directly installable.

Synthetic review fixtures do not validate live reviewer independence, search
availability, Cowork controls, actual permissions or SharePoint propagation.
