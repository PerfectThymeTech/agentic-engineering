# Research: The Workbench asks what is needed and decides the technology

Read on base commit `1b5be2ea`. Public pages were read on 2026-12-28.

## Where the choice comes from today

| Question | Evidence | Decision |
| --- | --- | --- |
| Why does the Workbench ask for products? | `arch-clarify` says "show a justified Microsoft fit ... then ask for their judgment", its example asks for the integration pattern, and `question.template.md` and `arch-discovery` say the same | Change these texts at their source |
| Which bank questions offer technologies? | All 132 questions read. 10 have choices that are technologies or technical patterns, 15 more describe a need with technical choices | See the table in [plan.md](plan.md#question-bank) |
| Does the bank ask whether AI is used? | Yes, `QB-AI-01` starts with it, and Cowork asked it in the live test | Ask for the need: free text, or cases that rules can't describe |
| Why did Cowork ask for the runtime and the data store? | The notes of the bike library list seven points as "not decided yet by the technical lead", and all seven became questions. Two of them, runtime and data store, are technologies | Treat them as decisions of the Workbench, and keep these notes in the example project |
| Which facts have no question? | How complex an agent's steps are, how the solution's own data is connected and who maintains it, and how much happens between start and result | Three new questions |
| Does the helper force a person's choice? | Yes. `select_option` needs a named person, an answered CP3 card and a CP3 approval; `_bound_selection`, the save check and `accept_adr` repeat this | One extra kind of selection that is recorded as the Workbench's |
| Is the name "workbench" refused as a person? | No. `NOT_A_DECIDER` lists AI, agent, copilot and others, but not "workbench", although the helper writes it in histories | Add it, otherwise a decision could count as a person's |
| Can an old question be replaced? | Only a partial answer can point to a follow-up. `supersededBy` alone is ignored by `_question_chain`, and a skipped question that is set to obsolete breaks `render_backlog` | Let `question follow-up` link an unanswered question and `_question_chain` follow the link |
| Can a deciding fact be asked live? | Customer requirements go only to the meeting sheet. The person in Cowork gets only questions for the technical lead | Ask the person first; if they don't know, hand over to a customer question |
| Is a decision possible in a first conversation? | The helper refuses decision points in sparse context, on average fewer than three evidence items per core topic | Provisional direction as text only (Q3) |
| Can both sides read one shared list? | The packager copies every `skills/_shared/*.md` into every skill. The single-skill layout already has 20 files, the maximum, and `--check-only` doesn't look at it | Put the list there, make it part of the question bank file in the single layout, and check both layouts |
| Can the comparison change after CP5? | No. The digest covers criteria, options and scores; only the recommendation is frozen with the selection | Keep the accepted comparison and change only the recommendation |
| Must the winner lead the totals? | Yes, the helper refuses another unconditional recommendation, and it doesn't know fixed requirements | Compare totals only among options that no fact rules out |
| Which tests use a CP3 card about a technology? | Two, with the seed `review-regression` (Azure App Service, Container Apps, Functions) | Convert them to decisions of the Workbench; keep the seeded selection by a person |
| What do new example names break? | The expected modes in `test_workbench.py` and the scenario choice in `test_review_fixes.py` | Update both with the examples |
| Does #418 touch the same code? | No. It changes `all_ids`, `save_cycle_record`, `_check_work_location`, `_work_is_free` and `_discard_cycle` | Avoid these; only the changelog can conflict |

## What separates the candidates

| Decision | Facts named by the documentation | Source |
| --- | --- | --- |
| AI platform | External channel, actions and workflow logic, own model or orchestration, who supports it later | [Choose where to build your agent](https://learn.microsoft.com/agents/agentic-choice/), [Agent Builder or Copilot Studio](https://learn.microsoft.com/plugins/copilot-studio-experience), [Declarative or custom engine agents](https://learn.microsoft.com/plugins/agents-overview#choose-what-type-of-agent-to-build) |
| Runtime | Who builds it, designer or code, business process or infrastructure task | [Integration and automation services](https://learn.microsoft.com/azure/azure-functions/functions-compare-logic-apps-ms-flow-webjobs), [Azure Logic Apps overview](https://learn.microsoft.com/azure/logic-apps/logic-apps-overview) |
| Data store | List-shaped or related records, who maintains them, permissions per record | [Manage data in your app](https://learn.microsoft.com/microsoft-copilot-studio/apps-experience/data-and-connections#store-and-use-organizational-data) |
| Integration | Direct call or asynchronous, delivery guarantees, shared interfaces | [Integration architecture design](https://learn.microsoft.com/azure/architecture/integration/integration-get-started), [Messaging services](https://learn.microsoft.com/azure/service-bus-messaging/compare-messaging-services) |

These pages change. Therefore the shared list links them as starting points
and names what to check, and `arch-research` reads them again in each project.

**Limits**: whether the model follows the texts can only be seen live. The
helper covers what can be checked without judgment.
