const {JSDOM} = require('jsdom'); const fs = require('fs');
let html = fs.readFileSync('live.html', 'utf8');
const d3src = fs.readFileSync(__dirname + '/node_modules/d3/dist/d3.min.js', 'utf8');
html = html.replace(/<script src="[^"]*d3[^"]*"><\/script>/, () => '<script>' + d3src.replace(/<\/script>/g, '<\\/script>') + '</script>');
const WIDTH = +(process.argv[2] || 390), errors = [];
const dom = new JSDOM(html, {runScripts: 'dangerously', url: 'https://abundancedonors.org/', pretendToBeVisual: true,
  beforeParse(w) { Object.defineProperty(w, 'innerWidth', {value: WIDTH, configurable: true}); w.matchMedia = (q) => ({matches: /hover: none/.test(q), addEventListener() {}}); w.scrollTo = () => {}; w.Element.prototype.scrollIntoView = () => {}; w.addEventListener('error', (e) => errors.push(String(e.message))); }});
const w = dom.window, d = w.document;
setTimeout(() => {
  const click = (el) => el.dispatchEvent(new w.MouseEvent('click', {bubbles: true}));
  const q = (a, p) => [...a].sort((x, y) => x - y)[Math.floor((a.length - 1) * p)];
  const out = {width: WIDTH, errors};
  const tm = (sel, tile) => { const svg = d.querySelector(sel), vb = svg.getAttribute('viewBox').split(' ').map(Number), gs = [...svg.querySelectorAll(tile)];
    const sides = gs.map((g) => { const r = g.querySelector('rect.o'); return Math.min(+r.getAttribute('width'), +r.getAttribute('height')); });
    const fonts = gs.map((g) => { const t = g.querySelector('text.lab'); return t ? parseFloat(t.style.fontSize) : 0; });
    return {viewBox: vb[2] + 'x' + vb[3], tiles: gs.length, unnamed: fonts.filter((f) => !f).length, minSide: Math.round(q(sides, 0)), medianSide: Math.round(q(sides, 0.5)), under44: sides.filter((x) => x < 44).length, minFont: q(fonts.filter(Boolean), 0), zones: [...svg.querySelectorAll('text.zone')].map((t) => t.textContent + '@y' + Math.round(t.getAttribute('y')))}; };
  try {
    const dv = d.querySelector('#d'); out.congress = {viewBox: dv.getAttribute('viewBox'), seats: dv.querySelectorAll('g.seat').length, facePx: 2 * +dv.querySelector('g.seat circle').getAttribute('r'), labels: [...dv.querySelectorAll('text.zone')].map((t) => t.textContent)};
    const xs = [...dv.querySelectorAll('g.seat')].map((g) => +g.getAttribute('transform').match(/translate\(([\d.]+)/)[1]); out.congress.xRange = [Math.round(Math.min(...xs)), Math.round(Math.max(...xs))];
    click(d.getElementById('tab-unions')); out.groups = tm('#b', 'g.org');
    click(d.getElementById('b-ca')); out.groupsCA = tm('#b', 'g.org'); click(d.getElementById('b-ca'));
    click(d.getElementById('tab-funders')); out.fundCA = tm('#ft', 'g.fund');
    click(d.querySelector('#f-filters [data-w=ca]')); out.fundAll = tm('#ft', 'g.fund'); click(d.querySelector('#f-filters [data-w=ca]'));
    const t = [...d.querySelectorAll('#ft g.fund')].find((g) => !g.__data__.r.other); click(t);
    const det = d.getElementById('f-detail'); const sl = det.querySelector('svg.pie path.sl'); click(sl);
    out.funderCard = {open: !det.hidden, sheet: det.classList.contains('sheet'), slices: det.querySelectorAll('svg.pie path.sl').length, tapShows: det.querySelector('.pie-src').textContent.slice(0, 70)};
  } catch (e) { out.thrown = String(e.stack || e).slice(0, 500); }
  console.log(JSON.stringify(out, null, 1)); process.exit(0);
}, 1500);
