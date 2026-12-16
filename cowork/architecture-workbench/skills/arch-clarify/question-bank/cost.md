# Question bank: Cost

- **Topics:** `TOP-cost` (Cost)
- **Practices:** Azure Well-Architected Framework (Cost Optimization), Microsoft Cloud Adoption Framework (cloud financial management), FinOps practices, ATAM-style trade-offs, quality attribute scenarios
- **Typically answered by:** Finance / procurement, Business owner, Product owner, Platform / infrastructure owner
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

## `TOP-cost` · L0 Relevance

### QB-CST-01 · Is there a budget envelope for building and running the solution?

- **Why it matters:** A firm envelope turns cost into a hard constraint on every design decision; an open budget shifts the focus to value.
- **Ask when:** Always first for this topic.
- **Options:**
  - **A. Yes, a fixed envelope for build and run**: ➕ clear constraint for trade-offs · ➖ may force lower resilience or scope · → design-to-cost; every decision point carries a cost estimate
  - **B. Indicative only; the business case is still being built**: ➕ room to shape the solution · ➖ risk of a later budget shock · → cost estimates per option feed the business case
  - **C. Cost is not a constraint at this stage (innovation funding)**: ➕ freedom to explore · ➖ run cost may surprise at scale-out · → cost topic kept light now; revisit before scale-out with real usage data
- **Explain (choice 5):** Is there a fixed amount of money for this, a rough idea still being worked out, or is cost not the deciding factor yet?
- **Likely knows:** Finance / procurement, Business owner
- **Look for evidence in:** Business case, budget approvals, procurement records
- **Typically blocks:** Design-to-cost decisions; licensing model

## `TOP-cost` · L1 Direction

### QB-CST-02 · What matters more: predictable cost or the lowest total cost?

- **Why it matters:** Predictability favors fixed licences and reservations; lowest total cost favors consumption and managed services; this choice shapes pricing models across the stack.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Predictable fixed monthly cost (per-user licences, reservations)**: ➕ easy budgeting · ➖ paying for unused capacity · → licence-based platforms and reserved capacity
  - **B. Pay only for actual usage (consumption)**: ➕ cost follows value; scales to zero · ➖ variable bills; spikes possible · → consumption-based services with budgets and alerts
  - **C. Lowest total cost of ownership over three years, including staff effort**: ➕ accounts for operations and skills cost · ➖ needs a fuller analysis up front · → managed and SaaS services preferred over self-operated components
- **Explain (choice 5):** Would Finance prefer the same bill every month, a bill that goes up and down with usage, or the lowest overall cost including people's time, even if monthly bills vary?
- **Likely knows:** Finance / procurement
- **Look for evidence in:** Finance policies, cloud cost guidelines, existing contracts
- **Typically blocks:** Pricing model; service selection

### QB-CST-03 · Which relevant licences do the target users already have?

- **Why it matters:** Existing licences can make a platform nearly free at the margin or add large per-user cost; licensing often decides the build approach.
- **Ask when:** L0 answered: the topic applies and Microsoft 365 or Copilot services are in scope.
- **Options:**
  - **A. Microsoft 365 plus Microsoft 365 Copilot licences for the target users**: ➕ Copilot extensibility available at low marginal cost · ➖ only licensed users benefit · → build as Copilot agents or extensions; licence coverage drives rollout
  - **B. Microsoft 365 without Copilot licences**: ➕ broad base of users with identity and collaboration · ➖ agent usage is billed per use or needs new licences · → pay-as-you-go agent billing or a licence purchase in the business case
  - **C. Mixed, or users without Microsoft licences (external, frontline)**: ➕ reaches every user group · ➖ licence gaps need alternative channels · → custom app or consumption-based services for unlicensed users
- **Explain (choice 5):** Licences people already have can make some designs much cheaper. For example, if everyone has Microsoft 365 Copilot, an agent inside Copilot may cost little extra; if not, each use may be billed.
- **Likely knows:** Finance / procurement, Platform / infrastructure owner
- **Look for evidence in:** Licence inventory, Microsoft agreements, admin center reports
- **Typically blocks:** Channel choice; platform choice; business case

