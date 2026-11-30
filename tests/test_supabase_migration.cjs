const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');

const sql = fs.readFileSync('supabase/migrations/202611300001_initial_schema.sql', 'utf8');

test('initial schema enables RLS on every application table', () => {
  const tables = [
    'profiles', 'organizations', 'organization_memberships', 'students',
    'student_professional_assignments', 'consents', 'anamneses',
    'anamnesis_reviews', 'assessments', 'assessment_revisions'
  ];
  for (const table of tables) {
    assert.ok(sql.includes('alter table public.' + table + ' enable row level security'), 'RLS missing: ' + table);
  }
});

test('security-definer functions use fixed search paths and explicit grants', () => {
  assert.ok(sql.includes('create or replace function public.create_organization(p_name text)'));
  assert.ok(sql.includes('create or replace function public.can_access_student(p_org_id uuid, p_student_id uuid)'));
  assert.equal((sql.match(/security definer/g) || []).length, 4);
  assert.ok(sql.includes("set search_path = ''"));
  assert.ok(sql.includes('as $org
  assert.ok(sql.includes('grant execute on function public.create_organization(text) to authenticated'));
  assert.ok(sql.includes('grant execute on function public.create_student_for_professional(uuid, text, uuid) to authenticated'));
  assert.ok(sql.includes('revoke all on public.profiles'));
  assert.ok(!sql.includes('revoke all on all tables in schema public'));
});

test('sensitive writes are scoped to the owner or assigned professional', () => {
  assert.ok(sql.includes('consents_insert_student_self'));
  assert.ok(sql.includes('s.user_id = auth.uid()'));
  assert.ok(sql.includes('reviews_insert_assigned_professional'));
  assert.ok(sql.includes('assessments_insert_assigned_professional'));
  assert.ok(sql.includes('public.can_access_student(organization_id, student_id)'));
  assert.ok(sql.includes('assessment_revisions.assessment_id'));
});

test('historical records have no client update/delete policy', () => {
  for (const table of ['consents', 'anamneses', 'anamnesis_reviews', 'assessment_revisions']) {
    const policyPattern = new RegExp('create policy[^;]*on public\\.' + table + '\\s+for (update|delete|all)', 'i');
    assert.doesNotMatch(sql, policyPattern);
  }
  assert.ok(sql.includes('grant select, insert on public.consents, public.anamneses, public.anamnesis_reviews,'));
});

test('migration is transaction-wrapped and function delimiters are balanced', () => {
  assert.match(sql, /^begin;/i);
  assert.match(sql.trim(), /commit;$/i);
  assert.equal((sql.split('$org
  assert.equal((sql.split('$$').length - 1) % 2, 0);
});
));
  assert.ok(sql.includes('as $student
  assert.ok(sql.includes('grant execute on function public.create_organization(text) to authenticated'));
  assert.ok(sql.includes('grant execute on function public.create_student_for_professional(uuid, text, uuid) to authenticated'));
  assert.ok(sql.includes('revoke all on public.profiles'));
  assert.ok(!sql.includes('revoke all on all tables in schema public'));
});

test('sensitive writes are scoped to the owner or assigned professional', () => {
  assert.ok(sql.includes('consents_insert_student_self'));
  assert.ok(sql.includes('s.user_id = auth.uid()'));
  assert.ok(sql.includes('reviews_insert_assigned_professional'));
  assert.ok(sql.includes('assessments_insert_assigned_professional'));
  assert.ok(sql.includes('public.can_access_student(organization_id, student_id)'));
  assert.ok(sql.includes('assessment_revisions.assessment_id'));
});

test('historical records have no client update/delete policy', () => {
  for (const table of ['consents', 'anamneses', 'anamnesis_reviews', 'assessment_revisions']) {
    const policyPattern = new RegExp('create policy[^;]*on public\\.' + table + '\\s+for (update|delete|all)', 'i');
    assert.doesNotMatch(sql, policyPattern);
  }
  assert.ok(sql.includes('grant select, insert on public.consents, public.anamneses, public.anamnesis_reviews,'));
});

test('migration is transaction-wrapped and function delimiters are balanced', () => {
  assert.match(sql, /^begin;/i);
  assert.match(sql.trim(), /commit;$/i);
  assert.equal((sql.split('$org$').length - 1) % 2, 0);
  assert.equal((sql.split('$$').length - 1) % 2, 0);
});
));
  assert.ok(sql.includes('grant execute on function public.create_organization(text) to authenticated'));
  assert.ok(sql.includes('grant execute on function public.create_student_for_professional(uuid, text, uuid) to authenticated'));
  assert.ok(sql.includes('revoke all on public.profiles'));
  assert.ok(!sql.includes('revoke all on all tables in schema public'));
});

