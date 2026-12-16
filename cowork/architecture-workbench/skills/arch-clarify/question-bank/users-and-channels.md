# Question bank: Users and channels

- **Topics:** `TOP-users` (Users, personas, channels)
- **Practices:** C4 model (system context: people and external systems), quality attribute scenarios, Azure Well-Architected Framework (Performance Efficiency, Operational Excellence), Microsoft Responsible AI Standard (fairness, inclusiveness), WCAG accessibility guidelines
- **Typically answered by:** Product owner, Business owner, End-user representative, Service owner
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

## `TOP-users` · L0 Relevance

### QB-USR-01 · Will people interact with the solution directly, and who are they?

- **Why it matters:** Direct human users bring channels, identity, accessibility, and experience requirements; a system-only solution does not.
- **Ask when:** Always first for this topic.
- **Options:**
  - **A. Yes, internal employees only**: ➕ known identities, managed devices, existing channels · ➖ none specific; usual internal constraints apply · → workforce identity and internal channels; C4 context shows employee personas
  - **B. Yes, including external users (customers, partners, citizens)**: ➕ broader business reach · ➖ brand, abuse, and accessibility exposure · → external identity, public endpoints, stronger content safety and capacity planning
  - **C. Not applicable (no direct users; a background or system-to-system process)**: ➕ no UI or channel design needed · ➖ consumers must still be documented · → topic closed with the consuming systems recorded in the C4 context
- **Explain (choice 5):** Does a person type, click, or talk to this solution? For example, an employee chatting with an HR agent in Teams, a customer on your website, or nobody at all because it runs overnight and updates records.
- **Likely knows:** Product owner, Business owner
- **Look for evidence in:** RFP, user stories, process maps, kickoff deck
- **Typically blocks:** Channel choice; identity model; public exposure

## `TOP-users` · L1 Direction

### QB-USR-02 · Which persona will use the solution most?

- **Why it matters:** The primary persona's devices, skills, and working context drive channel, UX, and connectivity decisions.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Information workers at a desk using Microsoft 365 daily**: ➕ rich devices, good connectivity, familiar tools · ➖ high expectations of integration with their existing tools · → embed in Microsoft 365 surfaces; delegated access to their content
  - **B. Frontline or field workers (mobile, shared devices, patchy network)**: ➕ large productivity potential · ➖ constrained devices, short attention, offline periods · → mobile-first, short interactions, shared-device sign-in, offline tolerance
  - **C. Specialists or power users (contact center, analysts, engineers)**: ➕ clear, repeatable workflows · ➖ demanding domain needs and low tolerance for errors · → deep integration into their line-of-business tools; higher accuracy targets
- **Explain (choice 5):** Think of the person who will use it most. An office worker in Outlook all day, a technician on a phone in a warehouse, or a call-center agent with a CRM screen open have very different needs.
- **Likely knows:** Product owner, End-user representative
- **Look for evidence in:** Persona documents, user research, HR role catalogs, process maps
- **Typically blocks:** Channel choice; UX pattern; device support

### QB-USR-03 · Where should users meet the solution?

- **Why it matters:** The channel determines hosting model, identity flow, UI capabilities, and much of the delivery effort.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Inside Microsoft 365 surfaces (Teams, Outlook, Microsoft 365 Copilot Chat)**: ➕ no new app to adopt; single sign-on · ➖ bound by host UI and platform limits · → build as agent or app extension; host platform governance applies
  - **B. A dedicated web or mobile app**: ➕ full control of the experience · ➖ adoption effort; more to build and operate · → own front end, hosting, CDN, and app identity registration
  - **C. Embedded in an existing business application, portal, or phone line**: ➕ meets users in their current workflow · ➖ depends on that application's extensibility and owner · → integration with the host app's SDK or telephony; owner coordination
- **Explain (choice 5):** Users already have places they work in. We can bring the solution into Teams or Outlook, give them a new app, or add it to a tool they already use, like the CRM or the intranet.
- **Likely knows:** Product owner, End-user representative, Service owner
- **Look for evidence in:** Digital workplace strategy, intranet roadmap, app catalog, user surveys
- **Typically blocks:** Hosting model; front-end architecture; identity flow

