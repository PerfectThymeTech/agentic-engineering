# Question bank: Reliability and performance

- **Topics:** `TOP-reliability` (Reliability), `TOP-performance` (Performance & scale)
- **Practices:** Azure Well-Architected Framework (Reliability, Performance Efficiency), quality attribute scenarios, ATAM-style trade-offs, arc42 (quality requirements), failure mode analysis
- **Typically answered by:** Service owner, Business owner, Operations lead, Platform / infrastructure owner, Enterprise architect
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

## `TOP-reliability` · L0 Relevance

### QB-REL-01 · How critical is the solution's availability to the business?

- **Why it matters:** Criticality sets the reliability tier and decides whether redundancy, multi-region design, and on-call support are justified.
- **Ask when:** Always first for this topic.
- **Options:**
  - **A. Business-critical: core processes stop without it**: ➕ justifies investment in resilience · ➖ high cost and operational rigor · → zone redundancy at minimum; multi-region and DR design required
  - **B. Important: hours of outage are painful but tolerable**: ➕ balanced cost and resilience · ➖ some outages will be felt by users · → zone-redundant single region with tested backup and restore
  - **C. Not applicable at this stage (pilot or non-essential; best effort)**: ➕ lowest cost and complexity · ➖ users may lose trust during outages · → topic closed at L0 with documented acceptance; platform defaults only
- **Explain (choice 5):** If the solution stopped working for a morning, what would happen? Would the business stop, would people complain but cope, or would hardly anyone notice?
- **Likely knows:** Business owner, Service owner
- **Look for evidence in:** Business impact analysis, service catalog tiers, BCM plans
- **Typically blocks:** Reliability tier; regional topology; support model

## `TOP-reliability` · L1 Direction

### QB-REL-02 · What should happen when the solution is unavailable?

- **Why it matters:** The fallback defines how much the architecture must absorb and how much the business process can absorb.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. No workaround; the business process stops**: ➕ clear priority for resilience · ➖ every outage is a business incident · → redundancy at every tier; automated failover
  - **B. A manual workaround exists for a limited time**: ➕ outages are survivable · ➖ workaround must be documented and practiced · → defined maximum outage; runbooks for the manual process
  - **C. Users simply wait and retry later**: ➕ simplest design · ➖ user frustration and lost productivity · → minimal redundancy; clear status messages
- **Explain (choice 5):** For example, if an expense assistant is down, can people still submit expenses the old way, or is there no other way at all?
- **Likely knows:** Business owner, Service owner
- **Look for evidence in:** BCM plans, process documentation, incident history of similar services
- **Typically blocks:** Degradation design; redundancy level

### QB-REL-03 · Which regional footprint fits the reliability need?

- **Why it matters:** Regional topology is the largest driver of reliability cost and complexity, and must match data residency rules.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. One region with availability-zone redundancy**: ➕ good resilience at moderate cost · ➖ a full regional outage stops the service · → zone-redundant services; backups restorable to a second region
  - **B. Two regions, active and passive (warm standby)**: ➕ survives regional loss · ➖ standby cost; failover must be tested · → asynchronous data replication; failover runbook or automation
  - **C. Two or more regions, active and active**: ➕ near-continuous availability and local latency · ➖ roughly doubles compute and replication cost; data consistency is hard · → global load balancing and multi-region data stores
- **Explain (choice 5):** Cloud regions are separate data center locations. One region with several zones covers most failures; a second region covers rare large outages, at a higher price.
- **Likely knows:** Platform / infrastructure owner, Enterprise architect
- **Look for evidence in:** Landing zone design, DR standards, residency requirements
- **Typically blocks:** Regional topology; data replication; cost

## `TOP-reliability` · L2 Constraint

### QB-REL-04 · Which availability target applies, measured how?

