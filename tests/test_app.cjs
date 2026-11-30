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