test('sensitive writes are scoped to the owner or assigned professional', () => {
  assert.ok(sql.includes('consents_insert_student_self'));
  assert.ok(sql.includes('s.user_id = auth.uid()'));
  assert.ok(sql.includes('reviews_insert_assigned_professional'));
  assert.ok(sql.includes('assessments_insert_assigned_professional'));
  assert.ok(sql.includes('public.can_access_student(organization_id, student_id)'));
  assert.ok(sql.includes('assessment_revisions.assessment_id'));
});

test('historical records have no client update/delete policy', () => {
  for (const table of ['consents', 'anamneses', 'anamnesis_reviews', 'assessment_revisions']) {
    const policyPattern = new RegExp('create policy[^;]*on public\\.' + table + '\\s+for (update|delete|all)', 'i');
    assert.doesNotMatch(sql, policyPattern);
  }
  assert.ok(sql.includes('grant select, insert on public.consents, public.anamneses, public.anamnesis_reviews,'));
});

test('migration is transaction-wrapped and function delimiters are balanced', () => {
  assert.match(sql, /^begin;/i);
  assert.match(sql.trim(), /commit;$/i);
  assert.equal((sql.split('$org$').length - 1) % 2, 0);
  assert.equal((sql.split('$$').length - 1) % 2, 0);
});
).length - 1) % 2, 0);
  assert.equal((sql.split('$student
  assert.equal((sql.split('$$').length - 1) % 2, 0);
});
));
  assert.ok(sql.includes('as $student
  assert.ok(sql.includes('grant execute on function public.create_organization(text) to authenticated'));
  assert.ok(sql.includes('grant execute on function public.create_student_for_professional(uuid, text, uuid) to authenticated'));
  assert.ok(sql.includes('revoke all on public.profiles'));
  assert.ok(!sql.includes('revoke all on all tables in schema public'));
});

test('sensitive writes are scoped to the owner or assigned professional', () => {
  assert.ok(sql.includes('consents_insert_student_self'));
  assert.ok(sql.includes('s.user_id = auth.uid()'));
  assert.ok(sql.includes('reviews_insert_assigned_professional'));
  assert.ok(sql.includes('assessments_insert_assigned_professional'));
  assert.ok(sql.includes('public.can_access_student(organization_id, student_id)'));
  assert.ok(sql.includes('assessment_revisions.assessment_id'));
});

test('historical records have no client update/delete policy', () => {
  for (const table of ['consents', 'anamneses', 'anamnesis_reviews', 'assessment_revisions']) {
    const policyPattern = new RegExp('create policy[^;]*on public\\.' + table + '\\s+for (update|delete|all)', 'i');
    assert.doesNotMatch(sql, policyPattern);
  }
  assert.ok(sql.includes('grant select, insert on public.consents, public.anamneses, public.anamnesis_reviews,'));
});

test('migration is transaction-wrapped and function delimiters are balanced', () => {
  assert.match(sql, /^begin;/i);
  assert.match(sql.trim(), /commit;$/i);
  assert.equal((sql.split('$org$').length - 1) % 2, 0);
  assert.equal((sql.split('$$').length - 1) % 2, 0);
});
));
  assert.ok(sql.includes('grant execute on function public.create_organization(text) to authenticated'));
  assert.ok(sql.includes('grant execute on function public.create_student_for_professional(uuid, text, uuid) to authenticated'));
  assert.ok(sql.includes('revoke all on public.profiles'));
  assert.ok(!sql.includes('revoke all on all tables in schema public'));
});

test('sensitive writes are scoped to the owner or assigned professional', () => {
  assert.ok(sql.includes('consents_insert_student_self'));
  assert.ok(sql.includes('s.user_id = auth.uid()'));
  assert.ok(sql.includes('reviews_insert_assigned_professional'));
  assert.ok(sql.includes('assessments_insert_assigned_professional'));
  assert.ok(sql.includes('public.can_access_student(organization_id, student_id)'));
  assert.ok(sql.includes('assessment_revisions.assessment_id'));
});

