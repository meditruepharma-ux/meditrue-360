# Trials Module V2 — Initial Implementation Audit

Date: 22 December 2026
Branch: `hybrid-platform-v1`
Scope: read-only inspection of `trials.html`, `trials-db.json`, and the site smoke-test workflow. This is not a runtime/API integration test.

## What already exists

- `trials.html` has a conventional search experience, standard/PICO search modes, topic shortcuts, reproductive-health ingredient synonyms, study comparison, saved items, full-record reader, and an optional separate ReproLens workspace.
- Existing filter controls include reproductive-only scope, Level-1 RCT/meta-analysis, guidelines, India cohort, registry results posted, publication recency, and phase/sponsor options.
- The page advertises ClinicalTrials.gov, Europe PMC/PubMed, OpenAlex, EU CTIS, ISRCTN and ReBEC in its broader source descriptions.
- The "Connected clinical-trial registry feeds" disclosure explicitly lists ClinicalTrials.gov, EU CTIS and ISRCTN as connected feeds. It says a feed is listed as connected only after a permitted search feed returns records and attribution/original links are retained.
- The header also contains source/topic views for recruiting/readouts, upcoming, EU CTIS, ISRCTN, ICMR research, ICMR-NIN and saved records.
- `trials-db.json` reports 830 mixed evidence items. The sample records inspected include PubMed publications and ClinicalTrials.gov registered trials. Therefore the count must not be presented as 830 registered clinical trials.
- The inspected ClinicalTrials.gov record contains a registry ID, recruitment label, phase, enrolment, intervention, outcomes, eligibility, locations and official record URL.
- The current page has a large curated intervention synonym list and dynamic intervention alias resolution.
- Existing CI workflow runs the site smoke-test script and JavaScript syntax checks for the Cloudflare Worker; it also runs clinic schema guardrails.

## Gaps and verification work

1. **Trial vs publication separation:** the data model contains both registered trials and published papers. The user-facing count and filters need explicit record-type labels and separate trial/publication counts.
2. **India registry coverage:** CTRI is not listed in the connected-feed disclosure. No automated CTRI integration should be claimed until access and permitted technical retrieval are verified.
3. **WHO ICTRP:** not shown as a connected live feed in the inspected section. Treat as link-out/pending verification unless a permitted integration is proven.
4. **Source claims consistency:** the hero advertises ReBEC as an authorised XML API while the connected-feed disclosure lists only three feeds. Verify whether ReBEC is actually called by current code and whether its permission/terms are documented; reconcile labels before claiming it is connected.
5. **Recruitment status mapping:** validate every source's native statuses and avoid collapsing unknown, suspended, terminated, withdrawn and completed into a generic "ongoing" bucket.
6. **India locations:** verify whether each displayed site is a true site-level location and whether its individual recruitment status is available. Do not infer local availability from country-level location.
7. **Trial details and provenance:** test missing fields, source update dates, direct registry links, study contacts, result availability, and linked publications.
8. **Deduplication:** inspect current deduplication behaviour across registries and publications. Preserve all source identifiers and avoid false merges.
9. **Saved searches/following:** current page has saved items and followed topic UI; verify persistence, scope, data model, and whether saved searches are supported separately from saved records.
10. **Comparison:** verify that trial comparisons show source-backed fields and distinguish unavailable values from negative findings.
11. **Search semantics:** validate query parsing, alias expansion, specialty scoping and source-specific limits against a test set of real clinical questions.
12. **Operational reliability:** test timeout, partial-source failure, stale cache, rate limiting, pagination, retries, and source attribution. UI claims must match actual live behaviour.

## Immediate next engineering sequence

- Trace all fetch/API functions in `trials.html` and `cloudflare/worker.js`; map each source to its actual endpoint, auth/permission basis, refresh cadence, cache and failure handling.
- Trace the data builder/workflows and document the exact meaning of each record type and count.
- Add test fixtures for source status normalisation, missing fields, India site parsing, duplicate matching and source failure.
- Implement P0 gaps in small changes only after this trace; do not replace working search logic wholesale.
- Keep CTRI/WHO as clearly labelled official link-outs until a permitted, stable integration is verified.

## Guardrails

