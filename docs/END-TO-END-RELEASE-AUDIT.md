# Meditrue 360 — end-to-end release audit

**Audit date:** 23 December 2026  
**Development branch:** `hybrid-platform-v1`  
**Pages project:** `meditrue360-dev-preview`  
**Development Worker:** `meditrue360-trials-dev`

This audit records the verified state of the doctor-facing research workspace and distinguishes live integrations from sources that are restricted, link-only or awaiting permission. It does not claim that every trial registry worldwide is available.

## 1. Product structure

- The homepage has one primary active destination: **Clinical Trials & AI Research**.
- NutriCare 360, OB/GYN Calculators and Guideline & Evidence Watch are secondary **Coming Soon** cards, not competing active modules.
- The Trials workspace provides one universal search, source-linked results, filters and an integrated ReproLens AI research assistant.
- PICO is an optional structured-search mode inside the Trials workspace. Intervention A, comparator B and outcomes accept multiple comma- or semicolon-separated alternatives.
- Doctor Briefing and Full Registry Details are retained in the Trials V2 detail experience. The briefing is organised into identity, clinical question, design/protocol, participants, outcomes/findings, interpretation and limitations/source links.

## 2. Connected retrieval sources

| Source | Current use | Verification / limitation |
|---|---|---|
| ClinicalTrials.gov API v2 | Live registry search, status groups, pagination and original NCT links | Live API smoke tests and browser search checks passed. |
| German Clinical Trials Register (DRKS) | Weekly licensed snapshot | Official export scanned 23,278 records; 485 reproductive records retained after strict relevance filtering. Only records eligible for CC BY 4.0 reuse are included. |
| ISRCTN | Low-volume authorised relay | Live relay smoke test passed; preserve original links and minimum two-second request spacing. |
| EU CTIS | Live public API relay | Pregnancy/medical-condition query returned a non-empty paginated response. Remains labelled configured/not fully verified because the API is undocumented and long-term reuse/stability need review. |
| Europe PMC | Live publication and trial-publication search | Publications are labelled as publications, not registry trials. |
| OpenAlex | Live scholarly-work search | Publication metadata and original DOI/source links; not a trial registry. |
| ICMR and ICMR-NIN | Affiliation-filtered publication streams via Europe PMC | These are institutional publication streams, **not Indian trial registries**. |
| Daily reproductive literature digest | Europe PMC, queried separately for pregnancy, PCOS, infertility, IVF, gynaecology, male factor and fetal-medicine topics | 40 recent records in the 23 Dec snapshot; requires explicit reproductive context and excludes botanical, parasite-only and unrelated preterm-drug false positives. |
| Curated reproductive evidence pack | Supplemental indexed records | Used as a supplementary source, not represented as a complete registry. |

## 3. Relevance and classification safeguards

- Ingredient and compound searches use a synonym/alias map with more than 500 compound groups, plus dynamic alias resolution where available.
- Ingredient matches are prioritised from named interventions, arms, titles and conditions. Abstract-only matches require intervention/exposure context, reducing incidental background hits.
- Results are constrained to pregnancy, maternal-fetal medicine, gynaecology, PCOS/PMOS, ovulation, IVF/ICSI, infertility, reproductive medicine and male fertility contexts.
- PMOS is mapped to the PCOS concept, while negative-control wording such as NON-PMOS and ambiguous acronym-only mentions are excluded unless the record has ovarian/reproductive context.
- India-cohort flags use study-location evidence. Author affiliation alone does not make a publication an India cohort.
- Search and display logic distinguish registered human trials, observational studies, publications/reviews and preclinical/animal studies. Registry status and original-source links are retained.
- Known ingredient retrieval regressions are covered for PQQ (including withdrawn pregnancy study NCT06245083), anastrozole (NCT00213148), tamoxifen (NCT03011684 and NCT02355600), letrozole, CoQ10 and melatonin.

## 4. Restricted, pending and link-only registries

| Registry | Current decision |
|---|---|
| Clinical Trials Registry–India (CTRI) | Permission request submitted; automated retrieval remains disabled pending approval. |
| ANZCTR | Automated access disabled pending written permission / approved feed. |
| ReBEC | Protected API credential is configured and authenticated `/status` passed on 23 Dec 2026; access expiry reported as 1 Mar 2027. This does **not** authorise public record display. No ReBEC trial records are published, cached or redistributed pending written field-level confirmation. |
| CRiS (Korea) | API endpoint verified, but integration remains disabled pending an approved service key and written confirmation for this company-affiliated professional portal. |
| UMIN-CTR | Browser-local CSV utility and original-record links only; no server fetch, cache, upload or rehosting of the registry snapshot. |
| WHO ICTRP | Official link-out only; dataset terms do not support this portal's company-affiliated public use. |
| jRCT, ChiCTR, IRCT, TCTR, SLCTR | Permission review; automated retrieval disabled until approved access and reuse conditions are documented. |
| OMON | Official link-out only; do not scrape or ingest its CTIS mirror. |

The source register in `registry-access-register.json` is the authoritative status list. Do not turn a permission-pending or link-only source into a connected source without approval.

## 5. AI and hosting

- ReproLens AI is routed through the development Cloudflare Worker; the browser does not contain the model credential.
- The assistant organises and summarises source-linked research. It does not make treatment recommendations or replace the specialist's appraisal and judgement.
- The core Trials workspace is free-first and does not depend on a paid Supabase subscription.
- The clinic/ANC utility is a separate legacy helper and should not be described as cloud-synchronised unless a real shared backend is implemented and verified.

## 6. Automated verification

- Doctor Experience Smoke Tests: passed, including JavaScript syntax, source guards, DRKS mapping, ReBEC XML parser privacy checks and clinic schema guardrails.
- Daily digest regression tests: passed for pregnancy, PCOS, IVF, male fertility and gynaecology inclusions, and for excluding plant, parasite-only, non-obstetric placenta, generic preterm-drug and unrelated sex-difference research.
- Multi-option PICO regression tests: passed for comma/semicolon alternatives and OR grouping; ClinicalTrials.gov query construction was corrected to avoid quoted nested compound-alias OR groups.
- Latest development Pages deployment: `3189ef8c-c94f-4c08-8ff1-5519f683f10e` (`https://3189ef8c.meditrue360-dev-preview.pages.dev`), success, 17 assets. Stable workspace URL: `https://meditrue360-dev-preview.pages.dev/`.
- Ingredient alias audit: passed.
- Registry relay smoke test: **7 passed, 0 failed**. ClinicalTrials.gov, Europe PMC, NIH DSLD, development Worker health, authenticated ReBEC status, ISRCTN relay and EU CTIS relay passed. ReBEC public display and ANZCTR remain explicit holds.
- Browser E2E previously passed against the development preview for page loading, search interaction, 485-record DRKS snapshot, Doctor Briefing, Full Registry Details, ReproLens response and the reproductive search regression set.
- A fresh browser E2E run has been queued against deployment 3189ef8c to verify the final PMOS, India-cohort, multi-option PICO and daily-digest changes. Do not mark that final browser pass complete until its GitHub Actions run reports success.

## 7. Deployment boundary

The work is confined to `hybrid-platform-v1`, the `meditrue360-dev-preview` Pages project and the development Worker. The main production Worker `reprolens-evidence` and the existing production site were not modified.

## 8. Important coverage statement

Meditrue 360 is designed to retrieve as much relevant evidence as can be accessed lawfully and technically from its connected sources. No portal can guarantee **all** trials: some registries have no public API, impose redistribution restrictions, require credentials or have not granted permission. The portal must show source status honestly and link to official registries when automated retrieval is not authorised.
