# Question bank: AI and agents

- **Topics:** `TOP-ai` (AI & agents)
- **Practices:** Microsoft Responsible AI Standard (human oversight, transparency, safety, fairness, privacy, accountability), Azure Well-Architected Framework (AI workloads), Zero Trust, STRIDE, quality attribute scenarios, ATAM-style trade-offs
- **Typically answered by:** AI / data science lead, Product owner, Business owner, Security / compliance officer, Data protection officer
- **Version:** 2.0.0

`arch-clarify` uses these questions as starting points. It picks questions for
the topic's allowed depth (current level + 1; an L3 question only when it blocks a
decision point, an L4 question only from maturity M3), adapts the wording to the
evidence it already has, and scores them with the priority formula. It asks
only what the context can't answer and what blocks the next step, one
question at a time; the rest go to the meeting's question sheet. Positions
1, 5, and 6 of the six-choice contract are fixed by the skill and aren't
repeated here. Each question below supplies
exactly three neutral options for positions 2-4.

## `TOP-ai` · L0 Relevance

### QB-AI-01 · Does the solution have to understand or write free text, or judge cases that fixed rules can't describe, and does it also act on its own?

- **Why it matters:** If fixed rules are enough, the solution stays simpler, cheaper and easier to check. If it also acts on its own, it needs human oversight, limited rights and a record of its actions.
- **Ask when:** Always first for this topic.
- **Options:**
  - **A. Yes, but it only answers or drafts; a person acts**: ➕ mistakes are visible before they have an effect · ➖ people still do the work in the other systems · → read-only access; sources and transparency matter most
  - **B. Yes, and it also acts in other systems (create, update, send, approve)**: ➕ saves whole steps · ➖ errors have real consequences · → rights, human approval and a record of actions become mandatory
  - **C. No, fixed rules are enough**: ➕ predictable, and simple to test and explain · ➖ can't handle cases that nobody described · → the design works with rules only; the topic is closed and the reason recorded
- **Explain (choice 5):** Rules are enough if you can write down every case, for example "take the first person who is free and has the right skill". They aren't enough if somebody has to read an e-mail and work out what it means. The answer decides whether the design contains AI at all, and how much control it needs.
- **Likely knows:** Product owner, AI / data science lead
- **Look for evidence in:** Use-case descriptions, RFP, user stories, demo recordings
- **Typically blocks:** Agent architecture; permission model; oversight design

## `TOP-ai` · L1 Direction

### QB-AI-02 · How much may the agent do without a person approving it?

- **Why it matters:** The autonomy level is the core human-oversight decision under the Microsoft Responsible AI Standard and sets workflow, UX, and audit design.
- **Ask when:** L0 answered: the solution takes actions (QB-AI-01 option B), or the autonomy level is still open.
- **Options:**
  - **A. A person approves every consequential action (human in the loop)**: ➕ strongest control and accountability · ➖ slower; approval fatigue at volume · → approval step in every action flow; pending-action state and notifications
  - **B. Autonomous within guardrails; approval only for high-impact actions**: ➕ balances speed and control · ➖ thresholds must be defined and maintained · → risk classification per action; policy-based approval routing
  - **C. Fully autonomous with after-the-fact review (human on the loop)**: ➕ maximum speed and scale · ➖ errors reach systems before anyone checks · → reversible actions, strict limits, anomaly monitoring, and rollback paths
- **Explain (choice 5):** Imagine an agent that issues refunds. Should a person click "approve" every time, only for refunds over 500 EUR, or only review a daily report of what the agent did?
- **Likely knows:** Business owner, Security / compliance officer
- **Look for evidence in:** Delegation-of-authority policy, approval matrices, risk register, AI governance policy
- **Typically blocks:** Approval workflow; action design; risk acceptance

### QB-AI-03 · Where is the knowledge that the answers must be based on?

