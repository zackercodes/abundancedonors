// D: Congress, one portrait per member. One State selector (California to start with) plus Full Senate and Full House.
(function () {
  const svg = d3.select('#d'), el = document.getElementById('d-read'), det = document.getElementById('d-detail');
  const titleEl = document.getElementById('d-title'), verdictEl = document.getElementById('d-verdict'), filt = document.getElementById('d-filters'), sel = document.getElementById('d-state');
  const order = {'Opposes': 0, "Don't know": 1, 'Supports': 2};
  const POS = {'Opposes': 'Against BAAJA', 'Supports': 'For BAAJA', "Don't know": "Don't know"};
  const ROLL = 'https://www.senate.gov/legislative/LIS/roll_call_votes/vote1192/vote_119_2_00270.htm';
  const VOTE = {Yea: 'Supports', Nay: 'Opposes'};
  // California keeps its researched record; everyone else comes from the member list and the Senate roll call.
  const ALL = DELEG.map((m) => ({...m, st: 'CA'})).concat(CONGRESS.map((m) => m.d === 'S'
    ? {...m, pos: VOTE[m.v] || "Don't know", basis: (m.v === 'Yea' || m.v === 'Nay' ? 'Voted ' + m.v + ' on final passage' : 'Did not vote on final passage') + ', Senate Roll Call 270, November 19, 2026.', src: ROLL}
    : m.pos ? {...m} : {...m, pos: "Don't know", nr: true, basis: 'The House has not voted on the bill. No public statement by this member was found in a first pass; House members outside California have not been researched one by one.', src: ''}));
  const stName = (st) => ST_NAMES[st] || st;
  const seat = (m) => (m.d === 'S' ? 'Senate, ' + stName(m.st) : m.st + '-' + (+m.d === 0 ? 'AL' : String(m.d).padStart(2, '0')));
  const state = {view: 'ca', all: false, unk: false};
  const q0 = new URLSearchParams(location.hash.startsWith('#congress') ? (location.hash.split('?')[1] || '') : '');
  if (['senate', 'house'].includes(q0.get('view'))) state.view = q0.get('view'); else if (ST_NAMES[(q0.get('state') || '').toUpperCase()]) state.view = 'st:' + q0.get('state').toUpperCase();
  if (state.view === 'st:CA') state.view = 'ca';
  window.CONGRESS_HASH = () => (state.view === 'ca' ? '' : state.view.startsWith('st:') ? '#congress?state=' + state.view.slice(3) : '#congress?view=' + state.view);
  for (const st of Object.keys(ST_NAMES).filter((s) => ALL.some((m) => m.st === s)).sort((a, b) => ST_NAMES[a].localeCompare(ST_NAMES[b]))) { const o = document.createElement('option'); o.value = st; o.textContent = ST_NAMES[st]; sel.append(o); }
  const scope = () => {
    const v = state.view, st = v === 'ca' ? 'CA' : v.startsWith('st:') ? v.slice(3) : null;
    const set = st ? ALL.filter((m) => m.st === st) : ALL.filter((m) => (v === 'senate') === (m.d === 'S'));
    const key = (a, b) => order[a.pos] - order[b.pos] || (st ? 0 : a.st.localeCompare(b.st)) || (+a.d || 0) - (+b.d || 0) || a.name.localeCompare(b.name);
    return {st, set, arc: (st ? set.filter((m) => m.d !== 'S') : set).sort(key), mid: st ? set.filter((m) => m.d === 'S') : []};
  };
  const NOVOTE = new Set(['DC', 'PR', 'GU', 'VI', 'AS', 'MP']);
  const hover = (m) => { el.replaceChildren(); const b = document.createElement('b'); b.textContent = m.name; el.append(b, document.createTextNode(' · ' + seat(m) + ' · ' + m.party + ' · ' + POS[m.pos])); };
  const open = (m, node) => {
    svg.selectAll('g.seat').classed('on', false); d3.select(node).classed('on', true);
    det.replaceChildren();
    let pic;
    if (m.img) { pic = document.createElement('img'); pic.src = 'faces/' + m.img + '.jpg'; pic.alt = 'Portrait of ' + m.name; } else { pic = document.createElement('div'); pic.className = 'noimg'; }
    pic.style.borderColor = COLOR[m.pos];
    const box = document.createElement('div');
    const h = document.createElement('h3'); h.textContent = m.name;
    const meta = document.createElement('div'); meta.className = 'meta'; meta.textContent = seat(m) + ' · ' + m.party;
    const pill = document.createElement('span'); pill.className = 'pill'; pill.style.background = COLOR[m.pos]; pill.textContent = POS[m.pos]; meta.append(pill);
    const basis = document.createElement('p'); basis.textContent = m.basis;
    box.append(h, meta, basis);
    if (/^https?:\/\//.test(m.src)) { const a = document.createElement('a'); a.href = m.src; a.target = '_blank'; a.rel = 'noopener'; a.textContent = 'Open the source'; box.append(a); }
    if (window.SHARE_MEMBER) window.SHARE_MEMBER(box, m, seat(m));
    det.append(pic, box); POP.show(det, node);
  };
  // Seats for n faces on a half circle: the largest face that fits, rows filled in proportion to their length.
  const hemicycle = (n, cx, cy, maxR, Rmax = 20) => {
    if (n === 52) { const rows = [10, 12, 14, 16], radii = [150, 200, 250, 300], seats = []; rows.forEach((k, ri) => { for (let i = 0; i < k; i++) { const t = Math.PI - (i + 0.5) * (Math.PI / k); seats.push({t, x: cx + radii[ri] * Math.cos(t), y: cy - radii[ri] * Math.sin(t)}); } }); return {R: 20, rOut: 300, seats: seats.sort((a, b) => b.t - a.t)}; }
    for (let R = Rmax; R >= 4; R -= 0.5) {
      const pitch = 2 * R + (R >= 14 ? 10 : R >= 9 ? 5 : 3), r0 = Math.max(90, 7.5 * R), radii = [];
      for (let r = r0; r <= maxR + 0.01; r += pitch) radii.push(r);
      // take the fewest inner rows that hold everyone, so a small delegation is not stretched along the outer edge
      let k = 0, cap = 0; while (k < radii.length && cap < n) { cap += Math.floor(Math.PI * radii[k] / pitch); k++; }
      if (cap < n) continue;
      const use = radii.slice(0, k), caps = use.map((r) => Math.floor(Math.PI * r / pitch)), sum = d3.sum(use), cnt = use.map((r, i) => Math.min(caps[i], Math.floor(n * r / sum)));
      let left = n - d3.sum(cnt); for (let i = k - 1; left > 0; i = (i - 1 + k) % k) if (cnt[i] < caps[i]) { cnt[i]++; left--; }
      const seats = []; use.forEach((r, ri) => { for (let i = 0; i < cnt[ri]; i++) { const t = Math.PI - (i + 0.5) * (Math.PI / cnt[ri]); seats.push({t, x: cx + r * Math.cos(t), y: cy - r * Math.sin(t)}); } });
      return {R, rOut: use[k - 1], seats: seats.sort((a, b) => b.t - a.t)};
    }
    return {R: 4, rOut: maxR, seats: []};
  };
  // The House roll call on the bill, once there is one (build-house-vote.py); null until then.
  const HR = typeof HOUSE_ROLL !== 'undefined' ? HOUSE_ROLL : null;
  const drawD = () => {
    POP.close(); svg.selectAll('*').remove();
    const {st, set, arc, mid} = scope(), v = state.view, n = (p) => set.filter((m) => m.pos === p).length,
      // The threshold to pass the House: a majority of the members who can vote. Delegates from DC and the territories cannot; vacant seats are not in the list.
      voters = v === 'house' ? set.filter((m) => !NOVOTE.has(m.st)) : [], voting = voters.length, need = Math.floor(voting / 2) + 1, nr = set.filter((m) => m.nr).length, dk = (k) => v === 'senate' || (v === 'house' && HR) ? k + ' did not vote' : k + " don't know" + (nr ? ' (' + nr + ' not yet researched)' : '');
    for (const b of filt.querySelectorAll('button')) b.setAttribute('aria-pressed', String(b.dataset.v === v));
    // Full House shows only the members for and against; one button adds the members with no known position.
    const nUnk = v === 'house' ? set.filter((m) => m.pos === "Don't know").length : 0;
    unkB.hidden = !nUnk || PHONE(); unkB.textContent = state.unk ? 'Hide the ' + nUnk + ' unknown' : 'Show the ' + nUnk + ' unknown'; unkB.setAttribute('aria-pressed', String(state.unk));
    sel.value = st || ''; sel.parentNode.classList.toggle('on', !!st);
    titleEl.textContent = v === 'senate' ? 'The full Senate' : v === 'house' ? 'The full House' : stName(st) + "'s congressional delegation";
    verdictEl.textContent = v === 'ca' ? 'One face per California member, grouped by position, with the two senators first and tagged. A position counts only if the member cast a recorded vote or said it publicly. As of November 27, 2026. Click a face for the evidence behind the call.'
      : v === 'senate' ? 'One face per senator, placed by the vote on final passage: Senate Roll Call 270 on November 19, 2026, which passed 62 to 33 with 5 not voting. Click a face for the record.'
      : v === 'house' ? ''
      : 'One face per member from ' + stName(st) + '. Senators are placed by their vote on final passage (Senate Roll Call 270, November 19, 2026). ' + (HR ? 'House members are placed by their vote: House Roll Call ' + HR.roll + ', ' + HR.date + ' (' + HR.question + ', ' + HR.result.toLowerCase() + ').' : 'The House has not voted. House members found on record for the bill are placed; the rest have not been researched one by one and are shown as "don\'t know".');
    svg.attr('aria-label', set.length + ' portraits, one per member, ringed by position');
    // A state view also uses the stacked grid on a tablet: the three-column layout scaled down to that width makes the names too small.
    const phone = PHONE() || (!!st && window.innerWidth < 900); let R, pts, labels = [], VW, VH, more = null, capW = 104, bar = null;
    if (phone) {
      // Phone: faces in a grid under three headings, big enough to tap.
      // A state with 20 or fewer members gets large faces, three to a row, with names; bigger sets get a tighter grid.
      const capP = !!st && set.length <= 20; VW = PHONE_W(); const perCap = Math.max(3, Math.floor(VW / 112)); R = set.length > 120 ? 16 : capP ? Math.min(36, Math.floor(VW / perCap / 2) - 12) : 22;
      const cell = capP ? Math.floor(VW / perCap) : 2 * R + 10, rowH = capP ? 2 * R + 58 : cell + 4, per = capP ? perCap : Math.max(4, Math.floor(VW / cell)), x0 = (VW - per * cell) / 2 + cell / 2; let y = 0; pts = []; capW = cell;
      if (voting) { bar = {x0: 2, x1: VW - 2, y: 26}; y = 52; }
      for (const [p, word] of [['Opposes', 'against BAAJA'], ['Supports', 'for BAAJA'], ["Don't know", "don't know"]]) {
        const mine = mid.filter((m) => m.pos === p).concat(arc.filter((m) => m.pos === p)); if (!mine.length) continue;
        labels.push({x: 2, y: y + 20, a: 'start', p, t: p === "Don't know" ? dk(mine.length) : mine.length + ' ' + word}); y += 34;
        const fold = p === "Don't know" && mine.length > 100 && !state.all, shown = fold ? mine.slice(0, per * 3) : mine;
        shown.forEach((m, i) => pts.push({...m, cap: capP, sen: !capP && !!st && m.d === 'S', x: x0 + (i % per) * cell, y: y + R + Math.floor(i / per) * rowH}));
        y += Math.ceil(shown.length / per) * rowH + 14;
        if (fold) { more = {y: y + 6, n: mine.length}; y += 44; }
      }
      VH = y;
    } else if (st) {
      // One layout for every state: three columns (against, don't know, for), each as wide as its share of the members,
      // with the faces as large as will fit. Names go under the faces whenever the faces can stay big with them.
      VW = 960; const HMAX = 480, EMPTY = 130, GAPC = 24, FLOORW = 150;
      const cols = [['Opposes', 'against BAAJA'], ["Don't know", "don't know"], ['Supports', 'for BAAJA']].map(([p, word]) => ({p, word, mine: mid.filter((m) => m.pos === p).concat(arc.filter((m) => m.pos === p))}));
      const full = cols.filter((c) => c.mine.length), avail = VW - (cols.length - full.length) * EMPTY - GAPC * (cols.length - 1);
      let ws = full.map((c) => Math.max(FLOORW, (avail * c.mine.length) / set.length)); const over = d3.sum(ws) - avail;
      if (over > 0) { const flex = d3.sum(ws, (w) => Math.max(0, w - FLOORW)); ws = ws.map((w) => (w > FLOORW ? w - (over * (w - FLOORW)) / flex : w)); }
      full.forEach((c, i) => { c.w = ws[i]; }); for (const c of cols) if (!c.mine.length) c.w = EMPTY;
      const lay = (r, cap) => { const cw = cap ? Math.max(2 * r + 14, 104) : 2 * r + 10, ch = 2 * r + (cap ? 60 : 12); let rows = 1; for (const c of full) { c.per = Math.max(1, Math.floor(c.w / cw)); rows = Math.max(rows, Math.ceil(c.mine.length / c.per)); } return {r, cap, cw, ch, h: 50 + rows * ch}; };
      const best = (cap) => { for (let r = 44; r > 10; r--) { const l = lay(r, cap); if (l.h <= HMAX) return l; } return lay(10, cap); };
      let L = best(true); if (L.r < 26) L = best(false);
      R = L.r; pts = []; let x = 0; capW = L.cw;
      for (const c of cols) {
        const cx = x + c.w / 2, k = c.mine.length;
        labels.push({x: cx, y: 26, a: 'middle', p: c.p, t: c.p === "Don't know" ? (c.w >= 330 ? dk(k) : k + " don't know") : k + ' ' + (c.w >= 150 ? c.word : c.word.split(' ')[0])});
        c.mine.forEach((m, i) => { const row = Math.floor(i / c.per), inRow = Math.min(c.per, k - row * c.per); pts.push({...m, R, cap: L.cap, sen: !L.cap && m.d === 'S', x: cx + ((i % c.per) - (inRow - 1) / 2) * L.cw, y: 50 + R + row * L.ch}); });
        if (!k) svg.append('text').attr('class', 'sub').attr('x', cx).attr('y', 50 + R).attr('text-anchor', 'middle').style('font-size', '13px').text('None');
        x += c.w + GAPC;
      }
      VH = L.h;
    } else {
      // The arc is as wide as the chart allows, and the chart is only as tall as the rows it used: no dead space above a small chamber.
      // Full House with the unknowns left out: a short arc of the members on record, with larger faces.
      const hideUnk = v === 'house' && !state.unk, arcS = hideUnk ? arc.filter((m) => m.pos !== "Don't know") : arc, Rmax = hideUnk ? 30 : 20;
      const maxR = 440, cx = 480, h0 = hemicycle(arcS.length, cx, 0, maxR, Rmax), cy = h0.rOut + h0.R + 6; VW = 960; VH = cy + 70;
      const h = hemicycle(arcS.length, cx, cy, maxR, Rmax); R = h.R;
      if (voting) { bar = {x0: Math.min(60, cx - h.rOut - R), x1: Math.max(900, cx + h.rOut + R), y: cy + R + 40}; VH = bar.y + 52; }
      pts = arcS.map((m, i) => ({...m, x: h.seats[i].x, y: h.seats[i].y})).concat(mid.map((m, i) => ({...m, R: 20, x: cx - 28 * (mid.length - 1) + i * 56, y: cy - 30})));
      labels = [['Opposes', bar ? bar.x0 : 150, 'start', 'against BAAJA'], ["Don't know", 480, 'middle', "don't know"], ['Supports', bar ? bar.x1 : 810, 'end', 'for BAAJA']].map(([p, x, a, word]) => ({x, y: VH - 16, a, p, t: p === "Don't know" ? dk(n(p)) : n(p) + ' ' + word}));
      if (mid.length) svg.append('text').attr('class', 'sub').attr('x', 480).attr('y', cy - 64).attr('text-anchor', 'middle').text(mid.length === 1 ? 'Senator' : 'Senators');
    }
    svg.attr('viewBox', '0 0 ' + VW + ' ' + VH);
    const rOf = (d) => d.R || R, defs = svg.append('defs');
    for (const r of new Set(pts.map(rOf))) defs.append('clipPath').attr('id', 'face-clip-' + String(r).replace('.', '_')).append('circle').attr('r', r);
    const g = svg.selectAll('g.seat').data(pts).join('g').attr('class', (d) => 'seat' + (!st && d.pos === "Don't know" ? ' dim' : '')).attr('transform', (d) => 'translate(' + d.x + ',' + d.y + ')')
      .attr('tabindex', 0).attr('role', 'button').attr('aria-label', (d) => d.name + ', ' + seat(d) + ', ' + POS[d.pos]);
    g.append('circle').attr('class', 'base').attr('r', rOf).attr('fill', (d) => COLOR[d.pos]);
    g.filter((d) => !d.img && rOf(d) >= 14).append('text').attr('class', 'lab').attr('text-anchor', 'middle').attr('dy', '0.35em').style('fill', '#fff').text((d) => (d.d === 'S' ? 'Sen' : d.d));
    /*SPRITE*/const SPRITE = {src: 'faces/sprite-v1.jpg', cols: 27, pw: 56, ph: 68, pad: 2, cw: 52, ch: 64, W: 1512, H: 1360, ids: 'A000055,A000148,A000369,A000370,A000371,A000372,A000375,A000379,A000380,A000381,A000382,B000490,B000668,B000740,B000825,B001230,B001236,B001243,B001257,B001260,B001261,B001267,B001277,B001278,B001281,B001282,B001285,B001287,B001288,B001291,B001292,B001295,B001296,B001298,B001299,B001300,B001301,B001302,B001303,B001305,B001306,B001307,B001309,B001313,B001314,B001315,B001316,B001317,B001318,B001319,B001321,B001322,B001323,B001324,B001325,B001326,B001327,B001328,C000059,C000127,C000537,C000880,C001035,C001039,C001047,C001051,C001053,C001055,C001056,C001059,C001061,C001063,C001066,C001067,C001068,C001069,C001072,C001075,C001080,C001087,C001088,C001091,C001095,C001096,C001098,C001101,C001103,C001108,C001110,C001112,C001113,C001114,C001115,C001116,C001117,C001118,C001119,C001120,C001121,C001123,C001125,C001126,C001129,C001130,C001131,C001132,C001133,C001136,C001137,D000032,D000096,D000197,D000216,D000230,D000399,D000530,D000563,D000594,D000600,D000616,D000617,D000618,D000622,D000623,D000624,D000626,D000628,D000629,D000631,D000634,D000635,E000071,E000235,E000246,E000294,E000295,E000296,E000297,E000298,E000299,E000300,E000301,F000110,F000246,F000446,F000450,F000454,F000459,F000462,F000463,F000466,F000468,F000469,F000470,F000471,F000472,F000474,F000475,F000476,F000477,F000478,F000479,F000480,F000481,F000482,F000483,F000484,F000485,G000386,G000546,G000553,G000555,G000558,G000559,G000565,G000568,G000574,G000576,G000581,G000583,G000585,G000586,G000587,G000589,G000591,G000592,G000593,G000597,G000598,G000599,G000600,G000601,G000602,G000603,G000604,G000605,G000606,G000607,G000608,H000273,H000601,H000874,H001042,H001046,H001047,H001052,H001058,H001061,H001066,H001067,H001068,H001072,H001076,H001077,H001079,H001081,H001082,H001085,H001086,H001089,H001090,H001091,H001093,H001094,H001095,H001096,H001098,H001099,H001100,H001101,H001102,H001103,H001104,I000056,I000058,J000288,J000289,J000293,J000294,J000295,J000298,J000299,J000301,J000302,J000304,J000305,J000307,J000309,J000310,J000311,J000312,K000009,K000367,K000375,K000376,K000377,K000383,K000384,K000385,K000388,K000389,K000391,K000392,K000393,K000394,K000397,K000398,K000399,K000400,K000401,K000402,K000403,K000404,K000405,L000273,L000397,L000491,L000557,L000560,L000562,L000566,L000570,L000571,L000575,L000577,L000582,L000583,L000585,L000590,L000593,L000595,L000596,L000597,L000598,L000599,L000600,L000601,L000602,L000603,L000606,L000607,M000133,M000194,M000312,M000317,M000355,M000687,M000871,M000934,M001111,M001136,M001137,M001143,M001153,M001157,M001160,M001163,M001169,M001176,M001177,M001184,M001188,M001194,M001196,M001198,M001199,M001204,M001205,M001206,M001208,M001210,M001211,M001212,M001213,M001214,M001215,M001216,M001217,M001218,M001219,M001220,M001222,M001223,M001224,M001225,M001226,M001227,M001228,M001229,M001230,M001231,M001232,M001233,M001234,M001235,M001236,M001237,M001238,M001239,M001240,M001241,M001242,M001243,M001244,M001245,M001246,N000002,N000015,N000026,N000147,N000188,N000189,N000190,N000191,N000193,O000019,O000086,O000172,O000173,O000174,O000175,O000176,O000177,P000034,P000048,P000145,P000197,P000595,P000597,P000603,P000605,P000607,P000608,P000609,P000610,P000613,P000614,P000617,P000620,P000621,P000622,Q000023,R000122,R000305,R000395,R000575,R000579,R000584,R000599,R000600,R000603,R000605,R000606,R000608,R000609,R000610,R000612,R000614,R000617,R000618,R000619,R000620,R000621,R000622,S000033,S000148,S000168,S000185,S000250,S000344,S000510,S000522,S000929,S001145,S001148,S001150,S001156,S001159,S001172,S001176,S001181,S001183,S001184,S001185,S001188,S001189,S001190,S001194,S001195,S001196,S001198,S001199,S001200,S001201,S001203,S001205,S001208,S001211,S001212,S001213,S001214,S001215,S001216,S001217,S001218,S001220,S001221,S001223,S001224,S001225,S001226,S001227,S001228,S001229,S001230,S001231,S001232,T000165,T000193,T000250,T000278,T000460,T000463,T000467,T000468,T000469,T000472,T000474,T000476,T000478,T000480,T000481,T000482,T000486,T000487,T000488,T000490,T000491,U000040,V000081,V000128,V000129,V000130,V000131,V000133,V000134,V000135,V000136,V000138,V000139,W000187,W000437,W000779,W000788,W000790,W000795,W000797,W000798,W000800,W000802,W000804,W000805,W000806,W000808,W000809,W000812,W000814,W000816,W000817,W000821,W000822,W000829,W000830,W000831,W000832,Y000064,Y000067,Z000018'.split(',')};/*END-SPRITE*/
    // Small faces come out of one shared picture (the sprite), so a 439-face view is one download, not 439.
    const spAt = {}; SPRITE.ids.forEach((b, i) => { spAt[b] = i; });
    const inSp = (d) => rOf(d) < 18 && spAt[d.img] != null, clipOf = (d) => 'url(#face-clip-' + String(rOf(d)).replace('.', '_') + ')';
    const sp = g.filter((d) => d.img && inSp(d)).append('g').attr('class', 'face').attr('clip-path', clipOf).append('svg').attr('x', (d) => -rOf(d)).attr('y', (d) => -rOf(d)).attr('width', (d) => 2 * rOf(d)).attr('height', (d) => 2 * rOf(d) * 1.22)
      .attr('viewBox', (d) => ((spAt[d.img] % SPRITE.cols) * SPRITE.pw + SPRITE.pad) + ' ' + (Math.floor(spAt[d.img] / SPRITE.cols) * SPRITE.ph + SPRITE.pad) + ' ' + SPRITE.cw + ' ' + SPRITE.ch).attr('preserveAspectRatio', 'xMidYMin slice');
    sp.append('image').attr('href', SPRITE.src).attr('width', SPRITE.W).attr('height', SPRITE.H);
    g.filter((d) => d.img && !inSp(d)).append('image').attr('class', 'face').attr('href', (d) => (rOf(d) < 18 ? 'faces/s/' : 'faces/') + d.img + '.jpg').attr('x', (d) => -rOf(d)).attr('y', (d) => -rOf(d)).attr('width', (d) => 2 * rOf(d)).attr('height', (d) => 2 * rOf(d) * 1.22).attr('preserveAspectRatio', 'xMidYMin slice').attr('clip-path', (d) => 'url(#face-clip-' + String(rOf(d)).replace('.', '_') + ')');
    g.append('circle').attr('class', 'ring').attr('r', rOf).attr('stroke', (d) => COLOR[d.pos]).style('stroke-width', (d) => (rOf(d) < 18 ? Math.max(1.5, rOf(d) * 0.2) + 'px' : null));
    g.append('circle').attr('class', 'halo').attr('r', (d) => rOf(d) + (rOf(d) < 18 ? 2.5 : 4.5));
    // Captions under each face in the small-delegation layout: the name on two lines (first name, then the rest), then the seat.
    const nameLines = (nm) => { const w = nm.split(' '); let k = 1; while (k < w.length - 1 && /^[A-Z]\.$/.test(w[k])) k++; return w.length < 2 ? [nm, ''] : [w.slice(0, k).join(' '), w.slice(k).join(' ')]; };
    // A long name shrinks a little, and is cut with "…" past that, so it never runs into the next face or off the edge.
    const capG = g.filter((d) => d.cap), capBase = phone ? 11.5 : 12.5, capMax = Math.floor((capW - 6) / (9.5 * 0.6));
    const capTxt = (t) => (t.length > capMax ? t.slice(0, capMax - 1).trimEnd() + '…' : t), capFs = (d, i) => Math.max(9.5, Math.min(capBase, (capW - 6) / (Math.max(1, nameLines(d.name)[i].length) * 0.6))) + 'px';
    capG.append('text').attr('class', 'lab').attr('text-anchor', 'middle').attr('y', (d) => rOf(d) + 19).style('fill', 'var(--fg)').style('font-size', (d) => capFs(d, 0)).style('font-weight', 500).text((d) => capTxt(nameLines(d.name)[0]));
    capG.append('text').attr('class', 'lab').attr('text-anchor', 'middle').attr('y', (d) => rOf(d) + 34).style('fill', 'var(--fg)').style('font-size', (d) => capFs(d, 1)).text((d) => capTxt(nameLines(d.name)[1]));
    capG.append('text').attr('class', 'sub').attr('text-anchor', 'middle').attr('y', (d) => rOf(d) + 50).style('font-size', '11.5px').text((d) => (d.d === 'S' ? 'Senator' : seat(d)));
    // Where there is no room for names, senators still get a small tag so they can be told from House members.
    const senG = g.filter((d) => d.sen);
    senG.append('rect').attr('x', -15).attr('y', (d) => rOf(d) - 8).attr('width', 30).attr('height', 15).attr('rx', 7.5).style('fill', 'var(--bg)').attr('stroke', (d) => COLOR[d.pos]).style('pointer-events', 'none');
    senG.append('text').attr('class', 'lab').attr('text-anchor', 'middle').attr('y', (d) => rOf(d) + 3).style('fill', 'var(--fg)').style('font-size', '10px').text('Sen');
    verdictEl.hidden = !verdictEl.textContent;
    // Mousing over a small face enlarges it, in full colour and from the full-size portrait, with the name under it.
    let zd = null; const ZMAX = 26, unzoom = () => { zd = null; svg.selectAll('g.zoom').remove(); };
    const zoom = (d) => {
      // Already showing this face: leave it, so the grow animation does not restart.
      if (zd === d && !svg.select('g.zoom').empty()) return;
      unzoom(); const r = rOf(d); if (phone || r >= ZMAX) return; zd = d;
      const Z = Math.min(40, Math.max(30, r * 2.4)), x = Math.max(Z + 4, Math.min(VW - Z - 4, d.x)), y = Math.max(Z + 4, Math.min(VH - Z - 4, d.y)), under = y + Z + 34 <= VH;
      const z = svg.append('g').attr('class', 'zoom').attr('transform', 'translate(' + x + ',' + y + ')'), zi = z.append('g').attr('class', 'zin');
      zi.append('clipPath').attr('id', 'face-clip-zoom').append('circle').attr('r', Z);
      zi.append('circle').attr('r', Z).attr('fill', d.img ? '#1d232c' : COLOR[d.pos]);
      if (d.img) zi.append('image').attr('href', 'faces/' + d.img + '.jpg').attr('x', -Z).attr('y', -Z).attr('width', 2 * Z).attr('height', 2 * Z * 1.22).attr('preserveAspectRatio', 'xMidYMin slice').attr('clip-path', 'url(#face-clip-zoom)');
      zi.append('circle').attr('r', Z).attr('fill', 'none').attr('stroke', COLOR[d.pos]).attr('stroke-width', 3.5);
      const tx = Math.max(70, Math.min(VW - 70, x)) - x;
      z.append('text').attr('text-anchor', 'middle').attr('x', tx).attr('y', under ? Z + 17 : -Z - 22).text(d.name);
      z.append('text').attr('class', 'zs').attr('text-anchor', 'middle').attr('x', tx).attr('y', under ? Z + 31 : -Z - 8).text(seat(d) + ' · ' + POS[d.pos]);
    };
    // A click also focuses the face; only keyboard focus (focus-visible) should enlarge it, or the zoom flickers off and on.
    const kb = (el) => { try { return el.matches(':focus-visible'); } catch (e) { return false; } };
    g.on('pointerenter', (ev, d) => { hover(d); if (ev.pointerType !== 'touch') zoom(d); })
     .on('focus', function (ev, d) { hover(d); if (kb(this)) zoom(d); })
     .on('pointerleave', unzoom)
     .on('blur', function (ev, d) { if (zd === d && !this.matches(':hover')) unzoom(); })
     .on('click', function (ev, d) { hover(d); open(d, this); })
     .on('keydown', function (ev, d) { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); open(d, this); } });
    if (more) { const mg = svg.append('g').attr('class', 'd-more').attr('tabindex', 0).attr('role', 'button').style('cursor', 'pointer').on('click', () => { state.all = true; drawD(); }).on('keydown', (ev) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); state.all = true; drawD(); } }); mg.append('rect').attr('x', 1).attr('y', more.y).attr('width', VW - 2).attr('height', 30).attr('rx', 15).attr('fill', 'none').attr('stroke', 'var(--line)'); mg.append('text').attr('x', VW / 2).attr('y', more.y + 20).attr('text-anchor', 'middle').style('font-size', '13px').style('font-weight', 600).text('Show all ' + more.n); }
    // House only: one bar of every member who can vote, against from the left and for from the right, with the line a side must reach.
    if (bar) {
      const W = bar.x1 - bar.x0, u = W / voting, k = (p) => voters.filter((m) => m.pos === p).length, tx = bar.x1 - need * u, bg = svg.append('g').attr('class', 'tally').style('pointer-events', 'none');
      bg.append('rect').attr('x', bar.x0).attr('y', bar.y).attr('width', W).attr('height', 8).attr('fill', '#262e39');
      bg.append('rect').attr('x', bar.x0).attr('y', bar.y).attr('width', k('Opposes') * u).attr('height', 8).attr('fill', 'var(--opp)');
      bg.append('rect').attr('x', bar.x1 - k('Supports') * u).attr('y', bar.y).attr('width', k('Supports') * u).attr('height', 8).attr('fill', 'var(--sup)');
      bg.append('rect').attr('x', tx - 1).attr('y', bar.y - 6).attr('width', 2).attr('height', 20).attr('fill', 'var(--fg)');
      bg.append('text').attr('class', 'need').attr('x', tx).attr('y', bar.y - 12).attr('text-anchor', 'middle').text(need + ' votes to pass');
    }
    for (const l of labels) svg.append('text').attr('class', 'zone').attr('x', l.x).attr('y', l.y).attr('text-anchor', l.a).style('fill', COLOR[l.p]).text(l.t);
  };
  const unkB = document.createElement('button'); unkB.type = 'button'; unkB.className = 'btn d-unk'; unkB.id = 'd-unk'; unkB.hidden = true;
  filt.after(unkB); unkB.addEventListener('click', () => { state.unk = !state.unk; drawD(); });
  let picked = q0.has('view') || q0.has('state');
  const go = (v) => { picked = true; state.view = v; state.all = false; drawD(); el.textContent = 'Hover a face to read it; click one and the evidence opens beside it.'; if (!document.getElementById('opt-d').hidden) history.replaceState(null, '', window.CONGRESS_HASH() || location.pathname + location.search); };
  for (const b of filt.querySelectorAll('button')) b.addEventListener('click', () => go(b.dataset.v));
  // Picking the blank line while a state is showing keeps that state; California is the 'ca' view.
  sel.addEventListener('change', () => { if (!sel.value) { drawD(); return; } go(sel.value === 'CA' ? 'ca' : 'st:' + sel.value); });
  // "Your Representatives" in the header shows that state's delegation here too.
  const hdrSel = document.getElementById('th-state');
  if (hdrSel) hdrSel.addEventListener('change', () => { const st = hdrSel.value; if (st && ALL.some((m) => m.st === st)) go(st === 'CA' ? 'ca' : 'st:' + st); });
  drawD();
  // A link can name one member (&m=bioguide id): open that member's card once the view has drawn.
  const wantM = q0.get('m');
  if (wantM) setTimeout(() => { const nd = svg.selectAll('g.seat').filter((d) => (d.b || d.img) === wantM).node(); if (nd && !document.getElementById('opt-d').hidden) { nd.scrollIntoView({block: 'center'}); nd.dispatchEvent(new MouseEvent('click', {bubbles: true})); } }, 350);
  // With no state in the link, start on the visitor's own: the one they chose in the banner before, or the one their connection points to.
  // Nothing is asked of the browser, and any choice made on the page wins.
  const auto = (st) => { if (picked || !st || st === 'CA' || !ALL.some((m) => m.st === st)) return; state.view = 'st:' + st; state.all = false; drawD(); };
  if (!picked) {
    let saved = null; try { saved = localStorage.getItem('th-state'); } catch (e) {}
    if (saved) auto(saved);
    else if (window.fetch) fetch('/api/geo').then((r) => (r.ok ? r.json() : null)).then((j) => { if (j && j.state) auto(j.state); }).catch(() => {});
  }
  onWidthChange(drawD);
})();
