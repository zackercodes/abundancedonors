#!/usr/bin/env python3
"""Write the age card (age of the organizations) into public/analysis/index.html from research/ages-analysis.json.

Run analyze-ages.py first. Replaces the 'Age and generation' card, or the block
between the AGE-CARDS markers on later runs.
"""
import json
import re
import statistics as st

PAGE = 'public/analysis/index.html'
DEAD = {'The Marcus Foundation', 'Buntrock Foundation for Leadership'}
# Several vehicles of one donor count once.
MERGE = {'Fernwood Group Fund': 'Bloomberg Philanthropies', 'Gates Foundation': 'Breakthrough Energy',
         'Benificus Foundation': 'Climate Imperative Foundation'}


def money(x):
    return '$%sM' % format(round(x / 1e6), ',')


def row(label, sub, a, f, width, unit=''):
    tot = a + f
    pa = round(100 * a / tot) if tot else 0
    return ('<div class="row"><div class="rl"><b>%s</b><span>%s</span></div><div class="track"><div class="bar" style="width:%.1f%%">'
            '<i class="o" style="flex:%d 1 0"></i><i class="s" style="flex:%d 1 0"></i></div></div>'
            '<div class="rv"><span class="ro">%s against</span><span class="rs">%s for</span></div></div>'
            % (label, sub, width, a, f, ('%d%s' % (a, unit)) if unit is not None else '%d%%' % pa,
               ('%d%s' % (f, unit)) if unit is not None else '%d%%' % (100 - pa)))


