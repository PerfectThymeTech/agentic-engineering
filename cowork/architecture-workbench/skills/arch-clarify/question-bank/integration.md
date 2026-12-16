# Question bank: Integration

- **Topics:** `TOP-integration` (Integration)
- **Practices:** C4 model (system context and containers), arc42 (context and scope, runtime view), Azure Well-Architected Framework (Reliability, Security, Operational Excellence), Zero Trust (network segmentation), quality attribute scenarios
- **Typically answered by:** Integration owner, Enterprise architect, Platform / infrastructure owner, Service owner
- **Version:** 1.3.1

`arch-clarify` uses these questions as starting points. It picks questions for
the topic's allowed depth (current level + 1; an L3 question only when it blocks a
decision point, an L4 question only from maturity M3), adapts the wording to the
evidence it already has, and scores them with the priority formula. It asks
only what the context can't answer and what blocks the next step, one
question at a time; the rest go to the meeting's question sheet. Positions
1, 5, and 6 of the six-choice contract are fixed by the skill and aren't
repeated here. Each question below supplies
exactly three neutral options for positions 2-4.

## `TOP-integration` · L0 Relevance

### QB-INT-01 · Must the solution talk to other systems beyond its host platform?

- **Why it matters:** Every integration adds a dependency, a trust boundary, and an owner to coordinate with; their number and direction shape the C4 context.
- **Ask when:** Always first for this topic.
- **Options:**
  - **A. Yes, read-only lookups**: ➕ low risk; failures do not corrupt data · ➖ users still act in the other systems themselves · → read permissions only; caching options open
  - **B. Yes, reads and writes or triggers transactions**: ➕ end-to-end automation · ➖ consistency, idempotency, and authorization become critical · → write paths need error handling, audit, and possibly human approval
  - **C. Not applicable (self-contained, no external systems)**: ➕ simplest design · ➖ must be revisited when scope grows · → topic closed; C4 context shows no external systems
- **Explain (choice 5):** For example, an assistant may only look up order status in SAP (read), or also create a return order in SAP (write), or work only with its own content (none).
- **Likely knows:** Enterprise architect, Product owner
- **Look for evidence in:** Process maps, RFP, application landscape, CMDB
- **Typically blocks:** System context; permission scope; human approval design

## `TOP-integration` · L1 Direction

### QB-INT-02 · Which kinds of systems must the solution talk to?

- **Why it matters:** The system type sets the available connectors, protocols, network paths, and authentication options.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Microsoft cloud services (Microsoft 365, Dynamics 365, Power Platform)**: ➕ native connectors and shared identity · ➖ bound to Microsoft API limits and throttling · → Microsoft Graph or Dataverse APIs; delegated or app permissions in Entra ID
  - **B. Other SaaS applications (for example ITSM, CRM, or HR SaaS)**: ➕ modern APIs are usually available · ➖ separate identity and vendor rate limits · → OAuth app registrations or connectors per vendor; vendor quotas in the capacity plan
  - **C. On-premises or legacy systems (mainframe, on-premises ERP, databases, file shares)**: ➕ unlocks core business data · ➖ network access, old protocols, and limited capacity · → hybrid connectivity (gateway, VPN, ExpressRoute) or an API facade
- **Explain (choice 5):** Which systems are involved: Microsoft products such as Outlook or Dynamics, other cloud products your company subscribes to, or systems running in your own data center?
- **Likely knows:** Integration owner, Enterprise architect
- **Look for evidence in:** Application inventory, CMDB, integration catalog, architecture diagrams
- **Typically blocks:** Connector strategy; hybrid connectivity

### QB-INT-03 · How should the solution be coupled in time to the other systems?

- **Why it matters:** Synchronous, event-driven, or batch coupling sets latency, failure propagation, and operational complexity.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Synchronous request and response while the user waits**: ➕ immediate results; simple mental model · ➖ the slowest or least available system sets our quality · → timeouts, retries, and circuit breakers per call
  - **B. Asynchronous messages or events**: ➕ decoupled, resilient to outages · ➖ eventual consistency; harder to trace · → message broker or event service; correlation IDs and dead-letter handling
  - **C. Scheduled batch or file transfer**: ➕ simple and robust for bulk data · ➖ data is only as fresh as the last run · → scheduled jobs, file landing zones, reconciliation reports
