#!/usr/bin/env python3
"""Age of principals versus position on the bill.

Reads research/ages-groups-against.json, ages-groups-for.json, ages-funders.json
and the page's own ORGS / DONORS / LIVING data. Prints the comparison; writes
research/ages-analysis.json.
"""
import collections
import json
import math
import random
import re
import statistics as st

YEAR = 2026
PAGE = 'public/index.html'


def page_const(text, name, close):
    return json.loads(re.search(r'const %s = (.*?%s);\n' % (name, close), text, re.S).group(1))


def norm(s):
    s = re.sub(r'\(.*?\)', '', s or '').lower().replace('&', 'and')
    s = re.sub(r'^the ', '', s.strip())
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def pearson(x, y):
    n = len(x)
    if n < 3:
        return None
    mx, my = sum(x) / n, sum(y) / n
    sx = math.sqrt(sum((a - mx) ** 2 for a in x))
    sy = math.sqrt(sum((b - my) ** 2 for b in y))
    if not sx or not sy:
        return None
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy)


def spearman(x, y):
    return pearson(ranks(x), ranks(y))


def perm_p(x, y, stat, n=20000, seed=7):
    """Two-sided permutation p-value for stat(x, y)."""
    obs = stat(x, y)
    if obs is None:
        return None
    rnd = random.Random(seed)
    y = list(y)
    hits = 0
    for _ in range(n):
        rnd.shuffle(y)
        s = stat(x, y)
        if s is not None and abs(s) >= abs(obs) - 1e-12:
            hits += 1
    return (hits + 1) / (n + 1)


def mean_diff(x, y):
    a = [v for v, g in zip(x, y) if g == 1]
    b = [v for v, g in zip(x, y) if g == 0]
    if not a or not b:
        return None
    return sum(a) / len(a) - sum(b) / len(b)


def describe(label, ages):
    if not ages:
        print(f'  {label:28} n=0')
        return
    q = sorted(ages)
    print(f'  {label:28} n={len(q):2}  median {st.median(q):.0f}  mean {st.mean(q):.0f}  range {q[0]}-{q[-1]}')


def two_group(title, rows, key='age'):
    """rows: dicts with key and side in {'for','against'}."""
    a = [r[key] for r in rows if r['side'] == 'against']
    f = [r[key] for r in rows if r['side'] == 'for']
    print(f'\n{title}')
    describe('against', a)
    describe('for', f)
    x = a + f
    y = [0] * len(a) + [1] * len(f)
    out = {'n_against': len(a), 'n_for': len(f)}
    if len(a) >= 3 and len(f) >= 3:
        r = pearson(x, y)
        d = mean_diff(x, y)
        p = perm_p(x, y, mean_diff)
        print(f'  for minus against: {d:+.1f} years; point-biserial r = {r:+.2f}; permutation p = {p:.3f}')
        out.update(median_against=st.median(a), median_for=st.median(f), mean_against=st.mean(a),
                   mean_for=st.mean(f), diff=d, r=r, p=p)
    return out


