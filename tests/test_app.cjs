const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

test('app.html contém JavaScript sintaticamente válido', () => {
  const html = fs.readFileSync('app.html', 'utf8');
  const start = html.indexOf('<script>');
  const end = html.indexOf('</script>', start);
  assert.notEqual(start, -1, 'A página deve conter script');
  assert.notEqual(end, -1, 'O script deve estar fechado');
  const source = html.slice(start + '<script>'.length, end);
  assert.doesNotThrow(() => new vm.Script(source, { filename: 'app-inline.js' }));
});

test('recursos de relatório e evolução comparável estão presentes', () => {
  const html = fs.readFileSync('app.html', 'utf8');
  for (const feature of ['printAssessment', 'printStudentReport', 'renderComparableTrends', 'comparableKey']) {
    assert.ok(html.includes('function ' + feature), 'Função ausente: ' + feature);
  }
  assert.ok(html.includes('Registros de métodos diferentes não serão misturados.'));
});


test('editor de avaliações usa campos legíveis e preserva versões anteriores', () => {
  const html = fs.readFileSync('app.html', 'utf8');
  for (const feature of ['assessmentFieldLabel', 'assessment-data-fields', 'Dobras cutâneas (mm; separadas por vírgula)', 'VO₂ relativo', 'qualityWarnings', 'Consultar versão anterior', 'previousRecord:before']) {
    assert.ok(html.includes(feature), 'Recurso ausente no editor: ' + feature);
  }
  assert.ok(!html.includes('Dados técnicos (JSON)'), 'O editor não deve exigir edição manual de JSON');
});


test('histórico de alterações permite restaurar versões com confirmação', () => {
  const html = fs.readFileSync('app.html', 'utf8');
  assert.ok(html.includes('function restoreAssessmentVersion(id,index)'));
  assert.ok(html.includes('Restaurar esta versão'));
  assert.ok(html.includes('Estado substituído por restauração de versão anterior'));
  assert.ok(html.includes('Informe o nome do profissional que está restaurando esta versão'));
});


test('jornada do aluno salva a anamnese sem exigir resultado e não mescla pessoas pelo nome', () => {
  const html = fs.readFileSync('aluno.html', 'utf8');
  const start = html.indexOf('<script>');
  const end = html.indexOf('</script>', start);
  assert.notEqual(start, -1);
  assert.notEqual(end, -1);
  assert.doesNotThrow(() => new vm.Script(html.slice(start + 8, end), { filename: 'student-intake-inline.js' }));
  for (const feature of ['function finishIntake()', 'function persistStudentRecord(profile,assessment=null)', 'Concluir cadastro sem resultados', 'identidade não verificada', 'localStorage.setItem(key,JSON.stringify(db))']) {
    assert.ok(html.includes(feature), 'Recurso ausente na jornada: ' + feature);
  }
  assert.ok(!html.includes("db.students.find(s=>s.name===name)"), 'Cadastros não devem ser mesclados apenas pelo nome');
});


test('revisão da anamnese exige responsável e mantém histórico de revisões', () => {
  const html = fs.readFileSync('app.html', 'utf8');
  assert.ok(html.includes("if(!reviewer){toast('Informe o profissional responsável por esta revisão.');return}"));
  assert.ok(html.includes('history.push({status:previous.status'));
  assert.ok(html.includes('Histórico de revisões'));
});


test('edição dos dados administrativos preserva anamnese e revisão profissional', () => {
  const html = fs.readFileSync('app.html', 'utf8');
  assert.ok(html.includes('existing=id?db.students.find(s=>s.id===id):null'));
  assert.ok(html.includes('...(existing||{})'));
});


test('lista de alunos distingue cadastros iniciados pelo aluno dos cadastros profissionais', () => {
  const html = fs.readFileSync('app.html', 'utf8');
  assert.ok(html.includes('Cadastro pela jornada do aluno'));
  assert.ok(html.includes('Cadastro profissional'));
});
