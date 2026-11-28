#!/usr/bin/env python3
"""Fill in public/analysis/index.html: chart styling, the cards drawn from data already on the site,
and the cards drawn from research/analysis-*.json when those files exist.

Each card is found by its <h3> title and replaced whole, so the script can be re-run at any time and
leaves every other card (for example the age cards written by build-age-cards.py) alone.
"""
import collections
import html
import json
import os
import re
import statistics as st
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analysis_data import consts, rollup  # noqa: E402

PAGE = 'public/analysis/index.html'
E = html.escape

STYLE = """
/*AN-STYLE*/
/* Square corners everywhere, and one chart treatment shared by every card. */
.card,.bar,.split>div,.cols i,.tiles div,.chip,nav a,.tbl,.tl,.kpi div{border-radius:0!important}
.chip{display:none}
.card{border-top:2px solid #3a4553;gap:12px}
.card.wide{grid-column:1 / -1}
.track{height:18px;background:repeating-linear-gradient(90deg,transparent 0,transparent calc(25% - 1px),#2a323d calc(25% - 1px),#2a323d 25%),#11161c;box-shadow:inset 0 0 0 1px #232b35}
.bar{height:18px;gap:2px;overflow:visible;min-width:3px}
.bar em{display:block}
.bar i,.bar em,.split>div,.cols i{box-shadow:inset 0 1px 0 rgba(255,255,255,.22),inset 0 -1px 0 rgba(0,0,0,.25)}
.split{gap:2px;height:104px}
.cols{border-bottom:1px solid #3a4553;background:repeating-linear-gradient(0deg,transparent 0,transparent calc(25% - 1px),#222a34 calc(25% - 1px),#222a34 25%)}
.cols i{border-radius:0}
.tiles div{border-left:3px solid #3a4553;background:#131920}
.o2{background:color-mix(in srgb,var(--opp) 58%,#11161c)}.o3{background:color-mix(in srgb,var(--opp) 28%,#11161c)}
.s2{background:color-mix(in srgb,var(--sup) 58%,#11161c)}.s3{background:color-mix(in srgb,var(--sup) 28%,#11161c)}
.oh{background:repeating-linear-gradient(135deg,var(--opp) 0 4px,color-mix(in srgb,var(--opp) 45%,#11161c) 4px 8px)}
.sh{background:repeating-linear-gradient(135deg,var(--sup) 0 4px,color-mix(in srgb,var(--sup) 45%,#11161c) 4px 8px)}
.n{background:#6c7684}.n2{background:#434c58}.g{background:var(--gold)}
.lg{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:12.5px;color:var(--muted)}.lg span{display:inline-flex;align-items:center;gap:6px}.lg i{display:inline-block;width:12px;height:12px}
.cols2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,430px),1fr));gap:10px 28px}
.blk{display:flex;flex-direction:column;gap:7px;min-width:0}.blk h4{margin:0 0 2px;font:600 13px 'Space Grotesk',Inter,sans-serif;letter-spacing:.04em;text-transform:uppercase}.blk h4.ho{color:#f08b8f}.blk h4.hs{color:#7db5f2}
.row.tight .rl b{font-size:13px}.row.tight .rl span{font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pairb{display:flex;flex-direction:column;gap:2px}.pairb .track{height:11px}.pairb .bar{height:11px}
.rv b{font-weight:600;color:var(--fg)}
.tbl{width:100%;border-collapse:collapse;font-size:13.5px}.tbl th{text-align:left;font-weight:600;color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.04em;border-bottom:1px solid #3a4553;padding:5px 8px 5px 0}.tbl td{border-bottom:1px solid var(--line);padding:6px 8px 6px 0;vertical-align:top;color:var(--fg)}.tbl td.num,.tbl th.num{text-align:right;white-space:nowrap;padding-right:0}.tbl td span{color:var(--muted)}
.tblw{overflow-x:auto}
.dot{display:inline-block;width:9px;height:9px;margin-right:6px}
.kpi{display:flex;flex-wrap:wrap;gap:10px}.kpi div{flex:1 1 130px;border-left:3px solid #3a4553;background:#131920;padding:10px 12px;display:flex;flex-direction:column}.kpi b{font-family:'Space Grotesk',Inter,sans-serif;font-size:26px;line-height:1.1}.kpi span{font-size:13px;color:var(--muted)}.kpi .ko{border-left-color:var(--opp)}.kpi .ks{border-left-color:var(--sup)}
.tl{width:100%;height:auto;display:block;background:#11161c;box-shadow:inset 0 0 0 1px #232b35}.tl text{font:11px Inter,sans-serif;fill:#9aa6b4}.tl .ax{stroke:#3a4553}.tl .ms{stroke:#d9b84a;stroke-dasharray:3 3}.tl .mt{fill:#f0dfa6}
.by{color:var(--muted);font-size:14px;margin-top:10px}
/*END-AN-STYLE*/
"""

LEDE = ('<p class="lede">This report was compiled for California donors planning end-of-year gifts to policymaking organizations. '
        'How the numbers were made, and a form to report an error, are on the <a href="/#analysis">methodology page</a>.</p>')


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


def bar(segs, width=100.0, tip='', pair=False):
    """segs: [(css class, value)]. Returns the track with one stacked bar.
    pair=True marks a true against/for dollar pair (<i> segments), which the page's percent/dollars switch rewrites;
    everything else uses <em> so the switch leaves it alone."""
    tag = 'i' if pair else 'em'
    inner = ''.join('<%s class="%s" style="flex:%d 1 0"></%s>' % (tag, c, max(1, round(v)), tag) for c, v in segs if v > 0)
    return '<div class="track"%s><div class="bar" style="width:%.1f%%">%s</div></div>' % (
        ' title="%s"' % E(tip) if tip else '', max(0.6, min(100, width)), inner)


def row(label, sub, track, right, tight=False):
    return ('<div class="row%s"><div class="rl"><b>%s</b><span title="%s">%s</span></div>%s<div class="rv">%s</div></div>'
            % (' tight' if tight else '', E(label), E(sub), E(sub), track, right))


