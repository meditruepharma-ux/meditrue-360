# Meditrue 360 — Doctor Experience Roadmap

Last updated: 19 December 2026

## Product direction

Meditrue 360 is being developed as both:
1. A daily reproductive-health clinical research assistant.
2. A problem-solving workspace for focused evidence questions.

It is an independent research discovery and education service. It must not make patient-specific diagnoses, prescribe treatment, imply endorsement of a medicine, or replace clinical judgement.

## Implemented in source on 19 December 2026

- Added the Doctor's Daily Evidence Desk to the home page.
- Added on-device topic preferences for PCOS, IVF/fertility, pregnancy, endometriosis, male infertility and pregnancy loss.
- Added a live, topic-based latest-publication feed from Europe PMC, sorted by publication date and linked to the original record. Results are relevance-screened for reproductive-health terms and show source metadata.
- Added a source-linked view of records matching followed topics in the current trial database snapshot.
- Shows the snapshot's own retrieval timestamp; does not label old records as newly published.
- Added one-tap handoff of a typed research question to the existing ReproLens workspace.
- Added automated site smoke tests for home-page controls, registry snapshot structure, HTTPS source links and inline JavaScript syntax.
- Added a GitHub Actions workflow to run those checks on relevant pushes.

## Existing capabilities to validate with doctors

The current Trials Desk already includes:
- PICO question builder and topic briefings.
- Search filters for guidelines, RCT/meta-analysis, India cohorts and posted registry results.
- Side-by-side study appraisal.
- Doctor Brief generation and CME evidence cards / learning.
- Followed evidence questions.
- ReproLens synthesis from retrieved records, with source links and explicit evidence limitations.

These capabilities must be usability-tested; their presence in source code is not proof that every provider, query or live deployment works.

## Next engineering priorities

### P0 — Reliability and safety
- Resolve the ReproLens Cloudflare Worker 502 using the active deployment version and runtime logs; do not rotate or expose secrets in source code.
- Verify the deployed Worker matches the reviewed GitHub source.
- Test each registry relay independently and show per-source success, failure and retrieval time.
- Prevent empty, stale or unrelated records from being presented as useful evidence.
- Keep original source URLs and identifiers attached to every record.
- Confirm data-use terms before enabling new automated retrieval or redistribution.

### P1 — Evidence quality
- Add citation validation: source identifier, DOI/registry ID, URL reachability and metadata consistency.
- Improve relevance ranking without treating search rank as evidence certainty.
- Compare studies only when population, intervention, comparator, outcome and follow-up are sufficiently comparable.
- Flag contradictory findings with the exact records and outcomes involved; do not create a conflict alert from superficial keyword overlap.
- Keep protocols, registry results, abstracts and full publications visibly distinct.
- Make missing fields explicit rather than inferred.

### P2 — Daily doctor workflow
- Add an opt-in scheduled digest from verified, dated records; the current home-page feed is on-demand when opened.
- Add a guideline watchlist using official, permitted sources and visible version/date information.
- Let doctors save topics and questions on-device first; add account sync only with a clear privacy model.
- Add a concise "what changed / why it matters / evidence limitations / original source" format.
- Make mobile OPD use fast, accessible and low-friction.

### P3 — Real-world validation
- Pilot with a small group of OB/GYN, IVF and fertility doctors.
- Measure time-to-useful-answer, successful searches, source-opening rate, repeat visits and reported errors.
- Collect feedback on relevance and clarity, not just feature requests.
- Do not describe the service as clinically validated until a suitable evaluation has been completed.

## Release acceptance criteria

A feature is not "done" because its UI exists or its code is committed. It must pass:
1. Static and JavaScript syntax checks.
2. Real source retrieval tests.
3. Mobile and desktop interaction checks.
4. Citation and source-link checks.
5. Failure-state checks.
6. Deployment verification on the actual public site.

No system can promise 100% accuracy. The goal is transparent, verifiable, clinically cautious evidence discovery.