### QB-USR-04 · Must the experience work in more than one language or region?

- **Why it matters:** Languages and regional variants affect content management, model selection, testing effort, and sometimes data residency.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. One language and one region**: ➕ simplest content and testing · ➖ costly retrofit if scope grows later · → single-language content and evaluation sets
  - **B. Several languages, same content and rules**: ➕ consistent experience · ➖ translation quality and test effort per language · → localized UI; multilingual model and evaluation per language
  - **C. Several languages with region-specific content and rules**: ➕ fits local regulation and practice · ➖ content governance per region · → per-region content sources and configuration; possibly regional deployments
- **Explain (choice 5):** A policy assistant for Germany only is simpler than one that must answer in German, French, and Polish, where each country has its own rules.
- **Likely knows:** Business owner, Product owner
- **Look for evidence in:** Rollout plan, HR country list, localization policy, RFP
- **Typically blocks:** Content architecture; model selection; regional deployment

## `TOP-users` · L2 Constraint

### QB-USR-05 · How many users will there be, and when do they use it most?

- **Why it matters:** User volume and concentration are the source and stimulus of capacity scenarios and drive scale, licensing, and cost.
- **Ask when:** L1 answered (QB-USR-02).
- **Options:**
  - **A. Up to about 1,000 users, usage spread through the day**: ➕ modest capacity, simple scaling · ➖ none significant · → consumption-based services; default quotas are likely enough
  - **B. 1,000 to 50,000 users with clear peaks (shift start, month end)**: ➕ predictable patterns to plan for · ➖ peaks can hit service quotas · → autoscale or reserved capacity for peaks; quota planning
  - **C. More than 50,000 users or an open public audience**: ➕ large reach · ➖ unpredictable load and abuse risk · → elastic scale, rate limiting, caching, and load testing are mandatory
- **Explain (choice 5):** Tell us how many people and when. For example, "3,000 nurses, mostly at the 7 a.m. shift change" is very different from "anyone visiting our website".
- **Likely knows:** Business owner, Service owner
- **Look for evidence in:** HR headcount, licence counts, current system usage statistics, call volumes
- **Typically blocks:** Capacity model; licensing; scale strategy

### QB-USR-06 · Which accessibility requirements apply?

- **Why it matters:** Accessibility obligations constrain channel and UI choices and add test and conformance-reporting effort.
- **Ask when:** L1 answered (QB-USR-03).
- **Options:**
  - **A. Internal standard aligned with WCAG 2.2 level AA**: ➕ clear, widely understood target · ➖ custom UI must be built and tested to it · → accessibility tests in the definition of done
  - **B. Legal obligation with a formal conformance report (for example European Accessibility Act or Section 508)**: ➕ removes legal risk · ➖ audit effort and documentation · → accessibility audit before go-live; conformance statement maintained
  - **C. Rely on the host platform's accessibility**: ➕ little extra effort · ➖ gaps in custom content (cards, documents) remain · → keep custom UI minimal; use the platform's standard components
- **Explain (choice 5):** Some users rely on screen readers, keyboard navigation, or high contrast. For example, a public service may be legally required to prove its app works for them.
- **Likely knows:** Product owner, Security / compliance officer, End-user representative
- **Look for evidence in:** Accessibility policy, legal requirements register, procurement terms
- **Typically blocks:** Front-end technology; test strategy

### QB-USR-07 · Which devices and network conditions must be supported?

- **Why it matters:** Device management and network location shape Conditional Access, client technology, and offline behavior.
- **Ask when:** L1 answered (QB-USR-02).
- **Options:**
  - **A. Managed corporate devices on the corporate network or VPN**: ➕ strong device trust, predictable network · ➖ excludes mobile and home use without VPN · → device-compliance policies; private access options
  - **B. Managed and personal devices over the internet**: ➕ flexible, works anywhere · ➖ weaker device trust · → app protection policies, internet-facing endpoints, Zero Trust session controls
  - **C. Shared or kiosk devices, or low-bandwidth and offline use**: ➕ reaches frontline staff · ➖ complex sign-in and sync behavior · → shared-device mode, lightweight UI, offline queueing
