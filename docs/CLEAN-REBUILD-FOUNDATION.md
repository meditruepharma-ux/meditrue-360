# Meditrue 360 — Clean rebuild foundation

Status: new independent replacement under construction; production untouched.
Branch: clean-rebuild-foundation

## Non-negotiable product rules
- One primary search box and one unified search action. Every topic chip fills that box and runs the same action.
- Reproductive and maternal-health scope is enforced at query construction and result validation. Ingredient searches must never silently return unrelated specialty trials.
- Q10 resolves to CoQ10, coenzyme Q10, ubiquinone and ubiquinol, with reproductive/maternal context required for inclusion.
- Registered trials, registry-posted results, journal publications, reviews and guidelines remain distinct evidence types.
- Every displayed record retains its original source identifier, URL, and available update/publication metadata. No fabricated records or inferred outcomes.
- Searches are cancellable. A new query aborts the previous browser request; stale responses cannot overwrite current results.
- Partial source failures are shown per source. One failed registry must not freeze the whole portal.
- No login, paid database, paid AI API, or mock data.
- Mobile-first, accessible, fast, clinician-facing presentation.

## Replacement sequence
1. Establish clean UI and isolated app entry point.
2. Implement a single query parser, explicit ingredient aliases and specialty-context policy.
3. Build source adapters independently with bounded concurrency, timeouts, cancellation, pagination and per-source status.
4. Add normalized records with provenance and conservative deduplication.
5. Add full trial record, clinician briefing and PICO completeness views.
6. Add source-aware filters, comparison, saved searches and export only after core retrieval is reliable.
7. Run automated unit, API-contract, browser and repeated-search tests.
8. Deploy to preview; verify live Q10, PCOS, IVF, pregnancy and unrelated-control queries before any production release.

## Initial implementation
The `rebuild/` directory is an isolated first-pass replacement. It does not overwrite the existing homepage, trial pages, data snapshots, registry workflows or production deployment. Its initial search surface calls only the existing read-only Cloudflare relay for ClinicalTrials.gov and Europe PMC; additional sources are added only after independent adapter tests.
