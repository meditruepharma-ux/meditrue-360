-- Meditrue 360 prototype clinic schema
-- DEVELOPMENT ONLY: use synthetic/test records until privacy, security, backup,
-- contractual and legal reviews are complete. Row-level security is mandatory.

create extension if not exists pgcrypto;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text not null default '',
  professional_registration text,
  specialty text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.clinics (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  created_by uuid not null references auth.users(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.clinic_members (
  clinic_id uuid not null references public.clinics(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  role text not null check (role in ('owner','admin','doctor','staff')),
  created_at timestamptz not null default now(),
  primary key (clinic_id, user_id)
);

create table if not exists public.patients (
  id uuid primary key default gen_random_uuid(),
  clinic_id uuid not null references public.clinics(id),
  patient_code text not null,
  display_name text not null,
  date_of_birth date,
  contact_phone text,
  contact_email text,
  created_by uuid not null references auth.users(id),
  is_archived boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (clinic_id, patient_code)
);

create table if not exists public.visits (
  id uuid primary key default gen_random_uuid(),
  clinic_id uuid not null references public.clinics(id),
  patient_id uuid not null references public.patients(id),
  visit_date timestamptz not null default now(),
  visit_type text not null default 'OPD',
  clinical_summary text,
  created_by uuid not null references auth.users(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.audit_events (
  id bigint generated always as identity primary key,
  clinic_id uuid not null references public.clinics(id),
  actor_id uuid references auth.users(id),
  action text not null check (action in ('INSERT','UPDATE')),
  table_name text not null,
  record_id uuid not null,
  occurred_at timestamptz not null default now()
);

create index if not exists clinic_members_user_idx on public.clinic_members(user_id);
create index if not exists patients_clinic_name_idx on public.patients(clinic_id, display_name);
create index if not exists visits_clinic_date_idx on public.visits(clinic_id, visit_date desc);
create index if not exists visits_patient_date_idx on public.visits(patient_id, visit_date desc);
create index if not exists audit_clinic_time_idx on public.audit_events(clinic_id, occurred_at desc);

-- SECURITY DEFINER helpers avoid recursive RLS checks on clinic_members.
create or replace function public.is_clinic_member(p_clinic_id uuid)
returns boolean
language sql stable security definer
set search_path = public, pg_temp
as $$
  select exists (
    select 1 from public.clinic_members m
    where m.clinic_id = p_clinic_id and m.user_id = (select auth.uid())
  );
$$;

create or replace function public.has_clinic_role(p_clinic_id uuid, p_roles text[])
returns boolean
language sql stable security definer
set search_path = public, pg_temp
as $$
  select exists (
    select 1 from public.clinic_members m
    where m.clinic_id = p_clinic_id
      and m.user_id = (select auth.uid())
      and m.role = any(p_roles)
  );
$$;

revoke all on function public.is_clinic_member(uuid) from public;
revoke all on function public.has_clinic_role(uuid, text[]) from public;
grant execute on function public.is_clinic_member(uuid) to authenticated;
grant execute on function public.has_clinic_role(uuid, text[]) to authenticated;

-- Automatically make the creator the clinic owner.
create or replace function public.add_clinic_creator_as_owner()
returns trigger
language plpgsql security definer
set search_path = public, pg_temp
as $$
begin
  insert into public.clinic_members (clinic_id, user_id, role)
  values (new.id, new.created_by, 'owner');
  return new;
end;
$$;

drop trigger if exists clinics_add_creator_owner on public.clinics;
create trigger clinics_add_creator_owner
after insert on public.clinics
for each row execute function public.add_clinic_creator_as_owner();

create or replace function public.set_updated_at()
returns trigger
language plpgsql
set search_path = public, pg_temp
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists profiles_set_updated_at on public.profiles;
create trigger profiles_set_updated_at before update on public.profiles
for each row execute function public.set_updated_at();
drop trigger if exists clinics_set_updated_at on public.clinics;
create trigger clinics_set_updated_at before update on public.clinics
for each row execute function public.set_updated_at();
drop trigger if exists patients_set_updated_at on public.patients;
create trigger patients_set_updated_at before update on public.patients
for each row execute function public.set_updated_at();
drop trigger if exists visits_set_updated_at on public.visits;
create trigger visits_set_updated_at before update on public.visits
for each row execute function public.set_updated_at();

-- Append-only audit trail for patient and visit changes. No clinical content is logged.
create or replace function public.audit_clinic_change()
returns trigger
language plpgsql security definer
set search_path = public, pg_temp
as $$
declare
  v_clinic_id uuid;
  v_record_id uuid;
begin
  if tg_op = 'INSERT' then
    v_clinic_id := new.clinic_id;
    v_record_id := new.id;
  else
    v_clinic_id := old.clinic_id;
    v_record_id := old.id;
  end if;

  insert into public.audit_events (clinic_id, actor_id, action, table_name, record_id)
  values (v_clinic_id, (select auth.uid()), tg_op, tg_table_name, v_record_id);

  if tg_op = 'DELETE' then return old; end if;
  return new;
end;
$$;

drop trigger if exists patients_audit_changes on public.patients;
create trigger patients_audit_changes after insert or update on public.patients
for each row execute function public.audit_clinic_change();
drop trigger if exists visits_audit_changes on public.visits;
create trigger visits_audit_changes after insert or update on public.visits
for each row execute function public.audit_clinic_change();

-- Prevent records from being moved between clinic security boundaries by an update.
create or replace function public.prevent_clinic_scope_change()
returns trigger
language plpgsql
set search_path = public, pg_temp
as $
begin
  if new.clinic_id is distinct from old.clinic_id then
    raise exception 'A record cannot be moved between clinics.';
  end if;
  return new;
end;
$;

drop trigger if exists patients_prevent_clinic_move on public.patients;
create trigger patients_prevent_clinic_move before update on public.patients
for each row execute function public.prevent_clinic_scope_change();
drop trigger if exists visits_prevent_clinic_move on public.visits;
create trigger visits_prevent_clinic_move before update on public.visits
for each row execute function public.prevent_clinic_scope_change();

alter table public.profiles enable row level security;
alter table public.clinics enable row level security;
alter table public.clinic_members enable row level security;
alter table public.patients enable row level security;
alter table public.visits enable row level security;
alter table public.audit_events enable row level security;

-- Profiles: each user can see and edit only their own profile.
drop policy if exists profiles_select_self on public.profiles;
create policy profiles_select_self on public.profiles for select to authenticated
using (id = (select auth.uid()));
drop policy if exists profiles_insert_self on public.profiles;
create policy profiles_insert_self on public.profiles for insert to authenticated
with check (id = (select auth.uid()));
drop policy if exists profiles_update_self on public.profiles;
create policy profiles_update_self on public.profiles for update to authenticated
using (id = (select auth.uid())) with check (id = (select auth.uid()));

-- Clinic rows are visible only to members. Clinic creation is tied to the signed-in user.
drop policy if exists clinics_select_member on public.clinics;
create policy clinics_select_member on public.clinics for select to authenticated
using (public.is_clinic_member(id));
drop policy if exists clinics_insert_creator on public.clinics;
create policy clinics_insert_creator on public.clinics for insert to authenticated
with check (created_by = (select auth.uid()));
drop policy if exists clinics_update_admin on public.clinics;
create policy clinics_update_admin on public.clinics for update to authenticated
using (public.has_clinic_role(id, array['owner','admin']))
with check (public.has_clinic_role(id, array['owner','admin']));

-- Members can see the roster; membership changes are intentionally not exposed to
-- ordinary browser clients. An invitation/admin workflow must be added server-side.
drop policy if exists members_select_clinic on public.clinic_members;
create policy members_select_clinic on public.clinic_members for select to authenticated
using (public.is_clinic_member(clinic_id));

-- All authenticated clinic roles may read patient index and create/update records.
-- Patient deletion is intentionally disabled; archive records instead.
drop policy if exists patients_select_clinic on public.patients;
create policy patients_select_clinic on public.patients for select to authenticated
using (public.is_clinic_member(clinic_id));
drop policy if exists patients_insert_clinic on public.patients;
create policy patients_insert_clinic on public.patients for insert to authenticated
with check (
  created_by = (select auth.uid())
  and public.has_clinic_role(clinic_id, array['owner','admin','doctor','staff'])
);
drop policy if exists patients_update_clinic on public.patients;
create policy patients_update_clinic on public.patients for update to authenticated
using (public.has_clinic_role(clinic_id, array['owner','admin','doctor','staff']))
with check (public.has_clinic_role(clinic_id, array['owner','admin','doctor','staff']));

-- Visits can be read by clinic members. Authors and clinic admins may update.
drop policy if exists visits_select_clinic on public.visits;
create policy visits_select_clinic on public.visits for select to authenticated
using (public.is_clinic_member(clinic_id));
drop policy if exists visits_insert_clinic on public.visits;
create policy visits_insert_clinic on public.visits for insert to authenticated
with check (
  created_by = (select auth.uid())
  and public.has_clinic_role(clinic_id, array['owner','admin','doctor','staff'])
  and exists (select 1 from public.patients p
              where p.id = patient_id and p.clinic_id = visits.clinic_id)
);
drop policy if exists visits_update_author_or_admin on public.visits;
create policy visits_update_author_or_admin on public.visits for update to authenticated
using (
  created_by = (select auth.uid())
  or public.has_clinic_role(clinic_id, array['owner','admin'])
)
with check (
  public.has_clinic_role(clinic_id, array['owner','admin','doctor','staff'])
  and exists (select 1 from public.patients p
              where p.id = patient_id and p.clinic_id = visits.clinic_id)
);

-- Audit trail is readable only by clinic owners/admins and has no client write policy.
drop policy if exists audit_select_admin on public.audit_events;
create policy audit_select_admin on public.audit_events for select to authenticated
using (public.has_clinic_role(clinic_id, array['owner','admin']));

grant usage on schema public to authenticated;
grant select, insert, update on public.profiles to authenticated;
grant select, insert, update on public.clinics to authenticated;
grant select on public.clinic_members to authenticated;
grant select, insert, update on public.patients to authenticated;
grant select, insert, update on public.visits to authenticated;
grant select on public.audit_events to authenticated;