## `TOP-cost` · L2 Constraint

### QB-CST-04 · How should run cost be allocated?

- **Why it matters:** The allocation model sets tagging, resource separation, and the telemetry needed for showback or chargeback.
- **Ask when:** L1 answered (QB-CST-02).
- **Options:**
  - **A. A central IT budget**: ➕ simple; no allocation work · ➖ weak incentive for efficient use · → basic tagging; central cost reporting
  - **B. Showback or chargeback to business units by usage**: ➕ cost transparency and accountability · ➖ needs per-unit usage metering · → tagging standards, per-tenant or per-unit metering, cost exports
  - **C. Charged to end customers per transaction or subscription**: ➕ cost covered by revenue · ➖ accurate unit metering is mandatory · → metering and billing integration as part of the architecture
- **Explain (choice 5):** Who pays the monthly bill? IT centrally, each department for its own use, or your customers as part of a product price?
- **Likely knows:** Finance / procurement
- **Look for evidence in:** Cost allocation policy, chargeback models, tagging standard
- **Typically blocks:** Tagging and metering; resource separation

### QB-CST-05 · Which unit cost target must the run cost meet?

- **Why it matters:** A unit cost target is the measurable response of the cost scenario and constrains model choice, caching, and capacity.
- **Ask when:** L1 answered (QB-CST-02).
- **Options:**
  - **A. A cost per user per month**: ➕ easy to compare with licences · ➖ heavy users distort the average · → per-user cost model; usage caps for heavy users
  - **B. A cost per transaction or conversation**: ➕ ties cost to value delivered · ➖ needs reliable transaction metering · → cost per request tracked in telemetry; model routing by cost
  - **C. A total monthly cap with alerts**: ➕ simple, hard limit · ➖ may throttle users at month end · → budgets with alerts and automated throttling at thresholds
- **Explain (choice 5):** Do you think in "no more than 5 EUR per user per month", "no more than 10 cents per answer", or "no more than 20,000 EUR per month in total"?
- **Likely knows:** Finance / procurement, Product owner
- **Look for evidence in:** Business case, cost targets, comparable service costs
- **Typically blocks:** Model selection; capacity model; throttling design

### QB-CST-06 · Which purchasing commitments or channels should be used?

- **Why it matters:** Existing commitments and procurement rules influence which services are attractive and how fast they can be bought.
- **Ask when:** L1 answered (QB-CST-02).
- **Options:**
  - **A. Consume an existing cloud commitment or enterprise agreement**: ➕ uses prepaid or discounted funds · ➖ limits choice to eligible services · → eligible first-party and marketplace services preferred
  - **B. Buy through a cloud marketplace**: ➕ fast procurement; may count toward commitments · ➖ limited to listed offers · → marketplace offers evaluated in service selection
  - **C. New spend through a formal tender**: ➕ competitive pricing · ➖ months of lead time · → design must stay vendor-neutral until the tender closes
- **Explain (choice 5):** Some companies have already committed to spend a certain amount with a cloud provider, some buy through an online marketplace, and some must run a tender for any new purchase.
- **Likely knows:** Finance / procurement
- **Look for evidence in:** Enterprise agreements, procurement policy, commitment consumption reports
- **Typically blocks:** Service selection; delivery timeline

## `TOP-cost` · L3 Design detail

### QB-CST-07 · How should AI consumption cost be controlled?

- **Why it matters:** Model calls are often the largest and most variable cost line; the control approach shapes model routing, quotas, and capacity.
- **Ask when:** L2 answered (QB-CST-05) and a decision point on models or capacity depends on it.
- **Options:**
  - **A. Pay-as-you-go with quotas and budget alerts**: ➕ no commitment; cost follows use · ➖ unpredictable at scale; throttling risk · → per-app quotas and budgets; alerts on spend anomalies
  - **B. Prepaid or provisioned capacity (capacity packs, provisioned throughput)**: ➕ predictable cost and performance · ➖ paid even when idle · → capacity sizing for peak; spill-over strategy
  - **C. Route to smaller models by default; larger models only when needed**: ➕ lower cost per request · ➖ routing logic and quality evaluation per tier · → model router with evaluation-based thresholds
