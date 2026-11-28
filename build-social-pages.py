#!/usr/bin/env python3
"""Link-preview pages for the charts, the Analysis cards, each group and each funder.

A crawler (Messages, X, LinkedIn, Slack) ignores everything after '#', so a link to a chart or a card used to
show the site's general picture. This writes, next to the state and member pages from build-share-pages.py:
  public/groups/, public/funders/      the Groups and Funders charts
  public/a/<card>/                     one Analysis card
  public/g/<group>/, public/f/<funder> one group's or one funder's card
each with its own 1200x630 picture under public/cards/ and a script that sends a person into the app.
Every picture carries the site's address.

Run after the build pipeline:  node build-social-shots.js /tmp/shots && python3 build-social-pages.py /tmp/shots
(the shots folder holds the chart and card screenshots; without it the chart and card pages are skipped)."""
import glob, hashlib, importlib.util, json, os, re, shutil, sys
from html import escape
from PIL import Image, ImageDraw

spec = importlib.util.spec_from_file_location('bsp', 'build-share-pages.py'); bsp = importlib.util.module_from_spec(spec); spec.loader.exec_module(bsp)
SITE, S, W, H, CREAM, INK, MUTED, COL, font, fit, B, M = bsp.SITE, bsp.S, bsp.W, bsp.H, bsp.CREAM, bsp.INK, bsp.MUTED, bsp.COL, bsp.font, bsp.fit, bsp.B, bsp.M
DARK, LIGHT, DIM = '#0f1318', '#e8ecf1', '#9aa6b4'
PAGE = 'public/index.html'
TAG = 'Who is for the permitting bill, who is against it, and who funds each side'


def slug(t): return re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', t.lower()))[:48].rstrip('-')


def money(x):
    if x >= 1e9: return '$%.1fB' % (x / 1e9)
    if x >= 1e6: return '$%dM' % round(x / 1e6) if x >= 10e6 else '$%.1fM' % (x / 1e6)
    if x >= 1e3: return '$%dK' % round(x / 1e3)
    return '$%d' % x


def page(path, title, desc, img, target):
    """A page a crawler can read; a person is sent on to the app, with any query string carried along."""
    v = hashlib.md5(open('public' + img, 'rb').read()).hexdigest()[:8]
    u, i = SITE + path, SITE + img + '?v=' + v
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%(t)s</title><meta name="description" content="%(d)s"><meta name="robots" content="noindex"><link rel="canonical" href="%(u)s">'
            '<meta property="og:type" content="website"><meta property="og:site_name" content="Abundance Donors"><meta property="og:url" content="%(u)s">'
            '<meta property="og:title" content="%(t)s"><meta property="og:description" content="%(d)s">'
            '<meta property="og:image" content="%(i)s"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="%(t)s. %(d)s">'
            '<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="%(t)s"><meta name="twitter:description" content="%(d)s"><meta name="twitter:image" content="%(i)s">'
            '<script>(function(){var t=%(js)s,q=location.search.slice(1);location.replace(t+(q?(t.indexOf("?")<0?"?":"&")+q:""));})();</script>'
            '<style>body{font:16px/1.5 system-ui,sans-serif;background:#0f1318;color:#e8ecf1;padding:40px 20px;max-width:40em;margin:auto}a{color:#3d8fe6}</style></head>'
            '<body><h1>%(t)s</h1><p>%(d)s</p><p><a href="%(tg)s">Open the BAAJA vote count</a></p></body></html>\n') % dict(
                t=escape(title, True), d=escape(desc, True), u=u, i=i, js=json.dumps(target), tg=escape(target, True))


def write(path, html):
    os.makedirs('public' + path, exist_ok=True); open('public' + path + '/index.html', 'w').write(html)


def save(im, img, q=68):
    os.makedirs(os.path.dirname('public' + img), exist_ok=True)
    im.resize((1200, 630), Image.LANCZOS).convert('RGB').save('public' + img, quality=q, optimize=True, progressive=True)


