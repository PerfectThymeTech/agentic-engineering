# Question bank: Delivery constraints and platform

- **Topics:** `TOP-delivery` (Delivery constraints), `TOP-platform` (Platform & landing zone)
- **Practices:** Microsoft Cloud Adoption Framework (Azure landing zones, governance), Azure Well-Architected Framework (Operational Excellence, Security), arc42 (constraints, deployment view), C4 model (deployment), Zero Trust (network segmentation), ATAM-style trade-offs
- **Typically answered by:** Delivery lead, Platform / infrastructure owner, Enterprise architect, Security / compliance officer, Finance / procurement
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

## `TOP-delivery` · L0 Relevance

### QB-DLV-01 · Are there fixed dates or mandated technologies that constrain delivery?

- **Why it matters:** Hard dates and technology mandates are architecture constraints (arc42 section 2) that eliminate options before any trade-off is made.
- **Ask when:** Always first for this topic.
- **Options:**
  - **A. A fixed date drives the delivery**: ➕ clear focus · ➖ less room for custom build or exploration · → favor proven, managed services; scope flexes, the date does not
  - **B. Technology standards drive the delivery (approved lists, mandated platforms)**: ➕ reuse of approved, supported technology · ➖ the best-fit option may be excluded · → options filtered against the approved list first
  - **C. Not applicable (no hard dates or mandates)**: ➕ full design freedom · ➖ risk of open-ended delivery · → topic closed at L0; constraints recorded as "none known"
- **Explain (choice 5):** Is there a date that cannot move, for example a contract ending, or a rule like "we only use technologies from this approved list"?
- **Likely knows:** Delivery lead, Enterprise architect
- **Look for evidence in:** Project plan, contracts, technology radar, architecture standards
- **Typically blocks:** Build vs. buy; technology selection

## `TOP-delivery` · L1 Direction

### QB-DLV-02 · What drives the delivery date?

- **Why it matters:** The nature of the deadline decides how much risk the architecture can take on and what must be in the first release.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. A fixed external deadline (regulation, contract expiry, event)**: ➕ unambiguous priority · ➖ no slack for surprises · → minimal custom build; early spikes on the riskiest parts
  - **B. An internal commitment with some flexibility (budget year, executive announcement)**: ➕ room for scope negotiation · ➖ pressure can still cut quality · → phased delivery with a protected MVP
  - **C. No fixed date; deliver incrementally when ready**: ➕ quality and learning first · ➖ risk of loss of momentum · → iterative releases with regular decision checkpoints
- **Explain (choice 5):** For example, "the old system is switched off on 30 June" is very different from "the CEO mentioned it for Q3" or "whenever it is good enough".
- **Likely knows:** Delivery lead, Business owner
- **Look for evidence in:** Contracts, steering committee minutes, project charter
- **Typically blocks:** MVP scope; build vs. buy

### QB-DLV-03 · How strict is the approved technology list?

- **Why it matters:** The strictness of technology governance decides whether new services (for example new AI services) can be used within the delivery window.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Strict: only approved services; new ones need a long approval**: ➕ predictable support and security · ➖ newer capabilities may be unavailable · → design limited to approved services; approval requests started early
  - **B. A preferred list with an exception process**: ➕ balance of standardization and innovation · ➖ exceptions need justification and time · → exceptions documented as decisions with rationale
  - **C. Open: the team chooses, subject to architecture review**: ➕ best-fit technology · ➖ risk of a fragmented landscape · → technology choices recorded and reviewed per decision point
- **Explain (choice 5):** Some companies allow only technologies on an approved list, some prefer a list but allow exceptions, and some let teams choose freely with a review.
- **Likely knows:** Enterprise architect, Security / compliance officer
- **Look for evidence in:** Technology radar, architecture standards, approved services catalog
- **Typically blocks:** Service selection; AI platform choice

## `TOP-delivery` · L2 Constraint

### QB-DLV-04 · How long do security and architecture reviews take?

