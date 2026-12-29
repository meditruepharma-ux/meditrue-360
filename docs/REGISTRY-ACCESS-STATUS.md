# Meditrue 360 — registry integration status

Last checked: 29 December 2026. This status distinguishes a verified live feed from an official link-out; a public search page is not treated as permission to scrape or redistribute its records.

| Source | Verified state | Portal treatment |
|---|---|---|
| ClinicalTrials.gov | Live API and pagination verified; 100 records/page and duplicate-free next page in QA. | Live trial results |
| EU CTIS | Live API adapter verified; pagination and source fields tested. | Live trial results |
| DRKS | 274-record local reproductive-health snapshot is loaded and browser-tested. | Snapshot results with update date |
| ReBEC | Cloudflare Worker secret REBEC_API_TOKEN exists; live API returned HTTP 200 and about 2 MB XML, containing 171 trial records, in one successful QA call. A repeat within the token's 60-second limit returned HTTP 429. Record-level XML parser has not yet been validated; routine CI no longer calls this rate-limited feed. | Do not count as trial results until parser QA passes; official link-out remains visible |
| PubMed | Live adapter verified. | Publication results |
| Europe PMC | Live search verified. | Publication / trial-index results as separately labelled |
| Crossref | Live adapter verified. | Publication results |
| OpenAlex | Unauthenticated live requests previously returned HTTP 429. Cloudflare Worker v8 is deployed with optional OPENALEX_API_KEY support, cache, serialized requests and Retry-After backoff. Post-deployment QA confirms the route now returns OPENALEX_KEY_MISSING (HTTP 503) instead of repeatedly hitting the unauthenticated API; the free key is still not configured. No key is configured yet. | Not shown as connected until free key is installed and live QA passes |
| ISRCTN | Official API documentation describes /api/query/format/default, but live requests to the official host returned HTTP 404 HTML. | Official link-out only pending registry support response |
| ANZCTR | Terms prohibit unauthorised third-party software collecting data from the site. | Official search link-out; request express permission before automation |
| CTRI | Official site is public and searchable; no approved automated feed permission was verified. | Official search link-out pending written permission/API route |
| UMIN-CTR | Terms prohibit commercial/promotional use of extracted records and allow hyperlink-only search in a commercial web service. | Official search link-out only |
| WHO ICTRP | Global search portal includes data providers such as ANZCTR, ReBEC, CRiS, CTRI and ISRCTN; automated Web Service is restricted to research/institutional partners and data terms prohibit commercial/promotional use. | Global official link-out only; request institutional access only if eligibility and use terms fit |
| CRiS Korea | Worker route exists; CRIS_SERVICE_KEY is absent. The public data.go.kr OpenAPI licence is attribution plus non-commercial use. | Official link-out only unless KDCA grants written commercial-use permission and key is issued |

## Required owner-side items

1. OpenAlex: create a free account and API key at https://help.openalex.org/api/authentication/ and add it to the Cloudflare Worker as secret `OPENALEX_API_KEY`. Never put the key in source code or the browser.
2. ANZCTR: obtain written express permission for automated retrieval and display from the registry before enabling a feed.
3. CTRI: ask ICMR-NIMS/CTRI for written permission or an official API/export route suitable for a public commercial-company portal.
4. CRiS: first obtain KDCA written approval for commercial display; only then apply for the data.go.kr service key and add it as secret `CRIS_SERVICE_KEY`.
5. ISRCTN: request support confirmation of the currently supported public XML API endpoint because the documented endpoint returned HTTP 404.

No restricted feed is enabled merely because an endpoint can be reached. All displayed trial counts must come from records actually returned and parsed.

## Worker deployment record

- 29 December 2026: Cloudflare Worker version 8 was uploaded and deployed to 100% traffic after source syntax and portal QA passed.
- The upload explicitly retained the existing `AI` and `REBEC_API_TOKEN` bindings. A post-deployment binding check confirmed `REBEC_API_TOKEN` remains present.
- OpenAlex now has protected-key gating, a free-key integration path, cache and retry/backoff in the deployed source. The `OPENALEX_API_KEY` secret is not yet configured, so OpenAlex is intentionally unavailable rather than repeatedly hitting the unauthenticated API.
- ISRCTN now uses the documented `default` XML format in the deployed source; the upstream API still returns HTTP 404 HTML, so its portal search remains disabled.
- ReBEC live API access was verified once with 171 XML trial records. Subsequent repeat calls inside the 60-second limit returned HTTP 429; do not query it on every doctor search. Use controlled, isolated syncs or a scheduled snapshot.
