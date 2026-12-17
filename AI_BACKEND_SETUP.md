# Meditrue 360 secure AI backend setup

The Trials Desk now contains a Vercel serverless endpoint at `/api/ask`. It calls the OpenAI Responses API server-side. The browser never receives the OpenAI API key.

## 1. Connect the repository to Vercel

1. Connect the GitHub repository `meditruepharma-ux/meditrue-360` to your Vercel account.
2. Deploy the repository from the `main` branch with the project root set to the repository root.
3. Vercel serves the static HTML pages and deploys `api/ask.js` as a serverless function.
4. Open the deployed Vercel URL and copy its exact origin, for example `https://your-project.vercel.app` (do not include a path).

## 2. Add private environment variables

In Vercel: Project → Settings → Environment Variables. Add these for Production (and Preview only if you intend to test previews):

- `OPENAI_API_KEY`: your OpenAI API key. Keep it private; never commit it or paste it into website code.
- `OPENAI_MODEL`: a model identifier enabled for your API project.
- `APP_ALLOWED_ORIGINS`: the exact deployed site origin, e.g. `https://your-project.vercel.app`. If using a custom domain, include that exact origin too, comma-separated.

Redeploy after adding or changing environment variables.

## 3. Use the Vercel-hosted website

Open the Trials Desk on the Vercel domain. On Vercel-hosted pages, the assistant calls the same-origin `/api/ask` endpoint automatically. The existing GitHub Pages address cannot run this serverless endpoint; keep it as a static fallback or later point its frontend to the deployed API with a configured API URL and matching allowed origin.

## Security and clinical safeguards

- The API key is read only from the server environment.
- The endpoint accepts POST requests only, validates the calling website origin, limits payload size by field length, and has a best-effort per-instance request throttle.
- The in-memory throttle is not a durable distributed rate limiter. Before public launch, enable Vercel Firewall/rate limiting or add a persistent rate-limit store and consider user authentication.
- Do not send patient names, contact details, medical record numbers, or other identifiable patient information.
- AI responses are constrained to the supplied retrieved records. Missing trial results must remain missing; the assistant must not invent outcomes, sample sizes, statistics, or citations.
- The answer is a rapid evidence synthesis, not a systematic review, formal GRADE assessment, diagnosis, or patient-specific treatment recommendation.
- OpenAI API usage is billed separately from ChatGPT subscriptions. Check API project billing and usage limits before enabling public access.

## Current deployment status

Code is committed, but the live AI service is not active until Vercel is connected, the three environment variables are configured, and the Vercel deployment is completed and tested.
