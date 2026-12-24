# DRKS Integration Specification — Meditrue 360

**Status:** Design specification; live ingestion is not enabled.  
**Registry response:** DRKS / BfArM email dated 22 December 2026.  
**Target branch:** hybrid-platform-v1. Production must remain untouched until development testing and release approval.

## 1. Reuse conditions confirmed by DRKS
- Do not download the complete DRKS dataset more than once per week.
- When reproducing data, state the date it was downloaded from DRKS.
- Cite the source, e.g. “Source: BfArM – German Clinical Trials Register”.
- Factual fields such as DRKS identifier, title, status, conditions, study type, recruitment status, recruitment sites and start date may be reproduced without apparent copyright concerns according to DRKS's current understanding.
- Content registered or last updated on/after 1 January 2025 is subject to CC BY 4.0, with contributor attribution, change indication and licence notice. The contributor, not BfArM, grants that licence.
- Content registered by 31 December 2024 and last updated before 1 January 2025 may be protected by rights holders; further reproduction/public communication is not permitted without their consent.
- Personal data requires a separate legal basis under GDPR Article 6. DRKS recommends omitting personal data or limiting it to what is necessary.

These are source-specific conditions from DRKS's email, not legal advice.

## 2. Safe initial scope
**Phase 1: factual metadata only.** Display only:
- DRKS registration ID;
- public title;
- public recruitment/status value;
- condition(s);
- study type/design category;
- non-personal recruitment site/location fields;
- public start date and other factual dates;
- original DRKS record URL;
- DRKS attribution and dataset download/processing date.

Do not ingest or publicly reproduce narrative descriptions, protocol text, uploaded documents, images, logos or other expressive content in Phase 1. Exclude investigator names, personal email addresses, phone numbers and other personal data. Do not reproduce pre-2025 copyrighted narrative/document content without rights-holder permission.

If a later phase uses contributor-authored content updated on/after 1 January 2025, preserve contributor attribution, include the CC BY 4.0 licence notice and indicate modifications.

## 3. Official export route verified
The current DRKS public-search manual (v1.5, 13 November 2025) documents a direct JSON export of all records at `https://drks.de/search/de/download/all-json`. It also documents JSON Schema 2020-12 at `https://drks.de/search/download/jsonschema`, and selection downloads through the public search UI. The full export route is the preferred import source; the connector must validate the JSON payload and refuse to publish if the record count or schema is unexpectedly small/changed. The public UI explicitly offers CSV, JSON and WHO-XML; WHO-XML is a reduced ICTRP transfer format, so it is not used for the full import.

## 4. Retrieval and refresh policy
- Use the official DRKS public search/download function described in “DRKS Search-Tool → DRKS Online Help – Public Area”.
- Do not fetch the complete dataset more than once in any seven-day period.
- Prefer one scheduled weekly refresh, not per-user downloads.
- Cache the approved snapshot server-side and serve filtered reproductive-health results from that cache.
- Store the source download timestamp (UTC) and processing date with each batch.
- Use filtered/incremental exports only if the official help/terms confirm them; otherwise retrieve the permitted snapshot once weekly and filter locally.
- Do not scrape individual records as a workaround for the weekly full-download restriction.
- Pause the connector if the download endpoint, format or terms change.

## 5. Reproductive-health relevance
Index only records relevant to pregnancy, maternal health, obstetrics, preconception, male/female infertility, IVF, ICSI, assisted reproduction, PCOS, ovulation disorders, ovarian reserve, endometriosis, adenomyosis, reproductive endocrinology, implantation, recurrent pregnancy loss, gynaecological conditions and reproductive surgery.

Ingredient or medicine searches must also match reproductive-health context. An ingredient/drug match alone is insufficient.

## 6. Normalised record mapping
| Meditrue field | DRKS source |
|---|---|
| registry | Constant DRKS |
| registryId | DRKS registration identifier |
| title | Factual public study title |
| status | Public recruitment/status value |
| conditions | Factual condition(s) |
| studyDesign | Factual study type/design |
| locations | Approved non-personal recruitment locations |
| startDate | Public start date |
| sourceUrl | Canonical DRKS record URL |
| sourceAttribution | Source: BfArM – German Clinical Trials Register (DRKS) |
| sourceDownloadedAt | Snapshot retrieval timestamp |
| sourceProcessingDate | Snapshot processing date |
| licence | Factual metadata – DRKS reuse conditions |

Do not map investigator/contact personal data into the public schema.

## 7. Validation gates
1. Read current DRKS Online Help – Public Area and identify the exact authorised export format and download route.
2. Confirm whether filtered/date exports exist and whether they count as a full dataset download.
3. Obtain a representative permitted sample and verify its schema.
4. Verify IDs, title, status, dates, conditions and canonical source URLs against original DRKS records.
5. Confirm pre-2025 narrative/document fields are not displayed.
6. Confirm personal data is excluded from the index and logs.
7. Test pregnancy, IVF, infertility, PCOS and ingredient-plus-condition queries.
8. Display source attribution and snapshot date on each DRKS result and source information panel.
9. Keep the connector disabled if licence/date/personal-data status cannot be reliably established.

## 8. Low-cost technical architecture
- A scheduled GitHub Actions workflow or other free scheduler triggers one weekly refresh.
- A server-side Cloudflare Worker fetches the official DRKS export, validates the response and parses only permitted factual fields.
- Store a filtered snapshot as a versioned static JSON artifact in the development environment, or another free storage option after checking limits.
- Browser searches read the cached snapshot; they must never trigger a full registry download per search.
- Add a source health indicator showing last successful retrieval, snapshot date and parser errors.
- Keep source-specific parsing isolated in a DRKS adapter so schema changes do not affect other registries.
- Do not store credentials or tokens in the repository or frontend.

The public all-records JSON URL is documented by DRKS. The importer is configured as a weekly GitHub Actions workflow, with a manual dispatch option. The first run must still validate the real response against the official schema before the connector is described as live.

## 9. Registry source note for UI
**DRKS — German Clinical Trials Register**  
Source: BfArM – German Clinical Trials Register (DRKS). Data download date: [date]. Only permitted factual metadata is displayed. Original record: [DRKS record link].

Where contributor-licensed content is used in a future approved phase, display contributor attribution, the CC BY 4.0 licence notice and a change indication.
