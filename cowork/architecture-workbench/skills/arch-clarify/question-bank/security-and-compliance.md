# Question bank: Security and compliance

- **Topics:** `TOP-security` (Security & compliance)
- **Practices:** STRIDE threat modeling per trust boundary, Zero Trust, Azure Well-Architected Framework (Security), Microsoft Cloud Adoption Framework (govern, secure), Microsoft cloud security benchmark, quality attribute scenarios
- **Typically answered by:** Security / compliance officer, Data protection officer, Enterprise architect, Identity architect, Platform / infrastructure owner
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

## `TOP-security` · L0 Relevance

### QB-SEC-01 · Which regulations and compliance regimes apply to the solution?

- **Why it matters:** The applicable regime sets non-negotiable controls, approval steps, and which services and regions are eligible.
- **Ask when:** Always first for this topic.
- **Options:**
  - **A. Corporate security policy plus general data protection law (for example GDPR)**: ➕ well-known baseline controls · ➖ still requires privacy-by-design and records of processing · → standard enterprise security baseline; DPIA if personal data is involved
  - **B. Sector regulation adds requirements (for example DORA, NIS2, HIPAA, or financial supervisory rules)**: ➕ clear, auditable requirements · ➖ extra controls, evidence, and possibly regulator notification · → control mapping per regulation; stricter logging, resilience, and third-party risk management
  - **C. Government or sovereignty requirements (classified data, national cloud rules)**: ➕ access to public-sector or defense scenarios · ➖ strongest restrictions on services, operators, and regions · → sovereign or in-country deployments; restricted service catalog; cleared personnel
- **Explain (choice 5):** Which rules must we follow beyond your internal policies? For example, GDPR for personal data in Europe, DORA for banks and insurers, or national rules for government data.
- **Likely knows:** Security / compliance officer, Data protection officer
- **Look for evidence in:** Compliance register, security policy, regulator correspondence, previous audit reports
- **Typically blocks:** Service eligibility; region selection; approval path

## `TOP-security` · L1 Direction

### QB-SEC-02 · Which security posture should the solution target?

- **Why it matters:** The posture ambition sets defaults for networking, encryption, identity, and monitoring across every design decision.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. The existing enterprise security baseline (for example aligned with the Microsoft cloud security benchmark)**: ➕ known, pre-approved controls · ➖ may not address AI-specific risks · → baseline policies inherited from the landing zone
  - **B. Hardened Zero Trust (private networking, least privilege, customer-managed keys)**: ➕ strongest protection for sensitive workloads · ➖ higher cost and complexity · → private endpoints, CMK, strict Conditional Access, no public data planes
  - **C. Minimum viable controls for a pilot with formal risk acceptance**: ➕ fastest start · ➖ rework before production; limited data allowed · → time-boxed exception; data restrictions documented
- **Explain (choice 5):** Do we follow the usual company rules, go further because the data or actions are sensitive, or accept fewer controls for a short pilot with the risk formally signed off?
- **Likely knows:** Security / compliance officer, Enterprise architect
- **Look for evidence in:** Security architecture standards, landing zone policies, risk acceptance records
- **Typically blocks:** Network isolation; encryption; pilot scope

### QB-SEC-03 · Which threats concern you most for this solution?

- **Why it matters:** The dominant threat focuses the threat model and the security budget on the controls that matter most.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Data leakage and oversharing (insiders, AI exposing content)**: ➕ addresses the most common AI and collaboration risk · ➖ needs content hygiene work beyond the solution · → sensitivity labels, DLP, security trimming, output controls
  - **B. External attack on exposed endpoints (account takeover, injection, denial of service)**: ➕ protects the internet-facing surface · ➖ ongoing tuning of protections · → WAF, DDoS protection, rate limits, strong authentication
  - **C. Misuse of actions (fraud, unauthorized transactions, privilege abuse)**: ➕ protects business processes and money · ➖ adds friction to legitimate actions · → approval steps, transaction limits, segregation of duties, action audit
- **Explain (choice 5):** What would be the worst headline? Confidential documents shown to the wrong people, hackers breaking in, or the system being used to approve fake payments?
- **Likely knows:** Security / compliance officer, Business owner
- **Look for evidence in:** Risk register, previous incident reports, threat intelligence briefings
- **Typically blocks:** Threat model scope; control priorities

## `TOP-security` · L2 Constraint

### QB-SEC-04 · Which audit evidence must be produced, for whom, and how long must it be kept?

