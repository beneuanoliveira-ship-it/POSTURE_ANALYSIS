-- POSTURE_ANALYSIS — initial Supabase/PostgreSQL schema
-- Draft migration. Review in a disposable Supabase project before applying anywhere.
-- No production project, secrets, or real personal data are used by this repository change.

begin;

create extension if not exists pgcrypto;

create type public.member_role as enum ('student', 'professional', 'admin');
create type public.anamnesis_review_status as enum ('pending', 'reviewed', 'needs_info');
create type public.assessment_modality as enum ('postural', 'cardiorespiratory', 'skinfold', 'bia', 'other');

create table public.profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  display_name text not null check (length(trim(display_name)) between 1 and 160),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.organizations (
  id uuid primary key default gen_random_uuid(),
  name text not null check (length(trim(name)) between 1 and 180),
  created_by uuid not null references auth.users(id),
  created_at timestamptz not null default now()
);

create table public.organization_memberships (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete restrict,
  user_id uuid not null references auth.users(id) on delete restrict,
  role public.member_role not null,
  active boolean not null default true,
  created_at timestamptz not null default now(),
  unique (organization_id, user_id)
);

create table public.students (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete restrict,
  user_id uuid references auth.users(id) on delete set null,
  created_by uuid not null references auth.users(id),
  display_name text not null check (length(trim(display_name)) between 1 and 180),
  administrative_data jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (organization_id, id),
  check (jsonb_typeof(administrative_data) = 'object')
);

create unique index students_org_user_unique
  on public.students (organization_id, user_id) where user_id is not null;

create table public.student_professional_assignments (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null,
  student_id uuid not null,
  professional_user_id uuid not null references auth.users(id) on delete restrict,
  assigned_by uuid not null references auth.users(id),
  active boolean not null default true,
  created_at timestamptz not null default now(),
  foreign key (organization_id, student_id)
    references public.students(organization_id, id) on delete restrict,
  unique (organization_id, student_id, professional_user_id)
);

create table public.consents (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null,
  student_id uuid not null,
  recorded_by uuid not null references auth.users(id),
  purpose text not null check (length(trim(purpose)) between 1 and 180),
  notice_version text not null check (length(trim(notice_version)) between 1 and 80),
  granted boolean not null,
  granted_at timestamptz,
  revoked_at timestamptz,
  created_at timestamptz not null default now(),
  foreign key (organization_id, student_id)
    references public.students(organization_id, id) on delete restrict,
  check ((granted and granted_at is not null) or not granted)
);

create table public.anamneses (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null,
  student_id uuid not null,
  version integer not null check (version > 0),
  answers jsonb not null check (jsonb_typeof(answers) = 'object'),
  submitted_by uuid not null references auth.users(id),
  submitted_at timestamptz not null default now(),
  supersedes_id uuid,
  unique (organization_id, student_id, version),
  unique (organization_id, student_id, id),
  foreign key (organization_id, student_id)
    references public.students(organization_id, id) on delete restrict,
  foreign key (organization_id, student_id, supersedes_id)
    references public.anamneses(organization_id, student_id, id) on delete restrict
);

create table public.anamnesis_reviews (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null,
  student_id uuid not null,
  anamnesis_id uuid not null,
  status public.anamnesis_review_status not null,
  notes text not null default '',
  considered_protocols jsonb not null default '[]'::jsonb
    check (jsonb_typeof(considered_protocols) = 'array'),
  reviewer_user_id uuid not null references auth.users(id),
  reviewed_at timestamptz not null default now(),
  foreign key (organization_id, student_id)
    references public.students(organization_id, id) on delete restrict,
  foreign key (organization_id, student_id, anamnesis_id)
    references public.anamneses(organization_id, student_id, id) on delete restrict
);

create table public.assessments (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null,
  student_id uuid not null,
  modality public.assessment_modality not null,
  title text not null check (length(trim(title)) between 1 and 180),
  performed_at timestamptz not null,
  origin text not null default '',
  protocol text not null default '',
  equipment text not null default '',
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  quality_warnings jsonb not null default '[]'::jsonb
    check (jsonb_typeof(quality_warnings) = 'array'),
  created_by uuid not null references auth.users(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (organization_id, id),
  foreign key (organization_id, student_id)
    references public.students(organization_id, id) on delete restrict
);

create table public.assessment_revisions (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null,
  assessment_id uuid not null,
  revision_number integer not null check (revision_number > 0),
  snapshot jsonb not null check (jsonb_typeof(snapshot) = 'object'),
  change_reason text not null,
  changed_by uuid not null references auth.users(id),
  changed_at timestamptz not null default now(),
  unique (assessment_id, revision_number),
  foreign key (organization_id) references public.organizations(id) on delete restrict,
  foreign key (organization_id, assessment_id)
    references public.assessments(organization_id, id) on delete restrict
);

-- Security-definer helpers avoid recursive RLS evaluation across membership/assignment policies.
create or replace function public.is_active_org_member(p_org_id uuid, p_roles public.member_role[] default null)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1
    from public.organization_memberships m
    where m.organization_id = p_org_id
      and m.user_id = auth.uid()
      and m.active
      and (p_roles is null or m.role = any(p_roles))
  );
