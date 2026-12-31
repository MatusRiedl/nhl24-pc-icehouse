// banner.html -> docs/images/banner.jpg, 2560x1440
const path = require('path'), { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch(), page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 4 / 3 });
  await page.goto('file://' + path.join(__dirname, 'banner.html'));
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: path.join(__dirname, '..', '..', 'docs', 'images', 'banner.jpg'), quality: 92 });
  await browser.close();
})();
