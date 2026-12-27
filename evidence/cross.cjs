// Called by check.py with its loopback server and a matching Playwright install.
const { firefox, webkit } = require('playwright-core');
const assert = require('node:assert/strict');
const path = require('node:path');

async function check(engine, url) {
  const browser = await engine.launch({
    headless: true,
    ...(engine === firefox && { firefoxUserPrefs: { 'webgl.force-enabled': true } }),
  });
  try {
    const errors = [];
    const page = await browser.newPage({ viewport: { width: 1366, height: 768 }, reducedMotion: 'reduce' });
    page.setDefaultTimeout(12000);
    page.on('pageerror', e => errors.push(e.message));
    page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    page.on('response', r => { if (r.status() >= 400) errors.push(r.url()); });
    await page.goto(url);
    await page.waitForSelector('#scene[data-settled]');
    await page.click('#desk');
    await page.click('#library li:nth-child(4) a');
    await page.waitForSelector('#repo[href*="FihSpot"]');
    const screens = [];
    for (const [width, height] of [[1366, 768], [390, 844]]) {
      await page.setViewportSize({ width, height });
      await page.waitForFunction(w => {
        const rect = work.getBoundingClientRect();
        return scene.hasAttribute('data-settled') && innerWidth === w &&
          library.inert === (w === 390) && rect.left >= 0 && rect.right <= w &&
          rect.top >= 0 && rect.bottom <= innerHeight && rect.width > w * .38;
      }, width).catch(async error => {
        console.error(await page.evaluate(() => ({
          width: innerWidth, height: innerHeight, inert: library.inert,
          settled: scene.hasAttribute('data-settled'), bounds: work.getBoundingClientRect().toJSON(),
        })));
        throw error;
      });
      assert.equal(await page.evaluate(() => work.scrollHeight - work.clientHeight), 0);
      screens.push(await page.evaluate(() => ({
        width: innerWidth, height: innerHeight, mode: work.style.transform.split('(')[0],
        back: document.querySelector('#back').hash,
      })));
      await page.screenshot({ path: path.join(__dirname, 'browser', `${engine.name()}-${width}.jpg`), quality: 91 });
    }
    await page.click('#back');
    await page.click('#library li:first-child a');
    await page.waitForSelector('#demo[href*="lampkey"]');
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({ version: browser.version(), screens, selection: ['FihSpot', 'Lampkey'], errors }));
  } finally {
    await browser.close();
  }
}

check(process.argv[2] === 'firefox' ? firefox : webkit, process.argv[3]).catch(e => {
  console.error(e);
  process.exitCode = 1;
});
