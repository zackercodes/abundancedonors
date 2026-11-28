#!/usr/bin/env python3
"""Per-state and per-member share pages.

A link pasted into X, LinkedIn, Messages or Slack is read by a crawler that does not run scripts and ignores
everything after '#', so every link to the app showed the same California picture. This writes, for each state:
  public/<st>/index.html          preview tags for that state, then a script that sends a person into the app
  public/cards/<st>.jpg           the 1200x630 picture
and for each member with a position (for or against):
  public/<st>/<name>/index.html   the same, for one member
  public/cards/m/<bioguide>.jpg
plus public/cards/members.json, which tells the page's share buttons which member pages exist.

Positions are read from the page itself (DELEG, CONGRESS in public/index.html), so the cards always say what the
Congress tab says. Run after build-congress.py."""
import hashlib, json, os, re, shutil, unicodedata
from html import escape
from PIL import Image, ImageDraw, ImageFont

SITE = 'https://abundancedonors.org'
PAGE = 'public/index.html'
S = 2; W, H = 1200 * S, 630 * S
CREAM, INK, MUTED = '#f3f0e8', '#141a22', '#5b6573'
COL = {'Supports': '#2f7fe0', 'Opposes': '#d93a40', "Don't know": '#8a93a0'}
HN = '/System/Library/Fonts/HelveticaNeue.ttc'
_names = {}
for i in range(14):
    try: _names[ImageFont.truetype(HN, 10, index=i).getname()[1]] = i
    except Exception: break
B, M = _names.get('Bold', 1), _names.get('Medium', _names.get('Regular', 0))
font = lambda sz, idx=B: ImageFont.truetype(HN, int(sz * S), index=idx)


def members():
    s = open(PAGE).read()
    grab = lambda name, o, c: json.loads(re.search(r'const %s = (\%s.*?\%s);\n' % (name, o, c), s, re.S).group(1))
    deleg, congress, names = grab('DELEG', '[', ']'), grab('CONGRESS', '[', ']'), grab('ST_NAMES', '{', '}')
    vote = {'Yea': 'Supports', 'Nay': 'Opposes'}
    out = []
    for m in deleg:
        out.append(dict(b=m.get('b') or m.get('img'), img=m.get('img'), name=m['name'], st='CA', d=m['d'], party=m.get('party', ''), pos=m['pos'] if m['pos'] in COL else "Don't know", voted=m.get('voted')))
    for m in congress:
        pos = vote.get(m.get('v'), "Don't know") if m['d'] == 'S' else m.get('pos', "Don't know")
        out.append(dict(b=m.get('b') or m.get('img'), img=m.get('img'), name=m['name'], st=m['st'], d=m['d'], party=m.get('party', ''), pos=pos, voted=m.get('voted')))
    return out, names


