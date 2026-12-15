# Question bank: Business context and scope

- **Topics:** `TOP-business` (Business context & goals), `TOP-scope` (Scope boundaries)
- **Practices:** arc42 (introduction and goals, constraints), C4 model (system context), ATAM-style trade-offs, quality attribute scenarios, Azure Well-Architected Framework, Microsoft Cloud Adoption Framework (strategy and plan)
- **Typically answered by:** Business owner, Product owner, Finance / procurement, Enterprise architect, Delivery lead
- **Version:** 1.3.0

`arch-clarify` uses these questions as starting points. It picks questions for
the topic's allowed depth (current level + 1; an L3 question only when it blocks a
decision point, an L4 question only from maturity M3), adapts the wording to the
evidence it already has, and scores them with the priority formula. It asks
only what the context can't answer and what blocks the next step, one
question at a time; the rest go to the meeting's question sheet. Positions
1, 5, and 6 of the six-choice contract are fixed by the skill and aren't
repeated here. Each question below supplies
exactly three neutral options for positions 2-4.

## `TOP-business` · L0 Relevance

### QB-BUS-01 · What kind of outcome is this engagement expected to deliver?

- **Why it matters:** A measurable business outcome justifies production-grade architecture; an exploratory engagement justifies a lighter, disposable one.
- **Ask when:** Always first for this topic.
- **Options:**
  - **A. A measurable business outcome**: ➕ clear yardstick for every trade-off · ➖ needs a baseline and KPI owner before design · → architecture must be production-grade and instrumented to prove the outcome
  - **B. Exploration or proof of value**: ➕ fast, cheap, low commitment · ➖ results may not carry over to production · → time-boxed prototype; design decisions recorded as provisional
  - **C. A mandated change (compliance, end of life, merger)**: ➕ funding and urgency are given · ➖ little room to optimize for value · → constraints and deadlines dominate; scope is fixed by the mandate
- **Explain (choice 5):** We want to know why this is being built. "Cut ticket handling time by 30%" leads to a different design than "see whether agents can help our sales team" or "replace the old portal before its support ends in June".
- **Likely knows:** Business owner, Product owner
- **Look for evidence in:** RFP or statement of work, business case, kickoff deck, sponsor emails, workshop transcripts
- **Typically blocks:** Solution maturity target; build vs. prototype approach

## `TOP-business` · L1 Direction

### QB-BUS-02 · Which outcome defines success in the first 6 to 12 months?

- **Why it matters:** The primary outcome decides which quality attributes win when they conflict and what the solution must measure from day one.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Employee productivity (time saved, less manual work)**: ➕ broad internal benefit, quick wins · ➖ value is hard to attribute and easy to overstate · → adoption program and usage telemetry are part of the architecture
  - **B. Customer experience or revenue**: ➕ directly visible business value · ➖ external exposure raises brand and reliability risk · → higher availability, latency, and content-safety targets; external identity likely
  - **C. Risk reduction, compliance, or cost avoidance**: ➕ strong executive backing, clear acceptance criteria · ➖ benefit is invisible to users, so adoption is weak · → auditability and traceability dominate the design
- **Explain (choice 5):** Pick the result the sponsor will report on first. For example, an HR assistant could be judged on hours saved by HR staff (A), on employee satisfaction scores (B), or on fewer policy breaches (C).
- **Likely knows:** Business owner, Product owner
- **Look for evidence in:** Business case, OKR documents, steering committee slides, RFP objectives section
- **Typically blocks:** Quality attribute priorities; telemetry design; channel choice

### QB-BUS-03 · Who sponsors the solution and how are business decisions made?

- **Why it matters:** Architecture decisions need an accountable approver; a missing or diffuse sponsor turns every trade-off into an escalation.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. One executive sponsor with decision authority**: ➕ fast, clear decisions · ➖ single point of failure if the sponsor changes role · → decision records name one approver; short review loops
  - **B. Steering committee across business units**: ➕ broad buy-in, shared funding · ➖ slower decisions, competing priorities · → design must allow per-unit variation (configuration, multi-tenancy of content)
  - **C. IT-led initiative with business consulted**: ➕ strong technical ownership · ➖ risk of weak business pull and adoption · → extra validation of business requirements before costly decisions