- **Explain (choice 5):** Each AI answer costs a little. We can pay per use with limits, buy capacity in advance, or use cheaper models for simple questions and expensive ones only for hard questions.
- **Likely knows:** Finance / procurement, AI / data science lead
- **Look for evidence in:** Cost reports from pilots, model pricing, capacity plans
- **Typically blocks:** Model selection; capacity model; gateway design

### QB-CST-08 · Which cost trade-offs are acceptable?

- **Why it matters:** Explicit cost trade-offs (an ATAM-style decision) prevent hidden over-engineering and document accepted risks.
- **Ask when:** L2 answered and a decision point involves a cost versus reliability or isolation trade-off.
- **Options:**
  - **A. Lower resilience outside production (shut-down schedules, single zone, smaller SKUs)**: ➕ large savings in non-production · ➖ non-production differs from production · → environment-specific sizing in IaC
  - **B. Shared platform components with other workloads (gateway, monitoring, hosting plans)**: ➕ lower unit cost through reuse · ➖ noisy-neighbor and shared change risk · → consumption of shared platform services; quotas per workload
  - **C. Pay a premium for dedicated, isolated resources**: ➕ performance and security isolation · ➖ higher fixed cost · → dedicated resources per workload or per tenant
- **Explain (choice 5):** We can save money by making test environments cheaper, by sharing components with other projects, or we can spend more to keep this solution fully separate.
- **Likely knows:** Finance / procurement, Platform / infrastructure owner
- **Look for evidence in:** Platform service catalog, cost optimization guidelines, previous architecture decisions
- **Typically blocks:** Environment sizing; shared services; isolation model

## `TOP-cost` · L4 Verification

### QB-CST-09 · How will the cost model be verified before committing to it?

- **Why it matters:** Estimates for AI and consumption services are often off by large factors; verification protects the business case.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Bottom-up estimate validated by a spike that measures cost per transaction**: ➕ grounded in real consumption data · ➖ spike effort and test cost · → cost spike early in delivery; estimate updated with measured unit costs
  - **B. A pilot with real usage and cost tracking for 4 to 8 weeks**: ➕ real behavior and adoption included · ➖ commitment decisions wait for the pilot · → pilot tagging and cost reports; go or no-go on scale-out
  - **C. A fixed-price quote from a vendor or partner**: ➕ shifts estimation risk · ➖ risk premium; less transparency · → contract terms define the cost envelope
- **Explain (choice 5):** Before signing up for a big spend, we check the numbers: by measuring the real cost of a small experiment, by running a pilot, or by getting a fixed price from a supplier.
- **Likely knows:** Finance / procurement, Delivery lead
- **Look for evidence in:** Pricing calculator exports, pilot reports, supplier quotes
- **Typically blocks:** Business case approval; commitment decisions

### QB-CST-10 · How will cost be monitored and controlled after go-live?

- **Why it matters:** Ongoing cost governance catches runaway consumption and keeps unit cost within target.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Budgets and anomaly alerts per environment and workload**: ➕ early warning on overspend · ➖ alerts need owners who act · → budgets and anomaly detection configured in IaC
  - **B. A monthly FinOps review with unit economics**: ➕ continuous optimization culture · ➖ needs FinOps capacity · → cost and usage data joined in reports
  - **C. An annual true-up only**: ➕ minimal effort · ➖ overspend discovered late · → licence and commitment reconciliation once a year
- **Explain (choice 5):** After launch, someone must watch the bill. That can be automatic alerts when spending jumps, a monthly review of cost per user or per answer, or a once-a-year check.
- **Likely knows:** Finance / procurement, Operations lead
- **Look for evidence in:** FinOps policy, cost management configuration, budget owner lists
- **Typically blocks:** Cost governance; operations model