- **Why it matters:** Review cycle time is often the longest lead time on the critical path and decides how the design must be staged.
- **Ask when:** L1 answered (QB-DLV-02 or QB-DLV-03).
- **Options:**
  - **A. A lightweight review taking days**: ➕ fast feedback · ➖ issues may surface later · → design can evolve during delivery
  - **B. A formal review board taking 2 to 6 weeks per cycle**: ➕ thorough and recognized approval · ➖ each design change costs weeks · → submit stable design early; batch changes
  - **C. Multiple stages (security, privacy, works council, procurement) taking months**: ➕ comprehensive assurance · ➖ dominates the timeline · → start reviews in parallel; prefer pre-approved patterns
- **Explain (choice 5):** Before building or going live, designs usually need approval. How long does that normally take in your organization: days, weeks, or months?
- **Likely knows:** Delivery lead, Security / compliance officer
- **Look for evidence in:** Governance process documents, review board calendars, previous project timelines
- **Typically blocks:** Delivery plan; design staging

### QB-DLV-05 · Which environments are required?

- **Why it matters:** The environment set drives cost, pipeline design, test data, and for Microsoft 365 solutions possibly separate tenants.
- **Ask when:** L1 answered (QB-DLV-02).
- **Options:**
  - **A. Development and production only**: ➕ lowest cost and effort · ➖ testing happens close to production · → two-stage pipeline; feature flags for safe testing
  - **B. Development, test, and production**: ➕ separate testing with integration partners · ➖ more environments to maintain · → three-stage pipeline; test data strategy
  - **C. Development, test, production-like pre-production, and production, possibly with a separate test tenant**: ➕ realistic validation for critical workloads · ➖ highest cost and synchronization effort · → full promotion pipeline; separate tenant for Microsoft 365 configuration testing
- **Explain (choice 5):** Environments are separate copies of the solution for building, testing, and real use. More copies mean safer releases but more cost and effort.
- **Likely knows:** Delivery lead, Platform / infrastructure owner
- **Look for evidence in:** Environment standards, landing zone design, release management policy
- **Typically blocks:** Pipeline design; subscription layout; cost

### QB-DLV-06 · Which skills does the team that builds and maintains the solution have?

- **Why it matters:** Team skills decide which platforms are maintainable after go-live; a design the team cannot operate is a delivery risk.
- **Ask when:** L1 answered (QB-DLV-03).
- **Options:**
  - **A. Low-code and Microsoft 365 administration skills**: ➕ fast delivery on low-code platforms · ➖ limited for complex integration or custom AI · → low-code-first design; pro-code only where unavoidable
  - **B. Professional developers with cloud and DevOps skills**: ➕ full flexibility · ➖ more code to own and maintain · → pro-code services with CI/CD and IaC
  - **C. Mostly an external partner; limited internal skills**: ➕ fast start with experts · ➖ dependency and knowledge-transfer risk · → documentation and handover requirements; simpler components preferred
- **Explain (choice 5):** Who will build and later change the solution? People who configure tools, software developers, or an outside partner?
- **Likely knows:** Delivery lead, Operations lead
- **Look for evidence in:** Team composition, skills matrix, sourcing strategy
- **Typically blocks:** Platform choice; build approach

## `TOP-delivery` · L3 Design detail

### QB-DLV-07 · How should delivery be staged to fit the review cycles?

- **Why it matters:** Staging aligns design maturity with review gates and limits the rework cost when reviewers raise findings.
- **Ask when:** L2 answered (QB-DLV-04) and a decision point on the delivery plan depends on it.
- **Options:**
  - **A. Submit the full design once, before build starts**: ➕ one approval; clear baseline · ➖ late learning forces re-review · → design must reach high maturity before build
  - **B. Incremental reviews per release using pre-approved patterns**: ➕ fast, low-risk approvals · ➖ needs a pattern library and reviewer buy-in · → reuse of reference architectures; delta reviews only
  - **C. Build in parallel with the review and accept rework risk**: ➕ fastest start · ➖ possible rework if findings are major · → riskiest decisions reviewed first; reversible choices preferred
