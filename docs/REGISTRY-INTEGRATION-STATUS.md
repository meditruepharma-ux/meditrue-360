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
- **ReBEC (Brazil)** — written, named API access and confidential credential/manual received 19 Dec 2026. The daily collector is implemented and reads `REBEC_API_TOKEN`; access expires 1 Mar 2027. The credential still needs to be installed as a protected GitHub Actions secret before an authenticated end-to-end run can be verified.
- **DRKS (Germany)** — official JSON export collector exists and filters to records eligible under CC BY 4.0 (registered or last updated on/after 1 Jan 2025); personal data is minimised. Verify a successful import before listing as live.
- **IRCT (Iran), jRCT (Japan), PACTR, LBCTR** — no permission to automate reuse confirmed. jRCT remains restricted; do not automate without written permission.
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
## Additional registry access findings (19 December 2026)

- **WHO ICTRP global download:** WHO's official Search Portal supports CSV downloads and XML downloads of selected or all records. The downloadable data are available at no charge and are updated weekly. WHO terms require source attribution and the date processed, require keeping data current, and prohibit marketing, promotional or commercial use. This is distinct from the separate real-time ICTRP Web Service, for which WHO requires an agreement and provides a fee quote. The portal download is a candidate for a controlled global snapshot only after Meditrue's intended non-profit educational use is confirmed against the terms and the current export/schema is tested.
- **South Korea CRiS:** Korea's official data.go.kr listing exposes a free, real-time REST API in JSON/XML with a service key. The listing states attribution and non-commercial-use conditions. The account holder must apply for the key; it must be stored only as a Cloudflare Worker secret. No key has been configured, so CRiS is not connected.
- **Germany DRKS:** An official all-record JSON download exists. BfArM's terms apply CC BY 4.0 only to records registered or last updated on/after 1 January 2025; personal data requires a separate legal basis and should be minimised. Collector code exists, but no successful current daily run has been verified, so DRKS is not shown as a live source.
- **Brazil ReBEC:** ReBEC sent a named access manual and confidential API credential to Meditrue 360 on 19 December 2026. The approved API is `https://ensaiosclinicos.gov.br/api2/api/ictrp`, with `/status`, `/xml/all` and `/xml/range` endpoints; XML requests are limited to one per minute and access expires 1 March 2027. The collector reads the `REBEC_API_TOKEN` environment secret. The credential is not yet confirmed in GitHub Actions, so the source remains configured/not verified and must not be shown as live.
- **Japan jRCT:** The official search page warns against automated-program downloads beyond personal-use scope. Do not automate without explicit permission.
- **Japan UMIN-CTR:** A daily CSV snapshot is available, but UMIN's terms prohibit redistributing the dataset and prohibit downloading it on behalf of users. A software service may search internally only if it displays hyperlinks to original UMIN pages rather than reproducing database contents. Do not ingest or rehost UMIN data.
- **WHO network coverage:** WHO currently lists 20 data providers. That is a network list, not 20 independent APIs and not a guarantee that every provider exposes reusable bulk data. Each feed must be assessed separately.

## Results availability

Registry registration records and posted results are different data. ClinicalTrials.gov API v2 exposes structured results modules when submitted. ISRCTN records may include study results. WHO ICTRP exports can expose results fields when supplied by data providers. For registries that publish registration metadata only, Meditrue must show 'results not posted / not supplied' and link to the original record; it must never infer trial efficacy from registration details.