- **Why it matters:** The target is the response measure of the availability quality attribute scenario; it must be achievable given the composite availability of all dependencies.
- **Ask when:** L1 answered (QB-REL-02).
- **Options:**
  - **A. 99.0% (about 7 hours of downtime per month)**: ➕ achievable with simple designs · ➖ noticeable outages · → single-instance components tolerable; basic health monitoring
  - **B. 99.9% (about 43 minutes per month)**: ➕ common enterprise target · ➖ requires redundancy in each tier · → zone redundancy; dependency SLAs checked for the composite
  - **C. 99.95% or higher (about 22 minutes per month or less)**: ➕ suits business-critical services · ➖ composite of dependencies may make it unreachable without multi-region · → multi-region or active-active design; strict change management
- **Explain (choice 5):** Availability is the share of time the solution works. The difference between 99% and 99.9% is about 7 hours versus 43 minutes of downtime per month, and the cost difference can be large.
- **Likely knows:** Service owner, Business owner
- **Look for evidence in:** SLA catalog, service tier definitions, contracts with customers
- **Typically blocks:** Redundancy design; SLO definition

### QB-REL-05 · What recovery time (RTO) and data loss (RPO) are acceptable after a disaster?

- **Why it matters:** RTO and RPO are the measures of the disaster-recovery scenario and directly select backup, replication, and failover patterns.
- **Ask when:** L1 answered (QB-REL-03).
- **Options:**
  - **A. RTO in days, RPO up to 24 hours (restore from backup)**: ➕ lowest cost · ➖ long outage and loss of a day's data · → daily backups with geo-redundant storage; restore runbook
  - **B. RTO in hours, RPO in minutes to one hour (warm standby)**: ➕ balanced cost and recovery · ➖ standby resources and replication to run · → asynchronous replication to a paired region; scripted failover
  - **C. RTO in minutes, RPO near zero (active and active)**: ➕ near-continuous service · ➖ highest cost and design complexity · → multi-region writes or synchronous replication; automated failover
- **Explain (choice 5):** RTO is how long you can be without the service after a major disaster; RPO is how much recent data you can afford to lose, for example "back within 4 hours, losing at most 15 minutes of data".
- **Likely knows:** Service owner, Operations lead
- **Look for evidence in:** BCM and DR policy, business impact analysis, service tier definitions
- **Typically blocks:** Backup and replication; regional topology

## `TOP-reliability` · L3 Design detail

### QB-REL-06 · How should the solution degrade when a dependency fails?

- **Why it matters:** Planned degradation modes keep core value available when a model endpoint, index, or back-end system is down.
- **Ask when:** L2 answered and a decision point on dependency handling depends on it.
- **Options:**
  - **A. Graceful degradation (read-only mode, cached answers, features switched off)**: ➕ users keep partial value · ➖ more states to design and test · → feature flags, caches, and clear user messaging
  - **B. Queue requests and process them later**: ➕ no lost work · ➖ delayed outcomes; users must be informed · → durable queues and notifications on completion
  - **C. Fail clearly and fall back to the manual process**: ➕ simple and honest · ➖ no automated value during the outage · → status page and runbook linking to the manual process
- **Explain (choice 5):** If the AI model service is overloaded, the assistant could still show search results without a summary, accept the request and reply later, or say "unavailable, please use the form".
- **Likely knows:** Product owner, Service owner
- **Look for evidence in:** Dependency inventory, incident history, process documentation
- **Typically blocks:** Resilience patterns; UX for failure states

### QB-REL-07 · Which failure scope must be survived without human intervention?

- **Why it matters:** Automating recovery for larger failure scopes costs more but shortens outages; the choice drives failover and redundancy design.
- **Ask when:** L2 answered (QB-REL-04 or QB-REL-05) and a decision point on failover depends on it.
- **Options:**
  - **A. Instance and zone failures automatically; regional failover is a manual decision**: ➕ avoids false failovers; moderate cost · ➖ regional outages take longer to recover · → zone redundancy plus a tested, manual regional runbook
  - **B. Regional failures automatically**: ➕ shortest outage for large incidents · ➖ complex; risk of split-brain and false triggers · → health-based global routing and automated data failover
  - **C. Dependency-level failures automatically (for example a second model deployment or provider endpoint)**: ➕ protects against throttling and service-specific outages · ➖ duplicate deployments and quotas · → gateway with fallback routing across model deployments or endpoints
