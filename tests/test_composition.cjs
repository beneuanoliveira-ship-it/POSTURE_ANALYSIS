const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const html = fs.readFileSync('composicao.html', 'utf8');
const scriptStart = html.indexOf('<script>');
const scriptEnd = html.indexOf('</script>', scriptStart);
assert.notEqual(scriptStart, -1, 'A página deve conter o script principal');
assert.notEqual(scriptEnd, -1, 'O script principal deve estar fechado');
const script = html.slice(scriptStart + '<script>'.length, scriptEnd);

const elements = new Map();
const document = {
  getElementById(id) {
    if (!elements.has(id)) elements.set(id, { value: '', innerHTML: '', classList: { add() {}, remove() {}, toggle() {} } });
    return elements.get(id);
  },
  querySelectorAll() { return []; }
};
const sandbox = {
  document,
  location: { search: '' },
  URLSearchParams: class { constructor() {} get() { return null; } },
  localStorage: { getItem() { return JSON.stringify({ students: [], assessments: [] }); }, setItem() {} },
  Date,
  Math,
  Number,
  String,
  JSON,
  console,
  crypto: { randomUUID: () => 'test-id' },
  alert() {}
};
vm.createContext(sandbox);
const executable = script + '\n globalThis.__calcSkinfold = calcSkinfold; globalThis.__biaInterpret = biaInterpret; globalThis.__renderProgress = renderProgress;';
new vm.Script(executable, { filename: 'composicao-inline.js' }).runInContext(sandbox);
const calc = sandbox.__calcSkinfold;

test('Jackson & Pollock 3 dobras masculino aplica densidade e Siri corretamente', () => {
  const sum = 12 + 20 + 18;
  const age = 25;
  const density = 1.10938 - 0.0008267 * sum + 0.0000016 * sum * sum - 0.0002574 * age;
  const result = calc('male', age, 'jp3', [12, 20, 18]);
  assert.equal(result.sum, sum);
  assert.ok(Math.abs(result.bd - density) < 1e-12);
  assert.ok(Math.abs(result.bf - (495 / density - 450)) < 1e-10);
});

test('Jackson, Pollock & Ward 3 dobras feminino aplica coeficientes próprios', () => {
  const sum = 15 + 18 + 22;
  const age = 30;
  const density = 1.0994921 - 0.0009929 * sum + 0.0000023 * sum * sum - 0.0001392 * age;
  const result = calc('female', age, 'jp3', [15, 18, 22]);
  assert.equal(result.sum, sum);
  assert.ok(Math.abs(result.bd - density) < 1e-12);
  assert.ok(Math.abs(result.bf - (495 / density - 450)) < 1e-10);
});

test('Durnin & Womersley seleciona a faixa etária e usa log10 da soma', () => {
  const sum = 8 + 12 + 10 + 14;
  const age = 25;
  const density = 1.1631 - 0.0632 * Math.log10(sum);
  const result = calc('male', age, 'dw4', [8, 12, 10, 14]);
  assert.equal(result.sum, sum);
  assert.ok(Math.abs(result.bd - density) < 1e-12);
  assert.ok(Math.abs(result.bf - (495 / density - 450)) < 1e-10);
});

test('Durnin & Womersley rejeita idade sem faixa codificada', () => {
  assert.throws(() => calc('male', 16, 'dw4', [8, 12, 10, 14]), /faixa etária/i);
});

test('resultados das equações são finitos para entradas válidas', () => {
  const result = calc('male', 25, 'jp3', [12, 20, 18]);
  assert.ok(Number.isFinite(result.sum));
  assert.ok(Number.isFinite(result.bd));
  assert.ok(Number.isFinite(result.bf));
});

test('bioimpedância calcula ângulo de fase a partir de R e Xc', () => {
  const result = sandbox.__biaInterpret({
    device: 'Aparelho teste', prep: 'Protocolo registrado', ratio: '',
    phase: '', r: '500', xc: '50', fat: '', weight: '',
    fatMass: '', tbw: ''
  });
  assert.ok(result.parts.some(part => part.includes('5.7°')));
  assert.equal(result.flags.length, 0);
});

test('bioimpedância sinaliza ausência de condições pré-teste', () => {
  const result = sandbox.__biaInterpret({
    device: 'Aparelho teste', prep: ' ', ratio: '',
    phase: '', r: '', xc: '', fat: '', weight: '',
    fatMass: '', tbw: ''
  });
  assert.ok(result.flags.some(flag => /condições pré-teste/i.test(flag)));
});

test('Jackson & Pollock 7 dobras masculino usa sete medidas e coeficientes publicados', () => {
  const values = [10, 8, 12, 14, 16, 11, 18];
  const sum = values.reduce((a, b) => a + b, 0);
  const age = 25;
  const density = 1.112 - 0.00043499 * sum + 0.00000055 * sum * sum - 0.00028826 * age;
  const result = calc('male', age, 'jp7', values);
  assert.equal(result.sum, sum);
  assert.ok(Math.abs(result.bd - density) < 1e-12);
  assert.ok(Math.abs(result.bf - (495 / density - 450)) < 1e-10);
});

test('Jackson, Pollock & Ward 7 dobras feminino usa coeficientes específicos', () => {
  const values = [10, 8, 12, 14, 16, 11, 18];
  const sum = values.reduce((a, b) => a + b, 0);
  const age = 30;
  const density = 1.097 - 0.00046971 * sum + 0.00000056 * sum * sum - 0.00012828 * age;
  const result = calc('female', age, 'jp7', values);
  assert.equal(result.sum, sum);
  assert.ok(Math.abs(result.bd - density) < 1e-12);
  assert.ok(Math.abs(result.bf - (495 / density - 450)) < 1e-10);
});

test('bioimpedância compara percentual de gordura com massa de gordura informada', () => {
  const result = sandbox.__biaInterpret({
    device: 'Aparelho teste', prep: 'Condições registradas', ratio: '',
    phase: '', r: '', xc: '', fat: '20', weight: '80',
    fatMass: '18', lean: '', tbw: ''
  });
  assert.ok(result.parts.some(part => part.includes('2.0 kg de diferença absoluta')));
});

test('bioimpedância confere a soma dos compartimentos com a massa corporal', () => {
  const result = sandbox.__biaInterpret({
    device: 'Aparelho teste', prep: 'Condições registradas', ratio: '',
    phase: '', r: '', xc: '', fat: '', weight: '80',
    fatMass: '20', lean: '58', tbw: ''
  });
  assert.ok(result.parts.some(part => part.includes('diferença para a massa corporal informada: 2.0 kg')));
});


test('histórico mostra tendências por método/equipamento sem misturar modalidades', () => {
  const host = document.getElementById('progress');
  sandbox.__renderProgress([
    { date: '2026-01-01T10:00', data: { method: 'jp3', formula: 'Jackson & Pollock 3', sex: 'male', bodyFatPercent: 18.2 } },
    { date: '2026-02-01T10:00', data: { method: 'jp3', formula: 'Jackson & Pollock 3', sex: 'male', bodyFatPercent: 17.4 } },
    { date: '2026-01-15T10:00', data: { device: 'BIA A', model: 'X', tech: 'Multifrequencial', config: 'Pé a pé', sex: 'male', fat: '19.1' } }
  ]);
  assert.match(host.innerHTML, /Jackson &amp; Pollock 3/);
  assert.match(host.innerHTML, /Bioimpedância · BIA A X/);
  assert.match(host.innerHTML, /-0.8 pontos percentuais/);
});