test('historical records have no client update/delete policy', () => {
  for (const table of ['consents', 'anamneses', 'anamnesis_reviews', 'assessment_revisions']) {
    const policyPattern = new RegExp('create policy[^;]*on public\\.' + table + '\\s+for (update|delete|all)', 'i');
    assert.doesNotMatch(sql, policyPattern);
  }
  assert.ok(sql.includes('grant select, insert on public.consents, public.anamneses, public.anamnesis_reviews,'));
});

test('migration is transaction-wrapped and function delimiters are balanced', () => {
  assert.match(sql, /^begin;/i);
  assert.match(sql.trim(), /commit;$/i);
  assert.equal((sql.split('$org$').length - 1) % 2, 0);
  assert.equal((sql.split('$$').length - 1) % 2, 0);
});
).length - 1) % 2, 0);
  assert.equal((sql.split('$$').length - 1) % 2, 0);
});
));
  assert.ok(sql.includes('as $student
  assert.ok(sql.includes('grant execute on function public.create_organization(text) to authenticated'));
  assert.ok(sql.includes('grant execute on function public.create_student_for_professional(uuid, text, uuid) to authenticated'));
  assert.ok(sql.includes('revoke all on public.profiles'));
  assert.ok(!sql.includes('revoke all on all tables in schema public'));
});

test('sensitive writes are scoped to the owner or assigned professional', () => {
  assert.ok(sql.includes('consents_insert_student_self'));
  assert.ok(sql.includes('s.user_id = auth.uid()'));
  assert.ok(sql.includes('reviews_insert_assigned_professional'));
  assert.ok(sql.includes('assessments_insert_assigned_professional'));
  assert.ok(sql.includes('public.can_access_student(organization_id, student_id)'));
  assert.ok(sql.includes('assessment_revisions.assessment_id'));
});

test('historical records have no client update/delete policy', () => {
  for (const table of ['consents', 'anamneses', 'anamnesis_reviews', 'assessment_revisions']) {
    const policyPattern = new RegExp('create policy[^;]*on public\\.' + table + '\\s+for (update|delete|all)', 'i');
    assert.doesNotMatch(sql, policyPattern);
  }
  assert.ok(sql.includes('grant select, insert on public.consents, public.anamneses, public.anamnesis_reviews,'));
});

test('migration is transaction-wrapped and function delimiters are balanced', () => {
  assert.match(sql, /^begin;/i);
  assert.match(sql.trim(), /commit;$/i);
  assert.equal((sql.split('$org$').length - 1) % 2, 0);
  assert.equal((sql.split('$$').length - 1) % 2, 0);
});
));
  assert.ok(sql.includes('grant execute on function public.create_organization(text) to authenticated'));
  assert.ok(sql.includes('grant execute on function public.create_student_for_professional(uuid, text, uuid) to authenticated'));
  assert.ok(sql.includes('revoke all on public.profiles'));
  assert.ok(!sql.includes('revoke all on all tables in schema public'));
});

test('sensitive writes are scoped to the owner or assigned professional', () => {
  assert.ok(sql.includes('consents_insert_student_self'));
  assert.ok(sql.includes('s.user_id = auth.uid()'));
  assert.ok(sql.includes('reviews_insert_assigned_professional'));
  assert.ok(sql.includes('assessments_insert_assigned_professional'));
  assert.ok(sql.includes('public.can_access_student(organization_id, student_id)'));
  assert.ok(sql.includes('assessment_revisions.assessment_id'));
});

test('historical records have no client update/delete policy', () => {
  for (const table of ['consents', 'anamneses', 'anamnesis_reviews', 'assessment_revisions']) {
    const policyPattern = new RegExp('create policy[^;]*on public\\.' + table + '\\s+for (update|delete|all)', 'i');
    assert.doesNotMatch(sql, policyPattern);
  }
  assert.ok(sql.includes('grant select, insert on public.consents, public.anamneses, public.anamnesis_reviews,'));
});

test('migration is transaction-wrapped and function delimiters are balanced', () => {
  assert.match(sql, /^begin;/i);
  assert.match(sql.trim(), /commit;$/i);
  assert.equal((sql.split('$org$').length - 1) % 2, 0);
  assert.equal((sql.split('$$').length - 1) % 2, 0);
});