- **Why it matters:** The place of the knowledge and the rights on it decide how the solution finds answers and how it keeps people from seeing too much.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. In files and messages that the users can already open (for example SharePoint, Teams or mail)**: ➕ the existing rights stay in force · ➖ answers are only as good as the content and its rights · → uses the content where it is; check for content that too many people can open
  - **B. In selected documents or business systems that somebody maintains**: ➕ controlled scope and quality · ➖ content and rights must be kept in step · → needs prepared access to these sources, including who may see what
  - **C. In public sources**: ➕ broad coverage without own content · ➖ can't be checked fully and may contradict company rules · → needs sources with every answer; not suitable for company-specific facts
- **Explain (choice 5):** For example, the rules for travel are in a folder that everybody can open, product manuals are looked after by one team, and public facts are on websites. The answer decides how the solution gets to its knowledge and who sees what.
- **Likely knows:** AI / data science lead, Product owner
- **Look for evidence in:** Content inventory, SharePoint site maps, knowledge-base exports
- **Typically blocks:** Retrieval architecture; data access model

### QB-AI-04 · Which rules apply to the AI model that processes the data?

- **Why it matters:** Rules for the model, its place and its network rule out solutions that can't meet them.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. No special rules beyond the normal contracts and data protection**: ➕ least effort; the provider looks after the model · ➖ little influence on which model is used · → the model that comes with the solution is enough
  - **B. A certain model, a certain region or a closed network is required**: ➕ control over model, place and network · ➖ somebody has to look after models and changes · → only solutions that let us choose model, region and network remain
  - **C. The model must run in the organization's own environment**: ➕ highest control · ➖ own computing power, updates and safety functions · → the organization runs the model itself; needs specialists
- **Explain (choice 5):** Some organizations accept the model that a service brings along. Others may only use an approved model, only data centers in one country, or nothing outside their own network. The answer decides which kinds of solution are possible at all.
- **Likely knows:** AI / data science lead, Enterprise architect, Security / compliance officer
- **Look for evidence in:** AI policy, approved services list, data protection assessments, existing Azure AI deployments
- **Typically blocks:** Model hosting; region selection; agent platform choice

### QB-AI-12 · How predictable are the steps from a request to the result?

- **Why it matters:** Finding an answer needs much less than a fixed procedure, and a fixed procedure much less than a case that is different each time.
- **Ask when:** L0 answered: the solution has to understand or write free text, or to judge cases.
- **Options:**
  - **A. One step: find or write the answer**: ➕ simple to build and to check · ➖ can't carry out a procedure · → only knowledge and instructions are needed
  - **B. A fixed order of steps, such as asking back, checking and opening a ticket**: ➕ can be described and tested step by step · ➖ changes when the procedure changes · → needs a procedure with connections to other systems
  - **C. Open: the next step depends on the case and on our own rules or calculations**: ➕ handles difficult cases · ➖ much more to build, test and look after · → needs own logic and people who can develop it
- **Explain (choice 5):** Answering "How many days off do I have?" is one step. Reporting a broken laptop always follows the same steps. Checking an insurance claim can take a different path each time. The answer decides how powerful the technology must be and who can maintain it.
- **Likely knows:** Product owner, Business owner
- **Look for evidence in:** Process descriptions, example cases, work instructions
- **Typically blocks:** AI platform; agent design; who maintains it

## `TOP-ai` · L2 Constraint

### QB-AI-05 · How fresh must the knowledge behind the answers be?

- **Why it matters:** The time from a change to a correct answer decides how the solution reads its sources, and it can be measured.
- **Ask when:** L1 answered (QB-AI-03).
- **Options:**
  - **A. Within minutes**: ➕ answers are always current · ➖ more load on the source systems · → reads the source for each answer; the source must cope with this
  - **B. By the next day**: ➕ good balance of freshness and effort · ➖ answers can be outdated for a short time · → regular updates; show how old the information is
  - **C. With the next approved release of the content**: ➕ only checked content is used · ➖ outdated between releases · → approval of content; answers name the version
