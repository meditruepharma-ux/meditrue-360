# Meditrue 360

A complimentary, doctor-first clinical research workspace by Meditrue Pharmaceuticals for gynecology, IVF, infertility, reproductive medicine, pregnancy and maternal/fetal medicine specialists.

## Product shape

- One active homepage workspace: **Clinical Trials & AI Research**.
- One universal reproductive-health search across permitted trial registries and literature sources.
- Integrated **ReproLens AI** to organise retrieved records into a source-linked research synthesis. The doctor retains clinical judgement.
- Doctor Briefing and Full Registry Details are available in the Trials experience.
- NutriCare 360, OB/GYN Calculators and Guideline & Evidence Watch are secondary Coming Soon items, not active modules.

## Development environment

- Repository: `meditruepharma-ux/meditrue-360`
- Development branch: `hybrid-platform-v1`
- Development homepage: https://meditrue360-dev-preview.pages.dev/
- Main Trials workspace: https://meditrue360-dev-preview.pages.dev/trials.html
- Doctor Briefing / Full Registry Details: https://meditrue360-dev-preview.pages.dev/trials-v2.html
- Cloudflare Pages project: `meditrue360-dev-preview`
- Development Worker: `meditrue360-trials-dev`

The production Worker `reprolens-evidence` and the main production site have not been modified by this development work.

## Evidence sources and record types

- ClinicalTrials.gov API v2 and ISRCTN are live, authorised registry feeds, with source-specific pagination and request controls.
- DRKS is a weekly CC BY 4.0-eligible snapshot: 485 reproductive-health records from 23,278 total records scanned on 23 December 2026.
- EU CTIS has a development public-search relay and a live response-shape check; its API is undocumented and remains marked configured/not fully verified pending representative query, reuse-terms and stability review.
- PubMed/Europe PMC, OpenAlex and Semantic Scholar are publication indexes, not trial registries.
- ICMR/NIN discovery is treated as institutional research/publication material, not a separate trial registry.
- CTRI, ANZCTR, UMIN, WHO ICTRP and other permission-restricted sources are not represented as connected feeds unless their rights and technical access are verified. See `registry-access-register.json` and `docs/REGISTRY-INTEGRATION-STATUS.md`.

The portal searches connected permitted sources; it does not claim to contain every global trial. A registry registration without posted results is not evidence of efficacy.

## ReproLens AI

The development Worker uses Cloudflare Workers AI with the `@cf/zai-org/glm-4.7-flash` model through the native `AI` binding. Workers Free includes a 10,000-Neuron daily allocation; usage is limited and may stop when the daily allowance is exhausted. No Groq/OpenAI key is required for the development path. See `AI_BACKEND_SETUP.md`.

## Quality checks

GitHub Actions checks:
- doctor-facing page structure and one-workspace homepage,
- reproductive-health search scope and ingredient aliases,
- source access guardrails and live read-only registry endpoints,
- DRKS snapshot schema, attribution and compressed-file checksum,
- Worker JavaScript syntax and clinic database guardrails,
- deployed browser routes, DRKS delivery, Doctor Briefing and ReproLens response.

See `docs/TRIALS-MODULE-V2-AUDIT.md` for the current audit and `registry-access-register.json` for the source-by-source access status.
