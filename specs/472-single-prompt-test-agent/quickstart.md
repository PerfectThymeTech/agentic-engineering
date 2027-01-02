# Quickstart: One prompt per upload, test agent only, and a cycle that goes on

From `cowork/architecture-workbench/tests`:

```powershell
python -B -W ignore -m unittest test_test_projects test_review_fixes test_save_block test_direct_upload
```

Live test after the next build is installed, with synthetic data only:

1. Create a test project from an example and give your own name when Cowork
   asks who starts. The cycle, the approvals and the PC block name "Test agent".
   An access file that is written by hand names "Test agent", too.
2. Upload a finished cycle late in the conversation. One prompt lists all files.
3. Before you run the block, send a new note. Cowork says what is repeated and
   which uploaded folder to delete, and asks for the approval once. The approval
   for documentation isn't asked again.
4. Run the block for the new upload. The cycle has the same number, and the
   summary has the right number of questions asked live.
5. Open every page of the cycle. Each says once that it is a test.
