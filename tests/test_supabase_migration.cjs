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
    assert.match(sql, new RegExp(`alter table public\\.${table} enable row level security`, 'i'));
  }
});

test('security-definer functions use fixed search paths and explicit grants', () => {
  assert.match(sql, /function public\\.create_organization[\\s\\S]*?security definer[\\s\\S]*?set search_path = ''[\\s\\S]*?as \\$org\\$/i);
  assert.match(sql, /function public\\.can_access_student[\\s\\S]*?security definer[\\s\\S]*?set search_path = ''/i);
  assert.match(sql, /grant execute on function public\\.create_organization\\(text\\) to authenticated/i);
  assert.match(sql, /revoke all on public\\.profiles[\\s\\S]*?from anon, authenticated/i);
  assert.doesNotMatch(sql, /revoke all on all tables in schema public/i);
});

test('students, consent, reviews and assessments have restrictive access policies', () => {
  assert.match(sql, /public\\.can_access_student\\(organization_id, id\\)/i);
  assert.match(sql, /consents_insert_student_self[\\s\\S]*?s\\.user_id = auth\\.uid\\(\\)/i);
  assert.match(sql, /reviews_insert_assigned_professional[\\s\\S]*?public\\.can_access_student/i);
  assert.match(sql, /assessments_insert_assigned_professional[\\s\\S]*?public\\.can_access_student/i);
  assert.match(sql, /revisions_insert_authorized[\\s\\S]*?assessment_revisions\\.assessment_id/i);
});

test('historical records do not expose client update or delete policies', () => {
  for (const table of ['consents', 'anamneses', 'anamnesis_reviews', 'assessment_revisions']) {
    assert.doesNotMatch(sql, new RegExp(`create policy [^;]+ on public\\.${table}\\s+for (update|delete|all)`, 'i'));
  }
  assert.match(sql, /grant select, insert on public\\.consents, public\\.anamneses, public\\.anamnesis_reviews,[\\s\\S]*?public\\.assessment_revisions to authenticated/i);
});

test('migration is transaction-wrapped and function dollar quoting is balanced', () => {
  assert.match(sql, /^begin;/i);
  assert.match(sql.trim(), /commit;$/i);
  assert.equal((sql.match(/\\$org\\$/g) || []).length % 2, 0);
  assert.equal((sql.match(/\\$\\$/g) || []).length % 2, 0);
});
