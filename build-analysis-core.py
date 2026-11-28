#!/usr/bin/env python3
"""Rebuild the Analysis cards that are computed straight from the grant roll-up.

These ten cards used to be written once by hand. Each is now built from the same roll-up the Funders tab uses
(analysis_data.rollup), so a change to the grant data reaches every card. Run after build-donors.py and before
build-analysis-tab.py. `--check` prints each card's numbers next to the ones on the page without writing.
"""
import collections
import html
import re
import sys

sys.dont_write_bytecode = True
from analysis_data import consts, rollup  # noqa: E402

PAGE = 'public/analysis/index.html'
E = html.escape


def money(x):
    x = x or 0
    if abs(x) >= 1e9:
        return '$%.1fB' % (x / 1e9)
    if abs(x) >= 1e6:
        return '$%sM' % format(round(x / 1e6), ',')
    if abs(x) >= 1e3:
        return '$%sK' % format(round(x / 1e3), ',')
    return '$%d' % round(x)


def pct(a, b):
    return round(100 * a / b) if b else 0


def card(title, q, body, note=None):
    return ('<article class="card"><div class="ch"><h3>%s</h3><span class="chip have">Data on hand</span></div><p class="q">%s</p>%s%s</article>'
            % (E(title, quote=False), E(q, quote=False), body, '<p class="note">%s</p>' % note if note else ''))


def bars(groups):
    """groups: [(label, funders)] in display order; one against/for bar per group, widths relative to the largest."""
    rows = []
    tot = [(lab, fs, sum(f['opp'] for f in fs), sum(f['sup'] for f in fs)) for lab, fs in groups]
    top = max((o + s for _, _, o, s in tot), default=0) or 1
    for lab, fs, o, s in tot:
        n = len(fs)
        rows.append('<div class="row"><div class="rl"><b>%s</b><span>%d funder%s · %s</span></div><div class="track"><div class="bar" style="width:%.1f%%">'
                    '<i class="o" style="flex:%d 1 0"></i><i class="s" style="flex:%d 1 0"></i></div></div>'
                    '<div class="rv"><span class="ro">%d%% against</span><span class="rs">%d%% for</span></div></div>'
                    % (E(lab, quote=False), n, '' if n == 1 else 's', money(o + s), 100 * (o + s) / top, o or 1, s or 1, pct(o, o + s), 100 - pct(o, o + s) if o + s else 0))
    return '<div class="bars">%s</div>' % ''.join(rows)


def last_year(g):
    ys = re.findall(r'(?:19|20)\d\d', str(g.get('years') or ''))
    return int(ys[-1]) if ys else None


