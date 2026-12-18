# Question bank: Operations

- **Topics:** `TOP-operations` (Operations)
- **Practices:** Azure Well-Architected Framework (Operational Excellence), Microsoft Cloud Adoption Framework (manage), quality attribute scenarios, site reliability engineering (SLOs and error budgets), arc42 (deployment view)
- **Typically answered by:** Operations lead, Service owner, Platform / infrastructure owner, Delivery lead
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

## `TOP-operations` · L0 Relevance

### QB-OPS-01 · Who runs the solution after go-live?

- **Why it matters:** The future operator sets tooling, skills, handover, and how much operational automation the design must include.
- **Ask when:** Always first for this topic.
- **Options:**
  - **A. Internal IT operations**: ➕ existing processes and tools · ➖ may lack skills for AI or cloud-native services · → design for existing tooling; handover and training planned
  - **B. A partner or managed service provider**: ➕ specialist skills and staffing · ➖ contract boundaries and handover overhead · → clear operational interfaces and runbooks; access model for the provider
  - **C. Not applicable (a time-boxed pilot, decommissioned afterwards)**: ➕ no long-term operations design · ➖ pilots often become production by accident · → topic closed with an explicit decommission date and exit criteria
- **Explain (choice 5):** When the project team leaves, who fixes problems, applies updates, and answers user questions? Your IT team, an external provider, or nobody because it is a short pilot?
- **Likely knows:** Operations lead, Service owner
- **Look for evidence in:** Sourcing strategy, managed service contracts, service catalog
- **Typically blocks:** Operating model; tooling choice; access model

## `TOP-operations` · L1 Direction

### QB-OPS-02 · Which operating model fits the solution?

- **Why it matters:** The operating model decides who owns changes, incidents, and on-call, and therefore how deployment and monitoring are designed.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Central IT operations with separate build and run teams**: ➕ standardized processes · ➖ slower changes; knowledge loss at handover · → formal handover package; change through central processes
  - **B. The product team builds and runs it (DevOps)**: ➕ fast feedback and fixes · ➖ the team carries on-call duty · → full automation; team-owned dashboards and alerts
  - **C. A platform team runs shared services; the application team runs the workload**: ➕ reuse and clear separation · ➖ split responsibilities need clear boundaries · → shared responsibility matrix; platform services consumed through defined interfaces
- **Explain (choice 5):** Some companies have one team build and another run the system, some let the builders also run it, and some split it between a central platform team and the application team.
- **Likely knows:** Operations lead, Delivery lead
- **Look for evidence in:** IT operating model, team topology documents, RACI
- **Typically blocks:** Deployment model; access and on-call design

### QB-OPS-03 · Which support hours do users need?

- **Why it matters:** Support hours set staffing, on-call, alert routing, and the value of automated self-healing.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Business hours in one time zone**: ➕ simple staffing · ➖ out-of-hours incidents wait until morning · → alerts routed to business-hours queues
  - **B. Extended or follow-the-sun across regions**: ➕ global users supported · ➖ multi-site coordination · → alert routing per region; shared runbooks
  - **C. Around the clock with on-call**: ➕ fastest response at any time · ➖ highest staffing cost · → on-call rotation, paging integration, automated remediation
- **Explain (choice 5):** If something breaks at 2 a.m. on a Sunday, does someone need to fix it right away, or can it wait until Monday morning?
- **Likely knows:** Service owner, Operations lead
- **Look for evidence in:** Service level agreements, support contracts, user locations
- **Typically blocks:** Support model; alerting design

## `TOP-operations` · L2 Constraint

### QB-OPS-04 · How quickly must incidents be detected and resolved?

