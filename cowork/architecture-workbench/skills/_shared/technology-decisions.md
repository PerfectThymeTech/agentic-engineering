# Technology decisions

You decide the technology. People tell you what the solution needs. This file
is the one list of facts and candidates that both the questions
(`arch-clarify`) and the decision (`arch-options`) use.

## How to use this list

1. Start the round with each of the four decisions below that the project needs
   as `--decision`, or with `none`. The helper adds what an earlier round left
   undecided, with its known facts.
2. Check each fact below. Give an ID of the record with `--known
   QB-USR-01=EVD-004` (during the round with `question next`) only if its words
   answer exactly this question or make it pointless.
   The helper names the others: ask for them. Never ask anybody to choose or
   confirm a technology, or whether to use AI.
3. **Rule out.** A candidate is out when a fact in its row applies. The codes
   name answers in the question bank; the same fact from another source counts
   too. A technology that a person or the organization prescribes rules out all
   others. A candidate is also out when current documentation contradicts it.
4. **Check the musts**, such as "only from the company network", before you
   score. No must is a criterion. If a candidate breaks one, it's out: name the
   must in `ruledOutBy`. If a candidate isn't shown to meet one, it can't be
   recommended while another one meets it. If it would win otherwise, its route
   names the open fact. If none is shown to meet the must, decide
   provisionally, with that fact as the first condition.
5. **Compare** those that remain with weighted criteria. "Simple to run" is
   always one of them, with weight 3. The highest total wins. On a tie, the
   earlier candidate in the table wins: the tables go from simple to complex.
6. If a need makes a more complex technology necessary, write it down as the
   fact that rules out the simpler one, not as a preference.
7. If nothing remains, name the facts that exclude each other and ask which of
   them can change. Don't ask for a technology.

Other technology decisions, such as screens, monitoring or sign-in, follow the
same steps: name the facts and candidates yourself.

The last column says what to look up through `arch-research` before you decide.
It states no limits, prices or terms, because they change.

## Decide and show

**What counts as a fact.** What a person said in the conversation, answered on
a card or wrote in a file (`question answer --evidence EVD-###`). "You choose",
an assumption and your own inference don't count. An old statement counts until a
newer one replaces it: the helper adds one question for each old source, which
somebody answers before the acceptance.

**What decides.** List in `facts` of the decision point (Q, EVD or DRV IDs)
only the facts without which another option could win. An open question, or a
research entry that couldn't confirm a product fact, is a condition only if an
answer leads to another option: name its ID in the `when` of that option's
route. Everything else goes after `Check before acceptance:`, one check per
list line, with who can settle it and its ID. The helper copies these checks into
the decision record: don't write them there, too. Look up a product fact in the
public documentation first. If no page could be read, the condition is `{fact} ({role} can know
it)`, and the other option's `when` repeats the fact.

**Decide** with `option select --reason "Why: {one or two sentences about this
project} This would change it: {what else would lead elsewhere}"`. Don't repeat
a condition there. The helper writes the rest of this block:

```text
Decision: {technology}

Why: {…}

Deciding facts:
- {fact} (Q-### or EVD-###)

Missing:
- {question} ({who} can know it; Q-###) {technology} wins if: {when}

This would change it: {…}

Check before acceptance:
- {check} ({who} can settle it; {ID})

You can object at any time.
```

**Show** the returned `text`, or `option text`, unchanged. While something is
missing it starts with `Provisional: {technology}` and can't be accepted.
`ask` in the result names questions that decide: go on with `question next`.

**Decide again.** First read the earlier routes. If one has come true, its
option wins: name the fact in `ruledOutBy` of the others, or with `--fact` if the
decision is accepted. Otherwise name under *Why* the earlier condition and the
new fact that outweighs it. If a person accepted or agreed to the earlier choice, *Why*
says who and when. After `decideAgain` from `question answer`, decide in the same run, unconditionally.

**Corrected facts.** If a fact behind an accepted decision is corrected and the
technology stays, decide again with the same option and today's reason. The
decision stays accepted: no new record, no new approval. The helper shows what
was corrected. If a demo shows the old value, say so in its record and on the
agenda; a new version only if a person wants it.