def shot_card(png, title, path):
    """A screenshot of a chart or card, fitted under its title, with the site's address along the bottom."""
    im = Image.new('RGB', (W, H), DARK); d = ImageDraw.Draw(im)
    d.text((56 * S, 40 * S), title, font=fit(d, title, 46, W - 112 * S), fill=LIGHT)
    sh = Image.open(png).convert('RGB'); bx, by, bw, bh = 56 * S, 112 * S, W - 112 * S, H - 112 * S - 84 * S
    k = min(bw / sh.width, bh / sh.height); sw, shh = int(sh.width * k), int(sh.height * k)
    sh = sh.resize((sw, shh), Image.LANCZOS); im.paste(sh, (bx + (bw - sw) // 2, by + (bh - shh) // 2))
    d.text((56 * S, H - 62 * S), 'abundancedonors.org' + path, font=font(28), fill=LIGHT)
    t2 = 'BAAJA vote count'; fn = font(24, M); d.text((W - 56 * S - d.textlength(t2, font=fn), H - 58 * S), t2, font=fn, fill=DIM)
    return im


def text_card(path, name, line, line_col, sub, rows, rows_head):
    """A group's or funder's picture, in the style of the state and member pictures."""
    im = Image.new('RGB', (W, H), CREAM); d = ImageDraw.Draw(im); x = 64 * S; y = 64 * S
    d.text((x, y), name, font=fit(d, name, 64, W - 128 * S), fill=INK); y += 84 * S
    d.text((x, y), line, font=fit(d, line, 44, W - 128 * S), fill=line_col); y += 64 * S
    if sub: d.text((x, y), sub, font=font(28, M), fill=MUTED); y += 46 * S
    if rows:
        y += 10 * S; d.text((x, y), rows_head, font=font(24, B), fill=MUTED); y += 36 * S
        for r in rows:
            if y > H - 170 * S: break
            d.text((x, y), r, font=fit(d, r, 28, W - 128 * S, M), fill=INK); y += 40 * S
    bsp.footer(d, path)
    return im


def main():
    shots = sys.argv[1] if len(sys.argv) > 1 else ''
    s = open(PAGE).read()
    grab = lambda n, o: json.loads(re.search(r'const %s = (\%s.*?\%s);\n' % (n, o, ']' if o == '[' else '}'), s, re.S).group(1))
    ORGS, DONORS = grab('ORGS', '['), grab('DONORS', '{')
    made = {'groups': 0, 'funders': 0, 'cards': 0}
    for d in ('public/a', 'public/g', 'public/f', 'public/cards/a', 'public/cards/g', 'public/cards/f'):
        shutil.rmtree(d, ignore_errors=True)

    # The two charts and the Analysis cards, from screenshots
    if shots and os.path.isdir(shots):
        for key, title, desc, target in (
                ('groups', 'Advocacy groups and unions, against and for BAAJA', 'Every advocacy group and union on record for or against the bipartisan permitting bill, sized by a year of revenue.', '/#unions'),
                ('funders', 'The funders behind each side of BAAJA', 'Each funder sized by its documented grants to groups for or against the bipartisan permitting bill.', '/#funding')):
            png = os.path.join(shots, key + '.png')
            if os.path.exists(png):
                img = '/cards/%s.jpg' % key; save(shot_card(png, title, '/' + key), img, 84); write('/' + key, page('/' + key, title, desc, img, target))
        meta = json.load(open(os.path.join(shots, 'analysis-cards.json'))) if os.path.exists(os.path.join(shots, 'analysis-cards.json')) else []
        for c in meta:
            png = os.path.join(shots, 'a-%s.png' % c['id'])
            if not os.path.exists(png): continue
            p = '/a/' + c['id']; img = '/cards/a/%s.jpg' % c['id']
            save(shot_card(png, c['title'], p), img, 84)
            write(p, page(p, c['title'] + ' · BAAJA vote count', c['q'] or TAG, img, '/#analysis?card=' + c['id'])); made['cards'] += 1

    # One page per group
    WORD = {'Opposes': 'is against BAAJA', 'Supports': 'is for BAAJA', 'No position found': 'is split or neutral on BAAJA'}
    for o in ORGS:
        if not o.get('rev'): continue
        g = slug(o['name']); p = '/g/' + g; img = '/cards/g/%s.jpg' % g
        ds = [x for x in (DONORS.get(o['name']) or {}).get('donors', []) if x.get('amount') and not x.get('nc')]
        rows = ['%s  %s' % (money(x['amount']), x['name']) for x in ds[:4]]
        sub = '%s a year · %s' % (money(o['rev']), o.get('kind') or 'Advocacy group')
        save(text_card(p, o['name'], WORD.get(o['side'], ''), COL.get(o['side'], MUTED), sub, rows, 'BIGGEST DOCUMENTED DONORS'), img)
        donors = ', '.join(x['name'] for x in ds[:3])
        desc = '%s %s, the bipartisan permitting bill. %s a year in revenue.%s' % (o['name'], WORD.get(o['side'], ''), money(o['rev']), (' Biggest documented donors: ' + donors + '.') if donors else '')
        write(p, page(p, 'Who funds %s?' % o['name'], desc, img, '/#unions?g=' + g)); made['groups'] += 1

    # One page per funder with grants to groups that took a side
    side = {o['name']: o['side'] for o in ORGS}
    fund = {}
    for grp, v in DONORS.items():
        for x in v.get('donors', []):
            if x.get('nc') or not x.get('amount') or side.get(grp) not in ('Opposes', 'Supports'): continue
            f = fund.setdefault(x['key'], {'name': x['key'], 'opp': 0, 'sup': 0, 'to': {}})
            k = 'opp' if side[grp] == 'Opposes' else 'sup'; f[k] += x['amount']; f['to'][grp] = f['to'].get(grp, 0) + x['amount']
    for f in fund.values():
        g = slug(f['name']); p = '/f/' + g; img = '/cards/f/%s.jpg' % g
        line = ' · '.join(t for t in (money(f['opp']) + ' to groups against' if f['opp'] else '', money(f['sup']) + ' to groups for' if f['sup'] else '') if t)
        col = COL['Opposes'] if f['opp'] > f['sup'] else COL['Supports']
        top = sorted(f['to'].items(), key=lambda kv: -kv[1])[:4]
        rows = ['%s  %s (%s)' % (money(a), grp, 'against' if side[grp] == 'Opposes' else 'for') for grp, a in top]
        save(text_card(p, f['name'], line, col, 'Documented grants, mostly 2021 to 2025', rows, 'BIGGEST GRANTS TO GROUPS THAT TOOK A SIDE'), img)
        desc = '%s: %s. Documented grants to groups that took a side on BAAJA, the bipartisan permitting bill.' % (f['name'], line)
        write(p, page(p, 'Where %s money goes on BAAJA' % bsp.poss(f['name']).replace("'", '’'), desc, img, '/#funding?where=all&f=' + g)); made['funders'] += 1
    cards = sorted(c['id'] for c in (json.load(open(os.path.join(shots, 'analysis-cards.json'))) if shots and os.path.exists(os.path.join(shots, 'analysis-cards.json')) else []))
    json.dump({'groups': sorted(slug(o['name']) for o in ORGS if o.get('rev')), 'funders': sorted(slug(k) for k in fund), 'cards': cards}, open('public/cards/social.json', 'w'))
    size = sum(os.path.getsize(f) for f in glob.glob('public/cards/[agf]/*.jpg') + glob.glob('public/cards/groups.jpg') + glob.glob('public/cards/funders.jpg'))
    print(made, round(size / 1e6, 1), 'MB of pictures')


if __name__ == '__main__':
    main()
