#!/usr/bin/env python3
"""Write `const SAID = {...}` into public/index.html: for each group, the public statements, posts and press
items about S. 5653 that were opened and read.

Inputs: research/analysis-timeline.json (first statement and first explicit side per group, plus the groups
that changed position), research/statements-*.json (deeper per-group research), orgs.json (the evidence link
behind each group's side). Items are de-duplicated by URL and listed newest first."""
import glob, json, re

PAGE = 'public/index.html'
s = open(PAGE).read()
known = {o['name'] for o in json.loads(re.search(r'const ORGS = (\[.*?\]);\n', s, re.S).group(1))}
out = {}

def key(u):
    u = re.sub(r'^https?://web\.archive\.org/web/\d+/', '', u or '')
    return re.sub(r'^https?://(www\.)?', '', u).rstrip('/').lower()

def add(name, it):
    if name not in known or not re.match(r'^https?://', it.get('url') or ''): return
    rows = out.setdefault(name, [])
    k = key(it['url'])
    for r in rows:
        if key(r['url']) == k:
            for f, v in it.items():
                if v and not r.get(f): r[f] = v
            return
    rows.append({f: v for f, v in it.items() if v})

# Deeper research first, so its fuller wording wins when the same page appears twice.
for path in sorted(glob.glob('research/statements-*.json')):
    for name, items in json.load(open(path)).get('groups', {}).items():
        for it in items:
            add(name, {f: it.get(f) for f in ('date', 'form', 'outlet', 'title', 'quote', 'what', 'url')})

T = json.load(open('research/analysis-timeline.json'))
for m in T['movers']:
    for end in ('from', 'to'):
        add(m['name'], {'date': m[end].get('date'), 'form': 'statement', 'what': m[end].get('stance'), 'url': m[end].get('url')})
for p in T['positions']:
    add(p['name'], {'date': p.get('date'), 'form': p.get('form'), 'what': p.get('what'), 'url': p.get('url')})
    if p.get('side_declared_url'):
        add(p['name'], {'date': p.get('side_declared_date'), 'form': 'statement', 'what': 'First explicit statement of its side on the bill.', 'url': p['side_declared_url']})
for o in json.load(open('orgs.json')):
    if o.get('side') in ('Opposes', 'Supports'):
        add(o['family'], {'form': 'source for its side', 'what': o.get('role'), 'url': o.get('evidence_url')})

for rows in out.values():
    rows.sort(key=lambda r: r.get('date') or '', reverse=True)
blob = 'const SAID = ' + json.dumps(out, ensure_ascii=False).replace('</', '<\\/') + ';\n'
s, n = re.subn(r'const SAID = .*?;\n', lambda m: blob, s, count=1)
assert n == 1, 'SAID line not found'
open(PAGE, 'w').write(s)
print(len(out), 'groups,', sum(len(v) for v in out.values()), 'items; none for:', sorted(known - set(out)))
