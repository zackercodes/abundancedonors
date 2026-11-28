const {JSDOM} = require('jsdom'); const fs = require('fs');
let html = fs.readFileSync('live.html', 'utf8');
const d3src = fs.readFileSync(__dirname + '/node_modules/d3/dist/d3.min.js', 'utf8');
html = html.replace(/<script src="[^"]*d3[^"]*"><\/script>/, () => '<script>' + d3src.replace(/<\/script>/g, '<\\/script>') + '</script>');
const run = (hash) => new Promise((res) => {
  const errors = [];
  const dom = new JSDOM(html, {runScripts: 'dangerously', url: 'https://abundancedonors.org/' + hash, pretendToBeVisual: true,
    beforeParse(w) { w.addEventListener('error', (e) => errors.push(String(e.message || e.error))); w.matchMedia = w.matchMedia || (() => ({matches: false, addEventListener() {}})); w.scrollTo = () => {}; w.Element.prototype.scrollIntoView = () => {}; w.fetch = undefined; }});
  const w = dom.window, d = w.document;
  setTimeout(() => {
    const logo = d.querySelector('.cd-home');
    const ev = new w.MouseEvent('click', {bubbles: true, cancelable: true}); logo.dispatchEvent(ev);
    const sel = [...d.querySelectorAll('.tabs button')].find((b) => b.getAttribute('aria-selected') === 'true').textContent;
    const r = {from: hash || '/', tab: sel, title: d.getElementById('d-title').textContent, seats: d.querySelectorAll('#d g.seat').length, housePressed: d.querySelector('#d-filters button[data-v="house"]').getAttribute('aria-pressed'), hash: w.location.hash, prevented: ev.defaultPrevented, congressShown: !d.getElementById('opt-d').hidden, href: logo.getAttribute('href'), errors};
    r.pass = r.tab === 'Congress' && r.congressShown && r.housePressed === 'true' && r.hash === '#congress?view=house' && r.seats > 400 && r.prevented && !errors.length;
    w.close(); res(r);
  }, 600);
});
(async () => { let ok = true; for (const h of ['', '#funding', '#unions', '#analysis', '#congress?state=TX', '#congress?view=senate']) { const r = await run(h); ok = ok && r.pass; console.log(JSON.stringify(r)); } console.log(ok ? 'PASS' : 'FAIL'); process.exit(ok ? 0 : 1); })();