- **Explain (choice 5):** Someone must say "yes, we accept this trade-off". For example, if a faster design costs more, who signs it off: a single VP, a committee that meets monthly, or the CIO's team?
- **Likely knows:** Business owner, Delivery lead
- **Look for evidence in:** Project charter, RACI matrix, governance slide in the kickoff deck, org charts
- **Typically blocks:** Decision approval path; phasing governance

## `TOP-business` · L2 Constraint

### QB-BUS-04 · Which KPIs will be measured, and what target values count as success?

- **Why it matters:** KPIs become measurable acceptance criteria; without targets, no design can be shown to be good enough.
- **Ask when:** L1 answered (QB-BUS-02).
- **Options:**
  - **A. Adoption KPIs (active users, sessions, tasks completed)**: ➕ easy to measure from platform analytics · ➖ usage does not prove value · → built-in usage reports suffice; little custom telemetry
  - **B. Efficiency KPIs against a baseline (handling time, cycle time)**: ➕ credible value story · ➖ requires a pre-go-live baseline measurement · → baseline capture becomes a delivery task; process events must be logged
  - **C. Financial KPIs (cost per case, revenue uplift)**: ➕ speaks the sponsor's language · ➖ needs data from finance or CRM systems and longer observation · → integration with business systems for KPI calculation
- **Explain (choice 5):** A KPI is a number with a target, such as "70% of agents use it weekly", "average case time drops from 12 to 8 minutes", or "cost per case falls by 2 EUR".
- **Likely knows:** Business owner, Product owner, Finance / procurement
- **Look for evidence in:** Business case, benefit realization plan, existing BI dashboards, RFP success criteria
- **Typically blocks:** Telemetry and analytics design; acceptance criteria

### QB-BUS-05 · Which business timeline is the value tied to?

- **Why it matters:** The value date sets how much can be built versus bought or configured, and how much risk the architecture can carry.
- **Ask when:** L1 answered (QB-BUS-02).
- **Options:**
  - **A. A hard external event (regulation, contract end, season)**: ➕ clear focus, no scope creep · ➖ no slack for surprises · → favor managed and proven services; defer custom build
  - **B. An internal planning cycle (budget year, quarterly review)**: ➕ some flexibility in scope · ➖ date can still become political · → plan an MVP that fits the cycle with a phased roadmap
  - **C. No hard date, value delivered incrementally**: ➕ room to explore and learn · ➖ risk of drifting without commitment · → evolutionary architecture with frequent releases
- **Explain (choice 5):** When must the business see results? For example, a tax season, a contract with an old vendor ending in March, or simply "as soon as it is useful".
- **Likely knows:** Business owner, Delivery lead
- **Look for evidence in:** Project plan, contracts, regulatory notices, steering committee minutes
- **Typically blocks:** Build vs. buy; MVP scope; delivery approach

### QB-BUS-06 · Who holds budget authority, and how is funding released?

- **Why it matters:** The funding model shapes what can be committed up front (reservations, licences) and links business goals to `TOP-cost`.
- **Ask when:** L1 answered (QB-BUS-03).
- **Options:**
  - **A. The sponsor holds a multi-year budget**: ➕ allows long-term commitments and reservations · ➖ larger up-front approval effort · → reserved capacity and licence commitments are options
  - **B. Stage-gated funding per phase, released on evidence**: ➕ limits financial risk · ➖ each phase must prove value before the next · → architecture must deliver measurable value per phase; avoid long-term commitments early
  - **C. Funded from an existing IT run budget**: ➕ no new approval needed · ➖ tight cap, competes with other services · → favor shared platforms and consumption pricing
- **Explain (choice 5):** We need to know who can say "yes" to spending. For example, a department head with a fixed annual budget, a phase-by-phase approval by a committee, or the IT department absorbing the cost.
- **Likely knows:** Finance / procurement, Business owner
- **Look for evidence in:** Business case, funding approvals, procurement records, budget plans
- **Typically blocks:** Licensing model; commitment vs. consumption pricing

