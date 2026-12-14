# Question bank: AI and agents

- **Topics:** `TOP-ai` (AI & agents)
- **Practices:** Microsoft Responsible AI Standard (human oversight, transparency, safety, fairness, privacy, accountability), Azure Well-Architected Framework (AI workloads), Zero Trust, STRIDE, quality attribute scenarios, ATAM-style trade-offs
- **Typically answered by:** AI / data science lead, Product owner, Business owner, Security / compliance officer, Data protection officer
- **Version:** 1.2.0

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

### QB-AI-01 · Does the solution use generative AI, and does it only answer or also take actions?

- **Why it matters:** Action-taking agents carry far higher risk than answer-only assistants: they need human oversight, scoped identities, and action audit trails.
- **Ask when:** Always first for this topic.
- **Options:**
  - **A. Answers only (search, summarize, draft; a person acts)**: ➕ lower risk; mistakes are visible before use · ➖ automation benefit stays limited · → read-only access; grounding and transparency dominate the design
  - **B. Takes actions in other systems (create, update, send, approve)**: ➕ end-to-end automation and larger benefit · ➖ errors have real consequences · → tool permissions, human approval, and action logging become mandatory
  - **C. Not applicable (no generative AI in the solution)**: ➕ no AI-specific risks · ➖ none; revisit if AI is added later · → topic closed; documented as out of scope
- **Explain (choice 5):** An assistant that drafts an email for you to send only answers. An agent that sends the email itself, books a meeting, or changes a record takes actions.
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

### QB-AI-03 · Which knowledge sources should answers be grounded on?

- **Why it matters:** Grounding sources determine retrieval architecture, permission trimming, freshness, and the main hallucination and oversharing risks.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Microsoft 365 content the user can already access (SharePoint, OneDrive, Teams, mail)**: ➕ no new index; permissions respected by the platform · ➖ answer quality depends on content hygiene and permissions · → Microsoft Graph or Copilot grounding; oversharing clean-up before go-live
  - **B. Curated business documents and line-of-business data in a dedicated index**: ➕ controlled scope and quality · ➖ ingestion, chunking, and permission sync to build · → own search index and ingestion pipeline; security trimming design
  - **C. General model knowledge plus web search**: ➕ broad coverage without content work · ➖ unverifiable, may contradict company rules · → web grounding policies and citations; not suitable for company-specific facts
- **Explain (choice 5):** Grounding means the AI answers from sources we choose rather than from memory. For example, the HR policy library in SharePoint, a curated set of product manuals, or public web results.
- **Likely knows:** AI / data science lead, Product owner
- **Look for evidence in:** Content inventory, SharePoint site maps, knowledge-base exports
- **Typically blocks:** Retrieval architecture; data access model

### QB-AI-04 · Where may the AI models run, and who chooses them?

- **Why it matters:** Model hosting decides data flow, residency, model choice, capacity control, and operational responsibility.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. The platform's built-in models (for example Microsoft 365 Copilot or Copilot Studio managed models)**: ➕ no model operations; covered by platform commitments · ➖ limited model choice and tuning · → SaaS or low-code agent platform; platform data handling terms apply
  - **B. Models deployed in the customer's own Azure subscription (for example through Azure AI Foundry)**: ➕ choice of models, regions, and capacity · ➖ customer operates quotas, deployments, and upgrades · → model deployments in the landing zone; private networking and quota management
  - **C. Self-hosted or open-weight models in a controlled environment**: ➕ maximum control and isolation · ➖ GPU capacity, patching, and safety tooling to build · → GPU compute, model serving, and own content safety layer
- **Explain (choice 5):** You can use the AI that comes built into products you already license, run chosen models in your own Azure account, or host models entirely yourself, for example for very strict data rules.
- **Likely knows:** AI / data science lead, Enterprise architect, Security / compliance officer
- **Look for evidence in:** AI policy, approved services list, data protection assessments, existing Azure AI deployments
- **Typically blocks:** Model hosting; region selection; agent platform choice

## `TOP-ai` · L2 Constraint

### QB-AI-05 · How fresh must the grounding knowledge be?

- **Why it matters:** Freshness sets the indexing pattern and is a measurable quality attribute (time from source change to correct answer).
- **Ask when:** L1 answered (QB-AI-03).
- **Options:**
  - **A. Near real time (minutes), through live lookups or tool calls**: ➕ always current answers · ➖ latency and load on source systems · → runtime tool calls instead of indexing; source capacity in scope
  - **B. Hourly or daily index refresh**: ➕ good balance of freshness and cost · ➖ short windows of outdated answers · → incremental indexing with change detection and freshness indicators
  - **C. Curated corpus updated on release (weekly or less often)**: ➕ fully reviewed, stable content · ➖ outdated between releases · → content approval workflow; version-stamped answers
- **Explain (choice 5):** If a policy changes today, when must the assistant answer with the new version? Within minutes, by tomorrow, or after the next content release?
- **Likely knows:** Product owner, AI / data science lead
- **Look for evidence in:** Content update frequency, source system change logs, publishing processes
- **Typically blocks:** Ingestion pattern; index design

### QB-AI-06 · Under whose identity should the agent act?

- **Why it matters:** User-delegated versus agent identity decides least privilege, audit attribution, and whether actions can run without a user present.
- **Ask when:** L1 answered (QB-AI-02).
- **Options:**
  - **A. The signed-in user's identity (delegated, on behalf of)**: ➕ never exceeds the user's rights; clear attribution · ➖ no background or scheduled actions · → on-behalf-of token flow; per-user consent and throttling
  - **B. Its own agent or application identity**: ➕ runs unattended and across users · ➖ standing permissions; the agent must enforce authorization · → dedicated agent identity with narrowly scoped permissions and an owner
  - **C. Mixed: reads as the user, acts through its own identity for specific actions**: ➕ least privilege for reads; controlled automation · ➖ two models to secure and explain · → per-tool identity matrix; action-level authorization checks
- **Explain (choice 5):** When the agent updates a record, is it "you" doing it with your permissions, or the agent with its own account, like a system user? Audit logs will show different names.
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
