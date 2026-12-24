# ReproLens — Groq API setup

ReproLens uses Groq for AI inference. The Cloudflare Worker in this folder is a secure server-side proxy: the Groq API key stays in Cloudflare and is never exposed in the browser or GitHub.

## Important capacity and pricing notes

- Groq Free is suitable for testing, not for a 100,000-question/day public service. Free limits are model- and account-specific and are shown in the Groq Console. The published limits can be restrictive.
- Groq's Developer plan provides substantially higher throughput and usage-based billing. Its published base limits include high requests-per-minute and token throughput; exact daily limits and eligibility must be checked in the account's Limits page. Higher or enterprise workloads require confirmation from Groq.
- Do not assume 100,000 questions/day is automatically included. The real ceiling is whichever comes first: requests/day, requests/minute, tokens/minute, tokens/day, account approval, or budget.
- Model configured: `openai/gpt-oss-120b`. Groq's model catalogue currently lists this production model at $0.33 per million input tokens and $0.71 per million output tokens. Prices and availability can change.
- Set a monthly spend limit in Groq before allowing public usage. Start with a low cap and increase only after measuring real prompt and answer sizes.

## Deploy / update the Worker

1. Sign in to Cloudflare and open Workers & Pages.
2. Open the existing Worker named `reprolens-evidence` (or create it if it does not exist).
3. Replace its module code with `cloudflare/worker.js` from this repository and deploy.
4. In Worker Settings → Variables and Secrets, add a secret named exactly `GROQ_API_KEY`; paste the API key generated in the Groq Console. Do not put this key in GitHub, `trials.html`, or a chat message.
5. Add a plain-text variable named `ALLOWED_ORIGIN` with exactly `https://meditruepharma-ux.github.io` (no trailing slash).
6. Deploy. No Cloudflare AI binding is needed.

## Connect the frontend

The Trials Desk already reads `window.REPROLENS_API_URL`. Once the Worker is deployed, its public URL must be set in `trials.html` before the main Trials Desk script runs:

```html
<script>
  window.REPROLENS_API_URL = "https://reprolens-evidence.YOUR-SUBDOMAIN.workers.dev";
</script>
```

Replace the example with the exact Worker URL. Do not include the Groq API key here.

## Clinical safeguards

- Only the first 8 retrieved study records are sent, with bounded text fields.
- The model is instructed to use only supplied records, not invent outcomes or statistics, and to disclose absent results.
- Do not enter patient names, contact information, medical record numbers or other identifiable patient data.
- This is a rapid evidence synthesis, not a systematic review, GRADE assessment, diagnosis or patient-specific treatment recommendation.
- There is no per-doctor question counter. Groq's organization-level request/token limits and the configured account spend limit govern shared usage.


## Meditrue 360 development Trials Worker

- The separate development relay source is `cloudflare/dev-worker.js`.
- It is deployed to `meditrue360-trials-dev` and is used by the development Trials Desk preview.
- It contains the public registry and literature relays, including ClinicalTrials.gov, Europe PMC, PubMed, OpenAlex, Semantic Scholar, Crossref, ISRCTN and EU CTIS.
- The authorised ReBEC XML relay uses the protected `REBEC_API_TOKEN` secret. The provider applies a strict request limit; HTTP 429 or a timeout is reported as a source hold, not as a successful import.
- The production ReproLens Worker and `cloudflare/worker.js` are separate. Do not replace the production Worker with the development Trials Worker.
- ANZCTR automated collection remains disabled pending written permission. CRiS is not enabled in the commercial-branded portal under its current non-commercial licence. WHO ICTRP bulk data is not imported under its commercial-use restriction.

## Deployment status

The Groq proxy code is committed in GitHub, but it is not live until the Worker owner adds the Groq secret, deploys the Worker, and connects its URL in the frontend. The actual account limits and AI responses must then be tested.
