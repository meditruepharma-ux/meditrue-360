# Meditrue 360 — Registry and API integration status

Last reviewed: 23 December 2026. Older dated notes below are historical and are superseded where they conflict with the current verified status.

## Module 1 scope

Module 1 is the **Clinical Evidence Desk** with a deliberately split search scope:
- Ingredient, nutraceutical, compound and drug-name searches default to **Reproductive Only**, matching the Meditrue 360 specialist remit.
- The clinician may deliberately switch an ingredient search to **All Clinical Evidence** when broader medical context is useful.
- Condition/topic searches remain within the reproductive-health remit: pregnancy, maternal/fetal/obstetric health, preconception, female and male fertility, infertility, IVF/ICSI/IUI, PCOS/PCOD, ovulation, ovarian reserve, endometriosis, uterine/endometrial conditions, sperm/semen and andrology.
- ReproLens remains a separate evidence-question assistant and does not replace the trial search.
- Module 2 and the later modules remain marked Coming Soon unless separately approved.

## Current verified state — 23 December 2026

- **ClinicalTrials.gov:** live API v2; a live smoke test returned 10 records for the combined melatonin/pregnancy query and confirmed pagination. Results still require relevance review in the browser.
- **EU CTIS:** relay responds with a valid paginated payload; one live test query returned zero records. Keep status as configured/not fully verified until representative reproductive queries return source records.
- **EU Clinical Trials Register / EudraCT:** added a browser-local import for clinician-selected official plain-text downloads of historical records. The portal parses selected records into the existing trial cards without uploading or caching the file. This is not an automated feed; newer EU/EEA trials remain covered by the CTIS search route. The register states that it does not offer an external API/web service.
- **ISRCTN:** authorised XML API route responds with valid XML; keep sequential request spacing and continue monitoring real result counts.
- **DRKS:** first official import succeeded. 23,278 records were scanned; 274 passed the strict reproductive-health filter and are served from the development Pages snapshot. Generic pregnancy mentions in exclusions/outcomes are not sufficient for inclusion.
- **PubMed/Europe PMC, OpenAlex, Semantic Scholar, ICMR/NIN:** publication discovery/enrichment, not trial registries. Clearly label publications separately from registry records.
- **CTRI:** official link-out only while written permission/API access remains pending. Do not bypass CAPTCHA or scrape restricted forms.
- **ReBEC:** private API access/credential is documented, but public display remains pending written confirmation of fields, attribution, caching and redistribution. No direct ReBEC registry records are in the public snapshot; PubMed/Europe PMC papers carrying RBR identifiers are tagged separately.
- **ANZCTR:** automated retrieval disabled pending written permission; official link-out only.
- **UMIN:** link-out only; do not import/rehost its dataset.
- **WHO ICTRP:** not integrated into the company portal under current terms; do not use the export for commercial/marketing/promotional use.
- **CRiS, ChiCTR, IRCT, TCTR, SLCTR, jRCT and other pending registries:** no public automated feed until the relevant permission/credential conditions are met.

The portal must never claim that it contains every global trial. It searches the connected permitted sources and identifies link-out-only or pending registries transparently.

## Connected sources and enrichment APIs

Clinical-trial and publication sources currently implemented in the search pipeline:
- **ClinicalTrials.gov API v2** — public registry API, now relayed server-side with a 9-second upstream timeout, status/intervention filters and pagination.
- **Europe PMC / PubMed E-utilities** — server-side live publication/abstract indexes; literature records are not registry records. PubMed ESearch/EFetch use an optional `NCBI_API_KEY` Worker secret.
- **OpenAlex and Crossref** — server-side scholarly works/DOI indexes; literature records are not registry records.
- **EU CTIS** — public search API relayed through the development Worker; a pregnancy medical-condition query returned a non-empty paginated response on 23 Dec 2026. The endpoint is undocumented, so the registry remains `configured_not_verified` pending reuse-terms and stability review; preserve EU CT numbers and official links.
- **ISRCTN** — WHO-format XML API relayed through the Worker. Written confirmation received from ISRCTN (18 Dec 2026) allows low-volume sequential queries and selected metadata display with original-record links and attribution. Keep requests sequential with at least two seconds between them; no parallel bulk downloads.
- **DRKS (Germany)** — verified weekly snapshot of 274 reproductive-health records from 23,278 total records scanned. Only records eligible under CC BY 4.0 (registered or last updated on/after 1 Jan 2025) are included, with attribution, processing date, disclosed field mapping and original-record links. This is a snapshot, not a live query API.
- **Preprints / Cochrane** — live indexed publication sources, not registries; preprints are prominently marked not peer reviewed and Cochrane records as systematic reviews.
- **Regional registry-ID index** — PubMed/Europe PMC papers are tagged for CTRI, ACTRN/ANZCTR, ChiCTR, jRCT, UMIN/JPRN, DRKS, ReBEC, PACTR, IRCT and NTR/NL-OMON identifiers. These are indexed papers with registry IDs, not direct registry records.
- **Semantic Scholar** — optional Related & Cited Research lookup, not a trial registry.

