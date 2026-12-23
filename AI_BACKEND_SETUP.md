# ReproLens AI backend — Cloudflare Workers AI

Last reviewed: 23 December 2026.

## Active development configuration

The Meditrue 360 Trials page sends AI requests to the development Worker:

- Worker: `meditrue360-trials-dev`
- Public endpoint: `https://meditrue360-trials-dev.wani-vijay.workers.dev`
- Request action: `reprolens_ai`
- Cloudflare binding: `AI`
- Model: `@cf/zai-org/glm-4.7-flash`

The development Worker runs inference through Cloudflare Workers AI. No Groq or OpenAI API key is required for this development path. The old paid Groq route is no longer used by the development Trials page. The production Worker `reprolens-evidence` has not been modified.

## Free-tier usage

Cloudflare Workers AI includes a free allocation of 10,000 Neurons per day on Workers Free. The allowance resets daily at 00:00 UTC. On the Free plan, requests stop when the daily allocation is exhausted; this is a daily allowance, not unlimited inference. Monitor usage in the Cloudflare Workers AI dashboard. The selected model has per-token pricing if the account is moved to a paid Workers plan or otherwise incurs billable usage.

Keep responses concise and cap retrieved evidence records and output tokens to protect the free allocation.

## Clinical and evidence safeguards

The Worker prompt is designed to:

- Stay within reproductive medicine: female and male fertility, infertility, IVF/ICSI/IUI, PCOS, ovulation, ovarian reserve, endometriosis, uterine/endometrial conditions, andrology, reproductive hormones, preconception, pregnancy, maternal/fetal/obstetric health, postpartum and lactation.
- Use supplied retrieved records for study-specific claims.
- Never invent sample sizes, study designs, interventions, comparators, outcomes, effect sizes, p-values, adverse events, guidelines or citations.
- Distinguish protocols and registrations without results from studies with posted or published results.
- Rank exact-question relevance before evidence hierarchy and disclose missing fields.
- Avoid patient-specific diagnosis, prescribing, dosage or treatment instructions.
- Label answers without matching records as general background, not a study synthesis.
- State that the output is a rapid synthesis, not a systematic review, formal GRADE assessment or substitute for full-paper appraisal.

The browser sends bounded study metadata to the Worker. Do not send patient names, contact details, medical record numbers or other identifiable patient information.

## Cloudflare deployment notes

The development Worker requires an AI binding named `AI` with type `ai`. The model is invoked using the native binding:

```js
await env.AI.run("@cf/zai-org/glm-4.7-flash", {
  messages,
  max_completion_tokens: 1400,
  temperature: 0.15
});
```

The model's chat response is read from `choices[0].message.content`. The Worker validates the approved website origin and returns CORS headers for the development portal.

## Operational limits

- CORS is not authentication. Before broad public launch, add robust per-IP rate limiting or an appropriate access-control layer.
- A Workers AI quota/rate-limit response should be shown as temporary unavailability, not replaced with fabricated evidence.
- Keep the AI binding and model selection in the development Worker until the owner approves a production change.
- Never put API keys or secret values in GitHub, browser JavaScript, email or chat.

## Verification

The deployed browser check should confirm that the development endpoint returns HTTP 200 and a non-empty answer. The GitHub smoke-test workflow checks Worker syntax, binding assumptions and the deployed portal. A failed AI request must be investigated; deployment success alone does not certify inference availability.
