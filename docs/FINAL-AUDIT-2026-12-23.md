# Meditrue 360 — end-to-end audit
**Audit date:** 23 December 2026  
**Repository:** `meditruepharma-ux/meditrue-360`  
**Branch:** `hybrid-platform-v1`  
**Development Pages project:** `meditrue360-dev-preview`  
**Development Worker:** `meditrue360-trials-dev`

**Canonical development URL:** https://meditrue360-dev-preview.pages.dev/

## Scope checked
Reviewed the doctor-facing homepage, main Trials Desk, Trials Desk V2, PICO builder, clinic/ANC tools, supporting research pages, source-access register, DRKS and local evidence data assets, Worker source/configuration, Wrangler configuration, Pages asset manifest, and the static/live/browser test workflows.

Production Worker `reprolens-evidence` was not deployed to or modified as part of this development audit. All code and deployment work remained on the development branch/project.

## Product structure and doctor experience
- Homepage retains one active module: **Clinical Trials & AI Research**. NutriCare 360, OB/GYN Calculators and Guideline & Evidence Watch remain secondary **Coming Soon** cards, not additional active modules.
- Main search defaults to the reproductive-health scope: obstetrics, gynecology, IVF/ART, female and male infertility, pregnancy, fetal medicine and reproductive medicine.
- Search supports conditions, medicines, ingredients and compounds, including synonym expansion and typo/concept handling (e.g. PCOS/PMOS).
- Compound retrieval uses both whole-record ClinicalTrials.gov search and a supplementary intervention-field search. Known reproductive records for Anastrozole, Tamoxifen and PQQ are also fetched by exact registry ID as discovery anchors.
- Doctor Briefing and Full Registry Details are preserved. Briefings summarise the study question, design/protocol, participants, interventions, outcomes/findings, conclusion, limitations and source links.
- AI is research assistance for organising and appraising source-linked evidence; it is not a diagnostic or treatment recommendation and does not replace clinician judgement.

## Live search regression audit
Observed browser-search results in the 23 Dec test run (counts can change as sources update; these are mixed evidence results, not counts of unique registered trials):

| Search | Results observed | Key verification |
|---|---:|---|
| PQQ | 7 | Includes withdrawn pregnancy study NCT06245083 |
| Melatonin pregnancy | 10 | Relevant pregnancy/peripartum evidence; incidental sleep-deprivation paper excluded |
| CoQ10 IVF | 31 | IVF/reproductive relevance checked |
| PCOS | 60 | Relevant PCOS evidence |
| PMOS | 18 | Typo/synonym handling works |
| PCOS infertility | 43 | Fertility word treated as context for PCOS, not an extra mandatory literal match |
| PMOS infertility | 94 | Synonym/context search returns reproductive evidence |
| Fetal growth restriction | 16 | Fetal/maternal evidence not mislabelled as IVF |
| Male infertility | 13 | Female-only IVF study excluded |
| Anastrozole | 9 | Includes NCT00213148 |
| Tamoxifen | 10 | Includes NCT03011684 and NCT02355600 |
| Letrozole | 14 | Reproductive evidence returned |

The initial homepage/default boolean feed was also corrected so synonym expansion does not create invalid empty OR clauses. Unsupported ClinicalTrials.gov `includeResults` requests were removed from the current Trials and Trials V2 assets.

## Registry and evidence-source status
- **ClinicalTrials.gov:** connected official API v2; all-status retrieval, pagination and intervention-field lookup tested. PQQ historical/withdrawn record NCT06245083 is discoverable.
- **ISRCTN:** connected low-volume API relay; live read-only test passed. Minimum two-second request spacing and original registry links are retained.
- **DRKS:** official export processed on 23 Dec 2026. 23,278 source records scanned; 485 retained after strict reproductive-relevance filtering. Seven-day full-export refresh interval is enforced. Observe the source's licence boundary: CC BY 4.0 applies to eligible records from 1 Jan 2025 onward; do not assume older records share the same terms.
- **EU CTIS:** public pregnancy-condition query returned a non-empty paginated response after correcting the query field. Remains `configured_not_verified` because the public API is undocumented and long-term stability/reuse terms still need review.
- **PubMed/PMC, Europe PMC, OpenAlex and Semantic Scholar:** literature discovery sources; publications are labelled as publications and are not represented as registered clinical trials.
- **ICMR/NIN:** institutional research/publication discovery, not a separate clinical-trial registry feed. CTRI is the Indian trial registry and remains permission-pending.
- **CTRI, ChiCTR, CRiS, IRCT, TCTR and SLCTR:** permission review. Automated retrieval remains disabled until written permission and an approved access method are obtained.
- **jRCT:** permission review; official link-out only pending the registry decision.
- **ReBEC:** private processing only; public display/cache/redistribution remains disabled pending written permission. The 724 ReBEC records were removed from the public development snapshot.
- **ANZCTR:** automated retrieval disabled; official link-out only pending rights confirmation.
- **UMIN-CTR:** browser-local CSV utility only; clinician-selected file is processed on-device and original UMIN links are shown. No server fetch, caching, upload or rehosting.
- **WHO ICTRP:** official link-out only; do not ingest/re-distribute its dataset for this company portal without explicit permission.
- **OMON:** official link-out only; do not scrape its CTIS mirror.

**Coverage limitation:** no portal can honestly promise every global trial when some registries do not provide an authorised API or prohibit third-party redistribution. Meditrue 360 therefore combines authorised live sources, licensed snapshots, literature discovery and clearly labelled official link-outs rather than bypassing registry restrictions.

## Technical and deployment checks
- Corrected the main Trials query so prebuilt boolean feeds are not synonym-expanded a second time.
- Removed unsupported ClinicalTrials.gov parameters from Trials and Trials V2.
- Synced stale deployed assets against the GitHub branch, including Trials V2, PICO, daily research, guideline watch, local trial database and headers.
- Corrected Wrangler compatibility date to match the deployed development Worker.
- Development Worker retains its AI binding and protected secret bindings; secret values are not stored in the repository.
- Pages manifest contains 17 assets. Latest canonical development deployment was verified successful; the exact preview deployment was also tested.
- Browser checks covered the homepage, Trials, Trials V2, PICO, clinic tools and supporting pages; Doctor Briefing, Full Registry Details and ReproLens AI interaction passed.
- Live smoke checks covered ClinicalTrials.gov, ISRCTN, CTIS, DRKS snapshot structure, ReBEC private parser/permission handling, clinic data schema and known exact NCT identifiers.
- Browser regression checks fail on ClinicalTrials.gov HTTP errors and on the named relevance regressions.

## Remaining work / permissions
1. Await written registry decisions for CTRI, ChiCTR, CRiS, IRCT, TCTR, SLCTR and jRCT before enabling automated collection.
2. Keep ReBEC private until public-display and redistribution rights are explicit.
3. Keep ANZCTR, UMIN and WHO ICTRP within their current restricted/link-out workflows.
4. Re-review CTIS API stability and reuse terms before changing its status from `configured_not_verified`.
5. Continue scheduled DRKS refresh and monitor API/schema changes.
6. Re-run the browser and live registry regression suites after source, Worker or search-logic changes.

**Clinical-use boundary:** Meditrue 360 presents evidence and research assistance. Clinical interpretation and decisions remain with the treating specialist.
