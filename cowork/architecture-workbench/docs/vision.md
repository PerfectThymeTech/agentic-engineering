# Vision: the Design stage of agentic engineering

The repository's [vision](../../../docs/vision.md) describes two connected
loops, the **customer lifecycle** and the **development cycle**, that carry a
project through four stages: **Explore**, **Design**, **Prove**, and
**Scale**. The workbench is tooling for the **Design** stage, on the
customer-lifecycle side, where "Microsoft Copilot or Cowork" turns
conversations into records.

| Vision element | Workbench counterpart |
| --- | --- |
| Design stage goal: "choose a solution shape that meets the constraints" | Options, ADRs, and diagrams with maturity M2 (candidate) to M4 (validated) |
| Design stage exit: "the architecture is accepted and the MVP scope is set" | Review outcome `ready-to-proceed-with-conditions` plus the deciders' accepted ADRs; the people decide the move, never the agents |
| "Conversations become records" | Transcripts and mails become evidence items with source, date, and speaker |
| "Records become issues" | Accepted ADRs, spike plans, and open technical questions become GitHub issues for the development cycle (today a manual step; see below) |
| "Gaps start the next conversation" | The verification backlog and the meeting pack |
| "Humans own intent and decisions" (constitution II) | Checkpoints CP1–CP8; "I don't know yet" never becomes an assumption |
| "Separation of duties" (constitution V) | `arch-review` is read-only and routes findings, like the spec-conformance reviewer |

## How it mirrors the SDD harness

The development cycle runs Spec-Driven Development with a gate ledger, human
loops, and independent review. The workbench reuses the same ideas one stage
earlier:

| SDD harness | Workbench |
| --- | --- |
| `gates.py`: a deterministic ledger CLI | `workbench.py`: the deterministic rules of the design |
| `gates.md` and `questions.md` | `project-manifest.json`, the registers, and the six-choice question cards |
| Clarify loop until a fresh scan finds nothing | Clarification in batches of three, broad before deep |
| Analyze loop and approval | Options (CP3) and ADR acceptance (CP5) |
| Spec-conformance reviewer and review triage (round limit 3) | `arch-review` and the orchestrator's routing (3 reviews after the newest approved source) |
| Idea assessment: cited claims, `ASSUMPTION` tags | Evidence ledger with confidence; inferences are low-confidence opinions |

## From Design to Prove (open item O10)

The design leaves the hand-off to the development cycle for later (§27 O10).
A natural next step, not built here: a skill that turns accepted ADRs, the
MVP scope, and the spike plans into *Feature request (SDD)* issues with the
architecture brief as their *Technical direction*, so `/speckit-agentic-start`
can take them from there.