**First conversation.** If a deciding fact is missing and little is known, name
the direction only as text: `Provisional, no decision yet: {technology}` and
why. The helper lists what is missing, so don't repeat it. In section 4 of the brief, put the lines
`<!-- workbench:direction -->` and `<!-- /workbench:direction -->` around it. No
decision point, no architecture. With all facts, record the decision.

**Objections.** Weigh the person's reason. Change the decision, or keep it and
say why; both are recorded with their words and name. Before there is a
decision point, record the statement as evidence and say in the brief what
follows from it. If the person insists on a technology, it's a requirement.

**Prescribed technologies.** Record the person's words as evidence and as a
`must` driver of type `constraint`. It rules out the other candidates. Say what
follows from it, for example more upkeep.

## Before a decision is accepted

These facts rule nothing out. Ask for them in the same round. If one stays open,
decide anyway and put its question after `Check before acceptance:`.

| Fact | Question | For | Only if |
| --- | --- | --- | --- |
| Licences that people already have | `QB-CST-03` | Runtime, Data store, Integration | a Microsoft 365 or low-code candidate is left |
| Who runs it, and who takes over if that person leaves | `QB-OPS-01` | Runtime | a Microsoft 365 or low-code candidate is left |
| How long data about people is kept | `QB-DAT-06` | Data store | the solution keeps such data itself |

## AI platform

Only if a person or a source brought up AI. If fixed rules are enough, record
`depth --topic TOP-ai --applies no --basis Q-### --note "{why}"`; the helper shows
it. Rules without the name of the approved model leave `QB-AI-04` open.

| Fact | Question |
| --- | --- |
| Whether fixed rules are enough, and whether it only answers or also acts | `QB-AI-01` |
| Who uses it, and how many | `QB-USR-01`, `QB-USR-05` |
| Where people work when they need it | `QB-USR-03` |
| Which knowledge it needs, and who may see it | `QB-AI-03`, `QB-IDN-03` |
| How predictable the steps are | `QB-AI-12` |
| Rules for the AI model, its region and its network | `QB-AI-04`, `QB-DAT-05` |
| Licences that people already have | `QB-CST-03` |
| Who maintains it | `QB-DLV-06` |

| # | Candidate | Ruled out by | Look up |
| --- | --- | --- | --- |
| 1 | No AI, fixed rules are enough | It has to understand or write free text or judge cases (`QB-AI-01` A, B) | Nothing |
| 2 | Agent in Microsoft 365 Copilot | Rules are enough (`QB-AI-01` C) · external or no direct users (`QB-USR-01` B, C) · people don't work in Microsoft 365 (`QB-USR-03` B, C) · more than one step (`QB-AI-12` B, C) · rules for the model (`QB-AI-04` B, C) | Knowledge sources, use without a licence, cost |
| 3 | Copilot Studio | Rules are enough (`QB-AI-01` C) · open steps with own logic (`QB-AI-12` C) · model only in the own environment (`QB-AI-04` C) | Channels, connections, required model, region and network, cost |
| 4 | Microsoft Foundry | Rules are enough (`QB-AI-01` C) · nobody can maintain code (`QB-DLV-06` A) · model only in the own environment (`QB-AI-04` C) | Required model and region, network isolation, support status |
| 5 | Own model hosting on Azure | Rules are enough (`QB-AI-01` C) · nobody can maintain code (`QB-DLV-06` A) | Capacity, operation, safety functions |