- **Explain (choice 5):** We can wait for full approval before building, get approval step by step, or start building while the review runs and adjust if reviewers ask for changes.
- **Likely knows:** Delivery lead, Enterprise architect
- **Look for evidence in:** Governance process, pattern catalog, previous review outcomes
- **Typically blocks:** Delivery plan; decision sequencing

### QB-DLV-08 · How will code and configuration move between environments?

- **Why it matters:** The promotion mechanism decides reproducibility, auditability, and the effort per release.
- **Ask when:** L2 answered (QB-DLV-05) and a decision point on deployment depends on it.
- **Options:**
  - **A. Fully automated pipelines with approval gates**: ➕ repeatable and auditable · ➖ setup effort; requires IaC · → CI/CD pipelines with environment approvals
  - **B. Platform solution packages promoted through built-in pipelines (for example managed solutions in low-code platforms)**: ➕ fits low-code tooling · ➖ limited for Azure resources and custom code · → packaging standards; separate IaC for Azure parts
  - **C. Manual deployment with checklists**: ➕ no tooling needed · ➖ error-prone; drift between environments · → detailed deployment runbooks; configuration audits
- **Explain (choice 5):** When a change is ready, how does it get from test to production? Automatically through a pipeline, as an exported package, or by someone repeating the steps by hand?
- **Likely knows:** Delivery lead, Platform / infrastructure owner
- **Look for evidence in:** DevOps standards, existing pipelines, ALM guidance
- **Typically blocks:** Pipeline design; environment strategy

## `TOP-delivery` · L4 Verification

### QB-DLV-09 · How will we confirm the delivery constraints are met before committing to the plan?

- **Why it matters:** Verified constraints prevent a plan that silently depends on approvals, environments, or skills that are not available.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Pre-submission review of the design draft with the review boards**: ➕ surfaces blockers early · ➖ needs reviewer time before formal submission · → review findings recorded as decision inputs
  - **B. A walking skeleton deployed through all environments early**: ➕ proves pipelines, environments, and approvals end to end · ➖ early engineering effort · → minimal end-to-end deployment in the first iteration
  - **C. Plan sign-off with dependencies and review dates confirmed by their owners**: ➕ explicit commitments from each owner · ➖ commitments can still slip · → dependency register with dated commitments
- **Explain (choice 5):** Before promising a date, we check the plan is realistic: by showing the design to reviewers early, by deploying a tiny version through every environment, or by getting each dependency owner to confirm their dates.
- **Likely knows:** Delivery lead
- **Look for evidence in:** Project plan, dependency register, review board calendars
- **Typically blocks:** Plan commitment; delivery risk acceptance

## `TOP-platform` · L0 Relevance

### QB-DLV-10 · Is there an existing Azure landing zone the solution must use?

- **Why it matters:** A Cloud Adoption Framework landing zone predefines subscriptions, networking, identity, and policies that the workload must fit into.
- **Ask when:** Always first for this topic.
- **Options:**
  - **A. Yes, an enterprise landing zone aligned with the Cloud Adoption Framework and run by a platform team**: ➕ governance, networking, and security are ready · ➖ workload must comply with its guardrails · → application landing zone within the existing platform
  - **B. Partially: subscriptions exist without consistent guardrails**: ➕ some foundations to reuse · ➖ gaps must be closed by the workload or the platform · → gap analysis; guardrails added as part of the project
  - **C. Not applicable (no Azure resources; pure SaaS or Microsoft 365 configuration)**: ➕ no infrastructure to govern · ➖ revisit if Azure components appear later · → topic closed at L0; Microsoft 365 tenant governance applies instead
- **Explain (choice 5):** A landing zone is the prepared foundation in Azure, with accounts, network, and security rules already set up. Does your company have one we must build on?
- **Likely knows:** Platform / infrastructure owner
- **Look for evidence in:** Landing zone documentation, Azure management group structure, platform team wiki
- **Typically blocks:** Hosting model; subscription design; network design

## `TOP-platform` · L1 Direction

### QB-DLV-11 · Where should the solution's Azure resources be placed?