def main():
    text = open(PAGE).read()
    orgs = page_const(text, 'ORGS', r'\]')
    donors = page_const(text, 'DONORS', r'\}')
    living = page_const(text, 'LIVING', r'\}')
    side_of = {o['name']: {'Opposes': 'against', 'Supports': 'for'}.get(o['side'], 'neutral') for o in orgs}
    org_by_norm = {norm(o['name']): o for o in orgs}
    result = {}

    # ---------- groups ----------
    rows = []
    for path in ('research/ages-groups-against.json', 'research/ages-groups-for.json'):
        for r in json.load(open(path))['rows']:
            rows.append(r)
    groups, unions, missing = [], [], []
    for r in rows:
        kind = r.get('kind', 'group')
        o = org_by_norm.get(norm(r['org']))
        if kind != 'union' and not o:
            cands = [v for k, v in org_by_norm.items() if k.startswith(norm(r['org'])) or norm(r['org']).startswith(k)]
            o = cands[0] if cands else None
        rec = dict(org=r['org'], leader=r.get('leader'), birth=r.get('birth_year'), method=r.get('method'),
                   founded=r.get('founded'), kind=kind)
        if kind == 'union':
            rec['side'] = 'for'
        elif o:
            rec['side'] = side_of[o['name']]
            rec['rev'] = o.get('rev') or 0
            rec['org_kind'] = o.get('kind')
        else:
            print('!! no page match for', r['org'])
            continue
        if rec['birth']:
            rec['age'] = YEAR - rec['birth']
        else:
            missing.append(rec['org'])
        if rec['founded']:
            rec['org_age'] = YEAR - rec['founded']
        (unions if kind == 'union' else groups).append(rec)
    seen = {norm(g['org']) for g in groups}
    print('groups on page with no row:', [o['name'] for o in orgs if norm(o['name']) not in seen and
                                          not any(s.startswith(norm(o['name'])) or norm(o['name']).startswith(s) for s in seen)])
    print('no birth year:', missing)

    # one age per org (mean of co-leaders)
    def per_org(recs, key):
        d = collections.defaultdict(list)
        meta = {}
        for r in recs:
            if key in r:
                d[r['org']].append(r[key])
                meta[r['org']] = r
        return [dict(meta[o], **{key: sum(v) / len(v)}) for o, v in d.items()]

    g_age = per_org(groups, 'age')
    result['groups_leader_age'] = two_group('GROUPS: leader age (for vs against, neutral left out)', g_age)
    stated = [g for g in g_age if g['method'] in ('stated', 'age-in-article')]
    result['groups_leader_age_stated_only'] = two_group('GROUPS: leader age, stated birth years only', stated)
    describe('neutral', [g['age'] for g in g_age if g['side'] == 'neutral'])
    g_org = per_org(groups, 'org_age')
    result['groups_org_age'] = two_group('GROUPS: age of the organization', g_org, key='org_age')
    both = [g for g in g_age if 'org_age' in g and g['side'] != 'neutral']
    if len(both) > 4:
        r = spearman([g['age'] for g in both], [g['org_age'] for g in both])
        print(f'  leader age vs organization age, Spearman rho = {r:+.2f} (n={len(both)})')
        result['leader_vs_org_age_rho'] = r
    # dollars-weighted
    for s in ('against', 'for'):
        w = [(g['age'], g.get('rev', 0)) for g in g_age if g['side'] == s and g.get('rev')]
        if w:
            print(f'  revenue-weighted mean leader age, {s}: {sum(a * b for a, b in w) / sum(b for _, b in w):.0f}')
    u_age = per_org(unions, 'age')
    print('\nUNIONS (all for):')
    describe('union presidents', [u['age'] for u in u_age])
    result['unions'] = {'n': len(u_age), 'median': st.median([u['age'] for u in u_age]) if u_age else None}
    result['groups_plus_unions'] = two_group('GROUPS + UNIONS: leader age', g_age + u_age)

    # ---------- funders ----------
    tot = collections.defaultdict(collections.Counter)
    for g, d in donors.items():
        for r in d.get('donors', []):
            tot[r.get('key') or r['name']][side_of.get(g, 'neutral')] += r.get('amount') or 0
    tot_norm = collections.defaultdict(collections.Counter)
    for k, c in tot.items():
        tot_norm[norm(k)].update(c)
    alias = {
        'breakthrough energy': ['breakthrough energy action', 'breakthrough energy foundation'],
        'open philanthropy good ventures': ['open philanthropy', 'good ventures foundation'],
        'open philanthropy': ['open philanthropy', 'good ventures foundation'],
        'arnold ventures and action now initiative': ['arnold ventures', 'action now initiative'],
        'arnold ventures': ['arnold ventures', 'action now initiative'],
        'stand together and the charles koch foundation institute': ['stand together', 'stand together c4 fund', 'charles koch institute', 'charles koch foundation'],
        'stand together': ['stand together', 'stand together c4 fund', 'charles koch institute', 'charles koch foundation'],
        'freedom together foundation': ['freedom together foundation'],
    }
    fr = json.load(open('research/ages-funders.json'))['rows']
    by_f = collections.defaultdict(list)
    for r in fr:
        by_f[r['funder']].append(r)
    funders, unmatched = [], []
    for name, people in by_f.items():
        keys = alias.get(norm(name), [norm(name)])
        c = collections.Counter()
        for k in keys:
            c.update(tot_norm.get(k, {}))
        if not c:
            for k in tot_norm:
                if k.startswith(norm(name)) or norm(name).startswith(k):
                    c.update(tot_norm[k])
        if not c:
            unmatched.append(name)
            continue
        part = people[0].get('part')
        prim = [p for p in people if p.get('birth_year') and not p.get('death_year') and
                (p.get('role') == 'donor' if part == 'living' else p.get('role') in ('president', 'ceo'))]
        if not prim:
            prim = [p for p in people if p.get('birth_year') and not p.get('death_year')]
        if not prim:
            dead = [p for p in people if p.get('birth_year') and p.get('death_year')]
            if not dead:
                continue
            prim = dead
        against, for_ = c.get('against', 0), c.get('for', 0)
        if against + for_ <= 0:
            continue
        ages = [YEAR - p['birth_year'] for p in prim]
        founded = next((p.get('founded') for p in people if p.get('founded')), None)
        funders.append(dict(funder=name, part=part, people=[p['person'] for p in prim], age=sum(ages) / len(ages),
                            eldest=max(ages), against=against, for_=for_, share_for=for_ / (against + for_),
                            total=against + for_, founded=founded,
                            methods=sorted({p.get('method') for p in prim})))
    print('\nfunder rows with no dollars on the page:', unmatched)

    def funder_block(title, fs):
        print(f'\n{title} (n={len(fs)})')
        out = {'n': len(fs)}
        if len(fs) < 5:
            return out
        x = [f['age'] for f in fs]
        y = [f['share_for'] for f in fs]
        rho = spearman(x, y)
        p = perm_p(x, y, spearman)
        print(f'  age vs share of dollars going to pro groups: Spearman rho = {rho:+.2f}, permutation p = {p:.3f}')
        out.update(rho=rho, p=p)
        for lab, test in (('only against', lambda f: f['share_for'] == 0),
                          ('both sides', lambda f: 0 < f['share_for'] < 1),
                          ('only for', lambda f: f['share_for'] == 1)):
            describe(lab, [f['age'] for f in fs if test(f)])
        lean = [dict(f, side='for' if f['share_for'] > 0.5 else 'against') for f in fs]
        out['lean'] = two_group('  by which side gets most of the money:', lean)
        for lo, hi in ((0, 50), (50, 65), (65, 80), (80, 200)):
            b = [f for f in fs if lo <= f['age'] < hi]
            if b:
                a, f_ = sum(f['against'] for f in b), sum(f['for_'] for f in b)
                print(f'  age {lo}-{hi - 1 if hi < 200 else "+"}: n={len(b):2}  against ${a / 1e6:,.0f}M  for ${f_ / 1e6:,.0f}M  '
                      f'share for {f_ / (a + f_):.0%}')
        return out

    liv = [f for f in funders if f['part'] == 'living']
    leg = [f for f in funders if f['part'] == 'legacy']
    result['funders_living'] = funder_block('FUNDERS, living donors: donor age', liv)
    result['funders_legacy'] = funder_block('FUNDERS, legacy foundations: president age', leg)
    fa = [f for f in funders if f.get('founded')]
    if len(fa) > 5:
        x = [YEAR - f['founded'] for f in fa]
        y = [f['share_for'] for f in fa]
        rho = spearman(x, y)
        print(f'\nFUNDERS, all with a founding year (n={len(fa)}): age of the foundation vs share for: '
              f'Spearman rho = {rho:+.2f}, p = {perm_p(x, y, spearman):.3f}')
        result['funders_foundation_age'] = {'n': len(fa), 'rho': rho}

    print('\n--- living-donor funders, youngest first ---')
    for f in sorted(liv, key=lambda f: f['age']):
        print(f"  {f['age']:4.0f}  {f['funder'][:38]:38} against ${f['against'] / 1e6:6.1f}M  for ${f['for_'] / 1e6:6.1f}M  "
              f"{f['share_for']:.0%} for  [{', '.join(f['people'])[:40]}]")
    print('\n--- legacy foundations, president youngest first ---')
    for f in sorted(leg, key=lambda f: f['age']):
        print(f"  {f['age']:4.0f}  {f['funder'][:38]:38} against ${f['against'] / 1e6:6.1f}M  for ${f['for_'] / 1e6:6.1f}M  "
              f"{f['share_for']:.0%} for  [{', '.join(f['people'])[:40]}]")
    print('\n--- group leaders, youngest first ---')
    for g in sorted(g_age + u_age, key=lambda g: g['age']):
        print(f"  {g['age']:4.0f}  {g['side']:8} {g['org'][:42]:42} {g.get('leader') or '':28} founded {g.get('founded')}  ({g.get('method')})")

    result['groups'] = g_age
    result['unions_rows'] = u_age
    result['funders'] = funders
    json.dump(result, open('research/ages-analysis.json', 'w'), indent=1, default=str)


if __name__ == '__main__':
    main()
