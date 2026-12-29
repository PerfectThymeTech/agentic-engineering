# Question card

The card a person sees (design §13.3). `workbench.py question card` renders it
from `questions.json`; never re-order or drop a choice.

```markdown
**{Q-###} · {Topic name} · Level {L#}**
### {Full question ending with a question mark?}

**Explanation:** {Only after choice 5: the explanation the person asked for.}
**Why this matters:** {One or two sentences on the architecture stake.}
**What we know:** {What the evidence says so far, with EVD-### IDs, or "Nothing recorded yet."}
**Blocks:** {DP-### title}

1. ◉ **I don't know yet – mark for verification** *(default)*
   No assumption will be made. Added to the list for the {stakeholder role}.
2. ○ **{Option A}** – ➕ {pro} · ➖ {con}
3. ○ **{Option B}** – ➕ {pro} · ➖ {con}
4. ○ **{Option C}** – ➕ {pro} · ➖ {con}
5. ○ **Explain this question in more detail before I answer**
6. ○ **Other – type your own answer**
```

The detailed card (`--format markdown`) is for artifacts and the explanation
(choice 5). In Cowork, ask the same question as one native single-select
request (`--format native`: the full question with the context below it as
`question`, five named options in order with choice 1 as the default, `allowFreeformInput` for
choice 6; see `interaction-standard.md`).

Text fallback (assumption A5), only when a choice list can't be shown
(`--format text`), short and plain for screen readers:

```text
{Full question?} ({Q-###}, {Topic name})
Explanation: {Only after choice 5.}
Why it matters: {One sentence.}

1. I don't know yet – mark for verification (default)
2. {Option A}
3. {Option B} (suggested)
4. {Option C}
5. Explain this question in more detail before I answer
6. Other – type your own answer

Reply with a number from 1 to 6. Skip means 1. Without a reply this stays pending.
```

## Input for `question add`

Pass the three forward options as `forward`; the helper adds positions 1, 5,
and 6 and checks the contract.

```json
{
  "topic": "TOP-reliability",
  "audience": "customer",
  "depthLevel": "L1",
  "title": "What recovery objective does the servicing experience need?",
  "whyItMatters": "Determines regional deployment, replication, and cost.",
  "whatWeKnow": "Described as business-critical (EVD-020, transcript 2026-11-20). No measurable target yet.",
  "currentEvidence": ["EVD-020"],
  "blocks": ["DP-004"],
  "dependentTopics": ["TOP-platform"],
  "raisedBy": null,
  "customerAnswerable": true,
  "verifyWith": { "stakeholderRole": "Service owner", "targetMeeting": "2027-01-14" },
  "forward": [
    { "label": "Recover within 15 minutes", "pros": ["Minimal disruption"], "cons": ["Highest cost and complexity"], "consequence": "Active-active or warm standby" },
    { "label": "Recover within 4 hours", "pros": ["Balanced"], "cons": ["Noticeable interruption"], "consequence": "Warm standby or redeploy", "suggested": true },
    { "label": "Recover next business day", "pros": ["Simplest"], "cons": ["Rarely acceptable for critical flows"], "consequence": "Backup and restore" }
  ]
}
```

Use `audience: technical-lead` for a fact that the person in Cowork can know,
such as who will maintain the solution. Describe needs in plain words and say in
`consequence` what each answer changes. Never offer technologies as choices; the
Workbench decides them (`technology-decisions.md`).
A variant question needs no `forward`:

```json
{
  "variant": "conflict",
  "ref": "CFL-001",
  "topic": "TOP-data",
  "depthLevel": "L2",
  "title": "Where must customer data be stored and processed?",
  "whyItMatters": "Residency decides the region, the services we can use, and the data flows.",
  "whatWeKnow": "Source A (EVD-003, CIO, 2026-11-12): data must stay in Switzerland. Source B (EVD-009, DPO, 2026-11-26): the EU Data Boundary is sufficient.",
  "currentEvidence": ["EVD-003", "EVD-009"],
  "verifyWith": { "stakeholderRole": "Data protection officer", "targetMeeting": "TBD" }
}
```
