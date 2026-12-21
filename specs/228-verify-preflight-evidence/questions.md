---
feature: 228-verify-preflight-evidence
gate: implement
round: 1
status: open
revision: b645421582f1f732e4f97494109f14af5f77cafa
---

# Implementation blocker · T010

## Q6: Native publisher identity

**Question:** Which existing GitHub-native source lets the publisher verify its own Copilot task and session against the current run, attempt and job?

The [installed checks and recorded controls](research.md#t010-verification)
cannot authenticate the caller. The [host contract](contracts/ordinary.md#host-verification)
requires a trusted assignment outside the checkout, independently checked
against GitHub before and after each action check. A public run link,
caller-supplied ID or another continuation cannot establish ownership.

Reply on [#251](https://github.com/PerfectThymeTech/agentic-engineering/pull/251)
with `@copilot Q6: <link to the documented source available with existing access>`
or `@copilot Q6: stop` to keep this blocked. Do not post credentials or raw
session data.

The [answered Q5 and analysis scan](https://github.com/PerfectThymeTech/agentic-engineering/blob/b645421582f1f732e4f97494109f14af5f77cafa/specs/228-verify-preflight-evidence/questions.md)
record [approval](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7906705973)
for `0b6f065`, not a waiver of cloud acceptance.