- **Why it matters:** The subscription model sets isolation, policy inheritance, cost tracking, and blast radius.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Dedicated application landing zone subscriptions per environment**: ➕ clear isolation, cost tracking, and policy scope · ➖ more subscriptions to provision and manage · → subscription per environment in the right management group
  - **B. A shared subscription with other workloads**: ➕ fast; no new subscription needed · ➖ shared quotas and blast radius · → resource-group-level isolation and tagging
  - **C. A sandbox or standalone subscription outside the landing zone (pilot)**: ➕ fastest start with few restrictions · ➖ must be migrated before production · → migration path to the landing zone documented
- **Explain (choice 5):** An Azure subscription is like a separate account for resources and billing. The solution can get its own, share one with other projects, or start in a sandbox for a pilot.
- **Likely knows:** Platform / infrastructure owner
- **Look for evidence in:** Subscription vending process, management group design, landing zone documentation
- **Typically blocks:** Subscription layout; policy inheritance

### QB-DLV-12 · Which network topology does the platform use?

- **Why it matters:** The topology decides how the workload connects to on-premises systems, the internet, and shared services.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Hub-and-spoke with a central firewall**: ➕ central control of traffic and inspection · ➖ firewall rules and peering requests add lead time · → workload virtual network as a spoke; egress through the hub firewall
  - **B. Azure Virtual WAN**: ➕ managed global transit and branch connectivity · ➖ less granular routing control · → virtual hub connection; routing intent for inspection
  - **C. No central network; services use public endpoints with service-level controls**: ➕ simple; fastest start · ➖ weaker network isolation for sensitive data · → identity-centric Zero Trust controls; service firewalls and private access where available
- **Explain (choice 5):** Most enterprises route cloud traffic through a central network hub with a firewall; others use a managed global network; small setups may connect services directly over the internet with strong logins.
- **Likely knows:** Platform / infrastructure owner
- **Look for evidence in:** Network architecture diagrams, landing zone documentation
- **Typically blocks:** Network design; hybrid connectivity

## `TOP-platform` · L2 Constraint

### QB-DLV-13 · Must platform services be reached through private endpoints only?

- **Why it matters:** Private endpoint mandates affect DNS, connectivity for SaaS and AI services, deployment agents, and cost.
- **Ask when:** L1 answered (QB-DLV-12).
- **Options:**
  - **A. Yes, private endpoints only; public network access disabled by policy**: ➕ no public data plane exposure · ➖ some SaaS and low-code connectors cannot reach the services · → private DNS integration; self-hosted build agents; gateway for SaaS access
  - **B. Private for data stores; public front ends behind a WAF**: ➕ balanced exposure and reachability · ➖ two connectivity patterns to manage · → WAF-protected entry points; private back ends
  - **C. Public endpoints allowed with firewall rules and strong authentication**: ➕ simplest connectivity · ➖ larger attack surface · → IP restrictions and identity-based access; monitoring of public access
- **Explain (choice 5):** A private endpoint gives a cloud service an address inside your private network, so it cannot be reached from the internet. Some policies require this for everything.
- **Likely knows:** Platform / infrastructure owner, Security / compliance officer
- **Look for evidence in:** Azure Policy assignments, network security standards, landing zone documentation
- **Typically blocks:** Network design; connector feasibility; build agents

### QB-DLV-14 · Which Azure Policy guardrails apply to the workload?

- **Why it matters:** Deny-mode policies can block deployments of otherwise valid designs; they must be known before service selection.
- **Ask when:** L1 answered (QB-DLV-11).
- **Options:**
  - **A. Deny-mode policies (allowed regions, SKUs, private endpoints, mandatory tags)**: ➕ enforced compliance · ➖ blocks non-conforming services until exemptions are granted · → design checked against policy set; exemptions requested early
  - **B. Audit-mode policies only**: ➕ deployments are not blocked · ➖ non-compliance is found after the fact · → compliance remediation tracked as technical debt
  - **C. No meaningful policies yet**: ➕ no deployment blockers · ➖ no guardrails; governance risk · → workload defines its own policy baseline