- **Explain (choice 5):** Must the other system answer right now while the user waits, can it be told "please do this" and report back later, or is a nightly exchange enough?
- **Likely knows:** Integration owner
- **Look for evidence in:** Integration standards, existing interface specifications, middleware catalog
- **Typically blocks:** Integration pattern; latency budget

## `TOP-integration` · L2 Constraint

### QB-INT-04 · Which interfaces do the target systems offer?

- **Why it matters:** Interface quality decides build effort, the reliability of tool calls by agents, and whether a facade or new API is needed.
- **Ask when:** L1 answered (QB-INT-02).
- **Options:**
  - **A. Documented REST or OData APIs with OAuth (for example with an OpenAPI description)**: ➕ fast integration; usable as agent tools · ➖ API versions and limits still need checking · → direct API or connector use; OpenAPI-based tool definitions
  - **B. Proprietary SDKs, older protocols (SOAP, RFC, JDBC), or prebuilt connectors only**: ➕ works with existing middleware · ➖ adapters needed; harder to secure and test · → adapter or facade service exposing a clean API
  - **C. No API (user interface or files only)**: ➕ no change needed in the target system · ➖ fragile and slow integration · → robotic process automation or a new API built by the system owner
- **Explain (choice 5):** An API is a defined way for software to talk to software. Modern systems have well-documented ones; older systems may need special adapters; some have none, so software must imitate a person clicking.
- **Likely knows:** Integration owner, Service owner
- **Look for evidence in:** API catalog, API management portal, vendor documentation, interface control documents
- **Typically blocks:** Adapter design; agent tool design

### QB-INT-05 · Can the solution reach the target systems over the network?

- **Why it matters:** Network reachability determines private connectivity needs, firewall lead times, and whether cloud-hosted components can call the target at all.
- **Ask when:** L1 answered (QB-INT-02).
- **Options:**
  - **A. Public internet endpoints protected by OAuth and IP allow-lists**: ➕ no network build-out · ➖ exposed endpoints; allow-lists need stable egress IPs · → fixed egress addresses (NAT gateway or firewall); public endpoint hardening
  - **B. Private connectivity only (private endpoints, VPN or ExpressRoute, data gateway)**: ➕ no public exposure; Zero Trust segmentation · ➖ network design and lead time · → workload integrated into the hub network; private DNS and routing design
  - **C. Segmented network needing firewall change requests**: ➕ fits existing security processes · ➖ weeks of lead time per change · → firewall requests early in the plan; connectivity spike before build
- **Explain (choice 5):** Some systems are reachable from the internet with a secure login; others sit inside the company network and need a private connection or a firewall opening that can take weeks to approve.
- **Likely knows:** Platform / infrastructure owner, Integration owner
- **Look for evidence in:** Network diagrams, firewall rule base, landing zone documentation
- **Typically blocks:** Network topology; delivery timeline

### QB-INT-06 · Who owns each interface, and how do changes and limits work?

- **Why it matters:** Interface ownership sets change coordination, support escalation, rate limits, and contractual dependencies.
- **Ask when:** L1 answered (QB-INT-02).
- **Options:**
  - **A. Owned by our team or a close internal team with agile changes**: ➕ fast changes and fixes · ➖ our team carries the maintenance · → joint backlog; interface changes released together
  - **B. Another internal team with a release calendar and service levels**: ➕ stable, supported interface · ➖ slow change cycles · → versioned contracts; plan around their release windows
  - **C. An external vendor with contract-bound changes and usage limits**: ➕ vendor maintains the interface · ➖ limited influence; quotas and fees per call · → rate limiting and caching on our side; vendor SLA in the dependency register
- **Explain (choice 5):** If the interface breaks or needs a new field, whom do we call and how long does it take? Your own team, another department with a release schedule, or an outside vendor bound by a contract?
- **Likely knows:** Integration owner, Service owner
- **Look for evidence in:** Service catalog, vendor contracts, interface agreements, RACI
- **Typically blocks:** Dependency management; capacity planning

## `TOP-integration` · L3 Design detail

### QB-INT-07 · How should integration failures be handled?

