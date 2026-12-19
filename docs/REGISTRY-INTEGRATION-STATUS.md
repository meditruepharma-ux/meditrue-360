# Meditrue 360 — Registry and API integration status

Last reviewed: 19 December 2026.

## Module 1 scope

Module 1 is the **Clinical Evidence Desk** with a deliberately split search scope:
- Ingredient, nutraceutical, compound and drug-name searches default to **all medical specialties**.
- The clinician can switch those ingredient searches to **Reproductive Only**, covering pregnancy, maternal/fetal/obstetric health, preconception, female and male fertility, infertility, IVF/ICSI/IUI, PCOS/PCOD, ovulation, ovarian reserve, endometriosis, uterine/endometrial conditions, sperm/semen and andrology.
- Condition/topic searches remain within the reproductive-health remit.
- ReproLens remains a separate evidence-question assistant and does not replace the trial search.
- Module 2 and the later modules remain marked Coming Soon unless separately approved.

## Connected sources and enrichment APIs

Clinical-trial and publication sources currently implemented in the search pipeline:
- **ClinicalTrials.gov API v2** — public registry API.
- **Europe PMC / PubMed** — publication and abstract index; literature records are not registry records.
- **OpenAlex** — scholarly works index; literature records are not registry records.
- **EU CTIS** — public search API relayed through the Meditrue Cloudflare Worker.
- **ISRCTN** — WHO-format XML API relayed through the Worker. Written confirmation received from ISRCTN (18 Dec 2026) allows low-volume sequential queries and selected metadata display with original-record links and attribution. Keep requests sequential with at least two seconds between them; no parallel bulk downloads.
- **Curated local trial snapshot** — supplemental cached records, visibly distinguished from live retrieval and subject to local relevance filters.

Ingredient-name enrichment APIs (not clinical-trial sources):
- **PubChem PUG REST** — chemical names and synonyms.
- **ChEBI OLS** — curated chemical entity labels and synonyms.
- **RxNorm** — generic/brand drug concept resolution.
- **NIH ODS DSLD** — US dietary-supplement ingredient groups and factsheet synonyms. It is not a worldwide ingredient master and does not provide clinical-trial records. The v9 ingredient-groups endpoint supports factsheet search by term; a live schema smoke test is being added.

Source identity and original-record links must remain visible. A registry record without posted results must never be presented as evidence of efficacy. A failed or empty source must not be represented as a successful search.

## Pending approval, credentials or terms

- **CTRI (India)** — access request sent; no approval or feed credentials received yet.
- **ChiCTR (China)** — automatic response directs registry-record audit/update questions to the contact corresponding to the record PID; no API permission confirmed.
- **IRCT (Iran), ReBEC (Brazil), jRCT (Japan), PACTR, LBCTR, DRKS** — requests sent; no permission to automate reuse confirmed. DRKS licensing for older records needs clarification.
- **ANZCTR** — automated collection intentionally disabled pending written permission or an approved feed.
- **CRiS Korea** — relay code exists but requires the approved CRIS_SERVICE_KEY Cloudflare secret. The key must be obtained by the account holder through the official data.go.kr application. Do not put the key in GitHub, browser code, email or chat.
- **WHO ICTRP** — WHO replied that access is available by application, with a quoted non-profit fee of **USD 7,500 per year**. No application or integration should proceed without the owner's explicit approval of this recurring cost.
- **TCTR Thailand** — initial message to the listed address bounced; a forwarding request was sent to MedResNet. No access approval yet.
- **OMON (Netherlands)** — acknowledgement received; substantive response pending.
- **SLCTR** — delivery/response status not verified; do not count as connected.

## ReproLens AI

The frontend sends bounded retrieved study records to the Cloudflare Worker. The Worker keeps the Groq API key server-side. The source code has been updated so the AI assistant is instructed to stay within pregnancy, maternal, fetal and obstetric evidence and to refuse out-of-scope reproductive topics. **This Worker source change is not live until the Worker is redeployed in Cloudflare.** Never put API keys in the repository or browser.

## Smoke tests and operational controls

- scripts/registry-smoke-test.py tests the ISRCTN and EU CTIS relay response formats using pregnancy queries.
- ANZCTR and CRiS are not part of the approved live-source smoke-test set.
- Before claiming an integration is live, verify the deployed Worker, response schema, original-record links, attribution, error handling and a real pregnancy query in the browser.
- Never infer that an email request, acknowledgement, public website, or code path equals API permission.
- Never silently substitute cached records for a failed live search. Label cached snapshots with their update date.