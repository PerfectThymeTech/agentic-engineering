# Contract: Command line changes

No command and no argument is added or removed.

| Command | Change |
| --- | --- |
| `question summary --upload-to` | `card.question` is shorter. New `details`: the complete list of open points |
| `question summary` | `decision.question` is shorter and has the number of waiting questions. New `decision.details`: the same list |
| `cycle handoff`, `upload prepare` | New `continueWith`: the sentence for the next conversation |
| `save` | Prints the two lines and then the complete list instead of the shortened summary, no warning about a missing image, and after every success the sentence for the next conversation before the line to copy back. That line stays the last one |

Compatibility: the fields are additions. The cards keep `header`, `message`, `options`
and `descriptions`. An open cycle is finished with its own package, as before.

Card before the upload (`claims-check`, second cycle of the live run):

```text
Should Cowork upload the files of cycle C002?

New: 2 answers, 3 sources. AI platform for the claim check: Microsoft Foundry (not accepted yet).

Open: Runtime isn't decided yet; 10 questions.

Target: Documents/Cowork-Tests/claims-check/Architecture-drafts/C002

Good to know: Cowork's own prompt shows only file names. ...
```

After a cycle that only corrected entries: `New: no answer, source or decision.` With contradictions:
`Open: your sources disagree on 2 points; 7 questions.`

Card at the end of a round:

```text
Stop here or continue with another technical round?

Open: AI platform and Runtime aren't decided yet; 1 question for you, 4 for others.

Continue: 1 question. Your answers can lead to more.

Stop: the review comes next. Nothing is uploaded or saved without asking you.

Target: https://...

Saved: Your answers are saved in the work folder, but not yet in the project record.
```

With more questions than a round takes: `Continue: 5 of 9 questions.` If the cycle had its last
review: `Continue: no question can come in this cycle.` In a test record, the target is
"test record" with its folder.

Terminal, after the save:

```text
C002 is saved in C:\...\Architecture.
Nobody needs these folders any more, so you can delete them: ...
For the next cycle, open a new conversation in Cowork and write: Continue architecture design for claims-check.
C002 saved, 45 files, check bf510f
```

After a new project, it says "For the first cycle" and "Run architecture design for ...".
