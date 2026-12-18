# CRiS Korea integration — deployment checklist

## Source and licence
- Provider: Korea Disease Control and Prevention Agency, Clinical Research Information Service (CRiS).
- Official API catalogue: https://www.data.go.kr/data/3033869/openapi.do
- API: `GET https://apis.data.go.kr/1352159/crisinfodataview/list`
- Format: JSON; list page size max 50; real-time updates.
- Licence: KOGL Type 2 — attribution required; non-commercial use only. Meditrue 360 must remain non-commercial for these records. Do not use this data for marketing or commercial purposes.
- Display source attribution as: “Source: Korea Disease Control and Prevention Agency (CRiS), via data.go.kr. Licence: KOGL Type 2. Retrieved: [date].”
- Official registry: https://cris.nih.go.kr/

## One-time API application
1. Sign in at https://www.data.go.kr/ using the account holder's own authenticated session.
2. Open https://www.data.go.kr/data/3033869/openapi.do
3. Select “활용신청” (Apply for use); request the development account.
4. The catalogue lists development and operating approval as automatic; development quota is 10,000 calls/day.
5. Copy the issued general service key privately. Never place it in source code, GitHub, browser JavaScript, email, or chat.

## Cloudflare Worker secret and deployment
1. Cloudflare Dashboard → Workers & Pages → `reprolens-evidence` → Settings → Variables and Secrets.
2. Add a secret named `CRIS_SERVICE_KEY` with the issued key value.
3. Deploy the updated Worker from `cloudflare/worker.js` in the repository's `main` branch.
4. Do not add the key as a plain-text variable or commit it to GitHub.

## Verification
- The Worker accepts `POST` action `cris_search`; it returns a clear `CRIS_KEY_MISSING` response until the secret is configured.
- Search returns only records that pass Meditrue 360's reproductive-health scope filter.
- Do not mark the source as live until the deployed Worker returns real CRiS records and the search UI is tested.
- Current implementation uses the CRiS list endpoint; records without a usable English title may not pass the reproductive-health scope filter. Verify Korean-language record handling before claiming complete CRiS coverage.