## `TOP-business` · L3 Design detail

### QB-BUS-07 · When goals conflict, which should win: speed, quality, or cost?

- **Why it matters:** An explicit priority order is the input for ATAM-style trade-off decisions; without it every decision point stalls.
- **Ask when:** L2 answered and a decision point involves a speed, quality, or cost trade-off.
- **Options:**
  - **A. Speed to market wins**: ➕ early value and feedback · ➖ technical debt and later rework · → prefer SaaS, low-code, and managed services; accept platform limits
  - **B. Quality and risk control win**: ➕ robust, auditable result · ➖ later go-live, higher build cost · → more environments, testing, and reviews; custom components where platforms fall short
  - **C. Lowest cost wins**: ➕ easier funding and approval · ➖ fewer redundancy and performance margins · → shared and consumption-based services; reduced availability targets
- **Explain (choice 5):** Most projects cannot be fast, perfect, and cheap at once. For example, if going live a month earlier means skipping a second region, would you accept that?
- **Likely knows:** Business owner, Product owner
- **Look for evidence in:** Steering committee decisions, risk register, prior project post-mortems
- **Typically blocks:** Hosting model; build vs. buy; redundancy level

### QB-BUS-08 · Where should the data for KPI measurement come from?

- **Why it matters:** KPIs that rely on custom events need instrumentation designed in, not bolted on after go-live.
- **Ask when:** L2 answered (QB-BUS-04) and a decision point on telemetry or analytics depends on it.
- **Options:**
  - **A. Built-in platform analytics (for example Copilot or Teams usage reports)**: ➕ no build effort · ➖ limited to what the platform exposes · → no custom telemetry store; KPIs limited to usage
  - **B. Custom telemetry from the solution feeding a BI model**: ➕ any KPI can be computed · ➖ build effort and privacy review for user-level data · → telemetry schema, analytics store, and dashboards become components
  - **C. Measured in business systems or surveys outside the solution**: ➕ trusted source of truth · ➖ slow feedback and weak attribution · → integration or manual reporting; solution only tags its transactions
- **Explain (choice 5):** To prove "time saved", someone has to collect numbers. They can come from the product's own reports, from events we add to the solution, or from systems like CRM and employee surveys.
- **Likely knows:** Product owner, Business owner
- **Look for evidence in:** Existing BI reports, analytics platform standards, works council agreements on user monitoring
- **Typically blocks:** Telemetry architecture; privacy review scope

## `TOP-business` · L4 Verification

### QB-BUS-09 · How will we prove that the success outcome was achieved?

- **Why it matters:** A verification method agreed up front turns the business goal into a testable acceptance criterion for the final maturity level.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Before-and-after measurement against a baseline, signed off by the sponsor**: ➕ simple and credible · ➖ other changes in the period can distort results · → baseline capture before go-live; KPI dashboard at go-live
  - **B. Controlled pilot with a comparison group**: ➕ strongest evidence of causation · ➖ more effort, and some users wait longer · → ring-based rollout and per-group telemetry required
  - **C. Qualitative acceptance (sponsor review plus user survey)**: ➕ fast and cheap · ➖ weak evidence for scale-out funding · → survey tooling; minimal instrumentation
- **Explain (choice 5):** At some point someone will ask "did it work?". We can compare numbers before and after, compare a pilot group with a group that does not use it yet, or ask users and the sponsor for their judgment.
- **Likely knows:** Business owner, Product owner
- **Look for evidence in:** Benefit realization plan, pilot plans, previous project evaluations
- **Typically blocks:** Rollout strategy; acceptance criteria

## `TOP-scope` · L0 Relevance

### QB-BUS-10 · Is there a first release that is smaller than the full vision?

- **Why it matters:** A phased MVP lets the architecture defer decisions; a single full release forces them all up front.
- **Ask when:** Always first for this topic.
- **Options:**
  - **A. Yes, an MVP followed by planned increments**: ➕ early value, decisions can be deferred · ➖ requires discipline about what is out · → architecture must document what later phases need from today's design
  - **B. No, a single release with the full scope**: ➕ one design, one approval cycle · ➖ high delivery risk and late feedback · → all decision points must be resolved before build starts
  - **C. Proof of concept only, no production scope yet**: ➕ minimal commitment · ➖ results may be discarded · → scope topic closed at a light level; production scope re-assessed later