- **Explain (choice 5):** If a policy changes today, when must the assistant answer with the new version? Within minutes, by tomorrow, or after the next content release?
- **Likely knows:** Product owner, AI / data science lead
- **Look for evidence in:** Content update frequency, source system change logs, publishing processes
- **Typically blocks:** Ingestion pattern; index design

### QB-AI-06 · When the agent changes something, who should appear as the one who did it, and must it also work when nobody is signed in?

- **Why it matters:** This decides whose rights apply, what the records show and whether the agent can work in the background.
- **Ask when:** L1 answered (QB-AI-02).
- **Options:**
  - **A. The person who uses it; it works only while they are signed in**: ➕ never more rights than the person; clear records · ➖ no work in the background or on a schedule · → acts with the rights of the signed-in person
  - **B. The agent itself; it also works when nobody is signed in**: ➕ works unattended and for many people · ➖ standing rights that must be limited · → needs its own account with narrow rights and a responsible person
  - **C. The person for reading, the agent for certain actions**: ➕ people see only what they may see; some steps run on their own · ➖ two rules to explain and check · → needs a list of actions that the agent may do itself
- **Explain (choice 5):** If the agent updates a customer record, should the history say "Jane Doe" or "service agent"? And should it still work at night when Jane is not there? The answer decides which rights the agent gets and what an audit shows.
- **Likely knows:** Identity architect, Security / compliance officer
- **Look for evidence in:** Identity standards, app consent policy, audit requirements
- **Typically blocks:** Agent identity; tool permissions; audit design

### QB-AI-07 · How must users be told they are dealing with AI, and what should they see?

- **Why it matters:** Transparency is a Responsible AI principle and, in some jurisdictions, a legal duty; it shapes UI, citations, and disclaimers.
- **Ask when:** L1 answered (QB-AI-03).
- **Options:**
  - **A. Clear AI disclosure plus source citations on every answer**: ➕ strongest transparency and verifiability · ➖ more UI space; citations must be reliable · → citation rendering and source links in every channel
  - **B. Disclosure at the entry point; citations on request**: ➕ cleaner experience · ➖ users may over-trust answers · → disclosure banner; optional "show sources" interaction
  - **C. AI works in the background; disclosure in process documentation**: ➕ no user-facing change · ➖ weak transparency to affected people · → background processing only; documented notice to affected people
- **Explain (choice 5):** Should every answer say "AI-generated, here are the sources", should a notice appear once when people start, or is the AI invisible because it works behind the scenes?
- **Likely knows:** Security / compliance officer, Product owner, Data protection officer
- **Look for evidence in:** AI governance policy, legal guidance on AI disclosure, brand guidelines
- **Typically blocks:** UX design; channel capabilities; compliance sign-off

## `TOP-ai` · L3 Design detail

### QB-AI-08 · How should the solution handle harmful content, jailbreaks, and prompt injection?

- **Why it matters:** Prompts and retrieved content cross a trust boundary; injected instructions can make an agent leak data or take unintended actions (STRIDE tampering and elevation of privilege).
- **Ask when:** L2 answered and a decision point on agent safety or tool access depends on it.
- **Options:**
  - **A. Platform content filters and prompt-attack detection with default settings**: ➕ no build effort; maintained by the platform · ➖ generic thresholds; limited protection against indirect injection in documents · → platform safety features enabled and documented
  - **B. Layered controls: platform filters plus custom blocklists, input and output validation, and tool allow-lists**: ➕ tuned to the domain and risks · ➖ tuning and maintenance effort · → safety layer in the request pipeline; tools restricted per agent
  - **C. Strict isolation: untrusted content never directly triggers actions**: ➕ strongest defense for action-taking agents · ➖ less flexible agent behavior · → deterministic workflows for actions; separate read and act steps; human approval for anything derived from untrusted input
- **Explain (choice 5):** People may try to trick the AI ("ignore your rules"), and a document or email could contain hidden instructions. We can rely on built-in filters, add our own checks, or design so that untrusted text can never trigger actions.
- **Likely knows:** Security / compliance officer, AI / data science lead
- **Look for evidence in:** AI security policy, threat models, red-team findings from similar solutions
- **Typically blocks:** Safety architecture; tool design; human approval design

