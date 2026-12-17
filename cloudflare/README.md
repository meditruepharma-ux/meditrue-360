# ReproLens — Cloudflare Workers AI setup

ReproLens uses Cloudflare Workers AI with the free Workers allocation. The repository includes the Worker source at `cloudflare/worker.js` and configuration at `cloudflare/wrangler.toml`.

## Free-tier facts

Cloudflare Workers AI currently includes 10,000 Neurons per account per day at no charge. The allowance is shared across the account and resets at 00:00 UTC. It is not unlimited per doctor. When the free allowance is exhausted, ReproLens returns a quota message and does not fall back to a paid model. Do not enable a paid Cloudflare plan or paid fallback if maintaining a ₹0 budget is essential.

## Deploy steps (Cloudflare dashboard)

1. Sign in to Cloudflare and open Workers & Pages.
2. Create a Worker named `reprolens-evidence`.
3. Deploy the contents of `cloudflare/worker.js` as the Worker module.
4. In Worker Settings → Bindings, add an AI binding named exactly `AI`. This enables `env.AI.run()`.
5. In Worker Settings → Variables, add `ALLOWED_ORIGIN` with the exact origin of the GitHub Pages site: `https://meditruepharma-ux.github.io` (no trailing slash).
6. Save and deploy. The Worker URL will look like `https://reprolens-evidence.<your-subdomain>.workers.dev`.

## Connect the frontend

In `trials.html`, set the Worker URL in the existing frontend configuration before the Trials Desk script runs:

```html
<script>
  window.REPROLENS_API_URL = "https://reprolens-evidence.YOUR-SUBDOMAIN.workers.dev";
</script>
```

Replace YOUR-SUBDOMAIN with the actual Cloudflare Workers subdomain. Do not put any Cloudflare API token or secret in this setting. The AI binding is server-side.

## Model and safeguards

- Model: `@cf/zai-org/glm-4.7-flash`, listed by Cloudflare among models available on the Workers Free plan.
- The Worker only accepts POST from the configured website origin.
- Only the first 8 retrieved trial records are sent, with bounded text fields.
- The AI is instructed to use only supplied records, not invent outcomes or statistics, and to disclose absent results.
- No patient names, contact information, medical record numbers or identifiable patient data should be entered.
- This is a rapid evidence synthesis, not a systematic review, GRADE assessment, diagnosis or patient-specific treatment recommendation.
- No per-doctor question counter is implemented. Actual usage is constrained by Cloudflare's shared daily Neuron allocation and service limits.

## Zero-cost safeguard

Use Cloudflare Workers Free and Workers AI free allocation only. Do not upgrade to Workers Paid, enable paid fallback, or configure billing for overage. Cloudflare documents that requests fail after the free allocation is exhausted unless the account is on a paid plan. Check the account dashboard periodically for usage.

## Deployment status

Source code is committed to GitHub, but the Worker is not deployed or connected until the account owner completes the Cloudflare dashboard steps and provides the public Worker URL for the frontend configuration.
