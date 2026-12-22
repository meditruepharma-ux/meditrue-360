# Meditrue 360 — Free-first infrastructure setup

## Non-negotiable budget rule

The development target is ₹0/month. Do not select a paid plan, enter a payment method, enable a paid add-on, purchase a domain, or deploy a service that can create charges without the owner's explicit approval.

Free-tier quotas and provider terms can change. Check the provider's current dashboard before creating resources.

## Proposed prototype stack

- GitHub repository and Actions: existing free-tier project.
- Static frontend: existing GitHub Pages deployment.
- Authentication and PostgreSQL: Supabase Free, if the account offers it.
- Existing research API integrations: public endpoints, respecting their terms and rate limits.
- Cloudflare Worker: existing free allowance, subject to current limits.
- AI: optional only. Do not make the core clinic workflow depend on a paid AI API.

Supabase currently lists a Free plan with two active projects, 500 MB database per project, 50,000 monthly active users and 5 GB egress. Free projects can pause after a week of low activity; automatic backups are not included. These limits can change. See https://supabase.com/pricing and https://supabase.com/docs/guides/platform/free-project-pausing.

## Important patient-data restriction

This is a development/prototype architecture, not approval to process real patient records.

Until an independent privacy/security review, legal review, backup/recovery test and appropriate provider/contract review are complete:
- Use synthetic test records only.
- Do not enter patient names, phone numbers, dates of birth, diagnoses, prescriptions, reports, scans or other identifiable/health information.
- Do not send patient data to ReproLens or any third-party AI provider.
- Do not claim the system is compliant or clinically validated.
- Do not use the free prototype as the sole record system for a clinic.

The free plan does not include automatic database backups and can pause inactive projects. This is unsuitable as the only system of record for live patient care.

## Supabase project creation (owner action required)

1. Open https://supabase.com and sign in.
2. Create a project only if the dashboard clearly shows the Free plan and ₹0/$0 recurring cost.
3. Do not add a paid compute add-on, custom domain, paid support, or upgrade.
4. Choose a strong unique database password and keep it private.
5. Select a region based on data-residency/legal advice before any real data is considered. For prototype testing, use synthetic data.
6. In SQL Editor, run the migration at `supabase/migrations/0001_clinic_foundation.sql`.
7. In Project Settings → API, copy the Project URL and publishable/anon key for local test configuration only.
8. Never expose the service-role key in browser code, GitHub, screenshots or chat.

## Environment variables

For a future frontend integration, use:
- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`

The publishable/anon key is designed for browser use only when Row Level Security is enabled and tested. Never use the service-role key in the browser.

No credentials belong in this repository. Store them only in local ignored environment files or GitHub/hosting secrets when needed. Do not commit them.

## Schema included in migration 0001

- `profiles`: a user's own professional profile.
- `clinics`: clinic workspace.
- `clinic_members`: clinic membership and role.
- `patients`: minimal patient index fields for synthetic testing.
- `visits`: basic OPD visit metadata.
- `audit_events`: append-only metadata about patient/visit inserts and updates.

Row Level Security is enabled on every table. Clinic membership is used to scope data. Patient deletion is intentionally disabled; archive records instead. Membership invitation and staff administration are intentionally not exposed to browser clients yet; a secure server-side workflow must be designed and tested first.

## Before frontend integration

1. Review the SQL migration with a PostgreSQL/Supabase specialist.
2. Apply it to a disposable test project first.
3. Test cross-clinic access denial with at least two separate test users and two clinics.
4. Test unauthenticated access denial.
5. Test owner/admin/doctor/staff role boundaries.
6. Verify audit events are created and cannot be edited by browser clients.
7. Test backup/export and restore manually.
8. Review logs to ensure they do not contain personal or clinical data.
9. Add signup, login, logout, session refresh and clinic onboarding only after the above checks pass.

## Current status

This repository change adds a reviewed starting schema and setup instructions only. It does not create a Supabase project, connect authentication, deploy a database, or make patient management live. Those steps require the owner's account action and testing.
