/* Draws the homepage's sharing image, 1200 x 630, from the workflow illustration. Run: node tools/brand-card.js */
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), os = require('os');
const root = path.resolve(__dirname, '..');
const html = `<!DOCTYPE html><meta charset="utf-8"><base href="file://${root}/"><style>
@font-face{font-family:F;src:url(fonts/fraunces-normal.woff2);font-weight:300 400}
@font-face{font-family:F;font-style:italic;src:url(fonts/fraunces-italic.woff2);font-weight:300 400}
@font-face{font-family:M;src:url(fonts/ibm-plex-mono.woff2)}
*{margin:0;box-sizing:border-box}body{width:1200px;height:630px;background:#F4F1EA;color:#17161A;position:relative;overflow:hidden}
img{position:absolute;width:1200px;left:324px;top:-23px}
.w{position:absolute;left:80px;top:60px;display:flex;align-items:center;gap:14px;font:17px M;letter-spacing:.2em;text-transform:uppercase}.w svg{height:44px}
h1{position:absolute;left:78px;top:150px;font:300 104px/1.04 F;letter-spacing:-.035em;font-variation-settings:"opsz" 144;white-space:nowrap}h1 em{color:#0B6574}
p{position:absolute;left:80px;bottom:64px;font:15px M;letter-spacing:.1em;text-transform:uppercase;color:#625D54}
</style><img src="images/agent-operator-workflow-1600.webp">
<div class="w"><svg viewBox="273 226 534 628"><circle cx="540" cy="351.6" r="94.1" fill="none" stroke="#17161A" stroke-width="62.7"/><path d="M423.4 456.7A156.9 156.9 0 0 0 524.3 507.7V602.6L398.8 853.8H273.2Z" fill="#17161A"/><path d="M656.6 456.7A156.9 156.9 0 0 1 555.7 507.7V602.6L681.2 853.8H806.8Z" fill="#096B7D"/></svg>Agent Operator</div>
<h1>Understanding<br>the age of<br>AI <em>agents</em>.</h1><p>www.agentoperator.io</p>`;
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
  const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'card-')), 'card.html');
  fs.writeFileSync(tmp, html);
  await page.goto('file://' + tmp);
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: path.join(root, 'og-agent-operator-home-v3.png') });
  await browser.close();
})().catch((e) => { console.error(e.message); process.exit(1); });
