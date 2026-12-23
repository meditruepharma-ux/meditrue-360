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
    page.on('requestfailed', r => { if (r.url().includes('meditrue360-trials-dev.wani-vijay.workers.dev')) failures.push('worker request failed: '+r.method()+' '+r.url()+' '+(r.failure()?.errorText||'')+' headers='+JSON.stringify(r.headers())); });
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

    // Verify the deployed, licensed DRKS reproductive snapshot is actually served
    // to clinicians, not merely present in the GitHub repository.
    await page.goto(base+'/trials.html', {waitUntil:'domcontentloaded'});
    const drks = await page.evaluate(async () => {
      const response = await fetch('./data/drks-reproductive.json');
      if (!response.ok) return {status:response.status};
      const data = await response.json();
      const metaResponse = await fetch('./data/drks-reproductive.json.gz.meta.json');
      const meta = metaResponse.ok ? await metaResponse.json() : {};
      return {status:response.status, count:data.records?.length||0,
        declared:data.reproductiveRecords, downloadedAt:data.downloadedAt,
        attribution:data.attribution, licenceNote:data.licenceNote, firstUrl:data.records?.[0]?.url||'',
        metaStatus:metaResponse.status, metaCount:meta.reproductiveRecords, metaSha:meta.gzipSha256};
    });
    assert.equal(drks.status, 200, 'Deployed DRKS snapshot is not reachable');
    assert.ok(drks.count >= 400 && drks.count === drks.declared && drks.metaStatus === 200 && drks.count === drks.metaCount && !!drks.metaSha,
      'Deployed DRKS JSON and compressed-asset metadata do not match; received '+drks.count);
    assert.ok(String(drks.licenceNote||'').includes('CC BY 4.0') && String(drks.attribution||'').includes('DRKS'), 'DRKS attribution/licence disclosure missing');
    assert.ok(String(drks.firstUrl||'').startsWith('https://drks.de/'), 'DRKS original-record link missing');
    console.log('PASS deployed DRKS reproductive snapshot '+drks.count+' records');

    // Ensure the restored physician-facing briefing and registry-detail views remain present.
    await page.goto(base+'/trials-v2.html', {waitUntil:'domcontentloaded'});
    assert(await page.locator('#briefTab').count(), 'Doctor Briefing tab missing');
    assert(await page.locator('#fullTab').count(), 'Full Registry Details tab missing');
    console.log('PASS Doctor Briefing and Full Registry Details tabs');

    // Check the configured ReproLens AI Worker from the allowed development-site origin.
    await page.goto(base+'/trials.html', {waitUntil:'domcontentloaded'});
    const ai = await page.evaluate(async () => {
      try {
        const response = await fetch('https://reprolens-evidence.wani-vijay.workers.dev', {
          method:'POST', headers:{'Content-Type':'application/json'},
          body:JSON.stringify({question:'In one short sentence, explain what a randomized controlled trial is.',evidence:[],history:[]})
        });
        const data = await response.json().catch(()=>({}));
        return {status:response.status,ok:response.ok,hasAnswer:typeof data.answer==='string'&&data.answer.trim().length>20,
          error:data.error||''};
      } catch (error) { return {status:0,ok:false,hasAnswer:false,error:String(error)}; }
    });
    assert.ok(ai.ok && ai.hasAnswer, 'ReproLens AI Worker failed: '+JSON.stringify(ai));
    console.log('PASS ReproLens AI Worker response');

    if (failures.length) throw new Error(failures.join('\n'));
    console.log('E2E RESULT: PASS');
  } finally { await browser.close(); }
})().catch(e => { console.error('E2E RESULT: FAIL',e); process.exit(1); });