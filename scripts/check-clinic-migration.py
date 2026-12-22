#!/usr/bin/env python3
"""Static guardrails; live PostgreSQL/RLS integration tests are still required."""
from pathlib import Path
import sys

sql = Path("supabase/migrations/0001_clinic_foundation.sql").read_text(encoding="utf-8").lower()
required_tables = ["profiles", "clinics", "clinic_members", "patients", "visits", "audit_events"]
for table in required_tables:
    if f"create table if not exists public.{table}" not in sql:
        sys.exit(f"Missing required table: {table}")
    if f"alter table public.{table} enable row level security" not in sql:
        sys.exit(f"RLS is not enabled on {table}")

if "service_role" in sql:
    sys.exit("Do not add service-role credentials or grants to this client-facing schema.")
for policy in ["create policy patients_select_clinic", "create policy visits_select_clinic"]:
    if policy not in sql:
        sys.exit(f"Missing required policy: {policy}")
for forbidden in ["create policy patients_delete", "create policy visits_delete"]:
    if forbidden in sql:
        sys.exit(f"Forbidden deletion policy found: {forbidden}")

print("Clinic schema static guardrails passed. Database/RLS integration tests are still required.")
