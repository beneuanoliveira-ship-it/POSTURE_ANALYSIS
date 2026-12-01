const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const html = fs.readFileSync('app.html', 'utf8');
function extract(name, nextName) {
  const start = html.indexOf('function ' + name + '(');
  assert.notEqual(start, -1, name + ' must exist in app.html');
  const end = nextName ? html.indexOf('function ' + nextName + '(', start) : html.indexOf("\n['cardio-type'", start);
  assert.notEqual(end, -1, 'end boundary for ' + name);
  return html.slice(start, end);
}
const source = [
  extract('parsePace', 'formatPace'),
  extract('formatPace', 'cardioEstimate'),
  extract('cardioEstimate')
].join('\n');

const elements = {};
for (const id of ['cardio-type','cardio-time-min','cardio-time-sec','cardio-speed','cardio-pace','cardio-protocol-help','cardio-calculation-result']) {
  elements[id] = { value: '', textContent: '', innerHTML: '', classList: { add(){}, remove(){} } };
}
const context = { document: { getElementById(id) { return elements[id]; } }, Number, String, Math };
vm.createContext(context);
vm.runInContext(source, context);

function reset(type) {
  for (const el of Object.values(elements)) { el.value=''; el.textContent=''; el.innerHTML=''; }
  elements['cardio-type'].value = type;
}
function close(a,b,tolerance=0.11) { assert.ok(Math.abs(a-b)<=tolerance, a+' differs from '+b); }

reset('Cooper 12 minutos');
elements['cardio-pace'].value='5:00';
let r=context.cardioEstimate();
assert.ok(r, 'Cooper should calculate from pace');
assert.equal(r.distanceMeters,2400);
close(r.vo2, (2400-504.9)/44.73);
assert.equal(r.averageSpeedKmh,12);
assert.equal(r.averagePaceMinPerKm,'5:00');
assert.match(elements['cardio-calculation-result'].innerHTML,/VO₂ estimado/);

reset('Cooper 12 minutos');
elements['cardio-speed'].value='12';
r=context.cardioEstimate();
assert.equal(r.distanceMeters,2400);
close(r.vo2,(2400-504.9)/44.73);

reset('Cooper 12 minutos');
elements['cardio-speed'].value='12';
elements['cardio-pace'].value='6:00';
assert.equal(context.cardioEstimate(),null,'incompatible pace and speed must be rejected');

reset('Corrida 1,5 milha');
elements['cardio-time-min'].value='12';
elements['cardio-time-sec'].value='0';
r=context.cardioEstimate();
assert.ok(r,'1.5 mile should calculate from finish time');
close(r.vo2,3.5+(483/12));
assert.equal(r.distanceMeters,2414);

reset('Corrida 1,5 milha');
elements['cardio-pace'].value='5:00';
r=context.cardioEstimate();
assert.ok(r,'1.5 mile should calculate from pace');
close(r.testTimeSeconds, 5*60*(2414.016/1000),1);
close(r.vo2,3.5+(483/(r.testTimeSeconds/60)));

reset('Corrida 1,5 milha');
elements['cardio-speed'].value='12';
r=context.cardioEstimate();
assert.ok(r,'1.5 mile should calculate from speed');
close(r.averageSpeedKmh,12);

reset('Corrida 1,5 milha');
elements['cardio-time-min'].value='12';
elements['cardio-pace'].value='6:00';
assert.equal(context.cardioEstimate(),null,'conflicting time and pace must be rejected');

console.log('OK: 8 cardio estimation scenarios passed');