- **Why it matters:** Audit requirements set what is logged, where logs live, how they are protected, and the retention cost.
- **Ask when:** L1 answered (QB-SEC-02).
- **Options:**
  - **A. Standard platform logs (sign-ins, resource activity, Microsoft 365 audit log) with default retention**: ➕ no extra build; low cost · ➖ may not cover business-level events or long retention · → platform logging enabled; default retention documented
  - **B. Central SIEM collection with alert rules and 1 to 2 years of retention**: ➕ correlated detection and investigation · ➖ ingestion cost; detection engineering effort · → diagnostic settings to the SIEM workspace; detection rules per threat
  - **C. Tamper-proof audit trail for regulators (5 to 10 years), including business events**: ➕ meets strict regulatory evidence duties · ➖ storage cost and design effort · → immutable storage; structured business event log with integrity protection
- **Explain (choice 5):** Who needs to see what happened, and how long afterwards? Your IT team for a few months, a security operations center for a year or two, or a regulator many years later?
- **Likely knows:** Security / compliance officer, Operations lead
- **Look for evidence in:** Logging standard, SIEM onboarding guide, regulatory retention requirements
- **Typically blocks:** Logging architecture; retention cost

### QB-SEC-05 · Who must control the encryption keys?

- **Why it matters:** Key ownership drives service eligibility, operational burden, and the ability to revoke access to data.
- **Ask when:** L1 answered (QB-SEC-02) or the data classification is highly confidential.
- **Options:**
  - **A. Platform-managed keys**: ➕ no key operations; widest service support · ➖ customer cannot independently revoke access · → default encryption at rest; no key vault dependency for data
  - **B. Customer-managed keys in a key vault or managed HSM**: ➕ customer controls rotation and revocation · ➖ key lifecycle and availability become critical dependencies · → key vault per environment; key rotation and access policies; service support checked per component
  - **C. Customer-held keys outside the cloud provider (external HSM or double key encryption)**: ➕ strongest separation from the provider · ➖ narrow service support; breaks some AI and search features · → limited service catalog; documented feature trade-offs
- **Explain (choice 5):** All data is encrypted. The question is who holds the key: the cloud provider, your organization inside the cloud, or your organization entirely outside it, which is safest but disables some features.
- **Likely knows:** Security / compliance officer, Platform / infrastructure owner
- **Look for evidence in:** Cryptography policy, key management standard, existing key vault design
- **Typically blocks:** Key management; service eligibility

### QB-SEC-06 · Does the solution need notification to or approval from a regulator, works council, or similar body?

- **Why it matters:** External approvals add lead time and may impose conditions that change the design.
- **Ask when:** L1 answered (QB-SEC-02) and the regime from QB-SEC-01 is sector-specific or involves employee data.
- **Options:**
  - **A. No external notification or approval needed**: ➕ no extra lead time · ➖ must be confirmed, not assumed · → internal approval path only
  - **B. Notification required (for example material outsourcing or cloud use)**: ➕ predictable process · ➖ documentation and lead time · → notification package with architecture and risk assessment
  - **C. Prior approval required (for example works council agreement on employee monitoring)**: ➕ secures legitimacy and adoption · ➖ conditions may restrict logging and analytics · → design constrained by agreed conditions; approval before go-live
- **Explain (choice 5):** Some organizations must inform a regulator before using a cloud or AI service, and in some countries employee representatives must agree before a tool that could monitor employees goes live.
- **Likely knows:** Security / compliance officer, Data protection officer
- **Look for evidence in:** Outsourcing register, works council agreements, regulator guidance
- **Typically blocks:** Delivery timeline; logging and analytics design

## `TOP-security` · L3 Design detail

### QB-SEC-07 · At the boundary between users and the solution's entry points, which STRIDE threats need dedicated controls first?

- **Why it matters:** The user-facing trust boundary sees spoofing, tampering (including prompt injection), and denial of service first; prioritizing controls here shapes the front door design.
- **Ask when:** L2 answered and a decision point on entry points, channels, or public exposure depends on it.
- **Options:**
  - **A. Spoofing and elevation of privilege (strong authentication, token validation, least-privilege scopes)**: ➕ stops impersonation and privilege abuse · ➖ adds sign-in friction · → Conditional Access, token audience and scope checks, no anonymous paths
  - **B. Tampering and denial of service (input validation, prompt-attack detection, WAF, rate limits)**: ➕ protects integrity and availability · ➖ tuning to avoid blocking legitimate users · → gateway with WAF, per-user rate limits, input and prompt filtering
  - **C. Repudiation and information disclosure (signed audit trail, output filtering, DLP)**: ➕ proves who did what; prevents leaks in responses · ➖ logs and filters handle sensitive data themselves · → user-attributed audit events; output DLP and sensitivity-label enforcement