- **Explain (choice 5):** Do you plan to start small and grow, or launch everything at once? For example, starting with one department and one use case is an MVP.
- **Likely knows:** Product owner, Delivery lead
- **Look for evidence in:** Roadmap, statement of work, RFP scope section, kickoff deck
- **Typically blocks:** Phasing; decision deferral

## `TOP-scope` · L1 Direction

### QB-BUS-11 · What is explicitly not in the MVP?

- **Why it matters:** Explicit exclusions prevent hidden requirements from inflating the design and make deferred decisions visible.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. No write-back integrations (MVP reads and advises only)**: ➕ much lower security and integration risk · ➖ users still finish tasks by hand · → read-only permissions; action-taking deferred to a later phase
  - **B. Only one user group, region, or business unit**: ➕ small, controllable rollout · ➖ design may not reveal multi-region or multi-language needs · → design for later expansion; avoid hard-coding one organization
  - **C. No custom UI (MVP lives in an existing channel)**: ➕ fast delivery, familiar for users · ➖ limited by the host channel's capabilities · → solution built as an extension of the host platform
- **Explain (choice 5):** Saying what is out is as important as saying what is in. For example, "the MVP answers questions about travel policy but will not book trips yet".
- **Likely knows:** Product owner, Business owner
- **Look for evidence in:** Backlog, statement of work exclusions, workshop notes, RFP
- **Typically blocks:** MVP architecture; permission scopes; channel choice

### QB-BUS-12 · Where does the solution's own responsibility end and existing systems begin?

- **Why it matters:** The C4 system-context boundary decides which components we design and own versus which we only integrate with.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. The solution owns its UI, logic, and data store**: ➕ full control of the design · ➖ more to build, secure, and operate · → full C4 container design; own data lifecycle
  - **B. The solution extends an existing platform (for example Copilot, Teams, or a CRM)**: ➕ reuses identity, UI, and governance · ➖ bound by the platform's limits and roadmap · → few own components; platform constraints become architecture constraints
  - **C. The solution orchestrates existing systems and owns no master data**: ➕ no new system of record · ➖ depends on many owners and interfaces · → integration and identity propagation dominate the design
- **Explain (choice 5):** Picture a box around "our solution". Is it a new application, an add-on to something you already use, or a coordinator between systems you already have?
- **Likely knows:** Enterprise architect, Product owner
- **Look for evidence in:** Enterprise architecture repository, CMDB, existing context diagrams, RFP
- **Typically blocks:** System context; ownership model; integration scope

## `TOP-scope` · L2 Constraint

### QB-BUS-13 · How are phases after the MVP planned and triggered?

- **Why it matters:** The phasing model sets how much later-phase capability the MVP architecture must anticipate.
- **Ask when:** L1 answered (QB-BUS-11).
- **Options:**
  - **A. Fixed roadmap with dated phases**: ➕ predictable for stakeholders · ➖ commits to scope before learning · → design for all planned phases now
  - **B. Evidence-gated phases (next phase starts when KPIs are met)**: ➕ invests only in proven value · ➖ later scope is uncertain · → design for the next phase only; keep extension points open
  - **C. Continuous backlog without formal phases**: ➕ maximum flexibility · ➖ hard to plan reviews and budgets · → evolutionary architecture; decisions revisited each release
- **Explain (choice 5):** After the first release, what decides what comes next? A dated plan, a "go" only when the numbers prove value, or a running list of improvements?
- **Likely knows:** Product owner, Delivery lead
- **Look for evidence in:** Roadmap, funding plan, steering committee minutes
- **Typically blocks:** Extensibility; decision deferral

### QB-BUS-14 · Which non-negotiable qualities must the MVP already meet, even if features are cut?

