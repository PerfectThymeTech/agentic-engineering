# Evidence policy decisions

**Inputs:** [#173](https://github.com/PerfectThymeTech/agentic-engineering/issues/173),
[P173a](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7826263969)
and the baseline at `da21287`. These are design decisions, not test results.

| Decision | Evidence and rationale | Alternative rejected |
| --- | --- | --- |
| Select from facts before generating documents. | The [preset](../../tooling/speckit/presets/agentic-sdd/preset.yml) appends the plan ledger update **after** core planning writes research, model and quickstart. Wrap the core instead and retain the common update. | Deleting placeholders afterwards still incurs generation, may ask needless questions and risks deleting authored work. |
| Put scope in the spec and approved obligations in the plan. | [Approval drift](../../tooling/ci/sdd_gates.py) compares both files with the approval commit. Checking off or appending a task does not invalidate approval. Recheck new scope even for [convergence tasks](../../tooling/speckit/presets/agentic-sdd/commands/speckit.converge.wrap.md). | A mutable track field in the ledger alone could silently weaken an approved design; file size and labels cannot prove intent. |
| Keep test observations in ledger history. | [Task rules](../../tooling/speckit/presets/agentic-sdd/commands/speckit.tasks.wrap.md) separate expected from observed outcomes. The ledger already belongs to every repair. | Requiring research just to hold results defeats the saving; editing approved task text reopens approval. |
| Share one deterministic decision across local and hosted checks. | [SDD gates](../../tooling/ci/sdd_gates.py) and [PR status](../../tooling/ci/status_block.py) both invoke the installed gates command. Extend it, including its JSON response. | Duplicating classification in prompts, CI and rendering invites inconsistent omissions. A separate service would not work offline. |
| Separate structural checks from judgment. | [Spec review](../../.github/workflows/sdd-spec-review.md) reads the actual head, diff and history. A valid reference does not establish authority, and the absence of a path keyword does not prove low risk. | Neither executing project text nor trusting a self-declared “safe” flag provides independent evidence. |
| [Separate member proof from combined validation](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7838024962). | A queue includes earlier entries; compare verified member changes against the base to detect overlap. | Whole-index equality rejects unrelated code. Ignoring all differences misses overlapping changes. |
| [Retain unverified historical obligations in both copies](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7838082594). | Resetting before the first reassessment leaves no facts to justify omissions. The installed check must follow the source. | A standard-only fallback can lose repair, interface and high-risk evidence. An earlier convergence pass cannot verify the fixes. |
| [Compare approved non-task lines](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7838127164). | CI checks the lines outside individual task blocks; align historical comparison and require tasks onward for a lost constraint. | Comparing IDs and indented lines alone allows deletion of list-wide checks. |
| [Use the safe regular-file boundary](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7840239477). | The current specification and approval ledger can establish eligibility only when they are regular in-repository files. | Following a symlink or an external path would trust content outside the verified repository snapshot. |
| Reject formatting-shaped placeholders. | Structural Markdown and clarification labels are checked before formatting is stripped, and each contract is evaluated independently. | A valid companion or removed brackets could otherwise make empty designs appear substantive. |
| Pin the reproducer file, not guessed dependencies. | The named case is reliable only while its complete module is unchanged; isolation or a fresh failing run restores proof. | Partial fixture dependency inference is fragile and can silently change what the failure proves. |
| Repair approval metadata conservatively. | A complete reset and fresh valid approval can repair an incomplete record; all plausible earlier obligations remain until verified facts resolve them. | Treating malformed metadata as absence permits a retrospective downgrade. |
| Bind final proof to every track's checked snapshot. | A later code change requires a fresh final reassessment, not an initial scope entry or an old convergence result. | A strict track is not a substitute for freshness. |
| [Separate implementation readiness from final proof](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7841258715). | The first convergence pass requires `implement=done`; only a full pass can establish final proof. | Requiring that proof at handoff makes the first pass impossible. Accepting readiness as final proof would waive convergence. |
| [Keep the strongest outstanding reset](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#discussion_r4977696001). | Each design transition can require an earlier gate, including the final working-tree comparison. | Stopping at the first outstanding reset or keeping only the last one can let a partial reset clear a spec change. |
| [Require standard for manual or contract sources (Q11 A)](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7990002721). | The validator can verify a citation's text and revision but not that a manual or contract is binding; `authority` is self-asserted. Approved specs carry a verifiable approval ledger. | Accepting self-asserted authority lets an arbitrary note select lightweight. Designing a binding record now would widen scope. |
| [Record the human diagram choice in the spec (Q12 A)](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7990002721). | The visual decision already lives in `spec.md`; a single parsed line makes the obligation deterministic and fails closed when absent. | Always requiring a diagram contradicts FR-003; leaving it to reviewers lets a required diagram pass validation. |

## Governance and delivery

The [constitution](../../.specify/memory/constitution.md) requires a spec,
test-first acceptance, plan justifications and tooling choices, human decisions
and independent checks. The blanket document list comes from
[shared instructions](../../.github/copilot-instructions.md), not a requirement
to amend those principles. Keep every constitutional obligation in the short
plan. Ask for explicit review of this distinction before changing the shared
rules. If an amendment is required, stop for a separate `constitution`-labelled
amendment and re-evaluate this design; a feature approval cannot amend it.

Use [Spec Kit sync](../../.github/workflows/speckit-sync.yml) for source and
generated parity. Its metadata-only cleanup is not proof that recorded hashes
match generated bytes. Check the affected entries independently. Pair the
review prompt with its compiled lock per [CI](../../.github/workflows/ci.yml).
The current PR cannot rely on a proposed policy to excuse its own omissions.
