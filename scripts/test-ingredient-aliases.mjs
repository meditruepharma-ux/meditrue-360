import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';

const source = fs.readFileSync(new URL('../trials.html', import.meta.url), 'utf8');
const start = source.indexOf('const COMPOUND_ALIASES = [');
assert.notEqual(start, -1, 'COMPOUND_ALIASES declaration must exist');
const arrayStart = source.indexOf('[', start);
const arrayEnd = source.indexOf('\n  ];', arrayStart);
assert.notEqual(arrayEnd, -1, 'COMPOUND_ALIASES array must close');
const literal = source.slice(arrayStart, arrayEnd + 4);
const aliases = vm.runInNewContext(literal);
assert.ok(Array.isArray(aliases) && aliases.length >= 500, 'Expected broad ingredient alias library (500+ groups)');

let invalid = [];
let empty = [];
for (const [i, entry] of aliases.entries()) {
  if (Object.prototype.toString.call(entry.rx) !== '[object RegExp]' || typeof entry.rx.test !== 'function') invalid.push({i, issue:'invalid regex'});
  if (!Array.isArray(entry.terms) || entry.terms.length < 1 || entry.terms.some(x => typeof x !== 'string' || !x.trim())) empty.push(i);
}
assert.deepEqual(invalid, [], 'All ingredient alias regular expressions must compile');
assert.deepEqual(empty, [], 'Every alias group must include at least one non-empty search term');

const probes = [
  ['PQQ', 'pyrroloquinoline quinone'],
  ['methoxatin', 'pyrroloquinoline quinone'],
  ['ubiquinol', 'CoQ10'],
  ['ubidecarenone', 'CoQ10'],
  ['NAC', 'N-acetylcysteine'],
  ['acetylcysteine', 'NAC'],
  ['DHA', 'docosahexaenoic acid'],
  ['EPA', 'eicosapentaenoic acid'],
  ['5-MTHF', 'Quatrefolic'],
  ['levomefolate', '5-MTHF'],
  ['cholecalciferol', 'vitamin D'],
  ['D-chiro-inositol', 'myo-inositol'],
  ['levocarnitine', 'L-carnitine']
];
for (const [query, expected] of probes) {
  const groups = aliases.filter(entry => entry.rx.test(query));
  assert.ok(groups.length > 0, 'No alias group matched: ' + query);
  assert.ok(groups.some(entry => entry.terms.join(' ').toLowerCase().includes(expected.toLowerCase())),
    'Alias group for ' + query + ' does not expand to ' + expected);
}

const reproductiveGate = source.match(/const REPRODUCTIVE_SCOPE_REGEX = (\/.*\/[a-z]*);/);
assert.ok(reproductiveGate, 'Full reproductive-health relevance regex must exist');
const reproductiveRx = vm.runInNewContext(reproductiveGate[1]);
for (const term of ['pregnant women','antenatal care','PCOS','IVF embryo transfer','male infertility','sperm quality','semen analysis','varicocele','endometriosis']) {
  assert.ok(reproductiveRx.test(term), 'Reproductive-health context matcher missed: ' + term);
}

console.log(JSON.stringify({
  status:'PASS',
  aliasGroups:aliases.length,
  regexesCompiled:aliases.length,
  probeCases:probes.length,
  reproductiveContextCases:9
}, null, 2));
