// Screenshots of the Groups chart, the Funders chart and every Analysis card, for the link-preview pictures
// that build-social-pages.py makes. Run from the repo root:  node build-social-shots.js OUTDIR
// Needs playwright-core and its Chromium; set PLAYWRIGHT_CORE to the module path if it is not resolvable.
const path = require('path'), fs = require('fs'), http = require('http');
const { chromium } = require(process.env.PLAYWRIGHT_CORE || 'playwright-core');
const OUT = process.argv[2] || 'shots';
const ROOT = path.resolve('public');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.json': 'application/json', '.woff2': 'font/woff2' };

const serve = () => new Promise((res) => {
  const s = http.createServer((req, rsp) => {
    let p = decodeURIComponent(req.url.split('?')[0]); if (p.endsWith('/')) p += 'index.html';
    const f = path.join(ROOT, p);
    if (!f.startsWith(ROOT) || !fs.existsSync(f)) { rsp.writeHead(404); rsp.end(); return; }
    rsp.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(rsp);
  });
  s.listen(0, '127.0.0.1', () => res(s));
});
const slug = (t) => t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 48);
const HIDE = '.shr-open, .shr-menu, .f-filters, .acc-h::before { display: none !important; } #ax article.card::after, .opt::after { display: none !important; }';

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const srv = await serve(), base = 'http://127.0.0.1:' + srv.address().port + '/';
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 1000 }, deviceScaleFactor: 2, colorScheme: 'dark' });
  const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
  const shot = async (hash, sel, name) => {
    await p.goto('about:blank'); await p.goto(base + hash, { waitUntil: 'load' }); await p.waitForTimeout(400); await p.addStyleTag({ content: HIDE }); await p.waitForTimeout(1500);
    const el = await p.$(sel); if (!el) { console.log('missing', sel); return; }
    await el.screenshot({ path: path.join(OUT, name + '.png') }); console.log('shot', name);
  };
  await shot('#unions', '#opt-un svg#un', 'groups');
  await shot('#funding?where=all', '#opt-f svg#ft', 'funders');
  await p.goto('about:blank'); await p.goto(base + '#analysis', { waitUntil: 'load' }); await p.waitForTimeout(400); await p.addStyleTag({ content: HIDE }); await p.waitForTimeout(1200);
  // open every folded section so every card is laid out
  await p.evaluate(() => document.querySelectorAll('#ax .acc-h:not(.open)').forEach((h) => h.click()));
  await p.waitForTimeout(1200);
  const cards = await p.$$('#ax article.card');
  const meta = [];
  for (const c of cards) {
    const t = (await c.$eval('h3', (h) => h.textContent.trim()).catch(() => '')); if (!t) continue;
    const id = slug(t); await c.scrollIntoViewIfNeeded(); await p.waitForTimeout(150);
    await c.screenshot({ path: path.join(OUT, 'a-' + id + '.png') }); meta.push({ id, title: t, q: await c.$eval('.q', (e) => e.textContent.trim()).catch(() => '') });
  }
  fs.writeFileSync(path.join(OUT, 'analysis-cards.json'), JSON.stringify(meta, null, 1));
  console.log('cards', meta.length, 'page errors', errs.length, errs.slice(0, 3));
  await b.close(); srv.close();
})();
