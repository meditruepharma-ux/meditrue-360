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
