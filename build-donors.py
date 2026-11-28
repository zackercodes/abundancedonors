#!/usr/bin/env python3
"""Merge research/donors-*.json into public/index.html as `const DONORS = {...};`.

Each research file: {"groups": [{"group", "notes", "donors": [{name, type, city, state, ca,
amount, amount_text, years, what, source, confidence}]}]}.
Donor names are normalised to one key per funder so the California table adds them up.
"""
import glob
import json
import re
import sys

PAGE = 'public/index.html'
MAX_PER_GROUP = 8
COUNT_UNLISTED = False

# Funder spellings that mean the same organisation -> one display name.
ALIASES = {
    'breakthrough energy foundation': 'Breakthrough Energy Foundation',
    'breakthrough energy action': 'Breakthrough Energy Action',
    'energy foundation': 'Energy Foundation',
    'fidelity': 'Fidelity Charitable',
    'vanguard charitable': 'Vanguard Charitable',
    'goldman sachs': 'Goldman Sachs Philanthropy Fund',
    'gs donor advised': 'Goldman Sachs Philanthropy Fund',
    'gates foundation': 'Gates Foundation',
    'schmidt family': 'Schmidt Family Foundation',
    'national philanthropic trust': 'National Philanthropic Trust',
    'schwab charitable': 'Schwab Charitable (DAFgiving360)',
    'dafgiving360': 'Schwab Charitable (DAFgiving360)',
    'hewlett': 'William and Flora Hewlett Foundation',
    'packard': 'David and Lucile Packard Foundation',
    'gordon and betty moore': 'Gordon and Betty Moore Foundation',
    'moore foundation': 'Gordon and Betty Moore Foundation',
    'macarthur': 'MacArthur Foundation',
    'bezos earth fund': 'Bezos Earth Fund',
    'bloomberg': 'Bloomberg Philanthropies',
    'sequoia climate': 'Sequoia Climate Foundation',
    'heising-simons': 'Heising-Simons Foundation',
    'climateworks': 'ClimateWorks Foundation',
    'open philanthropy': 'Open Philanthropy',
    'coefficient giving': 'Open Philanthropy',
    'arnold ventures': 'Arnold Ventures',
    'silicon valley community foundation': 'Silicon Valley Community Foundation',
    'ford foundation': 'Ford Foundation',
    'kresge': 'Kresge Foundation',
    'rockefeller brothers': 'Rockefeller Brothers Fund',
    'wyss': 'Wyss Foundation',
    'walton family': 'Walton Family Foundation',
    'mackenzie scott': 'MacKenzie Scott',
    'doris duke': 'Doris Duke Foundation',
    'annenberg': 'Annenberg Foundation',
    'valhalla foundation': 'Valhalla Foundation',
    'pivotal philanthropies': 'Pivotal Philanthropies',
    'partnership project': 'The Partnership Project',
    'helmsley': 'Helmsley Charitable Trust',
    'freedom together': 'Freedom Together Foundation',
    'jpb foundation': 'Freedom Together Foundation',
    'action now': 'Action Now Initiative',
    'open society': 'Open Society Foundations',
    'wyss': 'Wyss Foundation',
    'tides foundation': 'Tides Foundation',
    'heinz endowments': 'The Heinz Endowments',
    'yield giving': 'MacKenzie Scott',
}


def canon(name):
    low = name.lower()
    for needle, full in ALIASES.items():
        if needle in low:
            return full
    return re.sub(r'\s+', ' ', name).strip()