$$;

create or replace function public.create_organization(p_name text)
returns uuid
language plpgsql
security definer
set search_path = ''
as $org$
declare
  v_org_id uuid;
begin
  if auth.uid() is null then
    raise exception 'Authentication required';
  end if;
  if p_name is null or length(trim(p_name)) < 1 or length(trim(p_name)) > 180 then
    raise exception 'Invalid organization name';
  end if;

  insert into public.organizations (name, created_by)
  values (trim(p_name), auth.uid())
  returning id into v_org_id;

  insert into public.organization_memberships (organization_id, user_id, role)
  values (v_org_id, auth.uid(), 'admin');

  return v_org_id;
end;
$org$;

create or replace function public.create_student_for_professional(
  p_org_id uuid,
  p_display_name text,
  p_user_id uuid default null
)
returns uuid
language plpgsql
security definer
set search_path = ''
as $student$
declare
  v_student_id uuid;
begin
  if auth.uid() is null
     or not public.is_active_org_member(p_org_id, array['professional','admin']::public.member_role[]) then
    raise exception 'Not authorized to create a student in this organization';
  end if;
  if p_display_name is null or length(trim(p_display_name)) < 1 or length(trim(p_display_name)) > 180 then
    raise exception 'Invalid student display name';
  end if;
  if p_user_id is not null and not exists (
    select 1 from public.organization_memberships m
    where m.organization_id = p_org_id
      and m.user_id = p_user_id
      and m.role = 'student'
      and m.active
  ) then
    raise exception 'Student account must have an active student membership';
  end if;

  insert into public.students (organization_id, user_id, created_by, display_name)
  values (p_org_id, p_user_id, auth.uid(), trim(p_display_name))
  returning id into v_student_id;

  insert into public.student_professional_assignments
    (organization_id, student_id, professional_user_id, assigned_by)
  values (p_org_id, v_student_id, auth.uid(), auth.uid());

  return v_student_id;
end;
$student$;

create or replace function public.can_access_student(p_org_id uuid, p_student_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1
    from public.students s
    where s.id = p_student_id
      and s.organization_id = p_org_id
      and (
        s.user_id = auth.uid()
        or (
          public.is_active_org_member(p_org_id, array['admin']::public.member_role[])
        )
        or exists (
          select 1
          from public.student_professional_assignments a
          where a.organization_id = s.organization_id
            and a.student_id = s.id
            and a.professional_user_id = auth.uid()
            and a.active
            and public.is_active_org_member(p_org_id, array['professional']::public.member_role[])
        )
      )
  );
$$;

revoke all on function public.is_active_org_member(uuid, public.member_role[]) from public;
revoke all on function public.can_access_student(uuid, uuid) from public;\nrevoke all on function public.create_organization(text) from public;\nrevoke all on function public.create_student_for_professional(uuid, text, uuid) from public;
grant execute on function public.is_active_org_member(uuid, public.member_role[]) to authenticated;
grant execute on function public.can_access_student(uuid, uuid) to authenticated;\ngrant execute on function public.create_organization(text) to authenticated;\ngrant execute on function public.create_student_for_professional(uuid, text, uuid) to authenticated;

alter table public.profiles enable row level security;
alter table public.organizations enable row level security;
alter table public.organization_memberships enable row level security;
alter table public.students enable row level security;
alter table public.student_professional_assignments enable row level security;
alter table public.consents enable row level security;
alter table public.anamneses enable row level security;
alter table public.anamnesis_reviews enable row level security;
alter table public.assessments enable row level security;
alter table public.assessment_revisions enable row level security;

create policy profiles_select_self on public.profiles
  for select to authenticated using (user_id = auth.uid());
create policy profiles_insert_self on public.profiles
  for insert to authenticated with check (user_id = auth.uid());
create policy profiles_update_self on public.profiles
  for update to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());

create policy organizations_select_member on public.organizations
  for select to authenticated using (public.is_active_org_member(id));
-- Organization creation and initial admin membership are atomic through create_organization().

