# Question bank: Data

- **Topics:** `TOP-data` (Data)
- **Practices:** C4 model (containers and data stores), arc42 (crosscutting concepts), Azure Well-Architected Framework (Security, Reliability), Microsoft Cloud Adoption Framework (data governance), Zero Trust (protect data), privacy by design, quality attribute scenarios
- **Typically answered by:** Data protection officer, Business owner, Enterprise architect, Security / compliance officer, Service owner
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

## `TOP-data` · L0 Relevance

### QB-DAT-01 · Does the solution read, store, or produce business data?

- **Why it matters:** Whether the solution only reads data in place or keeps its own copy decides if it needs its own data stores, protection, and lifecycle.
- **Ask when:** Always first for this topic.
- **Options:**
  - **A. Reads existing data in place only**: ➕ no new system of record; smaller compliance scope · ➖ depends on source availability and performance · → no own persistent store beyond caches; source permissions apply
  - **B. Reads and also writes or stores its own data**: ➕ enables history, analytics, and new capabilities · ➖ new data to protect, retain, and delete · → own data stores with full lifecycle design
  - **C. Not applicable (only public or static content, no business data)**: ➕ minimal data risk · ➖ must be re-checked if scope grows · → topic closed; documented assumption that no business data flows
- **Explain (choice 5):** For example, an assistant that looks up policies in SharePoint only reads data. One that saves conversation history or creates tickets also writes data, which then needs protection and deletion rules.
- **Likely knows:** Product owner, Enterprise architect
- **Look for evidence in:** RFP, data flow diagrams, process maps, records of processing
- **Typically blocks:** Data store selection; compliance scope

## `TOP-data` · L1 Direction

### QB-DAT-02 · Which kind of data dominates the solution?

- **Why it matters:** Unstructured content, structured records, and sensitive personal data need different stores, retrieval patterns, and protection.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. Unstructured content (documents, email, chats, web pages)**: ➕ rich knowledge for answers · ➖ permissions and quality vary widely · → search index or retrieval over content; chunking and security trimming
  - **B. Structured business records (ERP, CRM, master data)**: ➕ precise, well-governed data · ➖ needs APIs or queries and schema knowledge · → API or query tools; possibly a semantic layer over records
  - **C. Sensitive personal data (HR, health, financial, customer PII)**: ➕ high-value use cases · ➖ strict legal and security obligations · → data minimization, strong access control, privacy impact assessment
- **Explain (choice 5):** Is the main material documents and messages, rows in business systems such as orders or invoices, or sensitive records about people such as salaries or medical notes?
- **Likely knows:** Business owner, Data protection officer
- **Look for evidence in:** Data inventory, records of processing, system documentation
- **Typically blocks:** Retrieval architecture; privacy controls

### QB-DAT-03 · Who owns the data the solution depends on?

- **Why it matters:** Data ownership defines who approves use, who fixes quality issues, and who decides on retention and access.
- **Ask when:** L0 answered: the topic applies.
- **Options:**
  - **A. The solution team (the solution is the system of record)**: ➕ full control over model and quality · ➖ full accountability for lifecycle and protection · → own master data design; backup and retention owned
  - **B. Other internal business units (the solution consumes their data)**: ➕ reuses governed data · ➖ needs data-sharing agreements and change coordination · → read interfaces and contracts per owner; dependency on their roadmaps
  - **C. External parties under contract or licence**: ➕ access to data not held internally · ➖ licence terms limit use, storage, and AI processing · → licence constraints recorded; caching and model use checked against terms
- **Explain (choice 5):** Who is responsible for the data being correct and allowed to be used? Your team, another department such as Finance, or an outside provider such as a market-data vendor?
- **Likely knows:** Enterprise architect, Business owner
- **Look for evidence in:** Data catalog, data ownership register, supplier contracts
- **Typically blocks:** Data-sharing agreements; integration scope

### QB-DAT-11 · How is the data that the solution keeps itself connected, and who looks after it?

- **Why it matters:** A simple list needs far less than connected records with separate rights or large amounts of data.
- **Ask when:** L0 answered: the solution stores its own data (QB-DAT-01 option B).
- **Options:**
  - **A. One or a few simple lists that a team looks after by hand**: ➕ everybody can see and correct them · ➖ no complex rules or links · → a shared list is enough
  - **B. Several kinds of records that refer to each other, or people may see only some of them**: ➕ clear structure and rights · ➖ needs a data model and somebody responsible · → needs connected records with rights for each record
  - **C. Large amounts that programs write and read all the time**: ➕ fast even with a lot of data · ➖ needs technical care · → needs a technical data store that developers look after
