# PR metadata decisions

1. **Render in the existing gate step.** `tooling/ci/status_block.py` already
   supplies absolute head links, asks `auto_continue` for guidance and
   replaces a marked region. `gates.py` provides both structured status
   (including task counts and pauses) and the detailed table. An open
   question's round may be ahead of the completed ledger count. Prefer it
   when it applies. Do not parse rendered Markdown to infer the phase.
   A separate workflow would duplicate state, triggers and write access.
2. **Use head-bound evidence, not copied outcomes.** GitHub's
   [checks for a Git reference](https://docs.github.com/en/rest/checks/runs#list-check-runs-for-a-git-reference)
   supply `head_sha` and `html_url` (also observed on `9118356`).
   Filter even if the request already specified the SHA. Permit only local
   repository job/check links, not arbitrary `details_url` values. No check
   conclusion in prose: reruns can invalidate it. A merge ref is not the head.
3. **Update only owned content.** A lone status block predates this feature;
   it does not prove title or footer ownership. An explicit footer marker
   ties a managed reference to its issue. Recheck the live title, description,
   state, base and head before a patch. GitHub's [update operation](https://docs.github.com/en/rest/pulls/pulls#update-a-pull-request)
   has no documented atomic expected-body parameter; a write after the last
   read remains a race, so do not promise locking or retry blindly.
4. **Prepare the squash input, not a guaranteed commit.** `setup-repo.sh`
   supplies `PR_TITLE` and `PR_BODY`. GitHub documents [editable squash
   defaults](https://docs.github.com/en/pull-requests/reference/pull-request-merges#merge-message-for-a-squash-merge).
   Compare #144's checklist-ending body with `2826784`: the subject includes
   `(#144)` and a co-author trailer follows the checklist. `Refs #N` is a
   final PR line, not a guaranteed final commit line or a Git `Key: value`
   trailer. No history rewriting or queue policy change.
5. **Keep identity independent of title.** `sdd_gates.py`, `notify.py` and
   the dashboard already use issue associations; the status skill uses the
   branch. Update feature title prescriptions, not the separate assessment
   convention or historical examples. Use the existing Spec Kit sync instead
   of maintaining generated prompts by hand.
