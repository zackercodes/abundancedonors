#!/usr/bin/env python3
"""Shared loader for the analysis page: reads the main page's data constants and rolls grants up by funder,
the same way the Funding tab does. Run directly to write research/analysis-rollup.json."""
import json
import re

PAGE = 'public/index.html'
AUTO = {'individual': 'living', 'donor-advised fund': 'pass-through', 'union': 'institution', 'government': 'institution', 'corporate': 'institution'}


def consts():
    s = open(PAGE, encoding='utf-8').read()
    def c(name, close):
        return json.loads(re.search(r'const %s = (.*?%s);\n' % (name, close), s, re.S).group(1))
    return dict(ORGS=c('ORGS', r'\]'), DONORS=c('DONORS', r'\}'), EXTRA=c('EXTRA', r'\}'), FUNDERS=c('FUNDERS', r'\}'),
                LIVING=c('LIVING', r'\}'), UNIONS=c('UNIONS', r'\}'), BREAK=c('BREAK', r'\}'), DELEG=c('DELEG', r'\]'))


def rollup(C):
    side = {o['name']: o['side'] for o in C['ORGS']}
    by = {}
    for grp, D in C['DONORS'].items():
        for x in D.get('donors') or []:
            key = x.get('key') or x['name']
            st = x.get('state') or ''
            r = by.setdefault(key, dict(name=key, type=x.get('type'), city=x.get('city') or '', state=st.upper() if len(st) == 2 else st, opp=0, sup=0, non=0, total=0, gifts=[]))
            # a gift marked not-counted stays on the group's card but adds to neither side
            k = 'non' if x.get('nc') else {'Opposes': 'opp', 'Supports': 'sup'}.get(side.get(grp), 'non')
            a = x.get('amount') or 0
            r[k] += a; r['total'] += a
            r['gifts'].append(dict(grp=grp, k=k, amount=a, years=x.get('years'), what=x.get('what'), source=x.get('source'), conf=x.get('conf'), soft=False))
    for key, ex in C['EXTRA'].items():
        r = by.setdefault(key, dict(name=key, type=ex.get('type'), city=ex.get('city') or '', state=ex.get('state') or '', opp=0, sup=0, non=0, total=0, gifts=[]))
        for g in ex['gifts']:
            r['sup'] += g['amount']; r['total'] += g['amount']
            r['gifts'].append(dict(grp=g['grp'], k='sup', amount=g['amount'], years=g.get('years'), what=None, source=g.get('source'), conf='high', soft=True))
    for r in by.values():
        L = C['LIVING'].get(r['name'])
        r['cat'] = (L and L.get('category')) or AUTO.get(r['type']) or 'unknown'
        r['people'] = [d['name'] for d in (L or {}).get('donors') or []]
        r['sided'] = r['opp'] + r['sup']
    return by


if __name__ == '__main__':
    C = consts(); by = rollup(C)
    rows = sorted(by.values(), key=lambda r: -r['sided'])
    json.dump(rows, open('research/analysis-rollup.json', 'w'), indent=1, ensure_ascii=False)
    sided = [r for r in rows if r['sided'] > 0]
    print(len(rows), len(sided), sum(r['opp'] for r in sided), sum(r['sup'] for r in sided))
    import collections
    print(collections.Counter(r['cat'] for r in sided)); print(collections.Counter(r['type'] for r in sided))
    print(sum(1 for r in sided if r['state'] == 'CA'), [r['name'] for r in sided if r['cat']=='living'][:60])
    print(collections.Counter(o['side'] for o in C['ORGS']))