- **Why it matters:** Detection and restore times are the measures of the operability quality attribute scenario and drive monitoring depth and automation.
- **Ask when:** L1 answered (QB-OPS-03).
- **Options:**
  - **A. Detect within one business day; fix by the next business day**: ➕ low monitoring and staffing effort · ➖ users report problems before IT knows · → basic health checks; ticket-based support
  - **B. Detect within 15 minutes through automated alerts; restore within 4 hours**: ➕ proactive operations at moderate cost · ➖ alert tuning and runbooks needed · → health and dependency alerts; runbooks for top failure modes
  - **C. Detect within 5 minutes; restore within 1 hour for severe incidents**: ➕ minimal business impact · ➖ requires 24x7 on-call and automation · → synthetic monitoring, paging, automated rollback
- **Explain (choice 5):** How long can a problem go unnoticed, and how long may it take to fix? For example, "we must know within 15 minutes and be back within 4 hours".
- **Likely knows:** Service owner, Operations lead
- **Look for evidence in:** SLA catalog, incident management process, service tier definitions
- **Typically blocks:** Monitoring design; support model

### QB-OPS-05 · Which monitoring and service management tools must be used?

- **Why it matters:** Mandated tooling determines telemetry export, alert routing, and integration effort.
- **Ask when:** L1 answered (QB-OPS-02).
- **Options:**
  - **A. Azure-native monitoring (Azure Monitor, Application Insights, Log Analytics)**: ➕ built-in integration, low effort · ➖ may duplicate an existing enterprise tool · → diagnostic settings and workbooks in the design
  - **B. Existing enterprise tools (third-party observability and ITSM platforms) are mandatory**: ➕ one pane of glass for operations · ➖ export and integration effort; licence cost · → telemetry export pipeline; alert-to-ticket integration
  - **C. Built-in admin analytics of the SaaS or low-code platform only**: ➕ nothing to build · ➖ limited depth and alerting · → rely on platform admin centers; gaps documented
- **Explain (choice 5):** Operations teams usually have tools they already watch. Should the solution report into Azure's own tools, into the company's existing monitoring and ticketing systems, or only into the product's admin portal?
- **Likely knows:** Operations lead, Platform / infrastructure owner
- **Look for evidence in:** Monitoring standard, ITSM integration guides, tool licences
- **Typically blocks:** Telemetry architecture; alert routing

### QB-OPS-06 · How often and how are changes released to production?

- **Why it matters:** The release process sets pipeline design, environment strategy, and how fast fixes, prompts, or model updates can ship.
- **Ask when:** L1 answered (QB-OPS-02).
- **Options:**
  - **A. Frequent automated deployments through pipelines with approval gates**: ➕ fast, low-risk changes · ➖ requires mature testing · → CI/CD with automated quality gates and progressive exposure
  - **B. Scheduled release windows through a change advisory board**: ➕ controlled, visible changes · ➖ slow fixes; batched risk · → release calendar; emergency change path for incidents
  - **C. Vendor-managed updates (SaaS); the customer only configures**: ➕ no deployment effort · ➖ behavior can change without notice · → change monitoring of vendor releases; regression checks after updates
- **Explain (choice 5):** Can the team ship a fix the same day, must changes wait for a monthly approved window, or does the software vendor push updates itself?
- **Likely knows:** Operations lead, Delivery lead
- **Look for evidence in:** Change management policy, CAB calendar, pipeline standards
- **Typically blocks:** Pipeline design; environment strategy

## `TOP-operations` · L3 Design detail

### QB-OPS-07 · Which signals must the primary operations dashboard show?

- **Why it matters:** Signal selection decides instrumentation, data volume, and what operators can act on.
- **Ask when:** L2 answered (QB-OPS-04) and a decision point on monitoring depends on it.
- **Options:**
  - **A. Technical health (errors, latency, dependency status, saturation)**: ➕ fast incident detection · ➖ says little about user value · → standard metrics, traces, and dependency maps
  - **B. Business and usage signals (adoption, task success, cost per transaction)**: ➕ connects operations to business outcomes · ➖ custom events and privacy review · → custom telemetry events and business dashboards
  - **C. AI quality and safety signals (groundedness, user feedback, blocked content, tool errors)**: ➕ detects silent quality decay · ➖ requires evaluation tooling and logged content · → AI telemetry and online evaluation feeding the dashboard
