// Sharing: member cards, every chart, and the header banner. Loaded after the page's own scripts.
// Links that name a state or a member go to /tx or /tx/cruz, which carry their own preview picture (build-share-pages.py).
(function () {
  'use strict';
  var SITE = 'https://abundancedonors.org', PHONE = window.innerWidth < 700, NATIVE = typeof navigator.share === 'function';
  var $ = function (id) { return document.getElementById(id); };
  var mk = function (tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  var enc = encodeURIComponent;
  var xUrl = function (text, url) { return 'https://twitter.com/intent/tweet?text=' + enc(text) + '&url=' + enc(url); };
  var liUrl = function (text, url) { return 'https://www.linkedin.com/feed/?shareActive=true&text=' + enc(text + ' ' + url); };
  var mailUrl = function (subject, text, url) { return 'mailto:?subject=' + enc(subject) + '&body=' + enc(text + '\n\n' + url); };
  var flash = function (b, t) { var was = b.textContent; b.textContent = t; setTimeout(function () { b.textContent = was; }, 1800); };
  var copy = function (text, b) { (navigator.clipboard ? navigator.clipboard.writeText(text) : Promise.reject()).then(function () { flash(b, 'Copied'); }, function () { flash(b, 'Copy failed'); }); };
  var link = function (cls, text, href) { var a = mk('a', cls, text); a.href = href; a.target = '_blank'; a.rel = 'noopener'; return a; };
  var btn = function (cls, text, fn) { var b = mk('button', cls, text); b.type = 'button'; b.addEventListener('click', fn); return b; };
  var native = function (data) { try { return navigator.share(data).catch(function () {}); } catch (e) { return Promise.resolve(); } };

  var css = '.shr-row{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}' +
    '.shr-b{font:600 .82rem var(--body,Inter,sans-serif);color:var(--fg);background:transparent;border:1px solid var(--line);border-radius:999px;padding:8px 13px;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;min-height:36px;white-space:nowrap}' +
    '.shr-b:hover{border-color:var(--fg)}.shr-b.p{background:var(--sup);border-color:var(--sup);color:#fff}' +
    // The card's own link and text rules would stretch these; pin the size.
    '.shr-row .shr-b{box-sizing:border-box;height:34px;min-height:0;padding:0 14px;margin:0;line-height:1;font-size:13px;font-weight:600;text-decoration:none}.shr-row .shr-b.p{color:#fff}' +
    '.shr-open{margin-left:auto;flex:none;font:600 .8rem var(--body,Inter,sans-serif);color:var(--fg);background:transparent;border:1px solid var(--line);border-radius:999px;padding:6px 12px;cursor:pointer;min-height:32px}' +
    '.shr-open:hover{border-color:var(--fg)}.opt-head{display:flex;align-items:flex-start;gap:10px}.ax .card .ch{display:flex;align-items:flex-start;gap:10px}.ax .card .ch h3{flex:1 1 auto;min-width:0}' +
    '.shr-menu{position:absolute;z-index:40;width:264px;max-width:calc(100vw - 16px);box-sizing:border-box;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:6px;display:flex;flex-direction:column;gap:1px;box-shadow:0 18px 50px rgba(0,0,0,.65);font-family:var(--body,Inter,sans-serif)}' +
    '.shr-menu .shr-h{font-size:11px;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);padding:9px 10px 7px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}' +
    '.shr-menu .shr-sep{height:1px;background:var(--line);margin:5px 4px}' +
    '.shr-menu .shr-i{box-sizing:border-box;display:grid;grid-template-columns:30px minmax(0,1fr);align-items:center;gap:10px;width:100%;height:42px;min-height:0;margin:0;padding:0 8px 0 6px;font:500 14px/1 var(--body,Inter,sans-serif);color:var(--fg);background:transparent;border:0;border-radius:9px;text-align:left;text-decoration:none;cursor:pointer}' +
    '.shr-menu .shr-i:hover,.shr-menu .shr-i:focus-visible{background:color-mix(in srgb,var(--fg) 9%,transparent);outline:none}' +
    '.shr-menu .shr-ic{width:30px;height:30px;border-radius:8px;display:grid;place-items:center;background:color-mix(in srgb,var(--fg) 8%,transparent);color:var(--fg)}' +
    '.shr-menu .shr-ic svg{width:16px;height:16px;display:block}.shr-menu .shr-i.hot .shr-ic{background:var(--sup);color:#fff}' +
    '.shr-menu .shr-t{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}' +
    '@media (max-width:700px){.opt-head>h2{flex:1 1 0;min-width:0}.shr-open{width:36px;height:36px;min-height:0;padding:0;display:grid;place-items:center;font-size:0;align-self:flex-start}.shr-open svg{width:17px;height:17px}}.shr-open svg{display:none}@media (max-width:700px){.shr-open svg{display:block}}' +
    '.shr-hit{outline:2px solid var(--neu,#d9b84a);outline-offset:4px}' +
    '.pop>.shr-open{position:absolute;top:8px;right:46px;margin:0;height:30px;min-height:0;padding:0 12px;font-size:12px;z-index:2}' +
    '.pop h3{padding-right:96px}@media (max-width:700px){.pop>.shr-open{width:30px;height:30px;padding:0;font-size:0}.pop>.shr-open svg{width:15px;height:15px}.pop h3{padding-right:72px}}' +
    '.opt::after,#ax article.card::after,main article.card::after,.rev::after,.detail::after{content:"abundancedonors.org";display:block;order:99;align-self:flex-end;margin-top:6px;font:600 11px/1 var(--body,Inter,sans-serif);letter-spacing:.02em;color:var(--muted);opacity:.9;pointer-events:none}';
  var st0 = mk('style'); st0.textContent = css; document.head.append(st0);

  // ---------- preview pages: /groups, /funders, /a/<card>, /g/<group>, /f/<funder> (build-social-pages.py) ----------
  var SOCIAL = {groups: [], funders: [], cards: []};
  if (window.fetch) fetch('/cards/social.json').then(function (r) { return r.ok ? r.json() : {}; }).then(function (j) { if (j && j.groups) SOCIAL = j; }).catch(function () {});
  var has = function (list, id) { return (SOCIAL[list] || []).indexOf(id) >= 0; };
  var qs = function (h) { var q = (h || '').split('?')[1] || ''; return q ? '?' + q : ''; };

  // ---------- members: which have their own page, and their X handle ----------
  var MEMBERS = {};
  if (window.fetch) fetch('/cards/members.json').then(function (r) { return r.ok ? r.json() : {}; }).then(function (j) { MEMBERS = j || {}; }).catch(function () {});
  var houseSoon = Date.now() < Date.parse('2026-12-04T00:00:00Z');
  var lastName = function (m) { var w = m.name.replace(/,.*$/, '').split(' ').filter(function (x) { return !/^(Jr\.?|Sr\.?|II|III|IV)$/.test(x); }); return w[w.length - 1]; };

  var LAST_MEMBER = null;
  // Called by the Congress view each time a member's card opens.
  window.SHARE_MEMBER = function (box, m) {
    var id = m.b || m.img, rec = MEMBERS[id] || [], sen = m.d === 'S', role = sen ? 'Sen.' : 'Rep.', who = role + ' ' + m.name, tag = rec[1] ? '@' + rec[1] : who;
    // A member with no page of their own shares the state page, which still opens on their card.
    var url = SITE + (rec[0] || '/' + String(m.st || 'CA').toLowerCase() + (id ? '?m=' + id : '')), text, label;
    if (m.pos === 'Supports') { text = 'Thank you ' + tag + ' for ' + (sen ? 'voting for' : 'backing') + ' BAAJA, the bipartisan bill to build energy faster and lower bills.'; label = 'Thank ' + role + ' ' + lastName(m) + ' on X'; }
    else if (m.pos === 'Opposes') { text = who + (sen ? ' voted against' : ' is against') + ' BAAJA, the bipartisan permitting bill. See where every member stands:'; label = 'Post on X'; }
    else if (sen) { text = who + ' did not vote on BAAJA, the bipartisan permitting bill. See where every member stands:'; label = 'Post on X'; }
    else { text = who + ', where do you stand on BAAJA, the bipartisan permitting bill?' + (houseSoon ? ' The House votes this week.' : ''); label = 'Ask ' + role + ' ' + lastName(m) + ' on X'; }
    var row = mk('div', 'shr-row'); row.setAttribute('data-noshot', '');
    row.append(link('shr-b p', label, xUrl(text, url)));
    box.append(row);
    // The card's Share button (top right, as on every chart) reads this when it opens.
    LAST_MEMBER = {title: who, text: text, url: url, xLabel: label};
  };

  // ---------- header banner: email, and the phone's own share menu ----------
  (function () {
    var row = $('th-btns'), x = $('th-x'); if (!row || !x) return;
    var cur = function () { try { var u = new URL(x.href); return {text: u.searchParams.get('text') || '', url: u.searchParams.get('url') || SITE + '/'}; } catch (e) { return {text: '', url: SITE + '/'}; } };
    var mail = link('th-btn th-copy', 'Email', '#'); mail.removeAttribute('target');
    mail.addEventListener('click', function () { var c = cur(); mail.href = mailUrl('Where Congress stands on the permitting bill', c.text.replace(/@(\w+)/g, '$1'), c.url); });
    var tip = row.querySelector('.th-tip');
    if (NATIVE) { var more = btn('th-btn th-copy', 'Text or other apps', function () { var c = cur(); native({text: c.text.replace(/@(\w+)/g, '$1'), url: c.url}); }); row.insertBefore(more, tip); }
    row.insertBefore(mail, tip);
  })();

  // ---------- picture of a chart ----------
  var HTML_PROPS = ['display', 'position', 'top', 'left', 'right', 'bottom', 'box-sizing', 'width', 'height', 'min-width', 'min-height', 'max-width', 'max-height',
    'margin-top', 'margin-right', 'margin-bottom', 'margin-left', 'padding-top', 'padding-right', 'padding-bottom', 'padding-left',
    'border-top-width', 'border-right-width', 'border-bottom-width', 'border-left-width', 'border-top-style', 'border-right-style', 'border-bottom-style', 'border-left-style',
    'border-top-color', 'border-right-color', 'border-bottom-color', 'border-left-color', 'border-top-left-radius', 'border-top-right-radius', 'border-bottom-left-radius', 'border-bottom-right-radius',
    'background-color', 'background-image', 'background-size', 'background-position', 'background-repeat', 'color', 'font-family', 'font-size', 'font-weight', 'font-style', 'line-height', 'letter-spacing',
    'text-align', 'text-transform', 'text-decoration-line', 'white-space', 'overflow-wrap', 'font-variant-numeric', 'vertical-align', 'flex-direction', 'flex-wrap', 'flex-grow', 'flex-shrink', 'flex-basis',
    'justify-content', 'align-items', 'align-self', 'align-content', 'row-gap', 'column-gap', 'order', 'grid-template-columns', 'grid-template-rows', 'grid-column-start', 'grid-column-end', 'grid-row-start', 'grid-row-end',
    'overflow-x', 'overflow-y', 'opacity', 'visibility', 'transform', 'transform-origin', 'object-fit', 'object-position', 'list-style-type', 'aspect-ratio', '-webkit-line-clamp', '-webkit-box-orient'];
  var SVG_PROPS = ['display', 'visibility', 'opacity', 'fill', 'fill-opacity', 'stroke', 'stroke-width', 'stroke-dasharray', 'stroke-opacity', 'font-family', 'font-size', 'font-weight', 'letter-spacing', 'text-anchor', 'dominant-baseline', 'clip-path', 'mix-blend-mode'];
  var dataCache = {};
  var toData = function (url) {
    if (/^data:/.test(url)) return Promise.resolve(url);
    if (!dataCache[url]) dataCache[url] = fetch(url).then(function (r) { if (!r.ok) throw 0; return r.blob(); }).then(function (b) { return new Promise(function (res, rej) { var fr = new FileReader(); fr.onload = function () { res(fr.result); }; fr.onerror = rej; fr.readAsDataURL(b); }); }).catch(function () { return ''; });
    return dataCache[url];
  };
  var loadImg = function (src) { return new Promise(function (res, rej) { var i = new Image(); i.onload = function () { res(i); }; i.onerror = rej; i.src = src; }); };
  var fontCss = null;
  var fonts = function () {
    if (fontCss) return fontCss;
    var l = document.querySelector('link[rel="stylesheet"][href*="fonts.googleapis.com"]');
    fontCss = !l ? Promise.resolve('') : fetch(l.href).then(function (r) { return r.text(); }).then(function (t) {
      var blocks = (t.match(/@font-face\s*\{[^}]*\}/g) || []).filter(function (b) { return /U\+0000-00FF/i.test(b); });
      return Promise.all(blocks.map(function (b) { var m = /url\((https:[^)]+)\)/.exec(b); return m ? toData(m[1]).then(function (d) { return d ? b.replace(m[1], d) : ''; }) : ''; })).then(function (a) { return a.join('\n'); });
    }).catch(function () { return ''; });
    return fontCss;
  };

  // Draw one element of the page into a PNG: copy it with its computed styles, inline its pictures and fonts, and paint it through an SVG.
  var snapshot = function (node, title) {
    var r = node.getBoundingClientRect(), W = Math.ceil(r.width), H0 = Math.ceil(r.height);
    // Boxes keep their on-screen height in the copy; when something inside is left out, let them close up.
    var shrink = function (d) { if (d.namespaceURI === 'http://www.w3.org/2000/svg') return; for (var a = d.parentNode; a && a.nodeType === 1 && a.namespaceURI !== 'http://www.w3.org/2000/svg'; a = a.parentNode) { a.style.height = 'auto'; a.style.minHeight = '0'; a.style.gridTemplateRows = 'none'; if (a === clone) break; } };
    var clone = node.cloneNode(true), src = [node].concat([].slice.call(node.querySelectorAll('*'))), dst = [clone].concat([].slice.call(clone.querySelectorAll('*'))), drop = [], jobs = [], sprite = {};
    for (var i = 0; i < src.length; i++) {
      var s = src[i], d = dst[i];
      if (s.hasAttribute('data-noshot') || s.hidden || (s.matches && s.matches('.read, .verdict, .more-btn, .f-filters, .shr-menu, .pop-x, script, style'))) { drop.push(d); shrink(d); continue; }
      var cs = getComputedStyle(s), inSvg = !!s.ownerSVGElement, props = inSvg ? SVG_PROPS : HTML_PROPS, out = '';
      if (cs.display === 'none') { drop.push(d); shrink(d); continue; }
      for (var k = 0; k < props.length; k++) { var v = cs.getPropertyValue(props[k]); if (v && !(inSvg && props[k] === 'display' && v !== 'none')) out += props[k] + ':' + v + ';'; }
      if (s.tagName === 'svg' && !inSvg) out += 'width:' + cs.width + ';height:' + cs.height + ';display:block;';
      d.setAttribute('style', out); d.removeAttribute('class'); d.removeAttribute('tabindex');
      if (s.tagName === 'IMG' && s.currentSrc) (function (d, u) { jobs.push(toData(u).then(function (x) { if (x) d.setAttribute('src', x); else d.remove(); })); })(d, s.currentSrc);
      if (s.tagName === 'image') (function (s, d) {
        var u = s.getAttribute('href') || s.getAttributeNS('http://www.w3.org/1999/xlink', 'href'); if (!u) return;
        var par = s.parentNode, vb = par && par.tagName === 'svg' && par.getAttribute('viewBox');
        // A face cut from the shared sprite: paint just that face, so the big sprite is not repeated hundreds of times.
        if (vb && /sprite/.test(u)) { var q = vb.split(/\s+/).map(Number); jobs.push((sprite[u] = sprite[u] || loadImg(u)).then(function (im) { var c = document.createElement('canvas'); c.width = q[2] * 2; c.height = q[3] * 2; c.getContext('2d').drawImage(im, q[0], q[1], q[2], q[3], 0, 0, c.width, c.height); d.setAttribute('href', c.toDataURL('image/jpeg', 0.85)); d.setAttribute('x', q[0]); d.setAttribute('y', q[1]); d.setAttribute('width', q[2]); d.setAttribute('height', q[3]); }).catch(function () { d.remove(); })); }
        else jobs.push(toData(new URL(u, location.href).href).then(function (x) { if (x) d.setAttribute('href', x); else d.remove(); }));
      })(s, d);
    }
    drop.forEach(function (d) { if (d !== clone) d.remove(); });
    clone.style.margin = '0'; clone.style.boxSizing = 'border-box'; clone.style.width = W + 'px'; clone.style.minHeight = '0'; clone.style.height = 'auto';
    // A card that floats over the chart: lay the copy out in place, at its full length, instead of at its spot on the screen.
    clone.style.position = 'static'; clone.style.left = clone.style.top = clone.style.right = clone.style.bottom = 'auto'; clone.style.transform = 'none'; clone.style.maxHeight = 'none'; clone.style.overflowY = 'visible'; clone.style.overflowX = 'visible';
    // Measure the copy off-screen: with the filters and notes removed it is shorter than the original.
    var probe = mk('div'); probe.style.cssText = 'position:fixed;left:-99999px;top:0;width:' + W + 'px;'; probe.append(clone); document.body.append(probe);
    var H = Math.ceil(clone.getBoundingClientRect().height) || H0; probe.remove();
    return Promise.all([Promise.all(jobs), fonts()]).then(function (a) {
      var xml = new XMLSerializer().serializeToString(clone);
      var svg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + W + '" height="' + H + '"><style>' + a[1] + '</style><foreignObject x="0" y="0" width="100%" height="100%">' + xml + '</foreignObject></svg>';
      return loadImg('data:image/svg+xml;charset=utf-8,' + enc(svg));
    }).then(function (img) {
      var PADX = 20, FOOT = 46, scale = Math.min(2, 4000 / (W + 2 * PADX), 8000 / (H + PADX + FOOT)), c = document.createElement('canvas'), bg = getComputedStyle(document.body).backgroundColor || '#0f1318';
      c.width = Math.round((W + 2 * PADX) * scale); c.height = Math.round((H + PADX + FOOT) * scale);
      var g = c.getContext('2d'), paint = function () { g.setTransform(scale, 0, 0, scale, 0, 0); g.fillStyle = bg; g.fillRect(0, 0, W + 2 * PADX, H + PADX + FOOT); g.drawImage(img, PADX, PADX, W, H); g.fillStyle = '#e8ecf1'; g.font = '700 17px Inter, system-ui, sans-serif'; g.textBaseline = 'middle'; g.fillText('abundancedonors.org', PADX, H + PADX + FOOT / 2); g.fillStyle = '#9aa6b4'; g.textAlign = 'right'; g.font = '500 13px Inter, system-ui, sans-serif'; g.fillText('BAAJA vote count', W + PADX, H + PADX + FOOT / 2); g.textAlign = 'left'; };
      // Safari can skip pictures inside the first paint of an SVG; paint again after a moment.
      paint(); return new Promise(function (res) { setTimeout(function () { paint(); setTimeout(function () { paint(); c.toBlob(function (b) { res(b); }, 'image/png'); }, 120); }, 120); });
    });
  };
  window.SHARE_SNAPSHOT = snapshot;

  // ---------- "Share" on every chart ----------
  var IC = {
    link: '<path d="M6.5 9.5a3 3 0 0 0 4.2 0l2.3-2.3a3 3 0 0 0-4.2-4.2l-.9.9M9.5 6.5a3 3 0 0 0-4.2 0L3 8.8A3 3 0 0 0 7.2 13l.9-.9"/>',
    pic: '<rect x="2" y="3" width="12" height="10" rx="2"/><circle cx="5.6" cy="6.4" r="1.1"/><path d="M2.5 11.5 6 8.5l2.4 2 2.1-1.7 3 2.6"/>',
    apps: '<path d="M8 10V2.2M5.2 4.8 8 2l2.8 2.8M3 8.5V12a1.5 1.5 0 0 0 1.5 1.5h7A1.5 1.5 0 0 0 13 12V8.5"/>',
    x: '<path d="M3 2.5 13 13.5M13 2.5 3 13.5"/>',
    li: '<path d="M4 7v5M4 4.2v.1M7.2 12V7M7.2 9.2c0-1.4.9-2.3 2.1-2.3 1.3 0 1.9.9 1.9 2.3V12"/>',
    mail: '<rect x="2" y="3.5" width="12" height="9" rx="1.8"/><path d="m2.6 5 5.4 4 5.4-4"/>'
  };
  // One menu row: an icon tile and a label. The label sits in its own span so status text can replace it.
  var item = function (node, icon, hot) { var t = node.textContent; node.textContent = ''; node.className = 'shr-i' + (hot ? ' hot' : ''); node.setAttribute('role', 'menuitem'); var ic = mk('span', 'shr-ic'); ic.innerHTML = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + IC[icon] + '</svg>'; node.append(ic, mk('span', 'shr-t', t)); return node; };
  var say = function (node, t) { var l = node.querySelector('.shr-t'); if (l) l.textContent = t; };
  var slug = function (t) { return t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 48).replace(/-+$/, ''); };  // same as build-social-pages.py
  var openMenu = null, closeMenu = function () { if (openMenu) { openMenu.remove(); openMenu = null; } };
  document.addEventListener('pointerdown', function (ev) { if (openMenu && !openMenu.contains(ev.target) && !(ev.target.closest && ev.target.closest('.shr-open'))) closeMenu(); });
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && openMenu) { var back = openMenu._for; closeMenu(); if (back) back.focus(); } });
  var attach = function (host, node, info) {
    if (!host || host.querySelector('.shr-open')) return;
    var b = btn('shr-open', 'Share', function () {
      if (openMenu && openMenu._for === b) { closeMenu(); return; }
      closeMenu();
      var i = info(); if (!i) return; var text = i.text || (i.title + ' · BAAJA vote count'), file = slug(i.title) + '.png', shot = null, blob0 = null, get = function () { return shot || (shot = snapshot(node, i.title).then(function (bl) { blob0 = bl; return bl; })); };
      var m = mk('div', 'shr-menu'); m._for = b; m.setAttribute('data-noshot', ''); m.setAttribute('role', 'menu');
      m.addEventListener('pointerdown', function (ev) { ev.stopPropagation(); });  // a floating card closes on any click outside it
      m.append(mk('div', 'shr-h', i.title));
      m.append(item(btn('', 'Copy link', function () { var me = this; (navigator.clipboard ? navigator.clipboard.writeText(i.url) : Promise.reject()).then(function () { say(me, 'Link copied'); }, function () { say(me, 'Copy failed'); }); setTimeout(function () { say(me, 'Copy link'); }, 1800); }), 'link', true));
      var canFile = NATIVE && PHONE && navigator.canShare && (function () { try { return navigator.canShare({files: [new File([''], 'a.png', {type: 'image/png'})]}); } catch (e) { return false; } })();
      var save = btn('', canFile ? 'Share as a picture' : 'Save as a picture', function () {
        var me = this;
        // Picture already made: hand it to the share sheet inside this tap, which iOS requires.
        if (canFile && blob0) { navigator.share({files: [new File([blob0], file, {type: 'image/png'})], text: text + ' ' + i.url}).catch(function () {}); return; }
        say(me, 'Making the picture…');
        get().then(function (blob) {
          if (!blob) throw 0;
          if (canFile) { say(me, 'Share as a picture'); return navigator.share({files: [new File([blob], file, {type: 'image/png'})], text: text + ' ' + i.url}).catch(function () { say(me, 'Picture ready: tap again'); }); }
          var u = URL.createObjectURL(blob), a = mk('a'); a.href = u; a.download = file; document.body.append(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(u); }, 4000); say(me, 'Picture saved');
        }).catch(function () { shot = null; say(me, 'Could not make the picture'); });
      });
      m.append(item(save, 'pic'));
      if (NATIVE && PHONE) m.append(item(btn('', 'Text or other apps', function () { native({text: text, url: i.url}); }), 'apps'));
      m.append(mk('div', 'shr-sep'));
      m.append(item(link('', i.xLabel || 'Post on X', xUrl(text, i.url)), 'x'), item(link('', 'Post on LinkedIn', liUrl(text, i.url)), 'li'));
      var em = link('', 'Email', mailUrl(i.title, text, i.url)); em.removeAttribute('target'); m.append(item(em, 'mail'));
      document.body.append(m);
      var r = b.getBoundingClientRect(), mw = m.offsetWidth;
      var mh = m.offsetHeight, vh = window.innerHeight, top = r.bottom + 6;
      if (top + mh > vh - 8) top = r.top - 6 - mh >= 8 ? r.top - 6 - mh : Math.max(8, vh - 8 - mh);
      m.style.top = top + window.scrollY + 'px'; m.style.left = Math.max(8, Math.min(document.documentElement.clientWidth - mw - 8, r.right - mw)) + window.scrollX + 'px';
      openMenu = m; var f1 = m.querySelector('.shr-i'); if (f1) f1.focus({preventScroll: true});
      if (canFile) get().catch(function () {});   // start early, so the share sheet can open straight from the tap
    });
    b.setAttribute('data-noshot', ''); b.setAttribute('aria-haspopup', 'menu'); b.setAttribute('aria-label', 'Share this');
    b.insertAdjacentHTML('beforeend', '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + IC.apps + '</svg>'); host.append(b);
  };
  var hashUrl = function (fn, fallback) { var h = (window[fn] && window[fn]()) || fallback; return SITE + '/' + h; };
  var sections = [
    ['opt-d', function () { var h = (window.CONGRESS_HASH && window.CONGRESS_HASH()) || '', m = /state=([A-Z]{2})/.exec(h); return {title: $('d-title').textContent, url: m ? SITE + '/' + m[1].toLowerCase() : h ? SITE + '/' + h : SITE + '/ca'}; }],
    ['opt-un', function () { return {title: 'Advocacy groups and unions, against and for', url: SITE + '/groups' + qs(window.UNIONS_HASH && window.UNIONS_HASH())}; }],
    ['opt-f', function () { return {title: 'The funders behind each side', url: SITE + '/funders' + qs(window.FUNDING_HASH && window.FUNDING_HASH())}; }]
  ];
  sections.forEach(function (s) { var sec = $(s[0]); if (sec) attach(sec.querySelector('.opt-head'), sec, s[1]); });
  var cards = [].slice.call(document.querySelectorAll('#ax article.card')); if (!cards.length) cards = [].slice.call(document.querySelectorAll('main article.card'));
  cards.forEach(function (c) { var h = c.querySelector('h3'); if (!h) return; var id = slug(h.textContent); c.dataset.card = id; attach(c.querySelector('.ch') || h.parentNode, c, function () { return {title: h.textContent.trim(), url: has('cards', id) ? SITE + '/a/' + id : SITE + '/#analysis?card=' + id}; }); });

  // A link to one Analysis card: open its section if it is folded, bring it into view, and mark it for a moment.
  var toCard = function () {
    var m = /^#analysis\?card=([a-z0-9-]+)/.exec(location.hash); if (!m) return;
    var c = cards.filter(function (x) { return x.dataset.card === m[1]; })[0]; if (!c) return;
    var e = c; while (e && e.tagName !== 'H2') e = e.previousElementSibling || e.parentNode.previousElementSibling && null || (e.parentNode && e.parentNode.id !== 'ax' ? e.parentNode : null);
    if (e && e.classList.contains('acc-h') && !e.classList.contains('open')) e.click();
    setTimeout(function () { var y = c.getBoundingClientRect().top + window.scrollY - 140; window.scrollTo({top: Math.max(0, y)}); c.classList.add('shr-hit'); setTimeout(function () { c.classList.remove('shr-hit'); }, 2600); }, 80);
  };
  window.addEventListener('hashchange', toCard); toCard();

  // ---------- a group's, a union's or a funder's card: its own share row ----------
  var short$ = function (v) { return v >= 1e9 ? '$' + (v / 1e9).toFixed(1) + 'B' : v >= 1e6 ? '$' + (v >= 1e7 ? Math.round(v / 1e6) : (v / 1e6).toFixed(1)) + 'M' : v >= 1e3 ? '$' + Math.round(v / 1e3) + 'K' : '$' + Math.round(v); };
  var nameOf = function (det) { var h = det.querySelector('h3'); if (!h) return ''; var t = ''; h.childNodes.forEach(function (n) { if (n.nodeType === 3) t += n.textContent; }); return t.trim(); };
  var detailInfo = function (det, kind) {
    if (kind === 'member') return LAST_MEMBER;
    var name = nameOf(det); if (!name) return null;
    var id = slug(name);
    if (kind === 'funder') {
      var r = (window.FUNDER_ROWS || []).filter(function (x) { return x.name === name; })[0]; if (!r) return null;
      var parts = []; if (r.opp) parts.push(short$(r.opp) + ' to groups against BAAJA'); if (r.sup) parts.push(short$(r.sup) + ' to groups for it');
      return {title: name, text: name + ' gave ' + (parts.join(' and ') || 'grants to groups on BAAJA') + ', the bipartisan permitting bill. See where the money went:', url: has('funders', id) ? SITE + '/f/' + id : SITE + '/funders?where=all'};
    }
    var o = (typeof ORGS !== 'undefined' ? ORGS : []).filter(function (x) { return x.name === name; })[0], side = o ? o.side : 'Supports';
    return {title: name, text: name + (side === 'Opposes' ? ' is against BAAJA' : side === 'Supports' ? ' is for BAAJA' : ' is split on BAAJA') + ', the bipartisan permitting bill. ' + (kind === 'union' ? 'See every union and group on record:' : 'See who funds it:'),
            url: kind === 'group' && has('groups', id) ? SITE + '/g/' + id : SITE + '/groups'};
  };
  var detailShare = function (det, kind) { if (!det.hidden && det.firstChild && !det.querySelector(':scope > .shr-open')) attach(det, det, function () { return detailInfo(det, kind); }); };
  [['b-detail', 'group'], ['un-detail', 'union'], ['f-detail', 'funder'], ['d-detail', 'member']].forEach(function (p) {
    var det = $(p[0]); if (!det || !window.MutationObserver) return;
    new MutationObserver(function () { detailShare(det, p[1]); }).observe(det, {childList: true, attributes: true, attributeFilter: ['hidden']});
  });

  // A link to one group (#unions?g=sierra-club) or one funder (#funding?f=arnold-ventures): open its card once the chart is drawn.
  (function () {
    var h = location.hash, q = new URLSearchParams(h.split('?')[1] || ''), g = /^#(unions|groups)/.test(h) && q.get('g'), f = /^#fund/.test(h) && q.get('f');
    if (!g && !f) return;
    var tries = 0, go = function () {
      if (g) {
        var o = (typeof ORGS !== 'undefined' ? ORGS : []).filter(function (x) { return slug(x.name) === g; })[0], svg = document.getElementById('un');
        if (o && window.OPEN_GROUP && svg && svg.querySelector('g')) { var node = null; d3.select(svg).selectAll('g').each(function (d) { if (d && d.k && d.k.group && d.k.group.name === o.name) node = this; }); window.OPEN_GROUP(o, node || svg); return; }
      } else {
        var r = (window.FUNDER_ROWS || []).filter(function (x) { return slug(x.name) === f; })[0], fs = document.getElementById('ft');
        if (r && window.OPEN_FUNDER && fs && fs.querySelector('g')) { window.OPEN_FUNDER(r.name); return; }
      }
      if (++tries < 40) setTimeout(go, 150);
    };
    setTimeout(go, 300);
  })();
})();