- **Explain (choice 5):** Will people use company laptops in the office, their own phones at home, or a shared tablet in a store with poor Wi-Fi?
- **Likely knows:** Service owner, End-user representative
- **Look for evidence in:** Device management policy, Intune configuration, network standards
- **Typically blocks:** Conditional Access design; client technology

## `TOP-users` · L3 Design detail

### QB-USR-08 · How should user context carry across channels and to human staff?

- **Why it matters:** Shared context requires a conversation or session store and identity correlation across channels; handoff requires integration with human workflows.
- **Ask when:** L2 answered and a decision point on session state or channel integration depends on it.
- **Options:**
  - **A. Each channel stands alone (no shared history)**: ➕ simplest; least personal data stored · ➖ users repeat themselves across channels · → stateless or per-channel state only
  - **B. Shared user context and history across channels**: ➕ seamless experience · ➖ stores more personal data; needs retention rules · → central conversation store keyed by user identity; privacy review
  - **C. Handoff to a human with full context**: ➕ resolves what automation cannot · ➖ requires staffed queues and integration · → integration with contact-center or ticketing systems; transcript transfer
- **Explain (choice 5):** If a user starts in Teams and continues on the phone, should the solution remember? And if it cannot help, should it pass the conversation to a person who sees what was already said?
- **Likely knows:** Product owner, Service owner
- **Look for evidence in:** Contact-center processes, service desk tooling, customer journey maps
- **Typically blocks:** State management; contact-center integration; retention

### QB-USR-09 · How should access roll out to users?

- **Why it matters:** The rollout pattern drives group design, licensing assignment, capacity ramp-up, and feedback loops.
- **Ask when:** L2 answered (QB-USR-05) and a decision point on rollout or licensing depends on it.
- **Options:**
  - **A. Everyone at once**: ➕ simple communication, fastest reach · ➖ full load and support volume on day one · → capacity and support sized for peak at launch
  - **B. Rings (pilot, early adopters, broad rollout)**: ➕ learn and fix before scale · ➖ longer total rollout · → group-based targeting and feature flags; telemetry per ring
  - **C. Self-service opt-in with request and approval**: ➕ motivated users, controlled growth · ➖ slower adoption · → entitlement workflow and licence assignment automation
- **Explain (choice 5):** We can switch it on for everyone, start with a small pilot group and widen in waves, or let people request access when they want it.
- **Likely knows:** Product owner, Service owner
- **Look for evidence in:** Change management plan, previous rollout plans, licence inventory
- **Typically blocks:** Group and entitlement design; capacity ramp-up

## `TOP-users` · L4 Verification

### QB-USR-10 · How will we verify that the experience works for each persona and channel?

- **Why it matters:** Persona- and channel-level evidence proves that user-facing quality attributes are met before scale-out.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Scripted usability tests with representative users per persona**: ➕ direct evidence of fitness for purpose · ➖ recruiting and moderating effort · → test scenarios per persona and channel in the test plan
  - **B. Pilot telemetry plus a satisfaction survey with thresholds**: ➕ real usage at low cost · ➖ problems surface only after go-live · → telemetry per persona and channel; survey tooling
  - **C. Formal accessibility and channel certification (for example store or app validation)**: ➕ external confirmation of compliance · ➖ narrow scope; not a usability measure · → certification lead time in the delivery plan
- **Explain (choice 5):** Before many people use it, how do we know it works for them? We can watch real users try tasks, measure a pilot and ask for ratings, or have the experience formally certified.
- **Likely knows:** Product owner, End-user representative
- **Look for evidence in:** Test strategy, UX research plans, pilot reports
- **Typically blocks:** Acceptance plan; rollout gates
