/* Draws the Journal's sharing images, 1200 x 630. Called by tools/journal.py, which sends the list on standard input. */
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), os = require('os');
const root = path.resolve(__dirname, '..');
const jobs = JSON.parse(fs.readFileSync(0, 'utf8'));
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
const mark = '<svg viewBox="273 226 534 628"><circle cx="540" cy="351.6" r="94.1" fill="none" stroke="#17161A" stroke-width="62.7"/><path d="M423.4 456.7A156.9 156.9 0 0 0 524.3 507.7V602.6L398.8 853.8H273.2Z" fill="#17161A"/><path d="M656.6 456.7A156.9 156.9 0 0 1 555.7 507.7V602.6L681.2 853.8H806.8Z" fill="#096B7D"/></svg>';
const html = (j) => `<!DOCTYPE html><meta charset="utf-8"><base href="file://${root}/"><style>
@font-face{font-family:F;src:url(fonts/fraunces-normal.woff2);font-weight:300 400}
@font-face{font-family:F;font-style:italic;src:url(fonts/fraunces-italic.woff2);font-weight:300 400}
@font-face{font-family:M;src:url(fonts/ibm-plex-mono.woff2)}
*{margin:0;box-sizing:border-box}body{width:1200px;height:630px;background:#F4F1EA;color:#17161A;position:relative;overflow:hidden}
.w{position:absolute;left:66px;top:50px;display:flex;align-items:center;gap:14px;font:17px M;letter-spacing:.2em;text-transform:uppercase}.w svg{height:46px}
.t{position:absolute;left:66px;top:138px;width:590px;height:390px;display:flex;flex-direction:column;justify-content:center}
.l{font:15px M;letter-spacing:.1em;text-transform:uppercase;color:#625D54;margin-bottom:22px}
h1{font:300 66px/1.03 F;letter-spacing:-.032em;font-variation-settings:"opsz" 144;text-wrap:balance}h1 em{color:#0B6574}
.u{position:absolute;left:66px;bottom:50px;font:19px M;color:#625D54}
/* The whole instrument is shown: every plate keeps its drawing inside the middle 1300 of 1600. */
.d{position:absolute;right:66px;top:64px;font:17px M;color:#625D54}
/* Short titles are set larger, to stay readable in a phone's feed. The plate ends 40px from the edge, so a 16:9 crop keeps it whole. */
img{position:absolute;width:800px;left:508px;top:90px;-webkit-mask:linear-gradient(90deg,transparent 14%,#000 19%)}
</style><img src="images/journal/${j.plate}.svg"><div class="w">${mark}Agent Operator</div>${j.date ? `<p class="d">${esc(j.date)}</p>` : ''}<div class="t"><p class="l">${esc(j.label)}</p><h1>${esc(j.title).replace(/\*(.+?)\*/g, '<em>$1</em>')}</h1></div><p class="u">${esc(j.url)}</p>`;
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
  const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'cards-')), 'card.html');
  for (const j of jobs) {
    fs.writeFileSync(tmp, html(j));
    await page.goto('file://' + tmp);
    await page.evaluate(async () => {
      await document.fonts.ready;
      const h = document.querySelector('h1'), box = document.querySelector('.t'); let s = h.textContent.length <= 40 ? 84 : 66;
      h.style.fontSize = s + 'px';
      while (s > 40 && box.scrollHeight > box.clientHeight) h.style.fontSize = --s + 'px';
    });
    await page.screenshot({ path: j.out });
    console.log(path.basename(j.out));
  }
  await browser.close();
})().catch((e) => { console.error(e.message); process.exit(1); });
