# Operating guide

How a person runs the Architecture Design Workbench on a real project. For
the approach and local setup, see the repository guide
[`docs/architecture-workbench.md`](../../../docs/architecture-workbench.md).

## Roles

| Role | Does |
| --- | --- |
| Primary owner (architect) | Runs cycles, answers or routes questions, confirms commits (CP8) |
| Secondary owner | Takes over the lock when the primary owner is away |
| Deciders | Select options (CP3), accept ADRs (CP5), decide blocking findings (CP6) |
| Reviewers | Read the review reports; never edit artifacts |
| Customer stakeholders | Answer the question sheet in meetings |
| New joiners | Read `00-Start-Here/START-HERE.md`; no chat history needed |

## Start a project

1. In Cowork, say: "Run architecture design for {customer} {initiative}."
2. `arch-onboarding` asks for the project's identity, owners, the
   group-owned SharePoint location, a Workspace, initial sources, the
   governance rules, and optional capabilities (off by default).
3. Fix every blocking readiness check (R1, R2, R3, R5, R6, R9, R10). The
   project is ready, or ready with exceptions, when the summary says so.

## Run a cycle

Say "Continue architecture design for {slug}" (or "Run…" the first time).

| Step | What you see | What you decide |
| --- | --- | --- |
| Lock and mode | "Cycle C004 started in candidate-design mode" | Resume or discard an unfinished cycle |
| Sources (CP1) | New transcripts, mails, files | Include all, selected, or none |
| Questions (CP2) | Cards with six choices, three at a time | Answer, say "I don't know yet", ask for an explanation, or answer in your own words |
| Options (CP3) | Three options per decision point, criteria first, a conditional recommendation | Select one, or leave it open |
| Spike (CP4) | Only if feasibility is uncertain and spikes are enabled | Approve the plan and timebox, or not |
| Diagrams | Context, container, Microsoft solution view, with a status legend | Nothing; say if something looks wrong |
| ADRs (CP5) | ADRs as `proposed` | A decider accepts, keeps proposed, or rejects |
| Review (CP6) | Findings with severity and route | Fix now, accept as a risk, or defer blocking findings |
| Demo (CP7) | Only if you ask for one and demos are enabled | Approve the storyboard, then the final media |
| Meeting pack | Agenda, question sheet, slide outline | Reorder if needed |
| Commit (CP8) | Changed artifacts, new IDs, maturity before → after | Confirm |

"I don't know yet" is always fine. It never becomes an assumption: it goes
to the verification backlog for the right stakeholder, and the next meeting
pack asks it.

## After the meeting

Fill `09-Meeting-Packs/<date>-<slug>/meeting-outcome.md` (answers by
question ID, decisions, new topics, actions), or attach the meeting
transcript. The next cycle reads it as a source.

## Cadence

One cycle per customer touchpoint is typical: before a meeting (prepare the
pack) or after it (absorb the answers). A cycle takes 20–60 minutes,
depending on how many questions you answer live.

## When something goes wrong

| Situation | What to do |
| --- | --- |
| "Someone holds the lock" | Ask them, or wait; after 8 hours you can take it over after confirming |
| "Uncommitted cycle" | Resume it, or discard it (nothing was written to the record) |
| "Partial commit" | Retry the commit; the lock stays flagged until it succeeds |
| A diagram isn't rendered | Fine: the source is the artifact; render it later with `render-diagrams.sh` |
| The skills can't write SharePoint | Upload the files the orchestrator lists, manifest last, then confirm |
| The answers look wrong | Run `workbench.py validate` and `lint` on the synced library and share the output |

## Quality signals (design §24)

| Metric | Target | Where to look |
| --- | --- | --- |
| Unknowns resolved by the next cycle | ≥ 60% | Verification backlog over time |
| Blocking findings per cycle | Decreasing | `08-Reviews/<cycle>/review.json` |
| Findings reopened | < 10% | `findings.json` history |
| Time to the next-meeting pack | < 30 min after the cycle | Cycle start and commit times |
| Commit success | ≥ 98% | `cycle-log.json` |
| New joiner time to context | < 1 hour | Ask them |
| Six-choice contract violations | 0 | `workbench.py lint`, contract tests |
