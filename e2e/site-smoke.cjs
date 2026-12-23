const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const base = process.env.BASE_URL || 'https://meditrue360-dev-preview.pages.dev';
const pages = [
  ['/', /Meditrue 360/i],
  ['/trials-v2.html', /Trials Desk V2/i],
  ['/trials.html', /Clinical Evidence Desk/i],
  ['/clinic.html', /OB\/GYN|Workstation/i],
  ['/connections.html', /Research Connection Map/i],
  ['/disease.html', /Disease Research Intelligence/i],
  ['/molecule.html', /Molecular Research Intelligence/i],
  ['/pico.html', /PICO Research Builder/i]
];
(async () => {
  const browser = await chromium.launch({headless:true});
  const failures = [];
  try {
    const page = await browser.newPage({ viewport: { width: 1365, height: 900 } });
    page.setDefaultTimeout(12000);
    page.on('pageerror', e => failures.push('pageerror @ '+page.url()+': '+(e.stack||e.message)));
    page.on('response', r => { if (r.url().includes('meditrue360-trials-dev.wani-vijay.workers.dev')) console.log('WORKER RESPONSE '+r.request().method()+' '+r.status()+' '+r.url()+' ACAO='+String(r.headers()['access-control-allow-origin']||'')); });
    page.on('requestfailed', r => { if (r.url().includes('meditrue360-trials-dev.wani-vijay.workers.dev')) failures.push('worker request failed: '+r.request().method()+' '+r.url()+' '+(r.failure()?.errorText||'')+' headers='+JSON.stringify(r.headers())); });
    for (const [path, title] of pages) {
      const response = await page.goto(base+path, {waitUntil:'domcontentloaded'});
      assert(response && response.status()===200, path+' HTTP status '+(response&&response.status()));
      await page.locator('body').waitFor();
      assert(title.test(await page.title()), path+' unexpected title: '+await page.title());
      assert((await page.locator('body').innerText()).trim().length>80, path+' empty body');
      console.log('PASS page '+path);
    }
    await page.goto(base+'/trials-v2.html', {waitUntil:'domcontentloaded'});
    assert(await page.locator('#q').count(), 'Trials Desk search input missing');
    assert(await page.locator('#searchBtn').count(), 'Trials Desk search button missing');
    await page.locator('#q').fill('PCOS');
    await page.locator('#searchBtn').click();
    await page.waitForTimeout(1500);
    console.log('PASS Trials Desk search interaction fired');
    await page.goto(base+'/disease.html', {waitUntil:'domcontentloaded'});
    await page.locator('#query').fill('PCOS');
    await page.locator('#searchBtn').click();
    await page.waitForTimeout(500);
    console.log('PASS disease search interaction fired');
    await page.goto(base+'/molecule.html', {waitUntil:'domcontentloaded'});
    await page.locator('#query').fill('CoQ10');
    await page.locator('#searchBtn').click();
    await page.waitForTimeout(500);
    console.log('PASS molecule search interaction fired');
    await page.goto(base+'/clinic.html', {waitUntil:'domcontentloaded'});
    assert(await page.locator('#hcg1').count(), 'Clinic hCG calculator input missing');
    assert(await page.locator('#semVol').count(), 'Clinic semen calculator input missing');
    await page.goto(base+'/pico.html', {waitUntil:'domcontentloaded'});
    assert(await page.locator('#topic').count(), 'PICO topic input missing');
    if (failures.length) throw new Error(failures.join('\n'));
    console.log('E2E RESULT: PASS');
  } finally { await browser.close(); }
})().catch(e => { console.error('E2E RESULT: FAIL',e); process.exit(1); });