- **Explain (choice 5):** Small failures like a single server are usually handled automatically. The question is whether larger ones, like a whole region or a single AI service going down, should also switch over on their own.
- **Likely knows:** Platform / infrastructure owner, Operations lead
- **Look for evidence in:** DR standards, operations runbooks, platform capabilities
- **Typically blocks:** Failover automation; gateway design

## `TOP-reliability` · L4 Verification

### QB-REL-08 · How will we prove the availability and recovery targets?

- **Why it matters:** Unpracticed recovery is assumed recovery; measured drills turn RTO, RPO, and availability claims into evidence.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. A scheduled disaster-recovery drill with measured RTO and RPO**: ➕ proves the full recovery path · ➖ planning effort and possible disruption · → DR drill in the release plan; results recorded against targets
  - **B. Fault-injection experiments in pre-production (chaos engineering)**: ➕ repeatable; tests degradation modes · ➖ pre-production may differ from production · → chaos experiments in the pipeline for key failure modes
  - **C. Tabletop exercise plus a backup-restore test**: ➕ low cost; validates people and data recovery · ➖ does not prove failover under load · → restore test evidence; runbook walkthrough sign-off
- **Explain (choice 5):** We should test that recovery actually works, for example by switching to the second region on a planned date and timing how long it takes and how much data was lost.
- **Likely knows:** Operations lead, Service owner
- **Look for evidence in:** BCM test reports, DR test calendar, previous drill results
- **Typically blocks:** Go-live readiness; operations acceptance

## `TOP-performance` · L0 Relevance

### QB-REL-09 · Are there explicit latency or throughput expectations?

- **Why it matters:** Explicit performance expectations become quality attribute scenarios that drive capacity, model choice, and caching.
- **Ask when:** Always first for this topic.
- **Options:**
  - **A. Yes, interactive users expect fast responses**: ➕ clear user-centric target · ➖ may constrain model size and reasoning depth · → latency budget per tier; streaming responses
  - **B. Yes, throughput or processing windows matter more than individual response time**: ➕ allows batch optimization · ➖ needs capacity planning for volume · → asynchronous processing and batch capacity sizing
  - **C. Not applicable (no specific expectations; platform defaults are fine)**: ➕ no performance engineering effort · ➖ risk of poor experience going unnoticed · → topic closed at L0; baseline monitoring only
- **Explain (choice 5):** Do users expect an answer in a couple of seconds, must the system process 100,000 documents overnight, or is there no particular expectation?
- **Likely knows:** Product owner, Service owner
- **Look for evidence in:** RFP non-functional requirements, SLA documents, user research
- **Typically blocks:** Model selection; capacity model

## `TOP-performance` · L1 Direction

### QB-REL-10 · Which interaction must feel fastest?

- **Why it matters:** Identifying the critical path focuses optimization effort and defines where the latency budget is spent.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. The conversational answer (time to first words)**: ➕ improves perceived speed through streaming · ➖ long reasoning chains still feel slow · → streaming responses; smaller or faster models for the first response
  - **B. A transactional action completing (submit, approve, update)**: ➕ clear, measurable completion · ➖ depends on back-end system speed · → optimized tool calls; asynchronous confirmation when back ends are slow
  - **C. Background processing finishing within a window (overnight, month end)**: ➕ users unaffected by individual latency · ➖ hard deadlines for completion · → batch orchestration with parallelism and checkpointing
- **Explain (choice 5):** For example, in a sales assistant the first words of an answer must appear quickly; in a claims process the claim must be filed within seconds; in reporting the overnight run must finish by 6 a.m.
- **Likely knows:** Product owner, End-user representative
- **Look for evidence in:** User journey maps, process SLAs, user research
- **Typically blocks:** Latency budget; model choice

### QB-REL-11 · How will the load develop over time?

