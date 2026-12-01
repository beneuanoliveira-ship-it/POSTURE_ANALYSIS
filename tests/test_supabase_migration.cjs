const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');

const sql = fs.readFileSync('supabase/migrations/202611300001_initial_schema.sql', 'utf8');

test('RLS is enabled for every application table', () => {
  const tables = ['profiles', 'organizations', 'organization_memberships', 'students',
    'student_professional_assignments', 'consents', 'anamneses', 'anamnesis_reviews',
    'assessments', 'assessment_revisions'];
  for (const table of tables) {
    assert.ok(sql.includes('alter table public.' + table + ' enable row level security'), 'RLS missing: ' + table);
  }
});

test('privileged functions are restricted and use a fixed search path', () => {
  assert.ok(sql.includes('function public.create_organization'));
  assert.ok(sql.includes('function public.create_student_for_professional'));
  assert.ok(sql.includes('function public.can_access_student'));
  assert.equal((sql.match(/security definer/g) || []).length, 4);
  assert.ok(sql.includes("set search_path = ''"));
  assert.ok(sql.includes('grant execute on function public.create_organization(text) to authenticated'));
  assert.ok(sql.includes('grant execute on function public.create_student_for_professional(uuid, text, uuid) to authenticated'));
  assert.ok(sql.includes('revoke all on public.profiles'));
  assert.ok(!sql.includes('revoke all on all tables in schema public'));
});

test('sensitive writes have owner or assigned-professional checks', () => {
  assert.ok(sql.includes('consents_insert_student_self'));
  assert.ok(sql.includes('s.user_id = auth.uid()'));
  assert.ok(sql.includes('reviews_insert_assigned_professional'));
  assert.ok(sql.includes('assessments_insert_assigned_professional'));
  assert.ok(sql.includes('public.can_access_student(organization_id, student_id)'));
  assert.ok(sql.includes('assessment_revisions.assessment_id'));
  assert.ok(sql.includes('foreign key (organization_id, student_id, anamnesis_id)'));
  assert.ok(sql.includes('foreign key (organization_id, assessment_id)'));
  assert.ok(sql.includes('foreign key (organization_id, student_id, supersedes_id)'));
});

test('historical tables do not expose update or delete policies', () => {
  const statements = sql.split('create policy').slice(1);
  for (const table of ['consents', 'anamneses', 'anamnesis_reviews', 'assessment_revisions']) {
    const statement = statements.find(part => part.includes('on public.' + table));
    assert.ok(statement, 'No policy found for ' + table);
    const policy = statement.split(';')[0];
    assert.ok(!/for (update|delete|all)/i.test(policy), 'Unexpected mutable policy for ' + table);
  }
});

test('migration is wrapped in a transaction', () => {
  assert.ok(sql.includes('begin;'));
  assert.match(sql.trim(), /commit;$/i);
});