Ingredient-name enrichment APIs (not clinical-trial sources):
- **PubChem PUG REST** — chemical names and synonyms.
- **ChEBI OLS** — curated chemical entity labels and synonyms.
- **RxNorm** — generic/brand drug concept resolution.
- **NIH ODS DSLD** — US dietary-supplement ingredient groups and factsheet synonyms. It is not a worldwide ingredient master and does not provide clinical-trial records. The v9 ingredient-groups endpoint supports factsheet search by term. PubChem, ChEBI, RxNorm and NIH ODS alias resolution now run server-side through the development Worker.

Source identity and original-record links must remain visible. A registry record without posted results must never be presented as evidence of efficacy. A failed or empty source must not be represented as a successful search.

## Pending approval, credentials or terms

- **CTRI (India)** — access request sent; no approval or feed credentials received yet.
- **ChiCTR (China)** — indexed ChiCTR-ID tagging is available in PubMed/Europe PMC; no direct registry API permission confirmed.
- **ReBEC (Brazil)** — written, named API access and confidential credential/manual received 19 Dec 2026. The daily collector is implemented and reads `REBEC_API_TOKEN`; access expires 1 Mar 2027. The protected GitHub Actions secret is configured; an authenticated ReBEC `/status` smoke test passed on 23 Dec 2026 and confirmed access expiry on 1 Mar 2027. This verifies credential access only: no ReBEC trial XML records are queried for public display, and field-level display, caching and redistribution remain pending written confirmation.
- **DRKS (Germany)** — now connected as a weekly licensed snapshot; first verified import on 23 Dec 2026 produced 274 reproductive records from 23,278 scanned records. Continue weekly refresh and schema/terms monitoring.
- **IRCT (Iran), jRCT (Japan), PACTR and Dutch Trial Register** — indexed registry-ID tagging is available through PubMed/Europe PMC only; no direct bulk reuse permission confirmed.
- **ANZCTR** — automated collection intentionally disabled pending written permission or an approved feed.
- **CRiS Korea** — relay code exists but requires the approved CRIS_SERVICE_KEY Cloudflare secret. The key must be obtained by the account holder through the official data.go.kr application. Do not put the key in GitHub, browser code, email or chat.
- **WHO ICTRP** — WHO replied that access is available by application, with a quoted non-profit fee of **USD 7,500 per year**. No application or integration should proceed without the owner's explicit approval of this recurring cost.
- **TCTR Thailand** — initial message to the listed address bounced; a forwarding request was sent to MedResNet. No access approval yet.
- **OMON (Netherlands)** — acknowledgement received; substantive response pending.
- **SLCTR** — delivery/response status not verified; do not count as connected.

## ReproLens AI

The development Trials page sends `reprolens_ai` requests to `meditrue360-trials-dev`. The Worker uses a native Cloudflare Workers AI binding and model `@cf/zai-org/glm-4.7-flash`; the old Groq credential is no longer used by the development path. The production Worker `reprolens-evidence` was not modified. Workers AI currently provides a 10,000-Neuron daily free allocation on Workers Free; it is not unlimited and requests may stop when the allowance is exhausted. See `AI_BACKEND_SETUP.md` for model, quota, deployment and clinical-safeguard details.

The AI uses retrieved records for study-specific claims, distinguishes protocols from results, does not invent missing data or citations, and must not provide patient-specific diagnosis, prescribing or dosing instructions. It is a rapid research synthesis, not a systematic review or formal GRADE assessment.

## Smoke tests and operational controls

- scripts/registry-smoke-test.py tests the ISRCTN and EU CTIS relay response formats using pregnancy queries.
- ANZCTR and CRiS are not part of the approved live-source smoke-test set.
- Before claiming an integration is live, verify the deployed Worker, response schema, original-record links, attribution, error handling and a real pregnancy query in the browser.
- Never infer that an email request, acknowledgement, public website, or code path equals API permission.
- Never silently substitute cached records for a failed live search. Label cached snapshots with their update date.
## Historical notes

Earlier dated access findings below this section were consolidated into the current verified-state and pending-approval sections above. They are intentionally not repeated here because several were superseded by later written replies, successful imports, or permission decisions. The current sections above are the sole operational source of truth; do not revive a historical integration without rechecking its current permission, credential, data rights and live response.

## Results availability

Registry registration records and posted results are different data. ClinicalTrials.gov API v2 exposes structured results modules when submitted. ISRCTN records may include study results. WHO ICTRP exports can expose results fields when supplied by data providers. For registries that publish registration metadata only, Meditrue must show 'results not posted / not supplied' and link to the original record; it must never infer trial efficacy from registration details.
