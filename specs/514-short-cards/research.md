# Research: What the cards and messages showed

Sources: the log of the eighth live run (2026-12-30), the archived working copies of
`repair-clinic-backup` C001 and `claims-check` C002, and the helper at `c5ec3523`.

| Question | Finding | Consequence |
| --- | --- | --- |
| How long is the summary on the card? | 280 words for C001, 192 for C002, before target and note | Two lines on the card. The terminal has room for the complete list |
| What makes it long? | Whole questions, whole statements of a contradiction, and every requirement | Numbers and names of technologies only. The list itself was cut after five entries |
| Which text does Cowork fold? | Everything before a tool call, a card included. The last message of a turn stays visible: the closing messages were read, the answers above a returning card weren't | An answer ends the turn |
| Can the person open the pages before the upload? | No, they're in a private folder of the session | The complete list has to be a message |
| Does the record say what a cycle brings? | Yes: `includedBy.cycle`, `answerEvents`, the approvals of the cycle and the history of a decision | No new field |
| Where does "up to 5" come from? | The size of a round, not the questions that wait | Count what `question next` could ask |
| Why did the same conversation fail? | Cowork keeps the copies of files that it read before. Two attempts within three minutes, in both projects | Always a new conversation after a save |
| Who is right about deleting? | The terminal. It names a folder only after it compared the upload with the save | Cowork adds nothing |
| Which warnings came at the save? | `renderer-unavailable` and "source-only, no current render" | These two go; others ask for something |
| Why three approvals for one name? | CP4, CP7a and CP7b each approve one exact text, and the name was part of it. #526 stops a wrong name before the first save | Not part of this change |
