const {JSDOM} = require('jsdom'); const fs = require('fs');
let html = fs.readFileSync('live.html', 'utf8');
const d3src = fs.readFileSync(__dirname + '/node_modules/d3/dist/d3.min.js', 'utf8');
html = html.replace(/<script src="[^"]*d3[^"]*"><\/script>/, () => '<script>' + d3src.replace(/<\/script>/g, '<\\/script>') + '</script>');
const errors = [];
const hash = process.argv[2] || '';
const dom = new JSDOM(html, {runScripts: 'dangerously', url: 'https://abundancedonors.org/' + hash, pretendToBeVisual: true,
  beforeParse(w) { w.addEventListener('error', (e) => errors.push(String(e.message || e.error))); w.matchMedia = w.matchMedia || (() => ({matches: false, addEventListener() {}})); w.scrollTo = () => {}; w.Element.prototype.scrollIntoView = () => {}; }});
const w = dom.window, d = w.document;
setTimeout(() => {
  const out = {errors};
  const click = (el) => el.dispatchEvent(new w.MouseEvent('click', {bubbles: true}));
  try {
    out.tabs = [...d.querySelectorAll('.tabs button')].map((b) => b.textContent + ':' + b.getAttribute('aria-selected'));
    click(d.getElementById('tab-unions'));
    out.groups = {tiles: d.querySelectorAll('#b g.org').length, zones: [...d.querySelectorAll('#b text.zone')].map((t) => t.textContent), btn: !!d.getElementById('b-ca')};
    click(d.getElementById('b-ca'));
    out.groupsCA = {tiles: [...d.querySelectorAll('#b g.org')].map((g) => g.__data__.data.name), pressed: d.getElementById('b-ca').getAttribute('aria-pressed'), hash: w.location.hash};
    click(d.getElementById('b-ca')); out.groupsBack = d.querySelectorAll('#b g.org').length;
    const sb = (n) => d.querySelector('#b-filters .side[data-side="' + n + '"]');
    click(sb('Supports')); out.groupsFor = {n: d.querySelectorAll('#b g.org').length, zones: [...d.querySelectorAll('#b text.zone')].map((t) => t.textContent), hash: w.location.hash};
    click(sb('Opposes')); out.groupsAgainst = d.querySelectorAll('#b g.org').length; click(d.getElementById('b-ca')); out.groupsAgainstCA = {n: d.querySelectorAll('#b g.org').length, hash: w.location.hash}; click(d.getElementById('b-ca')); click(sb('Opposes')); out.groupsReset = d.querySelectorAll('#b g.org').length;
    click(d.getElementById('tab-funders'));
    const snap = () => ({chips: [...d.querySelectorAll('#f-filters button')].map((b) => b.textContent + ':' + b.getAttribute('aria-pressed')), tiles: d.querySelectorAll('#ft g.fund').length, zones: [...d.querySelectorAll('#ft text.zone')].map((t) => t.textContent), unnamed: [...d.querySelectorAll('#ft g.fund')].filter((g) => !g.querySelector('text.lab')).length, other: [...d.querySelectorAll('#ft g.fund')].filter((g) => g.__data__.r.other).map((g) => g.__data__.k + ':' + g.__data__.r.members.length + ':' + (g.querySelector('text.lab') ? g.querySelector('text.lab').textContent : 'NO LABEL')), hash: w.location.hash});
    out.fundCA = snap();
    click(d.getElementById('f-living')); out.fundCAliving = Object.assign(snap(), {names: [...d.querySelectorAll('#ft g.fund')].map((g) => g.__data__.r.name)}); click(d.getElementById('f-living'));
    click(d.querySelector('#f-filters [data-w=sf]')); out.fundSF = snap();
    click(d.querySelector('#f-filters [data-w=sf]')); out.fundAll = snap();
    click(d.querySelector('#f-filters [data-w=ca]'));
    out.both = [...d.querySelectorAll('#ft g.fund')].filter((g) => g.__data__.k === 'both').map((g) => g.__data__.r.name.slice(0, 22) + ' > ' + [...g.querySelectorAll('text.sub')].map((t) => t.textContent).join(' | '));
  } catch (e) { out.thrown = String(e.stack || e).slice(0, 600); }
  console.log(JSON.stringify(out, null, 1)); process.exit(0);
}, 1500);