def card(title, q, body, note='', wide=False):
    return ('<article class="card%s"><div class="ch"><h3>%s</h3></div><p class="q">%s</p>%s%s</article>'
            % (' wide' if wide else '', title, q, body, '<p class="note">%s</p>' % note if note else ''))


def legend(items):
    return '<div class="lg">%s</div>' % ''.join('<span><i class="%s"></i>%s</span>' % (c, E(t)) for c, t in items)


def link(text, url):
    if url and re.match(r'https?://', str(url)):
        return '<a href="%s" target="_blank" rel="noopener">%s</a>' % (E(url, quote=True), E(text))
    return E(text)


def load(name):
    p = 'research/analysis-%s.json' % name
    if not os.path.exists(p):
        return None
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception as ex:  # a half-written file from a job still running
        print('  skip %s: %s' % (name, ex))
        return None


# ---------- cards from data already on the site ----------

def group_donors(C):
    out = {}
    side = {o['name']: o['side'] for o in C['ORGS']}
    for g, D in C['DONORS'].items():
        ds = sorted([x for x in D.get('donors') or [] if x.get('amount')], key=lambda x: -x['amount'])
        if side.get(g) in ('Opposes', 'Supports') and ds:
            out[g] = ds
    return out, side



def c_gift(C):
    gd, side = group_donors(C)
    rows = []
    for o in C['ORGS']:
        if o['side'] != 'Supports' or not o.get('exp'):
            continue
        months = max(0, (o.get('net') or 0) / o['exp'] * 12)
        ds = gd.get(o['name']) or []
        tot = sum(x['amount'] for x in ds)
        top2 = pct(sum(x['amount'] for x in ds[:2]), tot) if len(ds) >= 3 else None
        rows.append((o['exp'], o['name'], months, top2))
    rows.sort()
    b = []
    for exp, name, months, top2 in rows:
        sub = 'Yearly budget %s' % money(exp)
        b.append(row(name, sub, bar([('sh' if months < 6 else 's', min(months, 24))], width=min(months, 24) / 24 * 100,
                                    tip='%s: %.0f months of reserves' % (name, months)),
                     '<b>%d%s months</b><span>in reserve</span>' % (min(round(months), 24), '+' if months > 24 else ''), tight=True))
    small = [r for r in rows if r[0] < 5e6]
    body = legend([('sh', 'Under six months of reserves'), ('s', 'Six months or more')]) + '<div class="cols2"><div class="blk">%s</div><div class="blk">%s</div></div>' % (
        ''.join(b[:(len(b) + 1) // 2]), ''.join(b[(len(b) + 1) // 2:]))
    return card('Where a new gift goes furthest', 'For a donor giving in December, which groups for the bill are small enough that a gift changes what they can do?', body,
                'Groups for the bill, smallest yearly budget first. Reserves are net assets divided by one year of spending, from each group\'s latest tax filing; the scale stops at 24 months. '
                '%d of the %d have budgets under $5M. Searchlight Institute is left out because it has no public filing yet. A thin reserve can mean a young group or one that spends what it raises; it is not a rating.'
                % (len(small), len(rows)), wide=True)


PURPOSE = [
    ('Permitting, siting and transmission', r'permit|transmission|siting|\bnepa\b|abundance|build(ing)? (more|faster)|infrastructure'),
    ('General support', r'general operat|general support|unrestricted|core support|general purpose|operating support|general operations'),
    ('Energy and climate', r'climate|energy|clean|carbon|emission|electri|decarbon|renewable|nuclear|methane|fossil|coal'),
    ('Conservation, wildlife and land', r'wildlife|conservation|forest|ocean|\bland\b|lands\b|water|species|habitat|river|marine|wilderness|parks?\b'),
    ('Environmental justice and community', r'justice|communit(y|ies) (input|groups)|equity|civil rights|human services|tribal|branches'),
    ('Policy and advocacy, not further specified', r'policy|advocacy|campaign|educational resources|litigation|legal'),
]
BOILER = re.compile(r"from the funder's own tax filings\.?|donor-advised fund( grants?)?;?|community foundation grants?( listed for \d+)?|private foundation\.?|total across \d+ grants?|the advising donor is not public\.?|underlying donors not named|donor-advised grants?;?|also .*|\$[\d,\.]+[mk]? in \d{4}[;,.]?|stated purpose of one grant:|listed for \d{4}", re.I)


def purpose(text):
    t = BOILER.sub(' ', text or '').strip(' .;,')
    for name, rx in PURPOSE:
        if len(t) >= 4 and re.search(rx, t, re.I):
            return name
    return 'No purpose in the record'


def c_purpose(C):
    by = rollup(C)
    tot = collections.defaultdict(lambda: {'opp': 0, 'sup': 0})
    for r in by.values():
        for g in r['gifts']:
            if g['k'] in ('opp', 'sup'):
                tot[purpose(g['what'])][g['k']] += g['amount']
    so, ss = sum(v['opp'] for v in tot.values()), sum(v['sup'] for v in tot.values())
    order = [p[0] for p in PURPOSE] + ['No purpose in the record']
    b = []
    for name in order:
        v = tot[name]
        po, ps = pct(v['opp'], so), pct(v['sup'], ss)
        track = '<div class="pairb">%s%s</div>' % (bar([('o', 1)], width=po, tip='%s of money to groups against' % money(v['opp'])),
                                                   bar([('s', 1)], width=ps, tip='%s of money to groups for' % money(v['sup'])))
        b.append(row(name, '%s against · %s for' % (money(v['opp']), money(v['sup'])), track,
                     '<span class="ro">%d%% of against</span><span class="rs">%d%% of for</span>' % (po, ps)))
    return card('What the money is for', 'How much is general support, and how much is earmarked for permitting or energy work?',
                '<div class="bars">%s</div>' % ''.join(b),
                'Each grant\'s stated purpose, sorted by keyword by a script, not read one by one; a grant naming two purposes is counted under the first that matches, in the order shown. '
                'Each bar is that purpose\'s share of all the money to that side. The last row is money whose record gives no purpose: donor-advised fund grants, transfers between related organizations, and grants listed with an amount only.')


def c_arms(C):
    orgs = json.load(open('orgs.json'))
    tot = {'Opposes': collections.Counter(), 'Supports': collections.Counter()}
    n = {'Opposes': collections.Counter(), 'Supports': collections.Counter()}
    for e in orgs:
        if e['side'] not in tot or not e.get('revenue'):
            continue
        m = re.search(r'\((c\d)', e['entity'])
        k = {'c3': 'c3', 'c4': 'c4'}.get(m.group(1) if m else '', 'other')
        tot[e['side']][k] += e['revenue']; n[e['side']][k] += 1
    for t in json.load(open('research/intra-family-transfers.json'))['transfers']:
        tot[t['side']]['c4'] -= t['amount']
    mx = max(sum(t.values()) for t in tot.values())
    b = []
    for sd, cls, word in (('Opposes', 'o', 'Groups against the bill'), ('Supports', 's', 'Groups for the bill')):
        t = tot[sd]; s = sum(t.values())
        b.append(row(word, '%s a year across %d filings' % (money(s), sum(n[sd].values())),
                     bar([(cls, t['c3']), (cls + 'h', t['c4']), (cls + '3', t['other'])], width=s / mx * 100,
                         tip='Charity arms %s, advocacy arms %s, other %s' % (money(t['c3']), money(t['c4']), money(t['other']))),
                     '<b>%d%% advocacy arm</b><span>%s of %s</span>' % (pct(t['c4'], s), money(t['c4']), money(s))))
    return card('Charity money and political money', 'How much flows to the arms that can lobby and campaign, compared with the tax-deductible arms?',
                legend([('n', 'Charity arm, 501(c)(3): gifts are tax-deductible'), ('oh', 'Advocacy arm, 501(c)(4): can lobby without limit (striped)'), ('n2', 'Other or not marked')])
                + '<div class="bars">%s</div>' % ''.join(b),
                'One year of revenue per legal entity, from each entity\'s latest tax filing. Money a charity arm granted to its own advocacy arm is counted once, in the charity arm '
                '(on 2024 filings: Sierra Club Foundation to Sierra Club, LCV Education Fund to LCV, Greenpeace Fund to Greenpeace, Third Way Institute to Third Way). '
                '"Other or not marked" covers single-entity groups whose type the site has not marked, '
                'and the AFL-CIO, a labor federation. Funders\' grants are not split this way: most grant records do not say which arm received the money.')



def c_leftout():
    return ('<article class="card"><div class="ch"><h3>What is left out, and why</h3></div><p class="q">What does this report choose not to show?</p>'
            '<p>Race, ethnicity and religion of named people. These would have to be guessed from names or photos, which is unreliable and unfair to the people named. '
            'Ages of named people are not shown. Home addresses are never shown; places are the city of an organization\'s filing address.</p></article>')


# ---------- cards from research files ----------

SIDE_DOT = {'against': 'o', 'for': 's', 'Opposes': 'o', 'Supports': 's'}


def nice(name):
    """Lobbying filings spell clients in capitals; make them readable."""
    if not name or not name.isupper():
        return name
    t = name.title()
    for x, y in ((' And ', ' and '), (' Of ', ' of '), (' For ', ' for '), (' The ', ' the '), ('U.S.A.'.title(), 'U.S.A.'), ('Llc', 'LLC'), ("'S", "'s"), ('Bp ', 'BP '), ('Bnsf', 'BNSF'), ('Conocophillips', 'ConocoPhillips'), (' Lp', ' LP'), ('Lcv', 'LCV'), (' On ', ' on '), (' Usa', ' USA'), ('Pac', 'PAC') if False else ('  ', ' ')):
        t = t.replace(x, y)
    return t


def c_lobbying(d):
    cl = sorted(d.get('clients') or [], key=lambda c: -(c.get('amount') or 0))
    if not cl:
        return None
    t = d.get('totals') or {}
    kinds = collections.Counter()
    for c in cl:
        kinds[c.get('kind') or 'other'] += c.get('amount') or 0
    mxk = max(kinds.values()) or 1
    kb = ''.join(row(k[:1].upper() + k[1:], '%d clients' % sum(1 for c in cl if (c.get('kind') or 'other') == k),
                     bar([('g', 1)], width=v / mxk * 100), '<b>%s</b>' % money(v), tight=True) for k, v in kinds.most_common(8))
    mx = cl[0].get('amount') or 1
    rows = []
    for c in cl[:20]:
        cls = SIDE_DOT.get(c.get('side'), 'n')
        rows.append(row(nice(c['client']), '%s · %d filing%s%s' % (c.get('kind') or 'other', c.get('filings') or 0, '' if c.get('filings') == 1 else 's',
                                                           '' if cls == 'n' else ' · ' + c['side'] + ' the bill'),
                        bar([(cls, 1)], width=(c.get('amount') or 0) / mx * 100), '<b>%s</b>' % link(money(c.get('amount')), c.get('example_url')), tight=True))
    half = (len(rows) + 1) // 2
    kp = '<div class="kpi"><div><b>%s</b><span>lobbying reports that name the bill</span></div><div><b>%s</b><span>clients</span></div><div><b>%s</b><span>reported on those filings, all issues</span></div></div>' % (
        format(t.get('filings') or len(d.get('filings') or []), ','), format(t.get('clients') or len(cl), ','), money(t.get('amount') or sum(c.get('amount') or 0 for c in cl)))
    body = (kp + legend([('o', 'Publicly against'), ('s', 'Publicly for'), ('n', 'No public position found'), ('g', 'By kind of client')])
            + '<div class="cols2"><div class="blk"><h4>By kind of client</h4>%s</div></div>' % kb
            + '<div class="cols2"><div class="blk"><h4>Largest clients</h4>%s</div><div class="blk"><h4>&nbsp;</h4>%s</div></div>' % (''.join(rows[:half]), ''.join(rows[half:])))
    return card('Lobbying on the bill', 'Who is paying lobbyists on this bill, and how much?', body,
                'Source: Senate lobbying disclosures. %s A filing\'s dollar figure covers every issue on that filing, not this bill alone, so these are ceilings on what was spent on the bill. '
                'A lobbying filing does not say which side the client is on; a side is shown only where the client said so publicly.' % E(d.get('coverage') or ''), wide=True)


def c_fec(d):
    hh = [h for h in d.get('households') or [] if (h.get('dem') or 0) + (h.get('rep') or 0) + (h.get('other') or 0) > 0]
    if not hh:
        return None
    # One person or couple can stand behind several funders; show them once, with their funders' grants added together.
    seen = {}
    for h in hh:
        k = tuple(sorted(h.get('people') or [h['funder']]))
        if k in seen:
            m = seen[k]
            m['funder'] += ' and ' + h['funder']
            m['grants_against'] = (m.get('grants_against') or 0) + (h.get('grants_against') or 0)
            m['grants_for'] = (m.get('grants_for') or 0) + (h.get('grants_for') or 0)
        else:
            seen[k] = dict(h)
    hh = list(seen.values())
    hh.sort(key=lambda h: -((h.get('dem') or 0) + (h.get('rep') or 0) + (h.get('other') or 0)))
    # A person is labeled by the split of their foundations' grants only when the split rests on enough money and
    # enough separate grants; one or two gifts, often for unrelated work, are not a stance on the bill.
    FLOOR_USD, FLOOR_N = 5_000_000, 3
    ngr = {}
    for f in json.load(open('research/analysis-rollup.json')):
        ngr[f['name']] = sum(1 for g in f.get('gifts') or [] if g.get('k') in ('opp', 'sup'))

    def leans(h):
        n = sum(ngr.get(x.strip(), 0) for x in h['funder'].split(' and '))
        return (h.get('grants_against') or 0) + (h.get('grants_for') or 0) >= FLOOR_USD and n >= FLOOR_N

    camp = {'against': [0, 0, 0], 'for': [0, 0, 0]}
    for h in hh:
        if not leans(h):
            continue
        c = camp['against' if (h.get('grants_against') or 0) >= (h.get('grants_for') or 0) else 'for']
        c[0] += h.get('dem') or 0; c[1] += h.get('rep') or 0; c[2] += h.get('other') or 0
    kp = ''.join(row('Donors whose grants lean %s the bill' % w, '%s to Democrats · %s to Republicans · %s other' % (money(c[0]), money(c[1]), money(c[2])),
                     bar([('s', c[0]), ('o', c[1]), ('n', c[2])]), '<b>%d%% Dem</b><span>%d%% Rep</span>' % (pct(c[0], sum(c)), pct(c[1], sum(c)))) for w, c in camp.items() if sum(c))
    mx = max((h.get('dem') or 0) + (h.get('rep') or 0) + (h.get('other') or 0) for h in hh)
    b = []
    for h in hh:
        dm, rp, ot = h.get('dem') or 0, h.get('rep') or 0, h.get('other') or 0
        tot = dm + rp + ot
        ga, gf = h.get('grants_against') or 0, h.get('grants_for') or 0
        who = ' and '.join(h.get('people') or []) or h['funder']
        if leans(h):
            gsub = '%s · grants %d%% against, %d%% for' % (h['funder'], pct(ga, ga + gf), pct(gf, ga + gf))
        else:
            gsub = '%s · %s in grants on file to groups that took a side, too little to show a lean' % (h['funder'], money(ga + gf))
        b.append(row(who, gsub,
                     bar([('s', dm), ('o', rp), ('n', ot)], width=max(2, (tot / mx) ** 0.5 * 100),
                         tip='%s to Democrats, %s to Republicans, %s other' % (money(dm), money(rp), money(ot))),
                     '<b>%s</b><span>%d%% Dem · %d%% Rep</span>' % (link(money(tot), h.get('url')), pct(dm, tot), pct(rp, tot)), tight=True))
    half = (len(b) + 1) // 2
    lean_d = sum(1 for h in hh if (h.get('dem') or 0) > (h.get('rep') or 0))
    extra = ''
    if d.get('not_checked'):
        extra += ' Not yet checked: %s.' % E(', '.join(map(str, d['not_checked'])))
    if d.get('none_found'):
        extra += ' No federal records found for: %s.' % E(', '.join(filter(None, (x.get('person', '') if isinstance(x, dict) else str(x) for x in d['none_found']))))
    body = legend([('s', 'To Democrats and aligned committees'), ('o', 'To Republicans and aligned committees'), ('n', 'Cross-party or unclear')]) + \
        '<div class="bars">%s</div>' % kp + '<div class="cols2"><div class="blk">%s</div><div class="blk">%s</div></div>' % (''.join(b[:half]), ''.join(b[half:]))
    return card('Political giving', 'Do the living donors give to Democrats, Republicans or both, and does that line up with their side on this bill?', body,
                'Federal campaign contributions from 2019 to October 2026, from the FEC\'s published contribution files, matched to each person by city and employer; records that could not be tied to the right person were dropped. In this card only, blue is Democratic and red is Republican. '
                'Money a candidate gave to their own campaign, and gifts through companies, trusts or nonprofits, are not included. Which committees count as Democratic- or Republican-aligned is a judgment for a few outside groups. '
                'Bar length is on a square-root scale so small givers stay visible; the dollar figure is exact and opens the records. '
                '%d of %d households gave more to Democrats than to Republicans. A household is shown as leaning against or for the bill only when its foundations\' grants to groups that took a side total at least $5M across at least three grants; the others are listed without a lean and left out of the two summary rows.%s' % (lean_d, len(hh), extra), wide=True)


def c_boards_shared(d):
    allov = d.get('overlaps') or []
    cov = d.get('orgs_covered') or []
    if not cov:
        return None
    # Publish only ties a second source confirms; a bare name match can be two different people.
    ov = [o for o in allov if o.get('status') == 'confirmed' and not o.get('affiliated_entities')]
    # A "funder" seat counts only if that organization still has grants counted on the site (unions whose only
    # gift was a payment to the AFL-CIO no longer do); a tie needs two counted organizations to be shown.
    nm = lambda s: re.sub(r'[^a-z0-9]+', ' ', re.sub(r'\(.*?\)', '', s or '').lower().replace('&', 'and')).strip()
    fund = {nm(f['name']) for f in json.load(open('research/analysis-rollup.json')) if (f.get('sided') or 0) > 0}
    counted = lambda org: nm(org) in fund or any(len(k) > 6 and (nm(org).startswith(k) or k.startswith(nm(org))) for k in fund)
    ov = [o for o in ov if sum(1 for s in o.get('seats') or [] if s.get('role') != 'funder' or counted(s.get('org'))) >= 2]
    # The public copy of the data has these rows removed and carries only their count.
    left = d.get('name_only_left_out', sum(1 for o in allov if o.get('status') != 'confirmed'))
    both = lambda o: o.get('tie_type') == 'group-group' and o.get('crosses_sides')
    rank = {'funder-group': 1, 'group-group': 2, 'funder-funder': 3}
    ov.sort(key=lambda o: (not both(o), rank.get(o.get('tie_type'), 4), o.get('person') or ''))
    WORD = {'funder-group': 'Funder and group', 'group-group': 'Two groups', 'funder-funder': 'Two funders'}
    trs = []
    for o in ov:
        seats = '<br>'.join('<i class="dot %s"></i>%s <span>(%s)</span>' % ('g' if s.get('role') == 'funder' else SIDE_DOT.get(s.get('side'), 'n'), E(s.get('org') or ''),
                                                                         E((s.get('title') or s.get('role') or '').capitalize())) for s in o.get('seats') or [])
        trs.append('<tr><td><b>%s</b></td><td>%s</td><td>%s</td></tr>' % (E(o.get('person') or ''), seats, 'Sits on both sides' if both(o) else WORD.get(o.get('tie_type'), '')))
    n = collections.Counter(o.get('tie_type') for o in ov)
    kp = ('<div class="kpi"><div><b>%d</b><span>organizations whose officer lists were read</span></div><div><b>%d</b><span>people confirmed on more than one</span></div>'
          '<div><b>%d</b><span>link a funder to a group</span></div><div><b>%d</b><span>sit on a group against and a group for</span></div></div>'
          % (len(cov), len(ov), n['funder-group'], sum(1 for o in ov if both(o))))
    tbl = '<div class="tblw"><table class="tbl"><thead><tr><th>Person</th><th>Seats</th><th>Tie</th></tr></thead><tbody>%s</tbody></table></div>' % ''.join(trs)
    return card('Shared board members', 'Which funders and groups are tied together by the same people?',
                kp + legend([('o', 'Group against'), ('s', 'Group for'), ('g', 'Funder')]) + tbl,
                'Officers, directors and trustees from each organization\'s latest tax filing, mostly for 2024, so a few people listed have since left. Only ties confirmed by a second public source are shown; '
                '%d more where only the names match are left out until checked, as are pairs of sister organizations that share a board by design. Some confirmations rest on public directories of boards, not on the organization\'s own page. '
                'Donor-advised fund sponsors and government bodies were not read.' % left, wide=True)


def c_boards_legacy(d):
    lg = [x for x in d.get('legacy') or [] if x.get('n_board')]
    if not lg:
        return None
    order = {'family-led': 0, 'mixed': 1, 'staff-led': 2}
    lg.sort(key=lambda x: (order.get(x.get('verdict'), 3), -((x.get('opp') or 0) + (x.get('sup') or 0))))
    agg = collections.defaultdict(lambda: [0, 0, 0])
    b = []
    for x in lg:
        v = x.get('verdict') or 'unknown'
        agg[v][0] += x.get('opp') or 0; agg[v][1] += x.get('sup') or 0; agg[v][2] += 1
        nb, nf = x['n_board'], x.get('n_family') or 0
        b.append(row(x['funder'], '%s · %d of %d board seats are family · grants %s against, %s for' % (v, nf, nb, money(x.get('opp')), money(x.get('sup'))),
                     bar([('g', nf), ('n2', nb - nf)], tip='%d family, %d non-family' % (nf, nb - nf)),
                     '<b>%s</b>' % link('%d%% family' % pct(nf, nb), x.get('url')), tight=True))
    top = ''.join(row(v[:1].upper() + v[1:], '%d foundations' % a[2], bar([('o', a[0]), ('s', a[1])], pair=True),
                      '<span class="ro">%d%% against</span><span class="rs">%d%% for</span>' % (pct(a[0], a[0] + a[1]), 100 - pct(a[0], a[0] + a[1]) if a[0] + a[1] else 0))
                  for v, a in sorted(agg.items(), key=lambda kv: order.get(kv[0], 3)))
    half = (len(b) + 1) // 2
    return card('Who runs the foundations', 'For foundations whose donor has died, who decides: the family, or professional staff?',
                '<div class="bars">%s</div>' % top + legend([('g', 'Family board seats'), ('n2', 'Non-family board seats')])
                + '<div class="cols2"><div class="blk">%s</div><div class="blk">%s</div></div>' % (''.join(b[:half]), ''.join(b[half:])),
                'Boards from each foundation\'s latest tax filing. A member is counted as family when they share the donor\'s surname or a public source documents the relation. '
                'Some family ties are inferred from a shared surname and a few possible relatives could not be documented, so family counts may run low. The top bars show where each kind of foundation\'s documented grants went.', wide=True)


def c_districts(d):
    bd = [x for x in d.get('by_district') or [] if x.get('district') and (x.get('opp') or 0) + (x.get('sup') or 0) > 0]
    if not bd:
        return None
    bd.sort(key=lambda x: -((x.get('opp') or 0) + (x.get('sup') or 0)))
    mx = max((x.get('opp') or 0) + (x.get('sup') or 0) for x in bd) or 1
    POSW = {'Opposes': 'against', 'Supports': 'for'}
    def rows(xs):
        return ''.join(row('%s · %s' % (x['district'], x.get('member') or ''),
                           '%d funder%s: %s' % (x.get('n_funders') or 0, '' if x.get('n_funders') == 1 else 's', ', '.join(x.get('names') or [])),
                           bar([('o', x.get('opp') or 0), ('s', x.get('sup') or 0)], width=(((x.get('opp') or 0) + (x.get('sup') or 0)) / mx) ** 0.5 * 100),
                           '<b>%s</b><span>%s</span>' % (money((x.get('opp') or 0) + (x.get('sup') or 0)), 'member ' + POSW.get(x.get('member_position'), 'has no position')), tight=True) for x in xs)
    und = [x for x in bd if x.get('member_position') not in ('Opposes', 'Supports')]
    dec = [x for x in bd if x.get('member_position') in ('Opposes', 'Supports')]
    body = '<div class="cols2"><div class="blk"><h4>Members with no position yet</h4>%s</div><div class="blk"><h4>Members who have taken a side</h4>%s</div></div>' % (
        rows(und) or '<p>None placed.</p>', rows(dec) or '<p>None placed.</p>')
    unp = d.get('unplaced') or []
    return card('Funders in the undecided districts', 'Which funders sit in the districts of California members who have not taken a position?', body,
                'Each California funder\'s filing address, matched to the district of the member now in office with the Census Bureau geocoder. Bars show the funder\'s documented grants to groups against and for the bill, on a square-root scale. '
                'A filing address is often a lawyer\'s or accountant\'s office, not where the donor lives.%s' % (' %d could not be placed, mostly because the filing address is outside California or a post office box.' % len(unp) if unp else ''), wide=True)


def c_timeline(d):
    import datetime as dt
    ps = []
    for p in d.get('positions') or []:
        when = p.get('side_declared_date') or p.get('date')
        if when and re.match(r'\d{4}-\d{2}-\d{2}', when) and p.get('side') in ('against', 'for'):
            ps.append(dict(p, _d=dt.date.fromisoformat(when[:10]), _when=when[:10]))
    if not ps:
        return None
    KEY = {'2026-09-30': 'Introduced', '2026-10-05': '222-group letter against', '2026-11-07': 'Substitute amendment',
           '2026-11-12': 'AFL-CIO backs it', '2026-11-19': 'Senate passes, 62 to 33'}
    have = {m.get('date') for m in d.get('milestones') or []}
    ms = [(dt.date.fromisoformat(k), v) for k, v in KEY.items() if k in have]
    lo = min(p['_d'] for p in ps) - dt.timedelta(days=2); hi = max([p['_d'] for p in ps] + [m[0] for m in ms]) + dt.timedelta(days=3)
    span = (hi - lo).days
    cnt = collections.Counter((p['side'], p['_d']) for p in ps)
    up = max([n for (sd, _), n in cnt.items() if sd == 'against'] or [1]); dn = max([n for (sd, _), n in cnt.items() if sd == 'for'] or [1])
    STEP, TOP = 13, 58
    W, L, R = 1200, 24, 24
    mid = TOP + up * STEP + 10; H = mid + dn * STEP + 34
    X = lambda x: L + (x - lo).days / span * (W - L - R)
    out = ['<svg class="tl" viewBox="0 0 %d %d" role="img" aria-label="Timeline of first public positions on the bill, against above the line and for below">' % (W, H),
           '<line class="ax" x1="%d" x2="%d" y1="%d" y2="%d"/>' % (L, W - R, mid, mid)]
    cur = lo + dt.timedelta(days=(7 - lo.weekday()) % 7)
    while cur <= hi:
        out.append('<line class="ax" x1="%.1f" x2="%.1f" y1="%d" y2="%d"/><text x="%.1f" y="%d" text-anchor="middle">%s</text>' % (
            X(cur), X(cur), mid - 4, mid + 4, X(cur), H - 8, cur.strftime('%b ') + str(cur.day)))
        cur += dt.timedelta(days=7)
    for i, (x, label) in enumerate(sorted(ms)):
        end = X(x) > W * 0.6
        out.append('<line class="ms" x1="%.1f" x2="%.1f" y1="%d" y2="%d"/><text class="mt" x="%.1f" y="%d" text-anchor="%s">%s</text>' % (
            X(x), X(x), 8 + 14 * (i % 3), H - 22, X(x) + (-5 if end else 5), 16 + 14 * (i % 3), 'end' if end else 'start', E(label)))
    stack = collections.Counter()
    for p in sorted(ps, key=lambda p: (p['_d'], p.get('kind') == 'union', p['name'])):
        upw = p['side'] == 'against'
        n = stack[(upw, p['_d'])]; stack[(upw, p['_d'])] += 1
        y = mid - 8 - (n + 1) * STEP + 2 if upw else mid + 8 + n * STEP
        col = '#e5484d' if upw else '#3d8fe6'
        tip = E('%s · %s · %s' % (p['name'], p['_when'], p.get('form') or ''))
        if p.get('kind') == 'union':
            out.append('<rect x="%.1f" y="%.1f" width="9" height="9" fill="#11161c" stroke="%s" stroke-width="2"><title>%s</title></rect>' % (X(p['_d']) - 5.5, y + 1, col, tip))
        else:
            out.append('<rect x="%.1f" y="%.1f" width="11" height="11" fill="%s"><title>%s</title></rect>' % (X(p['_d']) - 5.5, y, col, tip))
    out.append('</svg>')
    mv = d.get('movers') or []
    mvh = ''
    if mv:
        def cell(x):
            x = x or {}
            return '%s<br><span>%s</span>' % (link(x.get('date') or 'dated source', x.get('url')), E(x.get('stance') or ''))
        mvh = '<div class="tblw"><table class="tbl"><thead><tr><th>Who moved</th><th>First said</th><th>Later said</th></tr></thead><tbody>%s</tbody></table></div>' % ''.join(
            '<tr><td><b>%s</b></td><td>%s</td><td>%s</td></tr>' % (E(m.get('name') or ''), cell(m.get('from')), cell(m.get('to'))) for m in mv)
    first = min(p['_d'] for p in ps)
    d1 = collections.Counter(p['side'] for p in ps if p['_d'] == first)
    na, nf = sum(1 for p in ps if p['side'] == 'against'), sum(1 for p in ps if p['side'] == 'for')
    nu = sum(1 for p in ps if p.get('kind') == 'union')
    und = d.get('undated') or []
    return card('Public statements', 'When did each group and union first take a position, and has anyone moved?',
                legend([('o', 'Against (above the line)'), ('s', 'For (below the line)'), ('g', 'Bill milestone')]) + ''.join(out) + mvh,
                'One square per group or union, on the day it first publicly took a side; hollow squares are unions. Point at a square for the name. '
                'Both camps formed on the day the bill was introduced, %s: %d for and %d against. Opposition grew with a mass letter on October 5; most unions came in on October 7 and again around the AFL-CIO letter on November 12. '
                '%d against and %d for are dated, %d of them unions.%s' % (first.strftime('%B ') + str(first.day), d1['for'], d1['against'], na, nf, nu,
                                                                          ' Not dated: %s.' % E(', '.join(u.get('name', '') for u in und)) if und else ''), wide=True)


def c_recent(d):
    gs = [g for g in d.get('grants') or [] if g.get('year') in (2025, 2026, '2025', '2026')]
    if not gs:
        return None
    tot = collections.defaultdict(lambda: collections.Counter())
    for g in gs:
        tot[str(g['year'])][g.get('recipient_side')] += g.get('amount') or 0
    mx = max(max(v.values()) for v in tot.values()) or 1
    b = []
    for y in ('2025', '2026'):
        v = tot[y]
        track = '<div class="pairb">%s%s</div>' % (bar([('o', 1)], width=v['against'] / mx * 100), bar([('s', 1)], width=v['for'] / mx * 100))
        b.append(row(y, '%d new grants found' % sum(1 for g in gs if str(g['year']) == y), track,
                     '<span class="ro">%s against</span><span class="rs">%s for</span>' % (money(v['against']), money(v['for']))))
    top = sorted([g for g in gs if g.get('amount')], key=lambda g: -g['amount'])[:12]
    trs = ''.join('<tr><td><i class="dot %s"></i>%s</td><td>%s</td><td>%s</td><td class="num">%s</td></tr>' % (
        SIDE_DOT.get(g.get('recipient_side'), 'n'), E(g.get('recipient') or ''), E(g.get('funder') or ''), E(str(g.get('date') or g.get('year'))), link(money(g['amount']), g.get('url'))) for g in top)
    return card('2025 and 2026 grants', 'What new giving to these groups can be seen for 2025 and 2026?',
                '<div class="bars">%s</div>' % ''.join(b) + '<div class="tblw"><table class="tbl"><thead><tr><th>To</th><th>From</th><th>When</th><th class="num">Amount</th></tr></thead><tbody>%s</tbody></table></div>' % trs,
                'This cannot answer the question yet. These are grants dated 2025 or 2026 found in the few funder databases that could be read (Hewlett, Packard, Sloan, Open Philanthropy\'s archive) and one group\'s own funder list, beyond those already on the site. '
                'Tax filings for these years are mostly not public, there is no earlier baseline counted the same way, and no grant names the bill. '
                'Niskanen Center is about half the money on the for side because it alone publishes a live funder list, mostly for work unrelated to permitting. Every group for the bill was searched; on the against side only the ten largest were.', wide=True)


def c_ads(d):
    ads = d.get('ads') or []
    if not ads and not d.get('blocked'):
        return None
    trs = ''.join('<tr><td><i class="dot %s"></i>%s</td><td>%s</td><td>%s<br><span>%s</span></td><td class="num">%s</td></tr>' % (
        SIDE_DOT.get(a.get('side'), 'n'), E(re.sub(r' \(not in orgs\.json.*?\)', '', a.get('group') or '')) + ('<br><span>account: %s</span>' % E(nice(a['advertiser_name'])) if a.get('advertiser_name') else ''),
        E((a.get('platform') or '').split(' (')[0].split(';')[0]), E(a.get('period') or ''),
        E({'advertiser total': 'all of this advertiser\'s ads', 'bill-specific': 'ads about this bill', 'press report': 'reported in the press'}.get(a.get('kind'), a.get('kind') or '')
          + (' · timed to the election' if a.get('likely_election_ads') else '')), link(money(a['spend']) if a.get('spend') else 'not stated', a.get('url')))
        for a in sorted(ads, key=lambda a: -(a.get('spend') or 0))[:24])
    tbl = '<div class="tblw"><table class="tbl"><thead><tr><th>Group</th><th>Where</th><th>Period</th><th class="num">Spend</th></tr></thead><tbody>%s</tbody></table></div>' % trs if trs else '<p>No ad spending could be tied to these groups from public sources.</p>'
    bl = d.get('blocked') or []
    return card('Advertising', 'Who is buying ads about the bill, and where?', tbl,
                'Google ad spending by each group\'s advertiser accounts from late September to late November 2026, from Google\'s public political-ads data. '
                'No spending could be confirmed as being about this bill: Google publishes account totals, which cover every ad on any subject, and most of the largest totals are campaign ads that stopped on election day, November 3. '
                'The accounts whose timing fits the Senate debate are small, led by Earthjustice. Facebook and Instagram spending is not included.'
                + (' Could not be read without an account: %s.' % E('; '.join(str(x.get('source') if isinstance(x, dict) else x) for x in bl)) if bl else ''), wide=bool(trs))


def c_ca_state(d):
    bf = [x for x in d.get('by_funder') or [] if (x.get('state_pro_building') or 0) + (x.get('state_anti') or 0) + (x.get('state_unclear') or 0) > 0]
    rws = d.get('rows') or []
    if not bf and not rws:
        return None
    bf.sort(key=lambda x: -((x.get('state_pro_building') or 0) + (x.get('state_anti') or 0) + (x.get('state_unclear') or 0)))
    mx = max([(x.get('state_pro_building') or 0) + (x.get('state_anti') or 0) + (x.get('state_unclear') or 0) for x in bf] or [1])
    b = []
    for x in bf:
        p, a, u = x.get('state_pro_building') or 0, x.get('state_anti') or 0, x.get('state_unclear') or 0
        well = min(a, x.get('anti_of_which_oil_well_setbacks') or 0)
        fo, fs = x.get('federal_opp') or 0, x.get('federal_sup') or 0
        b.append(row(x['funder'], 'On BAAJA: grants %d%% against, %d%% for' % (pct(fo, fo + fs), pct(fs, fo + fs)),
                     bar([('s', p), ('o', a - well), ('oh', well), ('n', u)], width=max(2, ((p + a + u) / mx) ** 0.5 * 100),
                         tip='%s pro-building, %s against faster review, %s for oil-well setbacks, %s unclear' % (money(p), money(a - well), money(well), money(u))),
                     '<b>%s</b><span>in California</span>' % money(p + a + u), tight=True))
    top = sorted([r for r in rws if r.get('amount') and r.get('counted') is not False], key=lambda r: -r['amount'])[:12]
    trs = ''.join('<tr><td>%s</td><td>%s<br><span>%s</span></td><td>%s</td><td class="num">%s</td></tr>' % (
        E(r.get('who') or r.get('funder') or ''), E(r.get('recipient') or ''), E((r.get('about') or '')[:150] + ('…' if len(r.get('about') or '') > 150 else '')), E(str(r.get('year') or '')), link(money(r['amount']), r.get('url'))) for r in top)
    half = (len(b) + 1) // 2
    return card('California state money', 'Do the same funders pay for California\'s own permitting and housing fights?',
                legend([('s', 'For building more or faster'), ('o', 'Against faster environmental review (No on Prop 45)'), ('oh', 'Defending the oil-well setback law (striped)'), ('n', 'Unclear')])
                + '<div class="cols2"><div class="blk">%s</div><div class="blk">%s</div></div>' % (''.join(b[:half]), ''.join(b[half:]))
                + ('<div class="tblw"><table class="tbl"><thead><tr><th>Who gave</th><th>To</th><th>Year</th><th class="num">Amount</th></tr></thead><tbody>%s</tbody></table></div>' % trs if trs else ''),
                'State ballot-measure and committee contributions from the Secretary of State\'s records, and grants to California pro-housing groups, 2021 to November 2026, by the California funders on this site or the people behind them. '
                'Bars are on a square-root scale. Money given through Building a Better California, a pooled committee funded by Sergey Brin, Eric Schmidt, John Doerr and others that passed $10M to Yes on Prop 45, cannot be split by donor and is not counted. '
                'State lobbying records could not be read, and local measures were not searched. %d of the %d funders had no state record found.' % (len(d.get('by_funder') or []) - len(bf), len(d.get('by_funder') or [])), wide=True)


# ---------- assemble ----------

def replace_card(s, title, new):
    rx = re.compile(r'<article class="card[^"]*">(?:(?!</article>).)*?<h3>%s</h3>.*?</article>' % re.escape(title), re.S)
    if not rx.search(s):
        print('  MISSING card: %s' % title)
        return s
    return rx.sub(lambda m: new, s, count=1)


def main():
    C = consts()
    s = open(PAGE, encoding='utf-8').read()
    s = re.sub(r'\n?/\*AN-STYLE\*/.*?/\*END-AN-STYLE\*/\n?', '', s, flags=re.S)
    # Keep our block ahead of the phone-layout block another builder owns, so its narrow-screen rules still win.
    if '/*PHONE-AX*/' in s:
        s = s.replace('/*PHONE-AX*/', STYLE + '/*PHONE-AX*/', 1)
    else:
        s = s.replace('</style></head>', STYLE + '</style></head>', 1)
    s = re.sub(r'<p class="lede">.*?</p>', lambda m: LEDE, s, count=1, flags=re.S)
    s = s.replace('<h1>Analysis: the ways to cut this data</h1>', '<h1>Analysis: who funds each side</h1>')
    s = s.replace('<meta name="robots" content="noindex">', '')
    s = re.sub(r'<h2 id="web">4\. .*?</h2><p class="sub">.*?</p>', '<h2 id="web">4. Lobbying, statements and other public records</h2><p class="sub">Records beyond grants and tax filings: who lobbies, who advertises, who sits on whose board, and when each side spoke up.</p>', s, flags=re.S)
    s = s.replace('<a href="#web">Web research</a>', '<a href="#web">Public records</a>')
    s = re.sub(r'<p class="by">.*?</p>', '', s)
    if '/share.js' not in s: s = s.replace('</body>', '<script src="/share.js" defer></script></body>')  # Share on every card, as on the main page
    s = s.replace('</main>', '<p class="by">Made by <a href="https://www.linkedin.com/in/zacharyrosen/" target="_blank" rel="noopener">Zack Rosen</a> and Claude. Zack founded Abundance Network and co-founded California YIMBY, and he supports the bill. Some funders shown here also fund those organizations; grants to them are not counted in the money split. The code and data are open source <a href="https://github.com/zackercodes/abundancedonors" target="_blank" rel="noopener">on GitHub</a>. Edits and pull requests are welcome. <a href="/">Back to the site</a> · <a href="/#analysis">Methodology and corrections</a></p></main>', 1)

    built, waiting = [], []
    # "How dependent each group is" and "Dollars per member" were removed at Zack's request (too sensitive); do not re-add.
    for title, fn in (('Where a new gift goes furthest', c_gift), ('What the money is for', c_purpose),
                      ('Charity money and political money', c_arms)):
        s = replace_card(s, title, fn(C)); built.append(title)
    for old in ('What I would leave out', 'What is left out, and why'):
        if '<h3>%s</h3>' % old in s:
            s = replace_card(s, old, c_leftout()); break
    for title, name, fn in (('Lobbying on the bill', 'lobbying', c_lobbying), ('Political giving', 'fec', c_fec), ('Shared board members', 'boards', c_boards_shared),
                            ('Who runs the foundations', 'boards', c_boards_legacy), ('Funders in the undecided districts', 'districts', c_districts),
                            ('Public statements', 'timeline', c_timeline), ('2025 and 2026 grants', 'recent-grants', c_recent),
                            ('Advertising', 'ads', c_ads), ('California state money', 'ca-state', c_ca_state)):
        d = load(name)
        h = fn(d) if d else None
        if h:
            s = replace_card(s, title, h); built.append(title)
        else:
            waiting.append(title)
    open(PAGE, 'w', encoding='utf-8').write(s)
    print('built:', built)
    print('waiting on research:', waiting)


if __name__ == '__main__':
    main()
