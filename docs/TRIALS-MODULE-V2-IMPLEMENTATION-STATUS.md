# Trials Desk V2 — Implementation Status

Branch: `main`
Date: 22 December 2026
Budget: ₹0; no paid API or database dependency added.
Production: merged to `main`; GitHub Pages deployment is managed by the repository workflow.

## Delivered in the first V2 build

- Added `trials-v2.html`, a separate mobile-friendly trial discovery desk, and linked it from the existing `trials.html` page.
- ClinicalTrials.gov API v2 search with registry ID, protocol summary, study design, phase, enrolment, dates, sponsor, interventions/arms, outcomes, eligibility, locations, contacts and results-section availability where supplied by the registry.
- Search relays to the existing ReproLens Worker for EU CTIS, ISRCTN and ANZCTR. Relay failures are surfaced per source rather than silently hidden.
- Search filters for recruitment status, country/state/city text in source locations, study type, available design fields, phase and registry results.
- Specialty shortcuts for PCOS, IVF/ICSI, female infertility, male infertility, endometriosis and major obstetric topics.
- Trial detail reader, side-by-side comparison (up to three records), followed-trial list, saved searches, JSON export and related publication search.
- Europe PMC publication lookup is kept separate from registered trial records.
- Repeat-search change detection for newly returned records and recruitment-status changes, stored locally in the same browser.
- Official CTRI and WHO ICTRP search links. The UI clearly labels these as link-outs, not connected live feeds.
- Potential same-title cross-source records are flagged for review; records are not automatically merged on title alone.
- No patient profile, patient identifiers, patient matching or clinical eligibility decision is stored or generated.
- Added a dedicated smoke test and wired it into the existing GitHub Actions site test workflow.

## Source coverage and limitations

| Source | Current V2 route | Claim allowed |
|---|---|---|
| ClinicalTrials.gov | Direct public API v2 query | Live query at search time; pagination is currently limited to first 100 records per query |
| EU CTIS | Existing Worker public relay | Search attempted when relay is reachable; fields depend on returned payload |
| ISRCTN | Existing Worker XML relay | Search attempted when relay is reachable; parser is defensive and may omit unfamiliar payload variants |
| ANZCTR | Existing Worker relay | Search attempted when relay is reachable; parser supports structured/XML response variants |\n| ReBEC | Authorised ReBEC ICTRP XML API via Worker | Integration code added; requires `REBEC_API_TOKEN` Cloudflare Worker secret before live search can run. One XML request per token per 60 seconds; feed cached for six hours. Credential expires 1 March 2027. |
| CTRI | Official registry link-out | No automated CTRI integration claimed |
| WHO ICTRP | Official registry link-out | No automated WHO ICTRP integration claimed |
| PubMed / Europe PMC | Europe PMC publication search | Publication records, not registry records |
| ReBEC | Not connected in V2 | No live-feed claim |

The existence of a relay in code does not prove that its remote endpoint is healthy, current, complete or authorised for every possible use. A live browser test against each registry and confirmation of current source terms/permissions remain necessary.

## Remaining work before a wider release

1. Perform browser-based integration tests against live public sources, including CORS, Worker deployment, rate limits, pagination and response-schema drift.
2. Verify the Worker relay's current upstream terms, source attribution and allowed reuse, especially CTIS, ISRCTN and ANZCTR.
3. Add cursor-based pagination and source-specific filters where supported; current ClinicalTrials.gov V2 query is capped at 100 records per search.
4. Improve cross-registry duplicate resolution using explicit cross-reference IDs first, then cautious title/sponsor/intervention similarity with human-visible provenance. Current same-title hint is not a deduplicator.
5. Improve source-specific field mapping and contacts/locations for non-ClinicalTrials.gov records; do not fill missing fields by inference.
6. Build an actual trial-to-publication association using NCT/registry IDs, DOI/PMID and cautious matching; current publication search is topic-related rather than a confirmed trial-publication link.
7. Add a persistent "new and changed" dashboard and optional browser notification only after testing browser permission behaviour. Current changes are detected only when the same search is rerun in that browser.
8. Add CTRI only after a permitted, reliable official data-access method is verified. Do not scrape or bypass controls.
9. Configure `REBEC_API_TOKEN` as a Cloudflare Worker secret (never in GitHub or browser code), then test ReBEC XML schema and search matching.\n10. Conduct accessibility, mobile and real clinician usability testing.
11. Review the medical wording and source presentation with clinical reviewers before promoting the module to clinicians.

## Verification

- JavaScript inline syntax was checked after the latest UI changes.
- GitHub Actions run `51103051400` for commit `3ac630b11380e658cf6aa09bf8835328efc5c406` passed all steps, including the expanded V2 smoke test.
- Follow-up changes then added site-level contact mapping and extra assertions; the latest inline JavaScript was syntax-checked, but the final branch head has not yet received a confirmed CI run.
- Static tests do not prove real-time API availability, source completeness, clinical accuracy or legal compliance.

## Safety and product boundary

This module is for trial discovery and evidence navigation. Registry status is not proof of efficacy or site-level recruitment. Published eligibility criteria are not a patient eligibility decision; the investigator/site must confirm eligibility. No patient data should be entered into this public search module.
\n\n## ReBEC access setup (confidential)\n\nReBEC supplied Meditrue 360_Team with a confidential token and integration manual by email on 19 December 2026. The token must not be copied into GitHub, HTML, JavaScript, logs, or this document. The Worker route reads it only from the `REBEC_API_TOKEN` Cloudflare secret. The repository integration is committed, but the route returns `REBEC_TOKEN_MISSING` until the secret is added in the Cloudflare Worker settings. The user must add the credential from the ReBEC email attachment directly in Cloudflare; do not paste it into ChatGPT or a GitHub file.\n