create policy memberships_select_self_or_admin on public.organization_memberships
  for select to authenticated using (
    user_id = auth.uid()
    or public.is_active_org_member(organization_id, array['admin']::public.member_role[])
  );
-- Membership creation is intentionally not exposed to browser clients in this first migration.
-- Provisioning must be performed by a trusted server/admin workflow.

create policy students_select_authorized on public.students
  for select to authenticated using (public.can_access_student(organization_id, id));
create policy students_insert_authorized on public.students
  for insert to authenticated with check (
    created_by = auth.uid()
    and (
      (user_id = auth.uid() and public.is_active_org_member(organization_id, array['student']::public.member_role[]))
      or public.is_active_org_member(organization_id, array['admin']::public.member_role[])
    )
  );
create policy students_update_authorized on public.students
  for update to authenticated
  using (public.can_access_student(organization_id, id))
  with check (public.can_access_student(organization_id, id));

create policy assignments_select_authorized on public.student_professional_assignments
  for select to authenticated using (
    professional_user_id = auth.uid()
    or public.is_active_org_member(organization_id, array['admin']::public.member_role[])
    or public.can_access_student(organization_id, student_id)
  );
-- Assignment writes are intentionally server-provisioned; do not let a student assign professionals.

create policy consents_select_authorized on public.consents
  for select to authenticated using (public.can_access_student(organization_id, student_id));
create policy consents_insert_student_self on public.consents
  for insert to authenticated with check (
    recorded_by = auth.uid()
    and exists (
      select 1 from public.students s
      where s.id = consents.student_id
        and s.organization_id = consents.organization_id
        and s.user_id = auth.uid()
    )
  );

create policy anamneses_select_authorized on public.anamneses
  for select to authenticated using (public.can_access_student(organization_id, student_id));
create policy anamneses_insert_authorized on public.anamneses
  for insert to authenticated with check (
    submitted_by = auth.uid()
    and public.can_access_student(organization_id, student_id)
    and (
      exists (select 1 from public.students s where s.id = anamneses.student_id and s.organization_id = anamneses.organization_id and s.user_id = auth.uid())
      or public.is_active_org_member(organization_id, array['professional','admin']::public.member_role[])
    )
  );

create policy reviews_select_authorized on public.anamnesis_reviews
  for select to authenticated using (public.can_access_student(organization_id, student_id));
create policy reviews_insert_assigned_professional on public.anamnesis_reviews
  for insert to authenticated with check (
    reviewer_user_id = auth.uid()
    and public.can_access_student(organization_id, student_id)
    and public.is_active_org_member(organization_id, array['professional','admin']::public.member_role[])
  );

create policy assessments_select_authorized on public.assessments
  for select to authenticated using (public.can_access_student(organization_id, student_id));
create policy assessments_insert_assigned_professional on public.assessments
  for insert to authenticated with check (
    created_by = auth.uid()
    and public.can_access_student(organization_id, student_id)
    and public.is_active_org_member(organization_id, array['professional','admin']::public.member_role[])
  );

create policy revisions_select_authorized on public.assessment_revisions
  for select to authenticated using (
    public.can_access_student(
      organization_id,
      (select a.student_id from public.assessments a where a.id = assessment_id)
    )
  );
create policy revisions_insert_authorized on public.assessment_revisions
  for insert to authenticated with check (
    changed_by = auth.uid()
    and public.is_active_org_member(organization_id, array['professional','admin']::public.member_role[])
    and public.can_access_student(
      organization_id,
      (select a.student_id from public.assessments a where a.id = assessment_revisions.assessment_id)
    )
  );

-- Explicit SQL privileges: RLS policies do not replace table privileges.
revoke all on public.profiles, public.organizations, public.organization_memberships, public.students, public.student_professional_assignments, public.consents, public.anamneses, public.anamnesis_reviews, public.assessments, public.assessment_revisions from anon, authenticated;
grant select, insert, update on public.profiles to authenticated;
grant select on public.organizations, public.organization_memberships to authenticated;
grant select, insert on public.students to authenticated;
grant update (display_name, administrative_data) on public.students to authenticated;
grant select on public.student_professional_assignments to authenticated;
grant select, insert on public.consents, public.anamneses, public.anamnesis_reviews,
  public.assessments, public.assessment_revisions to authenticated;

-- No UPDATE/DELETE policies are defined for anamneses, reviews, consents or revisions:
-- preserve history by appending new versions/events instead of silently rewriting records.
-- Assessment editing must create a revision in a trusted transaction before updating the active row.
-- Membership and assignment writes require a trusted provisioning path.

commit;