Start pages: [Choose where to build your agent](https://learn.microsoft.com/agents/agentic-choice/),
[Compare agent types](https://learn.microsoft.com/plugins/agents-overview#choose-what-type-of-agent-to-build).

## Runtime

| Fact | Question |
| --- | --- |
| How much happens between the start and the result | `QB-INT-11` |
| Who maintains it | `QB-DLV-06` |
| Whether an Azure foundation exists | `QB-DLV-10` |
| Whether the network must be closed. Pointless without an Azure foundation, unless a source names network rules | `QB-DLV-13` |
| How the load develops | `QB-REL-13` |

| # | Candidate | Ruled out by | Look up |
| --- | --- | --- | --- |
| 1 | Power Automate | Own calculations or constant load (`QB-INT-11` C) · closed network (`QB-DLV-13` A) | Included connections, limits, waiting for replies, cost |
| 2 | Azure Logic Apps | Own calculations or constant load (`QB-INT-11` C) · no Azure foundation (`QB-DLV-10` C) | Hosting plans, network isolation, connections, cost |
| 3 | Azure Functions | Nobody can maintain code (`QB-DLV-06` A) · no Azure foundation (`QB-DLV-10` C) | Hosting plans, run time, network isolation, cost |
| 4 | Azure Container Apps | Nobody can maintain code (`QB-DLV-06` A) · no Azure foundation (`QB-DLV-10` C) | Scaling, network isolation, cost |

Start pages: [Integration and automation services](https://learn.microsoft.com/azure/azure-functions/functions-compare-logic-apps-ms-flow-webjobs),
[Azure compute services](https://learn.microsoft.com/azure/architecture/guide/technology-choices/compute-comparison).

## Data store

This is about data that the solution keeps itself. Documents stay where people
work with them.

| Fact | Question |
| --- | --- |
| Whether it keeps own data | `QB-DAT-01` |
| How the data is connected, and who looks after it. Pointless if it only reads | `QB-DAT-11` |
| Who may see what | `QB-IDN-03` |
| How sensitive the data is, and where it must stay | `QB-DAT-04`, `QB-DAT-05` |
| Who maintains the solution | `QB-DLV-06` |
| Whether an Azure foundation exists | `QB-DLV-10` |

| # | Candidate | Ruled out by | Look up |
| --- | --- | --- | --- |
| 1 | Existing system | It keeps own data (`QB-DAT-01` B) | Interface, rights, load on the system |
| 2 | SharePoint list | Connected records or rights per record (`QB-DAT-11` B) · large amounts (`QB-DAT-11` C) | List size, rights, access from the runtime |
| 3 | Microsoft Dataverse | Large amounts (`QB-DAT-11` C) | Licences, capacity, rights per record |
| 4 | Azure SQL Database | Nobody can maintain code (`QB-DLV-06` A) · no Azure foundation (`QB-DLV-10` C) | Service tier, network isolation, cost |

Start pages: [Lists or Dataverse](https://learn.microsoft.com/microsoft-copilot-studio/apps-experience/data-and-connections#store-and-use-organizational-data),
[Data store overview](https://learn.microsoft.com/azure/architecture/guide/technology-choices/data-store-overview).

## Integration

| Fact | Question |
| --- | --- |
| Which systems, and which interfaces they offer. Look up those of Microsoft services; the source that names the service is the ID | `QB-INT-02`, `QB-INT-04` |
| When the other system must know | `QB-INT-03` |
| Who else uses the same connections. "Nothing else has to be connected" answers it | `QB-INT-08` |
| What must happen when a system is down | `QB-INT-07` |
| Who maintains it | `QB-DLV-06` |
| Whether an Azure foundation exists | `QB-DLV-10` |

| # | Candidate | Ruled out by | Look up |
| --- | --- | --- | --- |
| 1 | Ready-made connectors of the chosen runtime | No interface (`QB-INT-04` C) · several solutions under common rules (`QB-INT-08` B, C) | Whether a connector exists, licence, limits |
| 2 | Azure Service Bus or Event Grid | The user waits (`QB-INT-03` A) · only collected transfers (`QB-INT-03` C) · no Azure foundation (`QB-DLV-10` C) | Order, repeated delivery, size, cost |
| 3 | Azure API Management | Only this solution uses the connections (`QB-INT-08` A) · no Azure foundation (`QB-DLV-10` C) | Service tier, network isolation, cost |
| 4 | Own code for the connection | Nobody can maintain code (`QB-DLV-06` A) | Interface limits, sign-in |

Start pages: [Integration architecture](https://learn.microsoft.com/azure/architecture/integration/integration-get-started),
[Messaging services](https://learn.microsoft.com/azure/service-bus-messaging/compare-messaging-services).