- **Why it matters:** An MVP with real users or real data still needs production-grade controls; this sets the minimum bar for every later decision.
- **Ask when:** L1 answered (QB-BUS-11).
- **Options:**
  - **A. Full production security and compliance from day one**: ➕ no rework before scale-out · ➖ slower MVP · → all security and compliance decision points must close before MVP go-live
  - **B. Production security, but reduced availability and scale**: ➕ real data with a faster start · ➖ outages may hurt early adoption · → single region, limited users; reliability upgrade planned for scale-out
  - **C. Pilot grade with test or anonymized data only**: ➕ fastest, lowest risk · ➖ users cannot judge real value · → rework before production; real data excluded by design
- **Explain (choice 5):** Even a first version has a floor. For example, it might have only one feature but already be allowed to see real HR records, which means real security controls are needed.
- **Likely knows:** Product owner, Security / compliance officer
- **Look for evidence in:** Security policy, pilot governance rules, data protection guidance
- **Typically blocks:** MVP security baseline; environment design

## `TOP-scope` · L3 Design detail

### QB-BUS-15 · How far should the MVP architecture prepare for later phases?

- **Why it matters:** Preparing too little causes rework; preparing too much wastes budget on capabilities that may never ship.
- **Ask when:** L2 answered (QB-BUS-13) and a decision point on extensibility depends on it.
- **Options:**
  - **A. Design for all known later phases now**: ➕ least rework · ➖ higher MVP cost and complexity · → extension points, data model, and permissions designed for the full scope
  - **B. Prepare only for the most likely next phase**: ➕ balanced cost and flexibility · ➖ some rework if plans change · → one documented extension path; other phases deferred
  - **C. Build only the MVP and accept rework**: ➕ lowest MVP cost, fastest learning · ➖ possible re-platforming later · → decisions recorded as provisional with revisit triggers
- **Explain (choice 5):** If phase 2 adds booking trips, should the MVP already have the permissions and data model for bookings, or do we add them when we get there?
- **Likely knows:** Product owner, Enterprise architect
- **Look for evidence in:** Roadmap, architecture principles, previous re-platforming experiences
- **Typically blocks:** Data model; permission scope; component boundaries

### QB-BUS-16 · Who decides on scope changes during delivery?

- **Why it matters:** The change authority determines how quickly the architecture can react when assumptions turn out to be wrong.
- **Ask when:** L2 answered and a decision point depends on scope stability.
- **Options:**
  - **A. The product owner, within agreed budget and time**: ➕ fast, local decisions · ➖ scope may drift from the sponsor's intent · → architecture decisions can be revisited within each release
  - **B. A steering committee through change control**: ➕ controlled and transparent · ➖ slow; changes batch up · → design stability matters; fewer late changes
  - **C. Fixed-scope contract with priced change requests**: ➕ predictable cost · ➖ discourages learning and adjustment · → architecture must be complete and signed off before build
- **Explain (choice 5):** When something new comes up mid-project, who can say "yes, add it" or "no, later"?
- **Likely knows:** Delivery lead, Finance / procurement
- **Look for evidence in:** Contract, project charter, governance model
- **Typically blocks:** Decision timing; contract-driven design freeze

## `TOP-scope` · L4 Verification

### QB-BUS-17 · How will we confirm that the delivered scope matches what was agreed?

- **Why it matters:** Scope verification closes the loop between requirements, design decisions, and acceptance.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Traceability from each in-scope requirement to a test and a demo sign-off**: ➕ complete, auditable evidence · ➖ upfront effort to maintain the trace · → requirement IDs referenced in decisions and tests
  - **B. Sponsor demo per phase with acceptance**: ➕ lightweight and fast · ➖ gaps can slip through · → demo scenarios derived from scope statements
  - **C. Formal user acceptance testing with exit criteria**: ➕ users confirm fitness for purpose · ➖ needs test users and time · → UAT environment and representative test data required
- **Explain (choice 5):** At the end we must check "did we build what we agreed, and nothing important is missing?". That can be a formal checklist, a demo to the sponsor, or a test phase with real users.
- **Likely knows:** Delivery lead, Product owner
- **Look for evidence in:** Test strategy, contract acceptance clauses, quality plan
- **Typically blocks:** Acceptance plan; environment needs