- **Why it matters:** The growth pattern decides between fixed, reserved, and elastic capacity and the scaling strategy.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Stable and known population**: ➕ easy to size · ➖ little elasticity benefit · → fixed or reserved capacity sized once
  - **B. Steady growth with rollout waves**: ➕ predictable ramp-up · ➖ capacity must be revisited per wave · → capacity review per rollout ring; autoscale limits raised in steps
  - **C. Spiky or unpredictable (campaigns, incidents, seasons)**: ➕ elastic services pay off · ➖ quotas and cold starts can fail at the worst moment · → elastic autoscale, queue buffering, and pre-approved quota headroom
- **Explain (choice 5):** Will usage stay flat, grow as more departments join, or jump suddenly, for example when a product launch or an IT outage sends everyone to the assistant at once?
- **Likely knows:** Business owner, Service owner
- **Look for evidence in:** Rollout plan, historical usage of similar services, campaign calendars
- **Typically blocks:** Scaling strategy; capacity reservations

## `TOP-performance` · L2 Constraint

### QB-REL-12 · Which response time is acceptable, at which percentile?

- **Why it matters:** A percentile-based target is the response measure of the latency scenario; averages hide the slow experiences users remember.
- **Ask when:** L1 answered (QB-REL-10).
- **Options:**
  - **A. 95% of simple interactions under 2 seconds**: ➕ feels instant to users · ➖ limits model size, tool calls, and retrieval depth · → small or fast models, caching, and minimal round trips
  - **B. 95% under 10 seconds, with visible progress for complex requests**: ➕ allows richer reasoning and tool use · ➖ users must see progress to stay engaged · → streaming and progress indicators; larger models acceptable
  - **C. Minutes are acceptable; users are notified when done**: ➕ supports deep multi-step processing · ➖ not suitable for conversational use · → asynchronous jobs with notifications
- **Explain (choice 5):** "95% under 2 seconds" means only 1 in 20 requests may take longer. AI answers that search documents and reason usually take several seconds, so the target shapes which models we can use.
- **Likely knows:** Product owner, Service owner
- **Look for evidence in:** RFP non-functional requirements, existing SLOs, user research
- **Typically blocks:** Model selection; caching; latency budget

### QB-REL-13 · What peak load must the solution handle?

- **Why it matters:** The peak is the stimulus of the scalability scenario and determines quotas, throughput reservations, and autoscale limits.
- **Ask when:** L1 answered (QB-REL-11).
- **Options:**
  - **A. Peak up to twice the average**: ➕ modest headroom needed · ➖ none significant · → default quotas and standard autoscale
  - **B. Peak 5 to 10 times the average (start of day, month end)**: ➕ predictable peaks can be planned for · ➖ quota and throughput limits may be hit · → pre-scaling schedules; reserved model throughput or quota increases
  - **C. Bursts above 10 times the average, or unknown**: ➕ elastic design handles surprises · ➖ costly headroom; throttling risk · → admission control, queueing, rate limits per user, and load shedding
- **Explain (choice 5):** For example, 10,000 employees might send 2 requests per minute on average but 20 per minute at 9 a.m. on Monday. We need to size for the busiest moment, not the average.
- **Likely knows:** Service owner, Business owner
- **Look for evidence in:** Usage statistics of current systems, call-center volumes, seasonal reports
- **Typically blocks:** Capacity model; quota requests; cost

## `TOP-performance` · L3 Design detail

### QB-REL-14 · How should capacity be secured for peak load?

- **Why it matters:** Elastic, reserved, and throttled capacity models trade cost predictability against guaranteed throughput (an ATAM-style trade-off between cost and performance).
- **Ask when:** L2 answered (QB-REL-13) and a decision point on capacity or model throughput depends on it.
- **Options:**
  - **A. Elastic autoscale on consumption-based services**: ➕ pay for what is used · ➖ shared capacity may throttle at peak · → autoscale rules and quota monitoring; retry with back-off
  - **B. Reserved or provisioned capacity (for example provisioned model throughput)**: ➕ guaranteed throughput and predictable latency · ➖ paid even when idle · → capacity reservations sized for peak; spill-over to consumption
  - **C. Throttling and queueing with fair-use limits per user**: ➕ protects the system and cost · ➖ some users wait at peak · → rate limits at the gateway; queue with status feedback