- **Explain (choice 5):** A list of volunteers with their skills is a simple list. Customers with contracts and contacts are connected records. Measurements every second are large amounts. The answer decides where the data is kept.
- **Likely knows:** Business owner, Product owner
- **Look for evidence in:** Existing lists and forms, data descriptions, number of records
- **Typically blocks:** Data store; rights; effort

## `TOP-data` · L2 Constraint

### QB-DAT-04 · What is the highest classification of data the solution handles?

- **Why it matters:** The highest classification sets minimum controls for storage, encryption, logging, and which services and models may process the data.
- **Ask when:** L1 answered (QB-DAT-02).
- **Options:**
  - **A. Public or general business**: ➕ standard controls suffice · ➖ must prevent accidental use of higher-classified data · → default encryption and access control
  - **B. Confidential (internal business information)**: ➕ common case with known controls · ➖ oversharing risk in grounded answers · → sensitivity labels honored; private networking likely; DLP policies
  - **C. Highly confidential or regulated (special-category personal data, trade secrets)**: ➕ addresses the highest-value scenarios · ➖ strongest restrictions on services and regions · → customer-managed keys, strict isolation, restricted model and logging options
- **Explain (choice 5):** Most companies label data, for example "Public", "Internal", "Confidential", and "Strictly confidential". The highest label the solution touches sets the rules for all of it.
- **Likely knows:** Security / compliance officer, Data protection officer
- **Look for evidence in:** Information classification policy, sensitivity label taxonomy, data inventory
- **Typically blocks:** Encryption and key management; service eligibility; network isolation

### QB-DAT-05 · Where must data be stored and processed?

- **Why it matters:** Residency and sovereignty requirements restrict regions, services, AI model deployments, and support access.
- **Ask when:** L1 answered (QB-DAT-02).
- **Options:**
  - **A. Within a geography or boundary (for example the EU Data Boundary)**: ➕ broad region choice within the boundary · ➖ some global services or model deployments are excluded · → regions and model deployment types restricted to the boundary
  - **B. Within one specific country (sovereignty)**: ➕ meets national rules · ➖ fewer services and regions; capacity limits · → in-country regions only; service availability checked per component; possibly sovereign cloud options
  - **C. No residency restriction beyond corporate policy**: ➕ widest service and capacity choice · ➖ must be confirmed by the data protection officer · → regions chosen for latency and cost
- **Explain (choice 5):** Some data must not leave a region or a country. For example, EU personal data may need to stay in the EU, and some public-sector data must stay in Germany or France.
- **Likely knows:** Data protection officer, Security / compliance officer
- **Look for evidence in:** Data protection policy, contracts, regulator guidance, previous cloud assessments
- **Typically blocks:** Region selection; model hosting; service eligibility

### QB-DAT-06 · How long must data be kept, and how must it be deleted?

- **Why it matters:** Retention and deletion rules apply to every copy, including indexes, caches, logs, conversation history, and backups.
- **Ask when:** L1 answered (QB-DAT-02 or QB-DAT-03).
- **Options:**
  - **A. Short-lived (days to weeks), deleted after use**: ➕ smallest data footprint and risk · ➖ no history for audit or improvement · → time-to-live on stores and logs; transient processing
  - **B. Kept per records policy (years) with legal hold**: ➕ audit and legal defensibility · ➖ growing storage and discovery scope · → retention labels or policies; immutable storage where needed; eDiscovery support
  - **C. Mirror the source system's retention; no independent copy**: ➕ one rule set, owned by the source · ➖ caches and indexes must follow source deletions · → deletion propagation to indexes and caches
- **Explain (choice 5):** For example, chat transcripts could be deleted after 30 days, kept for 7 years because they count as business records, or simply follow whatever the original system does.
- **Likely knows:** Data protection officer, Security / compliance officer
- **Look for evidence in:** Records management policy, retention schedule, legal hold procedures
- **Typically blocks:** Storage lifecycle; logging design; backup design

## `TOP-data` · L3 Design detail

### QB-DAT-07 · How should personal data be handled inside the solution?

