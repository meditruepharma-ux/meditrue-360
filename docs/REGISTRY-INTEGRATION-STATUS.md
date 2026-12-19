# Meditrue 360 — Registry and API integration status

Last reviewed: 19 December 2026.

## Module 1 scope

Module 1 is the **Pregnancy Clinical Evidence Desk**. It is restricted to pregnancy, maternal, fetal and obstetric evidence. PCOS, IVF, infertility, preconception and unrelated specialties are out of scope. The default search, home-page topic watchlist, scheduled literature digest, guideline watch, topic chips, PICO examples, local record filter and ReproLens frontend guard are aligned to this boundary.

## Connected sources in the current implementation

- **ClinicalTrials.gov API v2** — direct public API search for registered trials and posted results.
- **Europe PMC / PubMed** — public literature API for indexed publications and abstracts.
- **OpenAlex** — public scholarly works API.
- **EU CTIS** — public search API accessed through the Meditrue Cloudflare Worker.
- **ISRCTN** — WHO-format XML API accessed through the Worker. Written confirmation received from ISRCTN (18 Dec 2026) allowing low-volume sequential queries and display of selected metadata, provided each record links back to its original ISRCTN record and source attribution is shown. The browser enforces a single in-flight ISRCTN request with at least a two-second interval; concurrent requests are skipped. Do not run parallel bulk downloads.
- **Curated ClinicalTrials.gov trial pack** — local snapshot is loaded and filtered by the same pregnancy-only relevance gate.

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