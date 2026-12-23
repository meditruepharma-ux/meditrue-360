# Meditrue 360 — development Worker

This directory contains the **development-only** Cloudflare Worker used by the Meditrue 360 Trials workspace.

- Worker name: `meditrue360-trials-dev`
- Public endpoint: `https://meditrue360-trials-dev.wani-vijay.workers.dev`
- Model: Cloudflare Workers AI `@cf/zai-org/glm-4.7-flash`
- Binding: `AI`
- Configuration: `wrangler.toml`

## Safety

**Do not rename this Worker to `reprolens-evidence` or deploy this configuration to production.** The production Worker is separate and must remain unchanged unless a separate production release is explicitly approved.

## Deploy the development Worker

From this directory, after authenticating Wrangler to the correct Cloudflare account:

```bash
wrangler deploy
```

The checked-in `wrangler.toml` targets `meditrue360-trials-dev` and binds Cloudflare Workers AI. Confirm the target account and Worker name before deployment. No Groq or OpenAI key is required for the development AI path.

## Frontend connection

The development Trials page sends `reprolens_ai` requests to the development Worker. The Worker validates the approved website origin and returns source-grounded research synthesis only from the bounded evidence records supplied by the page.

## Usage limits and safeguards

- Workers AI Free includes a daily Neuron allocation, not unlimited use. Check the current Cloudflare dashboard allocation and usage before wider public promotion.
- A quota or upstream failure must be shown as temporary unavailability; do not fabricate an answer.
- The Worker is not an authentication or patient-data service. Do not send patient-identifiable information.
- AI output is a research aid, not diagnosis, prescribing, formal GRADE or a substitute for clinician appraisal.

See `../AI_BACKEND_SETUP.md` for the current model, architecture, prompt safeguards and verification requirements.