def main():
    d = json.load(open('research/ages-analysis.json'))
    hh = {}
    for f in d['funders']:
        if f['part'] != 'living' or f['funder'] in DEAD:
            continue
        k = MERGE.get(f['funder'], f['funder'])
        m = hh.setdefault(k, dict(name=k, age=f['age'], against=0, for_=0))
        m['against'] += f['against']
        m['for_'] += f['for_']
        if k == f['funder']:
            m['age'] = f['age']
    P = list(hh.values())
    for p in P:
        p['pro'] = p['for_'] > p['against']
    bands = [('Under 65', 0, 65), ('65 to 79', 65, 80), ('80 and over', 80, 200)]
    rows, n_max = [], max(sum(lo <= p['age'] < hi for p in P) for _, lo, hi in bands)
    for lab, lo, hi in bands:
        b = [p for p in P if lo <= p['age'] < hi]
        a, f = sum(not p['pro'] for p in b), sum(p['pro'] for p in b)
        rows.append(row(lab, '%d donors · %s' % (len(b), money(sum(p['against'] + p['for_'] for p in b))), a, f, 100 * len(b) / n_max, ''))
    med_a = st.median([p['age'] for p in P if not p['pro']])
    med_f = st.median([p['age'] for p in P if p['pro']])
    old = [p for p in P if p['age'] >= 80]
    koch = next(p for p in P if p['name'].startswith('Stand Together'))
    old_for = sum(p['for_'] for p in old)
    old_all = sum(p['for_'] + p['against'] for p in old)
    ex = (old_for - koch['for_']) / (old_all - koch['for_'] - koch['against'])
    card1 = ('<article class="card"><div class="ch"><h3>Age of the living donors</h3><span class="chip have">Researched</span></div>'
             '<p class="q">Are younger donors more likely to fund the pro side?</p>'
             '<div class="tiles"><div><b class="ro">%d</b><span>median age, donors giving mostly against</span></div>'
             '<div><b class="rs">%d</b><span>median age, donors giving mostly for</span></div></div>'
             '<p>Donors counted by which side gets most of their money:</p><div class="bars">%s</div>'
             '<p>Yes, by head count: the younger the donor, the more likely the money leans pro. By dollars the picture flips at the top, '
             'because Stand Together, the donor network founded by Charles Koch (%d), accounts for %s of the %s that donors over 80 gave to pro groups. Without it that band is %d%% for.</p>'
             '<p class="note">%d living donors or couples with a published or estimated birth year; a couple counts once at its average age, '
             'and several foundations of one donor are merged.</p></article>'
             % (round(med_a), round(med_f), ''.join(rows), round(koch['age']), money(koch['for_']), money(old_for), round(100 * ex), len(P)))

    G = [g for g in d['groups'] if g['side'] in ('against', 'for')]
    ga = [g['age'] for g in G if g['side'] == 'against']
    gf = [g['age'] for g in G if g['side'] == 'for']
    rows, n_max = [], 0
    gb = [('Under 50', 0, 50), ('50 to 64', 50, 65), ('65 and over', 65, 200)]
    n_max = max(sum(lo <= g['age'] < hi for g in G) for _, lo, hi in gb)
    for lab, lo, hi in gb:
        a, f = sum(lo <= v < hi for v in ga), sum(lo <= v < hi for v in gf)
        rows.append(row(lab, '%d leaders' % (a + f), a, f, 100 * (a + f) / n_max, ''))
    un = [u['age'] for u in d['unions_rows']]
    card2 = ('<article class="card"><div class="ch"><h3>Age of the groups\' leaders</h3><span class="chip have">Researched, with gaps</span></div>'
             '<p class="q">Are the groups for the bill run by younger people?</p>'
             '<div class="tiles"><div><b class="ro">%d</b><span>median age, leaders of groups against</span></div>'
             '<div><b class="rs">%d</b><span>median age, leaders of groups for</span></div></div>'
             '<div class="bars">%s</div>'
             '<p>The gap points the same way as the donors but is too small, on too few people, to call. '
             'The %d union presidents, all for the bill, have a median age of %d, about the same as the opposing groups\' leaders.</p>'
             '<p class="note">A birth year was found for %d of the 57 groups that took a side; many are estimated from a degree year. '
             'Most of the missing leaders run pro groups founded after 2012, so the true gap is probably wider.</p></article>'
             % (round(st.median(ga)), round(st.median(gf)), ''.join(rows), len(un), round(st.median(un)), len(G)))

    rows_src = [r for p in ('research/ages-groups-against.json', 'research/ages-groups-for.json') for r in json.load(open(p))['rows']]
    side = {g['org']: g['side'] for g in d['groups']}
    seen, orgs = set(), []
    for r in rows_src:
        if r.get('kind') == 'union' or r['org'] in seen or not r.get('founded'):
            continue
        seen.add(r['org'])
        orgs.append((r['org'], r['founded']))
    # side for every group, including those with no leader birth year
    text = open('public/index.html').read()
    page_orgs = json.loads(re.search(r'const ORGS = (\[.*?\]);\n', text, re.S).group(1))
    norm = lambda s: re.sub(r'[^a-z0-9]+', ' ', re.sub(r'\(.*?\)', '', s).lower().replace('&', 'and')).strip()
    pside = {norm(o['name']): {'Opposes': 'against', 'Supports': 'for'}.get(o['side']) for o in page_orgs}
    O = []
    for name, founded in orgs:
        s = pside.get(norm(name)) or next((v for k, v in pside.items() if k.startswith(norm(name)) or norm(name).startswith(k)), None)
        if s:
            O.append((s, founded))
    eras = [('Founded before 1970', 0, 1970), ('1970 to 1999', 1970, 2000), ('2000 to 2011', 2000, 2012), ('2012 or later', 2012, 3000)]
    n_max = max(sum(lo <= y < hi for _, y in O) for _, lo, hi in eras)
    rows = []
    for lab, lo, hi in eras:
        a = sum(s == 'against' and lo <= y < hi for s, y in O)
        f = sum(s == 'for' and lo <= y < hi for s, y in O)
        rows.append(row(lab, '%d groups' % (a + f), a, f, 100 * (a + f) / n_max, ''))
    card3 = ('<article class="card"><div class="ch"><h3>Age of the organizations</h3><span class="chip have">Researched</span></div>'
             '<p class="q">Is this old institutions against new ones?</p>'
             '<div class="tiles"><div><b class="ro">%d</b><span>median years since founding, groups against</span></div>'
             '<div><b class="rs">%d</b><span>median years since founding, groups for</span></div></div>'
             '<div class="bars">%s</div>'
             '<p>Of the groups against, %d of %d were founded before 2000; of the groups for, %d of %d were founded in 2000 or later.</p>'
             '<p class="note">All %d groups that took a side and have a published founding year. Founding years are the standard published dates; a few were not re-checked.</p></article>'
             % (round(st.median([2026 - y for s, y in O if s == 'against'])), round(st.median([2026 - y for s, y in O if s == 'for'])),
                ''.join(rows),
                sum(s == 'against' and y < 2000 for s, y in O), sum(s == 'against' for s, _ in O),
                sum(s == 'for' and y >= 2000 for s, y in O), sum(s == 'for' for s, _ in O), len(O)))

    # Only the organizations card is published. The donor and leader cards rested on estimated birth years of named
    # people and on small counts (card1, card2 above are still computed so analyze-ages.py output stays checked).
    block = '<!--AGE-CARDS-->' + card3 + '<!--/AGE-CARDS-->'
    s = open(PAGE).read()
    if '<!--AGE-CARDS-->' in s:
        s2 = re.sub(r'<!--AGE-CARDS-->.*?<!--/AGE-CARDS-->', lambda m: block, s, flags=re.S)
    else:
        m = re.search(r'<article class="card"><div class="ch"><h3>Age and generation</h3>.*?</article>', s, re.S)
        assert m, 'age card not found'
        s2 = s[:m.start()] + block + s[m.end():]
    open(PAGE, 'w').write(s2)
    print(re.sub(r'<[^>]+>', ' | ', block))


if __name__ == '__main__':
    main()