- **Why it matters:** The personal-data strategy decides masking, data-subject-rights tooling, and what may appear in logs, prompts, and test data.
- **Ask when:** L2 answered (QB-DAT-04) and a decision point on storage, logging, or test data depends on it.
- **Options:**
  - **A. Minimize: process personal data transiently and do not store it**: ➕ smallest privacy risk and scope · ➖ limits history, analytics, and troubleshooting · → no PII in logs or stores; redaction before telemetry
  - **B. Pseudonymize or mask outside production and in analytics**: ➕ useful data with reduced risk · ➖ masking pipeline to build and maintain · → masking step in data flows; synthetic or masked test data
  - **C. Store it with full data-subject-rights support (access, correction, erasure, export)**: ➕ enables personalized features · ➖ highest compliance effort · → subject-request tooling across all stores, indexes, and logs
- **Explain (choice 5):** Personal data means anything that identifies a person, such as names, email addresses, or employee numbers. We can avoid keeping it, disguise it where it is not needed, or keep it and support people's right to see or delete it.
- **Likely knows:** Data protection officer
- **Look for evidence in:** Privacy policy, DPIA templates, records of processing
- **Typically blocks:** Logging design; test data strategy; conversation history

### QB-DAT-08 · How current and accurate must the data be when the solution uses it?

- **Why it matters:** This decides how the solution gets its data, and who corrects errors.
- **Ask when:** L2 answered and a decision point on data movement or caching depends on it.
- **Options:**
  - **A. Current at the moment of use**: ➕ never outdated · ➖ depends on the source being available and fast enough · → reads the source each time; its load and speed matter
  - **B. A few minutes old is fine**: ➕ works on when the source is busy · ➖ changes must be passed on all the time · → changes are passed on to the solution as they happen
  - **C. Up to a day or a week old is fine, but checked**: ➕ simple, cheap and checked before use · ➖ can be a day or more out of date · → regular copies with checks and a visible date
- **Explain (choice 5):** If a price list changes at 10:00, when must the solution know? Immediately, within a few minutes, or by tomorrow? And who fixes it when the data is wrong?
- **Likely knows:** Business owner, Service owner
- **Look for evidence in:** Source system documentation, data quality reports, integration catalog
- **Typically blocks:** Ingestion pattern; caching; index refresh

## `TOP-data` · L4 Verification

### QB-DAT-09 · How will we verify that classification, residency, and retention rules are met?

- **Why it matters:** Data protection obligations need evidence, not intent, before go-live and during audits.
- **Ask when:** L3 answered and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Data protection impact assessment and records of processing signed off by the data protection officer**: ➕ formal legal assurance · ➖ document-based; does not test the build · → DPIA completed before go-live; data flows kept current
  - **B. Automated policy checks (allowed regions, retention settings, label scans)**: ➕ continuous and repeatable · ➖ covers only what policies can express · → policy-as-code and data governance scans in the pipeline and in production
  - **C. Independent audit or certification evidence**: ➕ strong external assurance · ➖ costly and periodic · → audit-ready documentation and control mapping
- **Explain (choice 5):** We need proof that data stays where it should and is deleted when it should. That can be a legal assessment, automated checks, or an external audit.
- **Likely knows:** Data protection officer, Security / compliance officer
- **Look for evidence in:** DPIA register, compliance dashboards, previous audit reports
- **Typically blocks:** Go-live approval; compliance evidence

### QB-DAT-10 · How will data quality and freshness be measured in production?

- **Why it matters:** Stale or wrong data silently degrades answers and actions; measurement turns freshness targets into observable signals.
- **Ask when:** L3 answered (QB-DAT-08) and maturity M3 or above; needed for the final maturity level.
- **Options:**
  - **A. Automated quality rules with thresholds and alerts (completeness, staleness)**: ➕ early, objective detection · ➖ rules must be defined and maintained · → data quality monitoring component; alerts routed to data owners
  - **B. Periodic sampling by data owners**: ➕ business judgment on correctness · ➖ slow and partial · → sampling process and reporting in the operating model
  - **C. User feedback flags wrong or outdated content**: ➕ cheap; catches what matters to users · ➖ reactive; depends on user effort · → feedback capture in the UI and a triage workflow
- **Explain (choice 5):** For example, the system could alert when the product catalog has not refreshed in 24 hours, data owners could check samples monthly, or users could click "this is wrong".
- **Likely knows:** Service owner, Business owner
- **Look for evidence in:** Data quality reports, data governance processes, support tickets
- **Typically blocks:** Monitoring design; data ownership processes
