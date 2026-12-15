# Findings and decisions

| Evidence in 1.3.0 | Decision | Rejected alternative |
| --- | --- | --- |
| `_overlay` runs `_preflight` only after making an import or stage. `golden._check` compares pending mode with the base. | Exercise the same overlay on disposable copies, check the active cycle and surface pending vs committed separately. | Schema and lint alone miss handoff rejection. |
| `_review_snapshot` checks only the latest receipt. `_check_resolution` compares the live digest to the settlement revision. | Preserve per-round report/outcome evidence; bind change to that round and require recheck on later changed references. | Neither relaxing checks nor resetting the counter establishes review. |
| `_decision_digest` includes advice. `prerequisites` only follows decision-point relationships. | Preserve the historical choice and distinguish current advice; follow explicit decision and ADR dependencies. Match actual disposition events. | A narrative condition, owner name or scripted instruction is not consent. |
| `acquire_lock` reads and replaces the manifest. In three forced local interleavings both writers succeeded. | Use an OS-released guard on a stable local target, re-read ownership inside it and preserve failure recovery. | Locking the replaced manifest or checking ownership after returning success leaves a race. |
| `render_card` builds native options; `GoldenCycles` bypasses import for two cases and uses placeholder views. | Make the helper payload authoritative, exercise all four transfers and validate diagram content and format. | Counting stored answers or inspecting skill text cannot establish native composition. |
| `recommendation_text`, `render_backlog` and `question_budget` already supply canonical facts. | Reuse them for bounded generated sections, reject contradictions and require human review of unsupported inferences. | Scraping every prose claim or rewriting unrelated notes loses meaning. |

No dependency research outside the repository is necessary. Offline tests
cannot establish actual model selection, sync behavior or identity isolation.
