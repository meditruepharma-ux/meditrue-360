# Meditrue 360 — Trials Module V2 Specification

Status: approved development direction; implementation not yet complete.
Target branch: `hybrid-platform-v1`
Cost constraint: ₹0. Do not add paid APIs, subscriptions, hosted databases, or paid AI services.
Production safety: do not modify or deploy `main`; validate on the development branch first.

## Product objective

Make the Trials Desk a specialist clinical-trial discovery and appraisal workspace. A doctor should be able to find relevant registered trials, understand their design and eligibility, identify Indian sites and contacts where published, review posted results and linked publications, and follow changes without searching multiple websites manually.

The module is a discovery and evidence-navigation aid, not a recruitment service, medical decision-maker, or substitute for investigator screening.

## Existing foundation to preserve

The current `trials.html` already contains a substantial evidence desk: standard search, PICO builder, topic shortcuts, evidence filters, study comparison, saved items, full-record modal, curated `trials-db.json`, and connected-source integrations. ReproLens is a separate optional evidence assistant. V2 should improve and connect these existing parts rather than replace them or duplicate the research experience.

## P0 — must-have for first release

1. **Trial-first search and clear result typing**
   - Separate registered clinical trials from journal publications, reviews, guidelines, and curated evidence.
   - Search condition, intervention, drug, procedure, trial ID, sponsor, investigator, institution, and location.
   - Expand common synonyms and specialty terminology without silently broadening a query.
   - Display source, registry ID, original-record link, last-updated date when supplied, and data retrieval date.

2. **Specialty entry points**
   - Gynaecology: PCOS, endometriosis, fibroids, AUB, menopause, gynaecological cancers.
   - Infertility and IVF: ovarian reserve, ovulation induction, IVF, ICSI, embryo transfer, implantation, recurrent pregnancy loss, male infertility.
   - Obstetrics: GDM, hypertensive disorders, preterm birth, anaemia, fetal growth, maternal outcomes.
   - Fetal medicine: screening, diagnosis, fetal growth, genetic testing and fetal interventions.
   - Each shortcut must launch a real search, not a static sample result.

3. **Trial filters**
   - Recruitment status: recruiting, not yet recruiting, active not recruiting, completed, suspended, terminated, withdrawn, unknown.
   - Geography: India and available state/city/site filters; clearly distinguish country-level study location from a verified recruiting site.
   - Study type/design: interventional, observational, randomised, non-randomised, prospective, retrospective where source fields permit.
   - Phase, intervention type, sponsor type, age/sex criteria, date updated, and posted results.
   - Filters must be source-aware; do not fabricate fields missing from a registry.

4. **Complete trial detail**
   - Official title, brief/plain-language summary, registry ID and source.
   - Study purpose, design, phase, sample size/enrolment, arms/interventions, comparator, primary and secondary outcomes.
   - Inclusion and exclusion criteria, age/sex, recruitment status, dates, sponsor/collaborators.
   - Study locations and site contacts only where the source publishes them.
   - Link to the original registry record and clearly identify missing/unreported fields.

5. **Deduplication and provenance**
   - Detect likely duplicate records across registries using registry cross-references, identifiers, title, sponsor, intervention and study details.
   - Preserve every source ID and link; show uncertainty where a match is not definitive.
   - Never merge distinct trials solely because titles or interventions look similar.

6. **Quality and reliability safeguards**
   - Do not label a trial as an RCT unless the source/design supports it.
   - Do not equate registration with positive evidence or trial completion with results availability.
   - Show posted registry results separately from linked journal publications.
   - Avoid unsupported evidence grades or automated efficacy claims.
   - Display stale/failed source status rather than presenting old data as live.

## P1 — retention features

