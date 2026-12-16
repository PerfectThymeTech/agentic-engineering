# Question bank: Identity and access

- **Topics:** `TOP-identity` (Identity & access)
- **Practices:** Zero Trust, Azure Well-Architected Framework (Security), Microsoft Cloud Adoption Framework (identity and access management design area), STRIDE (spoofing, elevation of privilege), quality attribute scenarios
- **Typically answered by:** Identity architect, Security / compliance officer, Enterprise architect, Platform / infrastructure owner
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

## `TOP-identity` · L0 Relevance

### QB-IDN-01 · Which identity provider signs users in to the solution?

- **Why it matters:** The identity provider is the root of trust for authentication, authorization, and Zero Trust controls; it constrains every channel and integration choice.
- **Ask when:** Always first for this topic.
- **Options:**
  - **A. Microsoft Entra ID (the organization's workforce tenant)**: ➕ native single sign-on to Microsoft 365 and Azure; Conditional Access built in · ➖ external or multi-tenant users need extra design · → Entra ID app registrations; token-based access to Microsoft Graph and Azure
  - **B. Another enterprise identity provider federated with Entra ID or the app**: ➕ keeps the existing identity investment · ➖ extra federation hop; feature gaps for some Microsoft scenarios · → federation trust and claims mapping; check which flows the platform supports
  - **C. No end-user sign-in (anonymous or system-only)**: ➕ no user identity to manage · ➖ no per-user authorization or audit · → topic narrowed to workload identities; abuse protection must replace user authentication
- **Explain (choice 5):** When someone opens the solution, which login do they use? Usually the same company account as for email (Microsoft Entra ID), sometimes a different corporate login such as Okta, or no login at all for a public website.
- **Likely knows:** Identity architect
- **Look for evidence in:** Identity strategy, tenant configuration, SSO catalog, IAM policy
- **Typically blocks:** Authentication flow; channel choice; audit design

## `TOP-identity` · L1 Direction

### QB-IDN-02 · Which user populations need access?

- **Why it matters:** Each population needs a different identity pattern (workforce, B2B guest, or customer identity) with different lifecycle, licensing, and Conditional Access implications.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Employees of one organization (single tenant)**: ➕ simplest model; existing joiner-mover-leaver processes · ➖ excludes partners and subsidiaries in other tenants · → single-tenant app; group-based access
  - **B. Employees plus partners or other tenants (B2B)**: ➕ supports collaboration and subsidiaries · ➖ guest lifecycle, licensing, and cross-tenant policies to manage · → B2B guests or cross-tenant access settings; access reviews for guests
  - **C. Consumers or citizens (customer identity)**: ➕ reaches the public at scale · ➖ fraud, bot, and privacy concerns · → customer identity service (for example Microsoft Entra External ID); self-service sign-up and recovery
- **Explain (choice 5):** Who logs in? Only your staff, also people from partner companies, or members of the public creating their own accounts?
- **Likely knows:** Identity architect, Business owner
- **Look for evidence in:** Partner agreements, guest access policy, existing B2B or customer identity setups
- **Typically blocks:** Tenant model; licensing; external access design

### QB-IDN-03 · How should the solution decide what each user may see and do?

- **Why it matters:** The authorization model drives the data model, security trimming of grounded answers, and administrative effort.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Roles assigned through groups (RBAC)**: ➕ simple and well understood · ➖ role explosion for fine-grained needs · → app roles or group claims; role matrix in the design
  - **B. Attributes such as department, region, or data label (ABAC)**: ➕ fine-grained and scales across many units · ➖ needs clean, trusted attributes · → attribute source of truth and policy evaluation point
  - **C. Inherit permissions from the source systems**: ➕ no duplicate permission model; least oversharing risk · ➖ depends on source permissions being correct · → delegated access or security-trimmed indexes; permission sync
- **Explain (choice 5):** For example, should a sales rep see a contract because they have the "Sales" role, because the contract is tagged with their region, or because they already have access to that file in SharePoint?
- **Likely knows:** Identity architect, Security / compliance officer
- **Look for evidence in:** Authorization concept, role catalog, data access policy
- **Typically blocks:** Authorization architecture; search index design

## `TOP-identity` · L2 Constraint

### QB-IDN-04 · Should the solution act with the user's own permissions or with its own?

- **Why it matters:** Delegated (on-behalf-of) versus application permissions is the key boundary for least privilege, oversharing, and audit attribution.
- **Ask when:** L1 answered (QB-IDN-03).
- **Options:**
  - **A. Delegated: always on behalf of the signed-in user**: ➕ never exceeds the user's rights; clear audit attribution · ➖ no background work without a user; consent required · → on-behalf-of token flow through every tier; per-user throttling
  - **B. Application permissions: its own service identity**: ➕ supports background jobs and aggregated views · ➖ broad standing access; the app must enforce authorization itself · → admin-consented app permissions scoped as narrowly as possible; strong audit
  - **C. Hybrid: delegated for reads, application identity for specific writes**: ➕ least privilege for reads, controlled automation for actions · ➖ two models to secure and explain · → per-operation identity matrix; app-level authorization checks for writes
- **Explain (choice 5):** Think of a helper. It can borrow your badge and only open doors you can open (delegated), carry its own master key (application), or borrow your badge to look but use its own key for a few specific tasks (hybrid).
- **Likely knows:** Identity architect, Security / compliance officer
- **Look for evidence in:** App consent policy, Graph permission standards, prior security reviews
- **Typically blocks:** Token flow; agent identity; audit attribution

### QB-IDN-05 · Which Conditional Access and authentication-strength rules apply?

- **Why it matters:** Conditional Access requirements decide which devices, locations, and clients can be used and can break non-interactive or shared-device flows.
- **Ask when:** L1 answered (QB-IDN-02).
- **Options:**
  - **A. The standard tenant baseline (MFA, compliant or registered device)**: ➕ no new policies needed · ➖ may be too weak for sensitive data · → app inherits tenant policies; no special design
  - **B. Stronger rules for this app (phishing-resistant MFA, compliant device only, session limits)**: ➕ fits sensitive data and actions · ➖ excludes some devices and users · → dedicated Conditional Access policy; device strategy confirmed with users
  - **C. Exceptions needed (shared devices, external users, service accounts)**: ➕ enables real-world scenarios · ➖ exceptions widen the attack surface · → documented exclusions with compensating controls and reviews
- **Explain (choice 5):** Conditional Access is the set of rules that say "you may sign in only if...", for example only with an authenticator app, only from a company laptop, or not from certain countries.
- **Likely knows:** Identity architect, Security / compliance officer
- **Look for evidence in:** Conditional Access policy export, security baseline, Zero Trust roadmap
- **Typically blocks:** Device support; client choice; external access

### QB-IDN-06 · How are entitlements granted, reviewed, and removed?

- **Why it matters:** The entitlement lifecycle drives provisioning integration, access reviews, and the risk of stale access.
- **Ask when:** L1 answered (QB-IDN-03).
- **Options:**
  - **A. Self-service access packages with approval and expiry**: ➕ auditable, time-limited access · ➖ needs entitlement governance licences and set-up · → access packages per role; periodic reviews built in
  - **B. Group membership driven by HR or IT provisioning (joiner-mover-leaver)**: ➕ automatic, consistent · ➖ depends on HR data quality · → dynamic or provisioned groups mapped to app roles
  - **C. Managed by application administrators inside the solution**: ➕ flexible for the business · ➖ shadow permissions outside central governance · → app-internal user store; export for reviews required
- **Explain (choice 5):** When someone joins, changes jobs, or leaves, how is their access added or taken away? Requested and approved, automatic from HR data, or managed by hand by an app admin?
- **Likely knows:** Identity architect, Service owner
- **Look for evidence in:** IAM process documentation, identity governance tooling, audit findings
- **Typically blocks:** Provisioning design; access review process

## `TOP-identity` · L3 Design detail

### QB-IDN-07 · How should workload and agent identities be managed?

- **Why it matters:** Non-human identities hold standing access; credential type and lifecycle decide secret-leak risk and operational overhead.
- **Ask when:** L2 answered (QB-IDN-04) and a decision point on workload identity depends on it.
- **Options:**
  - **A. Managed identities only, no secrets**: ➕ no credentials to rotate or leak · ➖ works only for Azure-hosted workloads and supported targets · → managed identity per workload component; role assignments in IaC
  - **B. App registrations with certificates or federated credentials**: ➕ works across tenants, clouds, and CI/CD · ➖ certificate and trust lifecycle to manage · → workload identity federation for pipelines; certificate rotation process
  - **C. A dedicated identity per agent with an owner and lifecycle (for example Microsoft Entra Agent ID)**: ➕ per-agent audit, policy, and kill switch · ➖ newer capability; governance processes still maturing · → agent registry and sponsor per agent; Conditional Access for agents
- **Explain (choice 5):** Software also needs to log in to other systems. It can use an Azure-managed identity with no password, a registered app with a certificate, or a dedicated identity per AI agent that can be tracked and switched off individually.
- **Likely knows:** Identity architect, Platform / infrastructure owner
- **Look for evidence in:** Workload identity standards, Key Vault usage, secret-scanning reports
- **Typically blocks:** Agent identity; secret management; pipeline authentication

### QB-IDN-08 · How is privileged and administrative access handled?

- **Why it matters:** Admin paths are the highest-value attack target (STRIDE elevation of privilege) and must match the operating model.
- **Ask when:** L2 answered and a decision point on operations or admin roles depends on it.
- **Options:**
  - **A. Just-in-time elevation with approval (Privileged Identity Management)**: ➕ no standing admin rights · ➖ slower in incidents unless pre-approved · → eligible role assignments; approval workflow and audit
  - **B. Standing admin roles for a small named team with access reviews**: ➕ fast operations · ➖ standing privilege risk · → named admins, quarterly reviews, alerting on admin activity
  - **C. No routine human production access; changes only through pipelines plus break-glass accounts**: ➕ smallest human attack surface · ➖ requires mature automation · → everything as code; monitored emergency accounts
- **Explain (choice 5):** Who can change settings in production, and how? Only after requesting temporary rights, always as a small trusted group, or never by hand because all changes go through automated deployments?
- **Likely knows:** Identity architect, Operations lead
- **Look for evidence in:** Privileged access policy, PIM configuration, operations runbooks
- **Typically blocks:** Admin model; operations design

## `TOP-identity` · L4 Verification

### QB-IDN-09 · How will we prove that users can only see and do what they are entitled to?

- **Why it matters:** Authorization defects and oversharing are the most common causes of data exposure in grounded AI and collaboration solutions.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Automated positive and negative authorization tests per role in the pipeline**: ➕ repeatable, catches regressions · ➖ test identities and data to maintain · → test personas in a test tenant; authorization test suite
  - **B. Oversharing assessment of grounding sources plus access review sign-off**: ➕ finds real-world permission problems in content · ➖ point-in-time; remediation may take time · → permission clean-up before go-live; sensitivity labels and site restrictions
  - **C. Independent penetration test focused on authentication and authorization**: ➕ external, adversarial evidence · ➖ costly; late in the cycle · → test window in the plan; findings tracked to closure
- **Explain (choice 5):** We should prove, not assume, that a junior employee cannot see the board's documents. We can automate tests for each role, check the source content permissions, or hire testers to try to break in.
- **Likely knows:** Security / compliance officer, Identity architect
- **Look for evidence in:** Test strategy, previous pen-test reports, SharePoint permission reports
- **Typically blocks:** Go-live readiness; data exposure risk acceptance

### QB-IDN-10 · How will ongoing access hygiene be demonstrated after go-live?

- **Why it matters:** Access drifts over time; continuous evidence keeps the authorization design valid beyond the launch.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Scheduled access reviews with recorded decisions**: ➕ auditable evidence for regulators · ➖ reviewer fatigue · → recurring reviews for groups, guests, and app roles
  - **B. Continuous monitoring and alerting on sign-ins and permission changes**: ➕ fast detection of misuse · ➖ alert tuning effort · → identity logs streamed to the SIEM; detection rules
  - **C. Periodic audit sampling by internal audit**: ➕ low ongoing effort · ➖ slow detection; small coverage · → audit-ready exports of roles and assignments
- **Explain (choice 5):** After launch, someone needs to check that people who left or changed jobs lost access. That can be regular reviews, automated alerts, or occasional audits.
- **Likely knows:** Identity architect, Security / compliance officer
- **Look for evidence in:** Identity governance reports, audit plans, SIEM use cases
- **Typically blocks:** Monitoring design; compliance evidence
