# Evidence placement contract

For a setup task that checks a baseline and allocates IDs, generation must
name a destination for both observations. Analysis evaluates the instruction
in context, including continuations. The following are **test inputs**, not
directions to the implementer.

| Example wording | Expected analysis |
| --- | --- |
| Record the starting result and allocations beside this task. | Finding, even without a filename |
| Append the output below this checkbox. | Finding, including on a continuation |
| Put allocations in a results section of `tasks.md`. | Finding, even outside a task block |
| Record the result and allocations with `gates.py log`. | No placement finding |
| Save the result and allocations in the feature's `research.md`. | No placement finding |
| Report the result and allocations on the pull request. | No placement finding |
| Check: the validator should report zero errors. | No placement finding, even if indented |

Report the task ID, direction, consequence and a safe replacement in the
existing human loop. Explain that adding notes to an approved task changes
its wording; do not claim the gate detects every possible appendix.

For an older approved task with an unsafe direction, preserve the work and
record the requested evidence at a safe destination instead. Leave all text
intact and tick the completed task. Never silently revise the approved design.