1. Related publications: link PubMed/Europe PMC records using registry IDs, DOI, PMID, trial acronyms and cautious title matching. Show match basis.
2. Trial comparison: compare design, population, intervention, comparator, outcomes, enrolment, status, locations and results in a structured table.
3. Saved searches and followed trials: local-device storage initially; clearly explain that it does not sync across devices.
4. Change monitoring: show newly discovered and changed records with source update dates. Browser-only alerts are limited; do not promise push/email notifications without a supported free infrastructure.
5. Specialty updates: a "What's new" view for new registrations, status changes, newly posted results and linked publications.
6. Export/share: copy or print a source-linked search summary; never expose private patient data.

## P2 — advanced features

1. **Eligibility criteria assistant**: compare only the minimum user-entered, preferably de-identified criteria against published inclusion/exclusion text. Return criterion-by-criterion "potentially matches", "potential exclusion", or "not enough information", with quoted/linked source criteria. Never state that a person is eligible; investigator/site screening is authoritative. No patient identifiers or clinical records should be stored.
2. **Trial-site map**: map only verified named sites with usable addresses or coordinates; distinguish recruiting status at site level from overall study status.
3. **AI summaries**: defer unless a genuinely free, permitted and reliable implementation is available. Do not introduce paid API dependencies. Any summary must cite the underlying registry/publication and retain source text access.

## Data-source policy

- ClinicalTrials.gov: use its public API and preserve NCT identifiers, record URLs and update metadata.
- CTRI: India-specific priority. Do not claim automated integration until permitted access, terms, technical availability and refresh behaviour have been verified. Until then, provide an attributed official-record link or a clearly labelled manual/source-assisted route.
- WHO ICTRP: use only an official permitted access mechanism; do not imply a live API if none is verified.
- EU CTIS, ISRCTN and ReBEC: retain only integrations whose access permission, source behaviour and current implementation are verified.
- PubMed/Europe PMC and OpenAlex are literature sources, not clinical-trial registries. Label them accordingly.
- Do not scrape sites or bypass access controls. Respect source terms, attribution and rate limits.

## ₹0 architecture constraints

- Reuse the current GitHub Pages/static site and existing worker/integrations where already available.
- No Supabase or other hosted database is required for trial discovery.
- Do not add paid services, paid AI, paid email/SMS, or a paid map provider.
- Saved items and saved searches may use browser local storage/IndexedDB for this prototype, with clear local-only and data-loss warnings.
- Public trial search must remain usable without login.
- Do not add patient records or real patient data to this module.

## Acceptance criteria

- A doctor can search by condition, intervention, trial ID, sponsor and location.
- Search results visibly distinguish registered trials from publications and other evidence.
- A doctor can filter by recruitment status, India/location, design/type, phase and posted results when source data supports those filters.
- Every trial result has a stable source label, registry ID where applicable, and direct official source link.
- Trial details expose available eligibility, intervention, comparator, outcomes, sponsor, dates and locations without inventing missing values.
- Duplicate records are grouped cautiously with all original identifiers preserved.
- Comparison works for at least two selected trials and shows source-backed fields.
- Saved searches/followed trials survive reload on the same browser and are clearly labelled local-only.
- Source errors, partial results and stale data are communicated honestly.
- Mobile layout works; keyboard and screen-reader labels are provided for core search/filter controls.
- Automated smoke tests cover rendering hooks, data shape, source-link validity and JavaScript syntax.
- No change is deployed to production `main` without a separate review and explicit approval.

## Implementation sequence

1. Audit current trial page, data model, API calls, worker routes, scheduled workflows and tests.
2. Build a source coverage matrix: live/verified, curated/static, link-out only, pending verification.
3. Implement P0 gaps in small commits, retaining current working functionality.
4. Add fixtures and tests for status mapping, deduplication, missing fields, source failures and filters.
5. Implement P1 saved searches/comparison/publication links.
6. Consider P2 only after P0/P1 acceptance and a fresh zero-cost feasibility review.

## Explicit non-goals for this phase

- No patient database, patient eligibility record storage, or patient identifiers.
- No clinical recommendation or automated enrolment decision.
- No promise that every registry has an API or that every trial site is recruiting.
- No paid subscriptions or infrastructure.
- No production deployment or merge to `main`.
