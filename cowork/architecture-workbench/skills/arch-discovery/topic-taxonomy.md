# Topic taxonomy and depth model

## Topics (design §12.1)

| Topic ID | Topic | L0 relevance question (example) | Typical deeper topics | Core (§9.3) | Question bank |
| --- | --- | --- | --- | --- | --- |
| `TOP-business` | Business context & goals | What outcome defines success? | KPIs, sponsors, timeline | Yes | `business-context.md` |
| `TOP-users` | Users, personas, channels | Who uses it and where? | Volumes, languages, accessibility | Yes | `users-and-channels.md` |
| `TOP-scope` | Scope boundaries | What is explicitly not in the MVP? | Phasing | Yes | `business-context.md` |
| `TOP-identity` | Identity & access | Which identity provider do users use? | Entitlements, delegation, B2B | Yes | `identity-and-access.md` |
| `TOP-data` | Data | Which data does the solution read or write? | Classification, residency, retention | Yes | `data.md` |
| `TOP-integration` | Integration | Which systems must it talk to? | Protocols, network reachability, ownership | Yes | `integration.md` |
| `TOP-ai` | AI & agents | Does the solution take actions or only answer? | Models, grounding, human approval, evaluation | Yes, if it applies | `ai-and-agents.md` |
| `TOP-reliability` | Reliability | How critical is availability? | RTO/RPO, regions | Yes (non-functional) | `reliability.md` |
| `TOP-performance` | Performance & scale | Are there latency expectations? | Peak loads | Yes (non-functional) | `reliability.md` |
| `TOP-security` | Security & compliance | Which regulations apply? | Threats, audit, key management | No | `security-and-compliance.md` |
| `TOP-operations` | Operations | Who runs it after go-live? | Monitoring, support model | No | `operations.md` |
| `TOP-cost` | Cost | Is there a budget envelope? | Licensing, consumption | No | `cost.md` |
| `TOP-delivery` | Delivery constraints | Any fixed dates or approved tech lists? | Security review cycles, environments | No | `delivery-constraints.md` |
| `TOP-platform` | Platform & landing zone | Is there an existing Azure landing zone? | Subscriptions, networking, policies | No | `delivery-constraints.md` |

**Reserved: `TOP-process` (Process checkpoint).** Not a design topic and not
in the depth map: it holds the checkpoint questions (CP1 source inclusion,
CP6 finding disposition, the demo question) for the project owner. Always
L0, no depth level, never counted in the mode, maturity, the sparse-mode
question cap, the verification backlog, or the customer question sheet
(design v3, gap 33). `workbench.py depth` refuses it.

The question-bank files are in `arch-clarify`. The design's eleven bank files
cover fourteen topics: `TOP-scope` shares the business file, `TOP-performance`
the reliability file, and `TOP-platform` the delivery file.

## Depth model (§12.2)

| Level | Purpose | Allowed when | The topic reaches this level when the evidence or answers… |
| --- | --- | --- | --- |
| **L0 Relevance** | Does the topic apply? | Always first for a new topic | …say whether it applies (and if not, why) |
| **L1 Direction** | Broad intent | L0 = applies | …state the broad intent: who, what, roughly how much |
| **L2 Constraint** | Concrete boundaries | L1 answered | …give concrete boundaries: named systems, regulations, measurable targets, fixed limits |
| **L3 Design detail** | Implementation consequences | L2 answered and a decision point depends on it | …settle the detail a decision needs: protocols, identity flows, data stores, regions |
| **L4 Verification** | Measurable proof or test | L3 answered and maturity M3 or above; needed for M4 | …define how it will be verified: test, spike, measurement, sign-off |

```mermaid
flowchart LR
    L0["L0<br/>Relevance"] --> L1["L1<br/>Direction"] --> L2["L2<br/>Constraint"] --> L3["L3<br/>Design detail"] --> L4["L4<br/>Verification"]
    L0 -. "not applicable" .-> NA["Topic closed<br/>(documented)"]
```

## Rules

- **Allowed depth** for questions is the topic's level + 1 (an unassessed
  topic allows L0). In sparse context the cap is L1. An L3 question must
  also block a decision point, and an L4 question needs maturity M3 or above
  (the "allowed when" column, enforced since design v3).
  `workbench.py assess` reports the level cap per topic, and the helper never
  renders a question it doesn't allow (CT-07).
- **Non-functional expectations** (a core topic in §9.3) map to
  `TOP-reliability` and `TOP-performance`.
- **Core topics** decide the mode: under 50% at L1 or deeper means discovery
  mode; all at L2 or deeper with no decision point yet means candidate
  design. `TOP-ai` drops out of the count when it's closed as not
  applicable.
- **Basis.** Every level change lists the evidence or answered questions
  behind it.
- **Closing a topic** (`applies: no`) needs an explicit statement. The
  closing is documented in the depth map's `note`.
