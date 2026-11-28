#!/usr/bin/env python3
"""Look up the page title for each statement link that has none, one request per page, and cache the result in
research/statement-titles.json (url -> title, or null when the page would not load). Re-run is incremental."""
import html, json, os, re, subprocess, sys

PAGE, CACHE = 'public/index.html', 'research/statement-titles.json'
s = open(PAGE).read(); i = s.index('const SAID = ') + 13
said = json.JSONDecoder().raw_decode(s[i:])[0]
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
todo = sorted({x['url'] for v in said.values() for x in v if not x.get('title') and x['url'] not in cache})
for u in todo:
    t = None
    if not u.lower().endswith('.pdf'):
        try:
            body = subprocess.run(['curl', '-sL', '--max-time', '15', '-A', 'Mozilla/5.0 (compatible; research)', '--', u], capture_output=True, timeout=25).stdout[:400000].decode('utf-8', 'replace')
            m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)', body, re.I) or re.search(r'<title[^>]*>(.*?)</title>', body, re.I | re.S)
            if m: t = re.sub(r'\s+', ' ', html.unescape(m.group(1))).strip() or None
        except Exception as e:
            print('failed', u, e, file=sys.stderr)
    cache[u] = t; print(('ok   ' if t else 'none ') + u[:90], '|', (t or '')[:80])
    json.dump(cache, open(CACHE, 'w'), indent=1, ensure_ascii=False)
