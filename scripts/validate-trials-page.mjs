import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';

const html = fs.readFileSync('trials-v2.html', 'utf8');
const manifest = JSON.parse(fs.readFileSync('manifest.webmanifest', 'utf8'));
const icon = fs.readFileSync('assets/meditrue-icon.svg', 'utf8');
const sw = fs.readFileSync('sw.js', 'utf8');

const inline = html.match(/<script>([\\s\\S]*?)<\\/script>/);
assert.ok(inline, 'Trials Desk inline script exists');
new vm.Script(inline[1], { filename: 'trials-v2.inline.js' });

assert.equal(manifest.name, 'Meditrue 360 Clinical Evidence Desk');
assert.equal(manifest.start_url, './index.html');
assert.ok(manifest.icons.some(item => item.src === './assets/meditrue-icon.svg'));
assert.match(icon, /<svg[\\s>]/);
assert.match(fs.readFileSync('index.html', 'utf8'), /rel="manifest"/);
assert.match(html, /rel="manifest"/);
assert.match(html, /register\\('\.\\/sw\\.js'\\)/);
assert.match(sw, /Deliberately no fetch handler/);
assert.doesNotMatch(sw, /cache\\.put\\(/, 'clinical/API responses must not be cached');

const classifierText = html.match(/function classifySpecialty\\(x\\)\\{[\\s\\S]*?\\n\\}/)?.[0];
assert.ok(classifierText, 'specialty classifier exists');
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

assert.match(html, /function renderAnalytics\\(/);
assert.match(html, /function renderEligibilityChecklist\\(/);
assert.match(html, /id="changeAlerts"/);
assert.match(html, /PICO 4\\/4 reported/);
assert.match(html, /Compare up to five trials/);
console.log('Meditrue 360 Trials Desk validation passed.');
