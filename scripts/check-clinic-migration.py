#!/usr/bin/env python3
"""Static guardrails for the prototype clinic SQL migration.

This does not replace running the migration against a disposable Supabase project
or testing Row Level Security with multiple authenticated users.
"""
from pathlib import Path
import re
import sys

path = Path("supabase/migrations/0001_clinic_foundation.sql")
sql = path.read_text(encoding="utf-8").lower()

required_tables = ["profiles", "clinics", "clinic_members", "patients", "visits", "audit_events"]
missing = [name for name in required_tables if not re.search(rf"create table if not exists public\\.{name}\\b", sql)]
if missing:
    print("Missing required tables:", ", ".join(missing))
    sys.exit(1)

for table in required_tables:
    if not re.search(rf"alter table public\\.{table} enable row level security", sql):
        print(f"RLS is not enabled on {table}")
        sys.exit(1)

if "service_role" in sql:
    print("Do not add service-role credentials or grants to this client-facing schema.")
    sys.exit(1)

if "create policy patients_select_clinic" not in sql:
    print("Missing clinic-scoped patient read policy")
    sys.exit(1)
if "create policy visits_select_clinic" not in sql:
    print("Missing clinic-scoped visit read policy")
    sys.exit(1)
if "create policy patients_delete" in sql or "create policy visits_delete" in sql:
    print("Patient and visit deletion must remain disabled in the prototype.")
    sys.exit(1)

print("Clinic schema static guardrails passed. Database/RLS integration tests are still required.")
