#!/usr/bin/env python3
"""Refresh the grant totals that some research files store, from the grant roll-up.

research/analysis-rollup.json, the per-household grant totals in research/analysis-fec.json and the funder rows
and district sums in research/analysis-districts.json are all derived from the page's DONORS data. Run this after
build-donors.py, then analyze-ages.py, so every Analysis card is built from the same numbers.
"""
import json
import sys

sys.dont_write_bytecode = True
from analysis_data import consts, rollup  # noqa: E402


def dump(path, obj):
    json.dump(obj, open(path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


def main():
    C = consts(); R = rollup(C)
    dump('research/analysis-rollup.json', sorted(R.values(), key=lambda r: -r['sided']))
    changed = []
    # Political giving: each household's grants against and for.
    p = 'research/analysis-fec.json'; f = json.load(open(p, encoding='utf-8'))
    for h in f['households']:
        r = R.get(h['funder']) or {'opp': 0, 'sup': 0}
        if (h.get('grants_against') or 0, h.get('grants_for') or 0) != (r['opp'], r['sup']):
            changed.append('giving: %s' % h['funder'])
        h['grants_against'], h['grants_for'] = r['opp'], r['sup']
    dump(p, f)
    # Districts: funder rows, the sum for each district, and each member's current position.
    p = 'research/analysis-districts.json'; d = json.load(open(p, encoding='utf-8'))
    POS = {'Opposes': 'Opposes', 'Supports': 'Supports'}
    pos = {}
    for m in C['DELEG']:
        if m['d'] != 'S':
            pos['CA-%02d' % int(m['d'])] = POS.get(m['pos'], 'No position')
    for x in d['rows']:
        if x.get('role') == 'funder':
            r = R.get(x['name']) or {'opp': 0, 'sup': 0}
            if (x.get('opp') or 0, x.get('sup') or 0) != (r['opp'], r['sup']):
                changed.append('district funder: %s' % x['name'])
            x['opp'], x['sup'] = r['opp'], r['sup']
        if x.get('district') in pos and x.get('member_position') != pos[x['district']]:
            changed.append('member position: %s %s -> %s' % (x['district'], x.get('member_position'), pos[x['district']]))
            x['member_position'] = pos[x['district']]
    for b in d['by_district']:
        fs = sorted([x for x in d['rows'] if x.get('role') == 'funder' and x.get('district') == b['district'] and (x['opp'] + x['sup']) > 0], key=lambda x: -(x['opp'] + x['sup']))
        new = (len(fs), sum(x['opp'] for x in fs), sum(x['sup'] for x in fs))
        if (b.get('n_funders'), b.get('opp'), b.get('sup')) != new:
            changed.append('district sum: %s' % b['district'])
        b['n_funders'], b['opp'], b['sup'] = new
        b['names'] = [x['name'] for x in fs]
        if b['district'] in pos:
            b['member_position'] = pos[b['district']]
    dump(p, d)
    print('refreshed; %d stored values changed' % len(changed))
    for c in changed:
        print('  ', c)


if __name__ == '__main__':
    main()