- **Explain (choice 5):** STRIDE is a checklist of six threat types: pretending to be someone else, tampering, denying actions, leaking information, overloading the service, and gaining extra rights. We ask which matter most where users enter the system.
- **Likely knows:** Security / compliance officer, Enterprise architect
- **Look for evidence in:** Existing threat models, pen-test findings, security architecture standards
- **Typically blocks:** Front door design; gateway controls; audit design

### QB-SEC-08 · At the boundary between the solution and back-end systems, data, and models, how should STRIDE threats be controlled?

- **Why it matters:** Back-end boundaries are where agents and services hold standing access; information disclosure and elevation of privilege here have the widest blast radius.
- **Ask when:** L2 answered and a decision point on integration, data access, or agent tools depends on it.
- **Options:**
  - **A. Network isolation plus managed identities (private endpoints, no public data planes)**: ➕ removes network-level disclosure and spoofing paths · ➖ network complexity and lead time · → private endpoints and DNS; managed identities with least-privilege roles
  - **B. Per-call authorization with user context and audit of every call**: ➕ limits blast radius; addresses repudiation · ➖ more latency and token handling · → on-behalf-of flows to back ends; audit log per tool call
  - **C. Mediated access through a gateway with policies, quotas, and content inspection**: ➕ central enforcement and visibility · ➖ gateway becomes a critical component · → API gateway in front of back ends and models; policies as code
- **Explain (choice 5):** Behind the scenes the solution talks to databases, business systems, and AI models. We decide whether to protect that mainly by keeping traffic private, by checking the user's rights on every call, or by routing everything through a controlled gateway.
- **Likely knows:** Security / compliance officer, Platform / infrastructure owner, Integration owner
- **Look for evidence in:** Network security standards, API gateway policies, existing threat models
- **Typically blocks:** Network design; integration security; agent tool access

## `TOP-security` · L4 Verification

### QB-SEC-09 · How will the threat model be verified and kept current?

- **Why it matters:** A threat model is only useful if mitigations are proven and the model is updated when the design changes.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Documented STRIDE threat model reviewed at design time and on every major change, with mitigations traced to tests**: ➕ systematic, design-integrated assurance · ➖ discipline needed to keep it current · → threat model as a versioned artifact; mitigation IDs referenced in tests
  - **B. Independent penetration test (including AI red teaming) before go-live**: ➕ adversarial, external evidence · ➖ point-in-time; findings arrive late · → test window and remediation buffer in the plan
  - **C. Continuous posture management with compliance thresholds (secure score, policy compliance)**: ➕ ongoing evidence in production · ➖ covers configuration, not logic flaws · → posture tooling enabled; thresholds as release gates
- **Explain (choice 5):** We list how the solution could be attacked and what protects it. Then we prove the protections work: by keeping that list current and tested, by hiring testers to attack it, or by continuously scanning the configuration.
- **Likely knows:** Security / compliance officer
- **Look for evidence in:** Secure development lifecycle policy, previous pen-test reports, security tooling
- **Typically blocks:** Go-live approval; security acceptance

### QB-SEC-10 · How will compliance be evidenced to auditors and regulators?

- **Why it matters:** Evidence collection shapes logging, documentation, and tooling; retrofitting it after go-live is expensive.
- **Ask when:** L3 answered (QB-SEC-04) and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Control mapping to the framework with collected evidence per control**: ➕ audit-ready and traceable · ➖ manual effort to maintain · → control matrix maintained with the architecture documentation
  - **B. Automated compliance dashboards against regulatory standards**: ➕ continuous and low effort · ➖ covers technical controls only · → regulatory compliance tooling configured for the subscriptions and tenant
  - **C. External audit or attestation report**: ➕ strongest third-party assurance · ➖ cost and periodic only · → audit scope including the solution; audit-ready documentation
- **Explain (choice 5):** An auditor will ask "show me that you comply". We can keep a mapping of rules to evidence, use dashboards that check settings automatically, or rely on an external auditor's report.
- **Likely knows:** Security / compliance officer, Data protection officer
- **Look for evidence in:** Audit plans, compliance tooling, previous audit findings
- **Typically blocks:** Compliance evidence; documentation scope