def face(m, D):
    """A round portrait with a ring in the position colour; initials when there is no picture."""
    ring = max(4, D // 22) * 1
    im = Image.new('RGBA', (D + 2 * ring, D + 2 * ring), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((0, 0, D + 2 * ring - 1, D + 2 * ring - 1), fill=COL[m['pos']])
    path = 'public/faces/%s.jpg' % m['img'] if m.get('img') else ''
    if path and os.path.exists(path):
        f = Image.open(path).convert('RGB'); w, h = f.size; f = f.crop((0, 0, w, min(h, w))).resize((D, D), Image.LANCZOS)
    else:
        f = Image.new('RGB', (D, D), '#c9c4b8'); fd = ImageDraw.Draw(f); ini = ''.join(w[0] for w in m['name'].split()[:2]); fn = font(D / S * 0.36)
        fd.text((D / 2 - fd.textlength(ini, font=fn) / 2, D * 0.3), ini, font=fn, fill=INK)
    mask = Image.new('L', (D, D), 0); ImageDraw.Draw(mask).ellipse((0, 0, D - 1, D - 1), fill=255)
    im.paste(f, (ring, ring), mask)
    return im


def role(m): return 'Sen.' if m['d'] == 'S' else ('Del.' if m['st'] in ('AS', 'DC', 'GU', 'MP', 'VI') else 'Res. Comm.' if m['st'] == 'PR' else 'Rep.')
def seat(m, names): return 'Senate, ' + names.get(m['st'], m['st']) if m['d'] == 'S' else m['st'] + '-' + ('AL' if int(m['d']) == 0 else str(m['d']).zfill(2))
def stance(m):
    voted = m['d'] == 'S' or m.get('voted') in ('Yea', 'Nay', 'Aye', 'No')
    if m['pos'] == 'Supports': return 'voted for BAAJA' if voted else 'is for BAAJA'
    if m['pos'] == 'Opposes': return 'voted against BAAJA' if voted else 'is against BAAJA'
    return 'has not said'
def poss(name): return name + ("'" if name.endswith('s') else "'s")
def tally(ms): return [sum(1 for m in ms if m['pos'] == p) for p in ('Supports', 'Opposes', "Don't know")]
def tally_text(ms):
    f, a, n = tally(ms)
    # After the House vote every member has a recorded vote or did not vote, so "haven't said" no longer fits.
    if any(m.get('voted') for m in ms): return '%d for, %d against, %d did not vote' % (f, a, n)
    return '%d for, %d against, %d %s said' % (f, a, n, "hasn't" if n == 1 else "haven't")


def footer(d, path):
    fn = font(26, M); d.text((64 * S, H - 84 * S), 'Who is for the permitting bill, who is against it, and who funds each side', font=fn, fill=MUTED)
    fn = font(30); t = 'abundancedonors.org' + path; d.text((64 * S, H - 132 * S), t, font=fn, fill=INK)


def fit(d, text, size, width, idx=B):
    while d.textlength(text, font=font(size, idx)) > width and size > 30: size -= 2
    return font(size, idx)


def state_card(st, name, ms, out):
    im = Image.new('RGB', (W, H), CREAM); d = ImageDraw.Draw(im)
    order = {'Supports': 0, 'Opposes': 1, "Don't know": 2}
    show = sorted(ms, key=lambda m: (order[m['pos']], m['d'] != 'S'))[:8]
    D = 118 * S; x = 64 * S
    for m in show:
        f = face(m, D); im.paste(f, (x, 58 * S), f); x += D - 14 * S
    if len(ms) > len(show):
        fn = font(30, M); d.text((x + 34 * S, 58 * S + D / 2 - 18 * S), '+%d more' % (len(ms) - len(show)), font=fn, fill=MUTED)
    head = name + ' on BAAJA'; d.text((64 * S, 214 * S), head, font=fit(d, head, 84, W - 128 * S), fill=INK)
    f_, a_, n_ = tally(ms); x = 64 * S; fn = font(52)
    gone = 'did not vote' if any(m.get('voted') for m in ms) else ("hasn't said" if n_ == 1 else "haven't said")
    for txt, col in (('%d for' % f_, COL['Supports']), ('%d against' % a_, COL['Opposes']), ('%d %s' % (n_, gone), MUTED)):
        d.text((x, 336 * S), txt, font=fn, fill=col); x += d.textlength(txt, font=fn) + 40 * S
    footer(d, '/' + st.lower())
    im.resize((1200, 630), Image.LANCZOS).save(out, quality=86, optimize=True, progressive=True)


def member_card(m, names, path, out):
    im = Image.new('RGB', (W, H), CREAM); d = ImageDraw.Draw(im)
    D = 250 * S; f = face(m, D); im.paste(f, (64 * S, 86 * S), f)
    x = 64 * S + D + 70 * S; who = role(m) + ' ' + m['name']
    d.text((x, 118 * S), who, font=fit(d, who, 68, W - x - 64 * S), fill=INK)
    st = stance(m); d.text((x, 210 * S), st, font=fit(d, st, 60, W - x - 64 * S), fill=COL[m['pos']])
    sub = seat(m, names) + (' · ' + m['party'] if m.get('party') else ''); d.text((x, 300 * S), sub, font=font(32, M), fill=MUTED)
    footer(d, path)
    im.resize((1200, 630), Image.LANCZOS).save(out, quality=86, optimize=True, progressive=True)


def page(path, title, desc, img, target):
    """A page a crawler can read, that sends a person straight into the app."""
    v = hashlib.md5(open('public' + img, 'rb').read()).hexdigest()[:8]
    u, i = SITE + path, SITE + img + '?v=' + v
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%(t)s</title><meta name="description" content="%(d)s"><meta name="robots" content="noindex"><link rel="canonical" href="%(u)s">'
            '<meta property="og:type" content="website"><meta property="og:site_name" content="Abundance Donors"><meta property="og:url" content="%(u)s">'
            '<meta property="og:title" content="%(t)s"><meta property="og:description" content="%(d)s">'
            '<meta property="og:image" content="%(i)s"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="%(t)s. %(d)s">'
            '<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="%(t)s"><meta name="twitter:description" content="%(d)s"><meta name="twitter:image" content="%(i)s">'
            '<script>(function(){var t=%(js)s,m=new URLSearchParams(location.search).get("m");location.replace(t+(m&&/^[A-Z][0-9]{6}$/.test(m)&&t.indexOf("&m=")<0?"&m="+m:""));})();</script>'
            '<style>body{font:16px/1.5 system-ui,sans-serif;background:#0f1318;color:#e8ecf1;padding:40px 20px;max-width:40em;margin:auto}a{color:#3d8fe6}</style></head>'
            '<body><h1>%(t)s</h1><p>%(d)s</p><p><a href="%(tg)s">Open the BAAJA vote count</a></p></body></html>\n') % dict(
                t=escape(title, True), d=escape(desc, True), u=u, i=i, js=json.dumps(target), tg=escape(target, True))


def slug(name):
    w = [x for x in unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().replace(',', '').split() if not re.fullmatch(r'(Jr\.?|Sr\.?|II|III|IV)', x)]
    return re.sub(r'[^a-z]', '', w[-1].lower()), re.sub(r'[^a-z]', '', w[0].lower())


def main():
    ms, names = members()
    states = sorted(set(m['st'] for m in ms))
    # Start clean, so a member whose position is withdrawn loses the page too. Only folders this script owns are removed.
    shutil.rmtree('public/cards', ignore_errors=True); os.makedirs('public/cards/m')
    for st in states: shutil.rmtree('public/' + st.lower(), ignore_errors=True)
    manifest, n_m = {}, 0
    # X handles, from the header's thank-you data, so a post about one member can tag them.
    page_src = open(PAGE).read(); i = page_src.index('var T = ') + 8
    for v in json.JSONDecoder().raw_decode(page_src[i:])[0].values():
        for row in v.get('yes', []) + v.get('no', []):
            if row.get('x'): manifest[row['b']] = ['', row['x']]
    for st in states:
        mine = [m for m in ms if m['st'] == st]; name = names.get(st, st); low = st.lower()
        os.makedirs('public/' + low)
        state_card(st, name, mine, 'public/cards/%s.jpg' % low)
        open('public/%s/index.html' % low, 'w').write(page('/' + low, "Where %s members of Congress stand on BAAJA" % poss(name), tally_text(mine).capitalize() + '. See who is for the permitting bill, who is against it, and who funds each side.', '/cards/%s.jpg' % low, '/#congress?state=' + st))
        used = {}
        for m in mine:
            if m['pos'] == "Don't know" or not m['b']: continue
            last, first = slug(m['name']); sl = last if last not in used else last + '-' + first
            used[sl] = 1; path = '/%s/%s' % (low, sl)
            os.makedirs('public' + path, exist_ok=True)
            member_card(m, names, path, 'public/cards/m/%s.jpg' % m['b'])
            who = role(m) + ' ' + m['name']
            open('public%s/index.html' % path, 'w').write(page(path, 'Where %s stands on BAAJA' % who, '%s %s, the bipartisan permitting bill. %s: %s.' % (who, stance(m), name, tally_text(mine)), '/cards/m/%s.jpg' % m['b'], '/#congress?state=%s&m=%s' % (st, m['b'])))
            manifest[m['b']] = [path, (manifest.get(m['b']) or ['', ''])[1]]; n_m += 1
    json.dump(manifest, open('public/cards/members.json', 'w'), separators=(',', ':'), sort_keys=True)
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk('public/cards') for f in fs)
    print(len(states), 'state pages,', n_m, 'member pages,', round(size / 1e6, 1), 'MB of cards')


if __name__ == '__main__':
    main()
