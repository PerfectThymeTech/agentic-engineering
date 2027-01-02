# Data model

One optional field in `11-Cycle-History/C###/cycle.json`:

```json
"enabled": ["demo"]
```

| Rule | Why |
| --- | --- |
| Only `spike` and `demo`, each at most once | Nothing else can be switched on this way |
| Who and when are `startedBy` and `startedAt` of the same cycle | It happens only at the start, so there is nothing else to store |
| Only what is off in the base project | An entry that changes nothing would be noise |
| The marker of the working copy (`.workbench-work.json`) keeps the same list from the start | An entry that is added later is refused |

One optional field in an entry of `answerEvents` in `questions.json`:

```json
"quote": "Test whether only one mechanic gets confirmed, and make a video of it."
```

Only an answer from a request to the question whether there is an experiment or a demo has it. `text` keeps the label
of the choice, as for every other choice.

`project-manifest.json` has no new field. In the working copy, `capabilities.<name>.enabled` is `true` exactly for the
capabilities that the base has on or that the cycle lists. A manifest is never part of an upload, so the PC takes the
setting from `cycle.json`, as it takes the meeting date from `meeting.json`.

Integrity: the working copy and the import compare the permissions with the base plus this list, and refuse every other
difference. Nothing is switched on in the project before the final confirmation.

Transition: no migration. A cycle without `enabled` is read as before, and a stored question keeps its words, because
only the codes of the choices are checked.