def build(C=None):
    C = C or consts()
    F = [f for f in rollup(C).values() if f['sided'] > 0]
    A, S = sum(f['opp'] for f in F), sum(f['sup'] for f in F)
    out = {}
    out['Overall split'] = card(
        'Overall split', 'Of every documented grant dollar to a group that took a side, how much went to each side?',
        '<div class="split"><div class="o" style="flex:%d 1 0"><b>%s</b><span>against · %d%%</span></div><div class="s" style="flex:%d 1 0"><b>%s</b><span>for · %d%%</span></div></div>'
        % (A, money(A), pct(A, A + S), S, money(S), 100 - pct(A, A + S)),
        '%d funders, %s in documented grants. Grants are multi-year totals, mostly 2021 to 2025; a few larger gifts announced in 2020 are included. This is not a yearly figure.'
        % (len(F), money(A + S)))
    out['Funders who pick one side, and funders who fund both'] = card(
        'Funders who pick one side, and funders who fund both', 'How many funders are on one side only, and how much of the money comes from funders who back both?',
        bars([('Fund only groups against', [f for f in F if f['opp'] and not f['sup']]), ('Fund both sides', [f for f in F if f['opp'] and f['sup']]),
              ('Fund only groups for', [f for f in F if f['sup'] and not f['opp']])]),
        'The both-sides funders are the persuadable ones: they already give to pro-permitting groups.')
    yr = collections.defaultdict(lambda: [0, 0])
    for f in F:
        for g in f['gifts']:
            y = last_year(g)
            if g['k'] in ('opp', 'sup') and y:
                yr[y][0 if g['k'] == 'opp' else 1] += g['amount']
    ys = [y for y in range(2021, 2026)]
    top = max(max(yr[y]) for y in ys) or 1
    out['Year by year'] = card(
        'Year by year', 'Is the money moving toward the pro side over time?',
        '<div class="years">%s</div>' % ''.join(
            '<div class="yr"><div class="cols"><i class="o" style="height:%d%%" title="%s against"></i><i class="s" style="height:%d%%" title="%s for"></i></div><b>%d</b><span class="ro">%s</span><span class="rs">%s</span></div>'
            % (round(100 * yr[y][0] / top), money(yr[y][0]), round(100 * yr[y][1] / top), money(yr[y][1]), y, money(yr[y][0]), money(yr[y][1])) for y in ys),
        'By the last year of each grant. 2025 is incomplete: most 2025 tax filings are not public yet, so the drop is a reporting lag, not a fall in giving.')
    ca = [f for f in F if f['state'] == 'CA']
    sf = [f for f in ca if f['city'] == 'San Francisco']
    noloc = [f for f in F if not f['state']]
    out['San Francisco, California, United States'] = card(
        'San Francisco, California, United States', 'Where are the funders based, and does the split change with place?',
        bars([('San Francisco', sf), ('Rest of California', [f for f in ca if f['city'] != 'San Francisco']), ('Rest of the US', [f for f in F if f['state'] and f['state'] != 'CA'])]),
        'Based on the funder\'s headquarters. %d funders with no known location are left out.' % len(noloc))
    city = collections.defaultdict(list)
    for f in ca:
        if f['city']:
            city[f['city']].append(f)
    top6 = sorted(city.items(), key=lambda kv: -sum(f['sided'] for f in kv[1]))[:6]
    out['California, city by city'] = card('California, city by city', 'Which California cities hold the money?', bars(top6))
    st = collections.defaultdict(list)
    for f in F:
        if f['state']:
            st[f['state']].append(f)
    top6s = sorted(st.items(), key=lambda kv: -sum(f['sided'] for f in kv[1]))[:6]
    out['State by state'] = card('State by state', 'Which states outside California matter most?', bars(top6s),
                                 'Virginia is almost all Stand Together (the Koch network), which funds only the pro side.' if any(k == 'VA' for k, _ in top6s) else None)
    CAT = [('living', 'A living donor'), ('legacy', 'A donor who has died'), ('pass-through', 'A pass-through (donor not visible)'), ('institution', 'An institution'), ('unknown', 'Not yet researched')]
    out['Who is behind the money'] = card(
        'Who is behind the money', 'Is the money directed by a living person, a board carrying out the wishes of someone who has died, or an institution?',
        bars([(lab, [f for f in F if f['cat'] == k]) for k, lab in CAT]),
        'Pass-throughs are donor-advised funds and regranters, where the original donor cannot be seen. '
        'Much of the pro-permitting giving by living donors such as Sergey Brin, John and Laura Arnold, and Dustin Moskovitz and Cari Tuna '
        'went to groups with no stated position on the bill, which are not counted here, so the living-donor row leans further against than their giving overall.')
    # How each living donor made their money: sorted by hand from public biographies (see the card's note).
    WEALTH = {'Technology': ['Bezos Earth Fund', 'Sergey Brin Family Foundation', 'Open Philanthropy', 'Breakthrough Energy Action', 'Breakthrough Energy Foundation',
                             'Schmidt Family Foundation', 'Skyline Foundation', 'Gates Foundation', 'Hopper-Dean Foundation'],
              'Finance and investing': ['Bloomberg Philanthropies', 'Arnold Ventures', 'Heising-Simons Foundation', 'Freedom Together Foundation', 'Sea Change Foundation',
                                        'Crankstart Foundation', 'Action Now Initiative'],
              'Inherited or family fortune': ['The Kendeda Fund', 'Arcus Foundation', 'Catena Foundation', 'Quadrivium Foundation', 'Global Village Charitable Trust']}
    liv = [f for f in F if f['cat'] == 'living']
    placed = {n for ns in WEALTH.values() for n in ns}
    out["Where the living donors' money came from"] = card(
        "Where the living donors' money came from", 'Among living donors, does tech money lean differently from finance money or inherited money?',
        bars([(lab, [f for f in liv if f['name'] in ns]) for lab, ns in WEALTH.items()] + [('Other or not yet researched', [f for f in liv if f['name'] not in placed])]),
        'My own sorting of %d living donors from their public biographies; a first pass, not yet checked one by one.' % len(liv))
    order = sorted(F, key=lambda f: -f['sided'])
    tot = A + S
    out['How concentrated the money is'] = card(
        'How concentrated the money is', 'Does a handful of funders account for most of it?',
        '<div class="kpi">%s</div>' % ''.join('<div><b>%d%%</b><span>from the top %s</span></div>' % (pct(sum(f['sided'] for f in order[:n]), tot), lab)
                                              for n, lab in ((5, '5 funders'), (10, '10'), (20, '20'))),
        'Of %s from %d funders.' % (money(tot), len(F)))
    TYPE = [('foundation', 'Foundations'), ('donor-advised fund', 'Donor-advised funds'), ('other', 'Other nonprofits and funds'), ('government', 'Government grants'), ('corporate', 'Companies'), ('union', 'Unions')]
    known = {k for k, _ in TYPE}
    groups = [(lab, [f for f in F if (f['type'] or 'other') == k or (k == 'other' and (f['type'] or 'other') not in known)]) for k, lab in TYPE]
    groups = sorted([g for g in groups if g[1]], key=lambda g: -sum(f['sided'] for f in g[1]))
    out['What kind of funder'] = card('What kind of funder', 'Does the split change between foundations, donor-advised funds, companies and government?', bars(groups))
    return out, F


def nums(h):
    t = re.sub(r'<[^>]+>', ' ', re.sub(r'style="flex:(\d+) 1 0"', r'>[\1]<x', h))
    return re.sub(r'\s+', ' ', t).strip()


def main():
    s = open(PAGE, encoding='utf-8').read()
    out, F = build()
    check = '--check' in sys.argv
    for title, h in out.items():
        m = re.search(r'<article class="card[^"]*">(?:(?!<article).)*?<h3>%s</h3>.*?</article>' % re.escape(html.escape(title, quote=False)), s, re.S)
        assert m, 'card not found: ' + title
        if check:
            same = m.group(0) == h
            print('%-58s %s' % (title, 'identical' if same else 'DIFFERS'))
            if not same:
                print('   page :', nums(m.group(0))[:900]); print('   built:', nums(h)[:900])
        else:
            s = s[:m.start()] + h + s[m.end():]
    if not check:
        open(PAGE, 'w', encoding='utf-8').write(s)
        print('rebuilt %d cards from %d funders' % (len(out), len(F)))


if __name__ == '__main__':
    main()