- **Explain (choice 5):** Azure Policy rules can block things automatically, for example "no resources outside West Europe" or "no storage without a private endpoint". We need to know them before choosing services.
- **Likely knows:** Platform / infrastructure owner, Security / compliance officer
- **Look for evidence in:** Policy assignments in the management group hierarchy, governance documentation
- **Typically blocks:** Service selection; region selection; deployment design

## `TOP-platform` · L3 Design detail

### QB-DLV-15 · Which platform services should the workload consume rather than deploy itself?

- **Why it matters:** Consuming central services (DNS, egress, monitoring, API gateway) reduces workload effort but creates platform dependencies.
- **Ask when:** L2 answered and a decision point on shared services depends on it.
- **Options:**
  - **A. Consume central services (private DNS, firewall egress, central logging, shared gateway)**: ➕ less to build and operate; consistent governance · ➖ dependent on platform team capacity and change cycles · → dependency on platform service SLAs and request processes
  - **B. Consume some; deploy workload-specific ones (own gateway, own monitoring workspace)**: ➕ autonomy where it matters · ➖ partial duplication · → documented split of shared versus owned services
  - **C. Self-contained workload with its own services**: ➕ full autonomy and speed · ➖ duplication and weaker central visibility · → workload deploys all supporting services; platform integration minimal
- **Explain (choice 5):** The platform team may already offer shared building blocks like logging and internet access. Using them saves effort, but ties the project to that team's processes.
- **Likely knows:** Platform / infrastructure owner, Enterprise architect
- **Look for evidence in:** Platform service catalog, landing zone documentation, shared services SLAs
- **Typically blocks:** Component boundaries; operations model

### QB-DLV-16 · How are subscriptions, networks, and access provisioned for the workload?

- **Why it matters:** The provisioning path decides lead time and whether the workload team can automate its own infrastructure.
- **Ask when:** L2 answered (QB-DLV-11) and a decision point on deployment or timeline depends on it.
- **Options:**
  - **A. Automated subscription vending through the platform's IaC (request by pull request or portal)**: ➕ fast, consistent, auditable · ➖ requires a mature platform team · → workload requests captured as code; predictable lead time
  - **B. The platform team provisions on ticket**: ➕ controlled by experts · ➖ lead time of days to weeks per request · → requests planned early on the critical path
  - **C. The workload team has rights to create its own resources within guardrails**: ➕ maximum speed · ➖ relies on policies to prevent misconfiguration · → workload IaC covers networking and access; policy compliance in the pipeline
- **Explain (choice 5):** When the project needs a new subscription or network, does it happen automatically after a request, does the platform team do it by hand, or can the project team do it itself?
- **Likely knows:** Platform / infrastructure owner
- **Look for evidence in:** Subscription vending documentation, ITSM request catalog, platform team agreements
- **Typically blocks:** Delivery timeline; IaC scope

## `TOP-platform` · L4 Verification

### QB-DLV-17 · How will we prove the design fits the landing zone?

- **Why it matters:** Policy, DNS, and connectivity conflicts surface only on real deployment; early proof avoids late blockers.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Deploy test resources to the target subscription to validate policies, DNS, and connectivity**: ➕ direct, real evidence · ➖ needs the subscription early · → landing zone spike in the first iteration
  - **B. Platform team design review against the landing zone checklist**: ➕ expert validation without deployment · ➖ paper-based; may miss runtime issues · → review findings recorded in the decision log
  - **C. Automated policy compliance checks (what-if deployment and policy evaluation) in the pipeline**: ➕ repeatable on every change · ➖ covers policy only, not connectivity · → pre-deployment validation step in CI/CD
- **Explain (choice 5):** We need to show the solution can actually be deployed into your Azure foundation. We can try it with test resources, have the platform team review the design, or let the pipeline check the rules automatically.
- **Likely knows:** Platform / infrastructure owner, Delivery lead
- **Look for evidence in:** Landing zone checklists, pipeline logs, platform onboarding records
- **Typically blocks:** Deployment readiness; platform sign-off