- **Explain (choice 5):** We can rent capacity on demand, reserve a fixed amount so it is always there, or limit how many requests each user can send at once so everyone gets a fair share.
- **Likely knows:** Platform / infrastructure owner, Finance / procurement
- **Look for evidence in:** Capacity plans, existing reservations, cost reports
- **Typically blocks:** Capacity model; gateway design; cost model

### QB-REL-15 · Where may caching or precomputation trade freshness for speed?

- **Why it matters:** Caching and precomputation are the strongest latency levers but conflict with data freshness and permission trimming.
- **Ask when:** L2 answered (QB-REL-12) and a decision point on caching or data freshness depends on it.
- **Options:**
  - **A. No caching; always live**: ➕ always current and permission-correct · ➖ higher latency and back-end load · → every request hits sources and models
  - **B. Cache reference data and frequent answers with a time limit**: ➕ faster and cheaper for repeated questions · ➖ stale answers within the cache window; per-user permissions complicate caching · → cache keyed by permission scope with expiry
  - **C. Precompute results or summaries on a schedule**: ➕ instant responses for known questions · ➖ only works for predictable content · → scheduled jobs and a results store; freshness labels in the UI
- **Explain (choice 5):** If 500 people ask "what is the travel policy?" each day, we could compute the answer every time, remember it for an hour, or prepare it overnight.
- **Likely knows:** Product owner, Enterprise architect
- **Look for evidence in:** Query logs, FAQ statistics, data freshness requirements
- **Typically blocks:** Caching design; freshness trade-off

## `TOP-performance` · L4 Verification

### QB-REL-16 · How will we prove performance at peak before go-live?

- **Why it matters:** Load evidence at the agreed percentile and peak is the only way to close the performance scenarios for the final maturity level.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Load test at 1.5 to 2 times expected peak in a production-like environment**: ➕ direct evidence with headroom · ➖ test environment, quotas, and cost for model calls · → load test scripts and environment in the plan; results against percentiles
  - **B. Staged rollout with production telemetry and SLO alerts gating each ring**: ➕ real traffic, low test cost · ➖ early-ring users may feel problems · → SLO dashboards and ring gates in the rollout plan
  - **C. A benchmark spike on the critical path only (for example model latency)**: ➕ fast, cheap early signal · ➖ does not prove system-wide behavior · → spike early in delivery; full test deferred with documented risk
- **Explain (choice 5):** We simulate many users at once to see whether response times hold. We can do that in a test environment, watch real usage as we roll out in waves, or measure only the slowest step early on.
- **Likely knows:** Operations lead, Delivery lead
- **Look for evidence in:** Test strategy, previous load test reports, environment inventory
- **Typically blocks:** Go-live readiness; capacity sign-off

### QB-REL-17 · How will performance be tracked after go-live?

- **Why it matters:** Model updates, data growth, and usage drift change performance over time; ongoing measurement keeps targets valid.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. SLOs with error budgets and alerts on percentiles**: ➕ objective, actionable signal · ➖ needs operational maturity to act on budgets · → SLO definitions and alerting in the monitoring design
  - **B. Monthly performance review against targets**: ➕ low overhead · ➖ slow reaction to regressions · → performance report in the service review
  - **C. Synthetic transactions probing key journeys around the clock**: ➕ detects issues before users report them · ➖ probes cost money and can miss real-user paths · → synthetic monitoring per critical journey and region
- **Explain (choice 5):** After launch, someone must notice if the assistant gets slower, for example after a model update. That can be automatic alerts, a monthly report, or robot users that test the main journeys every few minutes.
- **Likely knows:** Operations lead, Service owner
- **Look for evidence in:** Monitoring standards, existing SLO dashboards, service review templates
- **Typically blocks:** Monitoring design; operations model
