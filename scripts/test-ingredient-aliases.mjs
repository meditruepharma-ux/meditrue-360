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

// Expanded regression matrix spans supplements, probiotic strain names and generic/brand medicines.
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
  ['levocarnitine', 'L-carnitine'],
  ['tadalafil', 'Cialis'],
  ['Cialis', 'tadalafil'],
  ['sildenafil', 'Viagra'],
  ['Viagra', 'sildenafil'],
  ['prednisolone', 'prednisone'],
  ['prednisone', 'prednisolone'],
  ['letrozole', 'aromatase inhibitor'],
  ['clomifene', 'clomiphene'],
  ['dydrogesterone', 'progesterone'],
  ['levothyroxine', 'thyroxine'],
  ['L. reuteri', 'Lactobacillus reuteri'],
  ['Lactiplantibacillus plantarum', 'Lactobacillus plantarum'],
  ['alpha-lipoic acid', 'thioctic acid'],
  ['Quatrefolic', '5-MTHF'],
  ['folinic acid', 'leucovorin'],
  ['DHA', 'docosahexaenoic acid'],
  ['EPA', 'eicosapentaenoic acid'],
  ['astaxanthin', 'astaxanthin'],
  ['ergothioneine', 'L-ergothioneine'],
  ['spermidine', 'polyamine'],
  ['berberine', 'berberine'],
  ['curcumin', 'turmeric'],
  ['resveratrol', 'trans-resveratrol'],
  ['metformin', 'metformin'],
  ['aspirin', 'aspirin'],
  ['enoxaparin', 'heparin'],
  ['cabergoline', 'cabergoline'],
  ['bromocriptine', 'bromocriptine'],
  ['ganirelix', 'GnRH antagonist'],
  ['cetrorelix', 'GnRH antagonist'],
  ['leuprolide', 'GnRH agonist'],
  ['triptorelin', 'GnRH agonist'],
  ['dienogest', 'dienogest'],
  ['tranexamic acid', 'tranexamic acid'],
  ['misoprostol', 'misoprostol'],
  ['mifepristone', 'mifepristone'],
  ['oxytocin', 'oxytocin'],
  ['atosiban', 'atosiban'],
  ['fluconazole', 'fluconazole'],
  ['metronidazole', 'metronidazole'],
  ['azithromycin', 'azithromycin'],
  ['doxycycline', 'doxycycline'],
  ['acyclovir', 'acyclovir'],
  ['tadalafil', 'PDE5 inhibitor'],
  ['sildenafil', 'PDE5 inhibitor'],
  ['prednisolone', 'corticosteroid']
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

// Exercise the exact reproductive-scope helper used by the main Trials Desk.
const scopeStart = source.indexOf('const REPRODUCTIVE_SCOPE_REGEX =');
const scopeEnd = source.indexOf('const NOISE_EXCLUDE_REGEX', scopeStart);
const matchStart = source.indexOf('function isReproductiveScopeMatch(item)');
const matchEnd = source.indexOf('function isPregnancyIngredientContextMatch', matchStart);
assert.ok(scopeStart >= 0 && scopeEnd > scopeStart && matchStart >= 0 && matchEnd > matchStart,
  'Reproductive-scope helper and regex declarations must exist');
const scopeContext = vm.createContext({});
vm.runInContext(
  source.slice(scopeStart, scopeEnd) + String.fromCharCode(10) +
  source.slice(matchStart, matchEnd) + String.fromCharCode(10) + 'this.__scope = isReproductiveScopeMatch;',
  scopeContext
);
const scopeCases = [
  [{title:'Melatonin supplementation in pregnant women'}, true],
  [{title:'Melatonin for sleep in adults', eligibility:'Pregnancy is an exclusion criterion'}, false],
  [{title:'Dexamethasone bioequivalence in healthy volunteers', fullAbstract:'Pregnant women were excluded from this study.'}, false],
  [{title:'Hip endoprosthesis implantation', fullAbstract:'Implantation of the hip prosthesis was assessed.'}, false],
  [{title:'Hylase testicular hyaluronidase in wound healing', condition:'Healthy volunteers'}, false],
  [{title:'General nutrition study', shortAbstract:'Pregnant women with iron deficiency were enrolled and maternal outcomes were recorded.'}, true],
  [{title:'Generic clinical study', outcomes:'Live birth rate'}, true],
  [{title:'Embryo transfer protocol comparison'}, true],
  [{title:'Unrelated trial', topic:'DRKS Reproductive Health Trials', condition:'Healthy volunteers'}, false]
];
for (const [record, expected] of scopeCases) {
  const actual = scopeContext.__scope(record);
  assert.equal(actual, expected, 'Reproductive-scope mismatch for: ' + record.title);
}

console.log(JSON.stringify({
  status:'PASS',
  aliasGroups:aliases.length,
  regexesCompiled:aliases.length,
  probeCases:probes.length,
  reproductiveContextCases:9
}, null, 2));
