#!/usr/bin/env python3
"""Fill `const BREAK` (the per-entity revenue behind each group's card) for groups that have no line-by-line
breakdown, from orgs.json: one entry per legal entity with its total revenue, fiscal year and filing link,
marked as not broken out. Without this the card summed nothing and showed $0."""
import json
PAGE = 'public/index.html'
s = open(PAGE).read()
def const(name):
    i = s.index('const %s = ' % name) + len('const %s = ' % name)
    v, end = json.JSONDecoder().raw_decode(s[i:]); return v, i, i + end
ORGS, _, _ = const('ORGS'); BREAK, a, b = const('BREAK')
fam = {}
for o in json.load(open('orgs.json')): fam.setdefault(o['family'], []).append(o)
added, none = [], []
for g in ORGS:
    if BREAK.get(g['name']): continue
    ents = [{'name': o['entity'], 'year': int(o['fiscal_year']), 'total': o['revenue'], 'parts': {'unsplit': o['revenue']}, 'url': o.get('filing_url') or ''}
            for o in fam.get(g['name'], []) if o.get('revenue') and o.get('fiscal_year')]
    if ents: BREAK[g['name']] = ents; added.append(g['name'])
    else: none.append(g['name'])
    if ents and g.get('rev') and abs(sum(e['total'] for e in ents) - g['rev']) > 1: print('MISMATCH', g['name'], sum(e['total'] for e in ents), g['rev'])
open(PAGE, 'w').write(s[:a] + json.dumps(BREAK, ensure_ascii=False).replace('</', '<\\/') + s[b:])
print('filled', len(added), '| no filing on record:', none)