- **Why it matters:** The failure strategy decides consistency guarantees, user experience during outages, and operational effort.
- **Ask when:** L2 answered and a decision point on write paths or reliability depends on it.
- **Options:**
  - **A. Fail fast and tell the user**: ➕ simple and transparent · ➖ user must retry; no automatic recovery · → timeouts and clear error messages; no queueing
  - **B. Queue and retry with idempotency and dead-letter handling**: ➕ survives temporary outages · ➖ delayed results; duplicate protection required · → durable queue, idempotency keys, dead-letter monitoring
  - **C. Compensating steps for multi-system changes (saga)**: ➕ keeps systems consistent across partial failures · ➖ complex to design and test · → orchestration with compensation logic and state tracking
- **Explain (choice 5):** If the ERP is down when a user submits a request, should we tell them to try later, keep the request and send it when the ERP is back, or undo the steps already done in other systems?
- **Likely knows:** Integration owner, Enterprise architect
- **Look for evidence in:** Integration standards, incident history, middleware runbooks
- **Typically blocks:** Integration pattern; reliability design

### QB-INT-08 · Where should integration logic live?

- **Why it matters:** Placement decides reuse, governance, skills needed, and how agents discover and call tools.
- **Ask when:** L2 answered and a decision point on integration components depends on it.
- **Options:**
  - **A. Low-code connectors and flows (for example Power Automate, Logic Apps, Copilot Studio connectors)**: ➕ fast, maintainable by citizen developers · ➖ limits on complex logic and throughput · → connector governance and data loss prevention policies
  - **B. A central API layer (for example Azure API Management) exposing reusable APIs or tool servers**: ➕ reuse, security policies, and quotas in one place · ➖ platform team dependency · → APIs or MCP servers published once and consumed by agents and apps
  - **C. Custom code inside the solution (functions or containers)**: ➕ full control and flexibility · ➖ more code to own; less reuse · → solution-specific integration services with their own pipeline and monitoring
- **Explain (choice 5):** Integrations can be built by configuring ready-made connectors, as shared company APIs that others can reuse, or as custom code just for this solution.
- **Likely knows:** Integration owner, Enterprise architect, Platform / infrastructure owner
- **Look for evidence in:** Integration strategy, API management catalog, Power Platform governance
- **Typically blocks:** Component design; tool exposure for agents

## `TOP-integration` · L4 Verification

### QB-INT-09 · How will we prove that each integration works end to end before go-live?

- **Why it matters:** Integration defects are a leading cause of late delivery; early evidence de-risks the riskiest interfaces.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Contract tests against mocks plus integration tests in a test environment**: ➕ repeatable and fast feedback · ➖ mocks can drift from reality · → contract definitions per interface; test environments for each target
  - **B. An early connectivity spike on the riskiest interface**: ➕ exposes network and authentication issues early · ➖ covers one interface only · → spike in the first iteration; results feed design decisions
  - **C. End-to-end tests in a production-like environment signed off by interface owners**: ➕ highest confidence · ➖ needs realistic test systems and data · → pre-production environment with connected test instances
- **Explain (choice 5):** We need to see the systems actually talk to each other. We can test against simulations, try the hardest connection first as an experiment, or run full tests in an environment that looks like production.
- **Likely knows:** Integration owner, Delivery lead
- **Look for evidence in:** Test strategy, environment inventory, previous integration test reports
- **Typically blocks:** Test environment design; delivery plan

### QB-INT-10 · How will we verify behavior under failures and throttling?

- **Why it matters:** Retry storms and quota exhaustion only show up under stress; verification proves the failure strategy works.
- **Ask when:** L3 answered (QB-INT-07) and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Fault-injection tests (dependency down, slow, or erroring)**: ➕ proves the resilience design · ➖ needs tooling and a safe environment · → chaos experiments in pre-production
  - **B. Load tests against provider quotas and rate limits**: ➕ finds throttling limits before users do · ➖ may need vendor permission and test tenants · → load test plan per interface with quota thresholds
  - **C. Runbook rehearsal with interface owners**: ➕ validates people and process · ➖ does not test the code paths · → joint incident drills; escalation paths documented
- **Explain (choice 5):** We test what happens when a connected system is down, slow, or says "too many requests". That can be done by simulating failures, by pushing high load, or by rehearsing the response with the system owners.
- **Likely knows:** Integration owner, Operations lead
- **Look for evidence in:** Resilience test reports, vendor quota documentation, incident runbooks
- **Typically blocks:** Reliability acceptance; operations readiness