### QB-AI-09 · What must be logged about AI interactions and agent actions, and for how long?

- **Why it matters:** Logs serve accountability, incident analysis, and evaluation, but prompts and outputs may contain personal or confidential data.
- **Ask when:** L2 answered (QB-AI-06) and a decision point on audit or telemetry depends on it.
- **Options:**
  - **A. Operational telemetry only (no prompts or responses stored)**: ➕ minimal privacy exposure · ➖ hard to investigate wrong answers or actions · → metrics and traces without content; evaluation needs separate consented data
  - **B. Full traces (prompts, retrieved sources, tool calls, outputs) with controlled access and retention**: ➕ complete accountability and debugging · ➖ sensitive data store; privacy review required · → secured trace store with retention policy and access logging
  - **C. An action audit log only (who, what, when, outcome) with content redacted**: ➕ accountability for consequences without storing conversations · ➖ cannot reconstruct why the agent acted · → structured action log per tool call linked to the identity used
- **Explain (choice 5):** If an agent does something wrong, we need to know what happened. We can keep only technical counters, record everything including the conversation, or record just the actions taken.
- **Likely knows:** Security / compliance officer, Data protection officer, AI / data science lead
- **Look for evidence in:** Logging standard, retention schedule, works council agreements, audit requirements
- **Typically blocks:** Telemetry design; audit trail; privacy review

## `TOP-ai` · L4 Verification

### QB-AI-10 · How will we prove answer and action quality before go-live, and keep proving it?

- **Why it matters:** Generative output is probabilistic; only evaluation against agreed thresholds turns quality claims into testable acceptance criteria.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. A curated offline evaluation set with thresholds (for example groundedness, relevance, task success) run in the pipeline**: ➕ repeatable; catches regressions from prompt or model changes · ➖ building and maintaining the set takes domain effort · → evaluation dataset as a versioned artifact; quality gate in CI
  - **B. A pilot with real users rating answers and outcomes**: ➕ real-world signal · ➖ issues reach users first; ratings are noisy · → feedback capture in the UI; pilot exit criteria
  - **C. Continuous online evaluation of sampled production traffic**: ➕ detects drift after go-live · ➖ needs logged content and review capacity · → sampling pipeline and evaluation dashboard; depends on logging choice
- **Explain (choice 5):** Before launch we want proof the AI is good enough, for example "95% of answers to our 200 test questions are correct and cite a source". We can test with a fixed question set, with pilot users, or by checking real traffic.
- **Likely knows:** AI / data science lead, Product owner
- **Look for evidence in:** Test strategy, sample questions from users, existing FAQ and ticket data
- **Typically blocks:** Go-live gate; model or prompt change process

### QB-AI-11 · How will we prove the solution resists misuse and unsafe behavior?

- **Why it matters:** Red teaming provides evidence for safety and security claims required by Responsible AI governance before release.
- **Ask when:** L3 answered (QB-AI-08) and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Internal red-teaming exercise with documented scenarios before go-live**: ➕ domain-aware testing at moderate cost · ➖ internal blind spots · → red-team plan and findings tracked to closure
  - **B. Automated adversarial testing in the pipeline (jailbreak and injection test suites)**: ➕ repeatable on every change · ➖ misses novel attacks · → adversarial test suite as a quality gate
  - **C. Independent external assessment plus sign-off by an AI governance board**: ➕ strongest assurance and accountability · ➖ cost and lead time · → review slot in the delivery plan; impact assessment documented
- **Explain (choice 5):** Red teaming means deliberately trying to make the AI misbehave, for example getting it to reveal confidential data or take an unauthorized action, and fixing what we find before users do.
- **Likely knows:** Security / compliance officer, AI / data science lead
- **Look for evidence in:** AI governance policy, responsible AI impact assessments, previous red-team reports
- **Typically blocks:** Go-live approval; safety acceptance
