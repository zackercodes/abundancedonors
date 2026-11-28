#!/usr/bin/env python3
"""Write the age card (age of the organizations) into public/analysis/index.html from research/ages-analysis.json.

Run analyze-ages.py first. Replaces the 'Age and generation' card, or the block
between the AGE-CARDS markers on later runs.
"""
import json
import re
import statistics as st

PAGE = 'public/analysis/index.html'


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

    # Only the organizations card is published; cards on the ages of named donors and leaders were removed
    # (they rested on estimated birth years and small counts).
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
