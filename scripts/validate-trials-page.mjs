import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';

const html = fs.readFileSync('trials-v2.html', 'utf8');
const manifest = JSON.parse(fs.readFileSync('manifest.webmanifest', 'utf8'));
const icon = fs.readFileSync('assets/meditrue-icon.svg', 'utf8');
const sw = fs.readFileSync('sw.js', 'utf8');

const scriptStart = html.indexOf('<script>');
assert.notEqual(scriptStart, -1, 'Trials Desk inline script exists');
const codeStart = scriptStart + '<script>'.length;
const codeEnd = html.indexOf('</script>', codeStart);
assert.notEqual(codeEnd, -1, 'Trials Desk inline script closes');
new vm.Script(html.slice(codeStart, codeEnd), { filename: 'trials-v2.inline.js' });

assert.equal(manifest.name, 'Meditrue 360 Clinical Evidence Desk');
assert.equal(manifest.start_url, './index.html');
assert.ok(manifest.icons.some(item => item.src === './assets/meditrue-icon.svg'));
assert.ok(icon.startsWith('<svg'));
assert.ok(fs.readFileSync('index.html', 'utf8').includes('rel="manifest"'));
assert.ok(html.includes('rel="manifest"'));
assert.ok(html.includes("register('./sw.js')"));
assert.ok(sw.includes('Deliberately no fetch handler'));
assert.ok(!sw.includes('cache.put('), 'clinical/API responses must not be cached');

const lineBreak = String.fromCharCode(10);
const classifierStart = html.indexOf('function classifySpecialty(');
const classifierEnd = html.indexOf(lineBreak + 'function classifyEvidenceLevel(', classifierStart);
assert.ok(classifierStart >= 0 && classifierEnd > classifierStart, 'specialty classifier exists');
const classifierText = html.slice(classifierStart, classifierEnd).trim();
const classifySpecialty = vm.runInNewContext('(' + classifierText + ')');
const expected = new Map([
  ['male infertility azoospermia sperm analysis', 'Andrology'],
  ['male reproductive urology erectile dysfunction', 'Urology'],
  ['thyroid dysfunction pregnancy', 'Reproductive Endocrinology'],
  ['hyperprolactinemia infertility', 'Reproductive Endocrinology'],
  ['hypogonadism testosterone deficiency', 'Andrology'],
  ['PCOS insulin resistance', 'Reproductive Endocrinology'],
  ['fetal growth restriction pregnancy', 'Fetal Medicine']
]);
for (const [title, specialty] of expected) {
  assert.equal(classifySpecialty({ title }), specialty, 'classification: ' + title);
}

assert.ok(html.includes('function renderAnalytics('));
assert.ok(html.includes('function renderEligibilityChecklist('));
assert.ok(html.includes('id="changeAlerts"'));
assert.ok(html.includes('PICO 4/4 reported'));
assert.ok(html.includes('Compare up to five trials'));
console.log('Meditrue 360 Trials Desk validation passed.');