- **Explain (choice 5):** A dashboard can show whether the system is up, whether people use it successfully, or whether the AI answers are still good and safe. We need to choose what the operations team sees first.
- **Likely knows:** Operations lead, Service owner
- **Look for evidence in:** Monitoring standards, existing dashboards, KPI definitions
- **Typically blocks:** Telemetry design; alerting

### QB-OPS-08 · How should infrastructure and configuration be managed?

- **Why it matters:** The configuration approach decides reproducibility across environments, drift risk, and who can change behavior such as prompts or topics.
- **Ask when:** L2 answered (QB-OPS-06) and a decision point on deployment or environments depends on it.
- **Options:**
  - **A. Everything as code (infrastructure, configuration, prompts) through pipelines**: ➕ reproducible, reviewable, auditable · ➖ business users cannot change content directly · → IaC and configuration repositories; no manual portal changes
  - **B. Infrastructure as code; business configuration in an admin interface**: ➕ business agility for content and topics · ➖ configuration drift between environments · → export and promotion process for business configuration
  - **C. Manual configuration with documented runbooks**: ➕ low initial effort · ➖ error-prone and hard to reproduce · → detailed runbooks and configuration audits
- **Explain (choice 5):** Should every setting, including the AI's instructions, be stored as code and deployed automatically, or may business admins change some settings in a portal, or is everything set up by hand?
- **Likely knows:** Platform / infrastructure owner, Operations lead
- **Look for evidence in:** IaC standards, platform governance, existing deployment practices
- **Typically blocks:** Deployment pipeline; environment promotion

## `TOP-operations` · L4 Verification

### QB-OPS-09 · How will operational readiness be proven before handover?

- **Why it matters:** Readiness evidence prevents handing over a system that cannot be monitored, supported, or recovered.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Operational readiness review signed by the operations lead (runbooks, alerts, on-call, access)**: ➕ structured and auditable · ➖ checklist can be ticked without proof · → readiness checklist in the delivery plan
  - **B. Game day: simulate incidents and measure detection and resolution times**: ➕ proves people, process, and tooling together · ➖ planning effort · → scripted incident scenarios run before go-live
  - **C. Hypercare period with the joint team and exit criteria**: ➕ real-world learning with a safety net · ➖ extends project cost · → hypercare duration and exit criteria in the plan
- **Explain (choice 5):** Before the operations team takes over, we check that they can actually run it, by reviewing a checklist, by practicing a simulated outage, or by running it together for a few weeks first.
- **Likely knows:** Operations lead, Delivery lead
- **Look for evidence in:** Service transition process, handover templates, previous go-live reports
- **Typically blocks:** Go-live readiness; handover plan

### QB-OPS-10 · How will service levels be tracked after go-live?

- **Why it matters:** Ongoing service-level evidence keeps operations accountable and shows when the architecture needs to change.
- **Ask when:** L3 answered (QB-OPS-07) and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. SLO dashboards with an error-budget policy**: ➕ objective trigger for reliability work · ➖ requires agreement on budget policy · → SLO definitions and burn-rate alerts
  - **B. Monthly service review with KPIs and incident trends**: ➕ simple, business-friendly · ➖ slow feedback loop · → service review report generated from monitoring data
  - **C. Contractual SLA reporting by the provider**: ➕ clear accountability for outsourced operations · ➖ SLA metrics may not match user experience · → provider reporting requirements in the contract
- **Explain (choice 5):** After launch, how do we know the service is as good as promised? Live targets with automatic warnings, a monthly report, or the provider's contractual report.
- **Likely knows:** Service owner, Operations lead
- **Look for evidence in:** Service review templates, SLA reports, managed service contracts
- **Typically blocks:** Monitoring design; service governance