- No changes to `main` and no production deployment.
- No paid services, paid APIs or Supabase dependency.
- No real patient data or patient eligibility records.
- This document records a static code/data inspection; it does not certify current live feed health, completeness, legal permission or clinical accuracy.


## Superseding end-to-end review — 23 December 2026

This section supersedes the initial static audit above where record counts, scope defaults, source status or AI architecture differ.

### Current product shape

- The homepage has exactly one active workspace: **Clinical Trials & AI Research**. NutriCare 360, OB/GYN Calculators and Guideline & Evidence Watch are secondary Coming Soon cards.
- The main `trials.html` page is the primary universal search and integrated ReproLens AI workspace. Ingredient/drug searches default to reproductive-health-only scope; condition/topic searches remain within reproductive health. A deliberate scope control allows broader all-clinical context.
- `trials-v2.html` retains the **Doctor Briefing** and **Full Registry Details** views. The Doctor Briefing is structured around trial identity, clinical question, design/protocol, participants, outcomes/results, conclusion/interpretation, limitations and source links.
- The homepage and main Trials page retain doctor-first language: evidence and research assistance support the specialist; the clinician retains clinical judgement.

### Current evidence counts — do not conflate record types

- `trials-db.json`: 119 mixed evidence records — 58 ClinicalTrials.gov records, 50 Semantic Scholar works and 11 Europe PMC publications. These are not 119 registered trials.
- `data/drks-reproductive.json`: 485 reproductive-health registry records from 23,278 DRKS records scanned. Only CC BY 4.0-eligible records (registered or last updated on/after 1 January 2025) are included, with source attribution, processing date, disclosed field mapping and original DRKS links.
- DRKS is a weekly snapshot, not a live API search. The public Pages deployment serves the 485-record JSON and its compressed-asset metadata.
- ReBEC records are excluded from the public snapshot pending written confirmation of public-display and redistribution rights.

### Relevance and search safeguards

- Ingredient, nutraceutical, compound and drug searches use curated and dynamic synonyms, including PQQ/pyrroloquinoline quinone/methoxatin and CoQ10/ubiquinol.
- Reproductive scope includes gynecology, IVF/ICSI/IUI, infertility, female/male fertility, reproductive endocrinology, pregnancy, maternal/fetal/obstetric medicine, endometriosis, uterine/endometrial conditions and andrology.
- A compound match alone is insufficient: ingredient results must also pass the reproductive-health context gate.
- Pregnancy appearing only in eligibility exclusions or incidental outcome text must not make an unrelated trial appear reproductive.
- Registry records without posted results must be labelled as registrations/protocols, not efficacy evidence. Publications must be distinguished from registry records.

### Verified source and platform checks

- ClinicalTrials.gov API v2: live smoke test returned 10 records for a melatonin/pregnancy query and confirmed pagination.
- EU CTIS: live relay returned a valid paginated response; one test query returned zero records, so representative search-result coverage remains under monitoring.
- ISRCTN: authorised XML relay returned valid XML; requests remain sequential with minimum spacing.
- DRKS: import and published snapshot verified at 485 reproductive records.
- GitHub smoke tests check source code, data counts, alias logic, registry permissions, DRKS metadata/checksum and JavaScript syntax.
- Browser checks verify the deployed Pages routes, DRKS JSON delivery, Doctor Briefing/Full Registry tabs and ReproLens endpoint response. A passing static build alone is not proof of live source completeness.

### AI backend

- The development Worker uses Cloudflare Workers AI through the `AI` binding and `@cf/zai-org/glm-4.7-flash`.
- The development path no longer depends on the old Groq credential. Production Worker `reprolens-evidence` remains untouched.
- Workers AI Free includes 10,000 Neurons per day; usage is limited and not unlimited. If the daily allocation is exhausted, the AI request can fail until reset.
- ReproLens must use supplied records for study-specific claims, disclose missing fields, distinguish protocols from results and avoid patient-specific diagnosis/prescribing/dosing.
- The AI response is a rapid research synthesis, not a systematic review, formal GRADE assessment or replacement for full-paper appraisal.

### Access and coverage limitations

The portal cannot truthfully promise every global trial. CTRI, ANZCTR, UMIN, WHO ICTRP and other restricted/pending sources remain link-out-only or excluded until their specific permission and reuse conditions are satisfied. The source register is authoritative for current access status.