def main():
    known = {o['name'] for o in json.loads(re.search(r'const ORGS = (\[.*?\]);\n', open(PAGE).read(), re.S).group(1))}
    known.add('Searchlight Institute')
    out, problems = {}, []
    for path in sorted(glob.glob('research/donors-*.json')):
        for g in json.load(open(path))['groups']:
            name = g['group']
            if name not in known:
                problems.append('%s: unknown group %r' % (path, name))
                continue
            donors = []
            for d in g.get('donors', []):
                src = d.get('source') or ''
                if not re.match(r'https?://', src):
                    problems.append('%s / %s: no source, dropped' % (name, d.get('name')))
                    continue
                amount = d.get('amount')
                if not isinstance(amount, (int, float)) or amount <= 0:
                    amount = None
                state = (d.get('state') or '').strip()
                text = (d.get('amount_text') or '').strip()
                # AFL-CIO affiliates: no dollar figure is published, so estimate from paid members x 65 cents a month.
                m = re.search(r'average of ([\d,]+) members', text)
                if amount is None and (d.get('type') or '') == 'union' and m:
                    members = int(m.group(1).replace(',', ''))
                    amount = round(members * 0.65 * 12)
                    d = dict(d, amount_text='about $%.1fM a year (estimate: %s members x 65 cents a month)' % (amount / 1e6, m.group(1)), confidence='medium')
                donors.append({
                    'name': d['name'].strip(), 'key': canon(d['name']), 'type': (d.get('type') or '').strip(),
                    'city': (d.get('city') or '').strip(), 'state': state, 'ca': state.upper() in ('CA', 'CALIFORNIA'),
                    'amount': amount, 'amount_text': (d.get('amount_text') or '').strip(),
                    'years': str(d.get('years') or '').strip(), 'what': (d.get('what') or '').strip(), 'source': src,
                    'conf': 'high' if (d.get('confidence') or '').lower() == 'high' else 'medium',
                })
                # Shown on the group's card but left out of the money split: government grants, and any gift the
                # research marks "count": false because it paid for something unrelated to the bill.
                why = d.get('count_why') if d.get('count') is False else ('it is a government grant for an unrelated program' if (d.get('type') or '').strip() == 'government' else '')
                if why:
                    donors[-1]['nc'] = True
                    donors[-1]['what'] = ('Not counted in the money split: %s. %s' % (why, donors[-1]['what'])).strip()
            donors.sort(key=lambda d: -(d['amount'] or 0))
            out[name] = {'notes': (g.get('notes') or '').strip(), 'donors': donors[:MAX_PER_GROUP]}  # the page shows the top eight on a group's card
    # Grants read from funders' own IRS filings (research/ca-pro-funders-*.json): add them to the groups they went to.
    FUNDER = {'Heising-Simons Foundation': ('Heising-Simons Foundation', 'foundation', 'Los Altos'), 'Energy Foundation': ('Energy Foundation', 'foundation', 'San Francisco'),
              'Energy Action Fund': ('Energy Action Fund', 'other', 'San Francisco'), 'Tempest Advisors': ('Sea Change Foundation', 'foundation', 'San Francisco'),
              'Bayshore': ('Sergey Brin Family Foundation', 'foundation', 'San Francisco'), 'Clean Break Fund': ('Clean Break Fund', 'foundation', 'San Francisco')}
    RECIP = [('natural resources defense council', 'NRDC'), ('nrdc action fund', 'NRDC'), ('sierra club foundation', 'Sierra Club'), ('earthjustice', 'Earthjustice'),
             ('league of conservation voters educ', 'League of Conservation Voters'), ('union of concerned scientists', 'Union of Concerned Scientists'),
             ('west harlem environmental action', 'WE ACT for Environmental Justice'), ('we act 4 change', 'WE ACT for Environmental Justice'), ('greenlatinos', 'GreenLatinos'),
             ('center for biological diversity', 'Center for Biological Diversity'), ('environment america', 'Environment America'), ('evergreen', 'Evergreen Action'),
             ('niskanen', 'Niskanen Center'), ("citizens' climate", "Citizens' Climate Lobby"), ('citizens climate', "Citizens' Climate Lobby"),
             ('environmental defense fund', 'Environmental Defense Fund'), ('environmental defense action fund', 'Environmental Defense Fund'),
             ('center for american progress', 'Center for American Progress'), ('national audubon society', 'National Audubon Society'), ('clean air task force', 'Clean Air Task Force'),
             ('bipartisan policy center', 'Bipartisan Policy Center'), ('bpc action', 'Bipartisan Policy Center'), ('third way', 'Third Way'), ('public citizen', 'Public Citizen'),
             ('progressive policy institute', 'Progressive Policy Institute'), ('breakthrough institute', 'Breakthrough Institute'), ('institute for progress', 'Institute for Progress'),
             ('center for climate and energy solutions', 'Center for Climate and Energy Solutions'), ('southern environmental law center', 'Southern Environmental Law Center'),
             ('conservation law foundation', 'Conservation Law Foundation'), ('defenders of wildlife', 'Defenders of Wildlife'), ('wilderness society', 'The Wilderness Society'),
             ('oceana', 'Oceana'), ('friends of the earth', 'Friends of the Earth'), ('greenpeace', 'Greenpeace USA'), ('food & water watch', 'Food & Water Watch'), ('food and water watch', 'Food & Water Watch'),
             ('native american rights fund', 'Native American Rights Fund'), ('climate justice alliance', 'Climate Justice Alliance'), ('oil change international', 'Oil Change International'),
             ('national wildlife federation', 'National Wildlife Federation'), ('mercatus', None), ('r street', 'R Street Institute'), ('clearpath', 'ClearPath'), ('american conservation coalition', 'American Conservation Coalition'), ('advanced energy institute', 'Advanced Energy United'), ('advanced energy works', 'Advanced Energy United'), ('advanced energy united', 'Advanced Energy United'), ('clean energy buyers', 'Corporate Energy Buyers Association'), ('american council on renewable energy', 'American Council on Renewable Energy'), ('conservative coalition for climate solutions', 'C3 Solutions'), ('nuclear innovation alliance', 'Nuclear Innovation Alliance'), ('inclusive abundance', 'Inclusive Abundance'), ('employ america', 'Employ America'), ('abundance institute', 'Abundance Institute'), ('foundation for american innovation', 'Foundation for American Innovation'), ('americans for a clean energy grid', 'Americans for a Clean Energy Grid'), ('pacific legal foundation', 'Pacific Legal Foundation'), ('americans for prosperity', 'Americans for Prosperity'), ('citizens for responsible energy solutions', 'Citizens for Responsible Energy Solutions'), ("securing america's future energy", "Securing America's Future Energy"), ('naacp', 'NAACP'), ('surfrider', 'Surfrider Foundation'), ('yimby action', 'YIMBY Action'), ('up for growth', 'Up for Growth')]
    EXACT = {'ceres': 'Ceres', 'ceres inc': 'Ceres', 'sierra club': 'Sierra Club', 'league of conservation voters': 'League of Conservation Voters', 'league of conservation voters inc': 'League of Conservation Voters'}
    def group_of(recipient):
        low = re.sub(r'\s+', ' ', recipient.lower()).strip()
        if low in EXACT: return EXACT[low]
        if 'league of conservation vot' in low and not low.startswith('league of conservation voters educ'): return None  # state leagues: position not checked
        if 'sierra club' in low and 'foundation' not in low: return None  # state chapters
        for needle, grp in RECIP:
            if needle in low: return grp
        return None
    added = 0
    extra = {}
    REGRANT = ('energy foundation', 'energy action fund', 'climate imperative', 'multiplier')
    NATIONAL = [('Arnold', ('Arnold Ventures', 'foundation', 'Houston', 'TX')), ('Open Philanthropy', ('Open Philanthropy', 'foundation', 'San Francisco', 'CA')),
                ('Stand Together', ('Charles Koch Foundation', 'foundation', 'Arlington', 'VA')), ('Alfred P. Sloan', ('Alfred P. Sloan Foundation', 'foundation', 'New York', 'NY')),
                ('Linden Trust', ('Linden Trust for Conservation', 'foundation', 'New York', 'NY')), ('Recoding America', ('Recoding America Fund', 'other', 'Washington', 'DC'))]
    units = []
    for path in sorted(glob.glob('research/ca-pro-funders-A*.json')):
        for f in json.load(open(path)).get('funders', []):
            key0 = next((k for k in FUNDER if f['name'].startswith(k)), None)
            if key0: units.append((FUNDER[key0] + ('CA',), f.get('grants_pro') or [], f.get('grants_against') or []))
    for path in sorted(glob.glob('research/funder-grants-national*.json')):
        for f in json.load(open(path)).get('funders', []):
            if f['name'].startswith('Breakthrough Energy'):
                # two legal entities: keep them apart, as elsewhere on the chart
                for tag, nm, tp in (('Action', 'Breakthrough Energy Action', 'other'), ('Foundation', 'Breakthrough Energy Foundation', 'foundation')):
                    pick = lambda rows: [g for g in rows if tag in (g.get('from') or '')]
                    units.append(((nm, tp, 'Kirkland', 'WA'), pick(f.get('grants_pro') or []), pick(f.get('grants_against') or [])))
                continue
            hit = next((v for k, v in NATIONAL if f['name'].startswith(k)), None)
            if hit: units.append((hit, f.get('grants_pro') or [], f.get('grants_against') or []))
    for (fname, ftype, fcity, fstate), gpro, gagainst in units:
        if True:
            f = {'grants_pro': gpro, 'grants_against': gagainst}
            # Grants to pro-permitting groups that are not on the Groups tab. Regranters are left out here:
            # they are funders on the chart in their own right, so counting them again would double the money.
            ex = {}
            for g in f.get('grants_pro') or []:
                amt = g.get('amount'); rec = re.sub(r'\s+', ' ', (g.get('recipient') or '')).strip()
                if not isinstance(amt, (int, float)) or amt <= 0 or not rec or group_of(rec) or any(k in rec.lower() for k in REGRANT): continue
                e = ex.setdefault(rec.lower(), {'grp': rec, 'amount': 0, 'years': set(), 'source': ''})
                e['amount'] += amt; e['years'].update(re.findall(r'20\d\d', str(g.get('year') or '')))
                e['source'] = e['source'] or (g.get('view') if re.match(r'https?://', g.get('view') or '') else g.get('source') or '')
            rowsx = []
            for e in sorted(ex.values(), key=lambda e: -e['amount']):
                ys = sorted(e['years']); rowsx.append({'grp': e['grp'], 'amount': round(e['amount']), 'years': ys[0] if len(ys) == 1 else (ys[0] + '-' + ys[-1] if ys else ''), 'source': e['source']})
            total_doc = sum((g.get('amount') or 0) for g in (f.get('grants_pro') or []) + (f.get('grants_against') or []) if isinstance(g.get('amount'), (int, float)))
            # Grants to recipients that are not on the Groups tab are no longer counted: their positions on the bill are not confirmed.
            if COUNT_UNLISTED and rowsx and total_doc >= 10e6: extra[canon(fname)] = {'name': fname, 'type': ftype, 'city': fcity, 'state': fstate, 'gifts': rowsx}
            agg = {}
            for g in (f.get('grants_pro') or []) + (f.get('grants_against') or []):
                amt = g.get('amount')
                if not isinstance(amt, (int, float)) or amt <= 0: continue
                grp = group_of(g.get('recipient') or '')
                if not grp or grp not in known: continue
                a = agg.setdefault(grp, {'amount': 0, 'years': set(), 'src': '', 'purposes': []})
                a['amount'] += amt; a['years'].update(re.findall(r'20\d\d', str(g.get('year') or '')))
                a['src'] = a['src'] or (g.get('view') if re.match(r'https?://', g.get('view') or '') else g.get('source') if re.match(r'https?://', g.get('source') or '') else '')
                pur = (g.get('purpose') or '').strip()
                if pur and pur not in a['purposes']: a['purposes'].append(pur)
            for grp, a in agg.items():
                if not a['src']: continue
                ys = sorted(a['years']); years = ys[0] if len(ys) == 1 else (ys[0] + '-' + ys[-1] if ys else '')
                row = {'name': fname, 'key': canon(fname), 'type': ftype, 'city': fcity, 'state': fstate, 'ca': fstate == 'CA', 'amount': round(a['amount']), 'amount_text': '',
                       'years': years, 'what': ("From the funder's own tax filings. " + '; '.join(a['purposes'][:2]))[:220], 'source': a['src'], 'conf': 'high'}
                slot = out.setdefault(grp, {'notes': '', 'donors': []})
                slot['donors'] = [d for d in slot['donors'] if d['key'] != row['key']] + [row]
                slot['donors'].sort(key=lambda d: -(d['amount'] or 0)); added += 1
    print('grants added from funder filings:', added)
    print('funders with extra pro-permitting grants:', {k: round(sum(g['amount'] for g in v['gifts']) / 1e6, 1) for k, v in extra.items()})
    s = open(PAGE).read()
    blob = 'const DONORS = ' + json.dumps(out, ensure_ascii=False).replace('</', '<\\/') + ';\n'
    s, n = re.subn(r'const DONORS = .*?;\n', lambda m: blob, s, count=1)
    assert n == 1, 'DONORS line not found'
    xblob = 'const EXTRA = ' + json.dumps(extra, ensure_ascii=False).replace('</', '<\\/') + ';\n'
    s, n = re.subn(r'const EXTRA = .*?;\n', lambda m: xblob, s, count=1)
    assert n == 1, 'EXTRA line not found'
    prof = {}
    for path in sorted(glob.glob('research/funders-*.json')):
        for name, f in json.load(open(path))['funders'].items():
            ok = lambda u: bool(re.match(r'https?://', u or ''))
            prof[canon(name)] = {
                'about': (f.get('about') or '').strip(), 'size': (f.get('size') or '').strip(),
                'programs': [{'name': g.get('name', ''), 'focus': g.get('focus', ''), 'url': g.get('url') if ok(g.get('url')) else ''} for g in f.get('programs') or [] if g.get('name')],
                'people': [{'name': h.get('name', ''), 'title': h.get('title', ''), 'url': h.get('url')} for h in f.get('people') or [] if h.get('name') and ok(h.get('url'))],
                'stance': (f.get('stance') or '').strip() if ok(f.get('stance_source')) else '',
                'stance_source': f.get('stance_source') if ok(f.get('stance_source')) else '',
            }
    living = {}
    for path in sorted(glob.glob('research/living-*.json')):
        for name, f in json.load(open(path))['funders'].items():
            cat = f.get('category') if f.get('category') in ('living', 'legacy', 'pass-through', 'institution') else 'unknown'
            living[canon(name)] = {'category': cat, 'donors': [{'name': x.get('name', ''), 'made': x.get('made', ''), 'status': x.get('status', '')} for x in f.get('donors') or [] if x.get('name')],
                                   'where': f.get('where') or '', 'note': (f.get('note') or '').strip(), 'source': f.get('source') if re.match(r'https?://', f.get('source') or '') else ''}
    lblob = 'const LIVING = ' + json.dumps(living, ensure_ascii=False).replace('</', '<\\/') + ';\n'
    s, n = re.subn(r'const LIVING = .*?;\n', lambda m: lblob, s, count=1)
    assert n == 1, 'LIVING line not found'
    print('living classifications: %d' % len(living))
    emp = {}
    try:
        emp = {k: {'employees': v.get('employees') or 0, 'year': v.get('year')} for k, v in (json.load(open('research/employees.json')).get('families') or {}).items() if v.get('employees')}
    except Exception:
        emp = {}
    if '--employees' in sys.argv:  # the page's employee counts were emptied on purpose; rewrite them only when asked
        eblob = 'const EMP = ' + json.dumps(emp, ensure_ascii=False) + ';\n'
        s, n = re.subn(r'const EMP = .*?;\n', lambda m: eblob, s, count=1)
        assert n == 1, 'EMP line not found'
    print('groups with employee counts: %d' % len(emp))
    fblob = 'const FUNDERS = ' + json.dumps(prof, ensure_ascii=False).replace('</', '<\\/') + ';\n'
    s, n = re.subn(r'const FUNDERS = .*?;\n', lambda m: fblob, s, count=1)
    assert n == 1, 'FUNDERS line not found'
    funder_keys = {d['key'] for v in out.values() for d in v['donors']}
    print('funder profiles: %d, not matching any donor row: %s' % (len(prof), sorted(set(prof) - funder_keys)))
    open(PAGE, 'w').write(s)
    print('groups with donors: %d of %d' % (sum(1 for v in out.values() if v['donors']), len(known)))
    print('missing groups:', sorted(known - set(out)))
    ca = {}
    for g, v in out.items():
        for d in v['donors']:
            if d['ca']:
                ca.setdefault(d['key'], []).append((g, d['amount']))
    for k, v in sorted(ca.items(), key=lambda kv: -sum(a or 0 for _, a in kv[1])):
        print('CA', k, v)
    for p in problems:
        print('PROBLEM', p, file=sys.stderr)


if __name__ == '__main__':
    main()
