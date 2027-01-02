# Research: Workbench commands finish or explain why

Reproduced on commit `4bdff470` with synthetic records, unless a row says
otherwise.

| Question | Evidence | Decision |
| --- | --- | --- |
| Why do `route` and `question add` crash? | Both end in `AttributeError: 'Namespace' object has no attribute 'mapping_evidence'`. `route` never defines the option, and `question add` builds its own arguments without it | Define and pass on the value |
| Does any other command have this gap? | Every other command with `--root` or `--record` defines the option, and no other caller builds its own arguments. `init` runs without it | No other change |
| Why does `cycle start` fail in the Cowork session folder? | The rename of a finished folder ends in `OSError: [Errno 5]`. The same command works under `/tmp` | Explain the refusal and name a folder that was checked |
| Which commands rename a finished folder? | `cycle start`, `cycle import` and `cycle stage` share one code path. `cycle handoff` has its own | One helper for both |
| Can a refusal still lose data? | Yes: the first version of this fix deleted the earlier working copy before the final rename. Refusing only that rename lost the copy | Delete the earlier copy last ([plan](plan.md#design), item 3) |

**Limit**: The refusal is simulated in tests. No live Cowork session was used.
