#!/usr/bin/env python3
"""Fetch and clean funder logos: site icon -> transparent 160px PNG in public/logos/f-<slug>.png, map in funder-logos.json."""
import json, os, re, subprocess
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

DOM = {
 'Bezos Earth Fund':'bezosearthfund.org','Fidelity Charitable':'fidelitycharitable.org','Bloomberg Philanthropies':'bloomberg.org','Foundation For The Carolinas':'fftc.org','Wells Fargo':'wellsfargo.com','Climate Imperative Foundation':'climateimperative.org','National Philanthropic Trust':'nptrust.org','MacArthur Foundation':'macfound.org','Sixteen Thirty Fund':'sixteenthirtyfund.org','U.S. Department of Agriculture (Forest Service)':'usda.gov','USDA Forest Service':'fs.usda.gov','Annenberg Foundation':'annenberg.org','William and Flora Hewlett Foundation':'hewlett.org','California Wildlife Conservation Board':'wcb.ca.gov','U.S. Environmental Protection Agency':'epa.gov','Silicon Valley Community Foundation':'siliconvalleycf.org','Walton Family Foundation':'waltonfamilyfoundation.org','Freedom Together Foundation':'freedomtogether.org','Vanguard Charitable':'vanguardcharitable.org','The Columbus Foundation':'columbusfoundation.org','Arcadia':'arcadiafund.org.uk','U.S. Department of Justice, Office of Justice Programs':'justice.gov','Goldman Sachs Philanthropy Fund':'goldmansachs.com','Breakthrough Energy Action':'breakthroughenergy.org','Breakthrough Energy Foundation':'breakthroughenergy.org','Ford Foundation':'fordfoundation.org','Sandler Foundation':'sandlerfoundation.org','Open Philanthropy':'openphilanthropy.org','Greater Kansas City Community Foundation':'growyourgiving.org','American Federation of Teachers (AFT)':'aft.org','Service Employees International Union (SEIU)':'seiu.org','American Federation of State, County and Municipal Employees (AFSCME)':'afscme.org','Schmidt Family Foundation':'tsffoundation.org','ClimateWorks Foundation':'climateworks.org','Rockefeller Philanthropy Advisors':'rockpa.org','Energy Foundation':'ef.org','NEO Philanthropy Action Fund':'neophilanthropy.org','American Online Giving Foundation (Benevity)':'benevity.com','The Pew Charitable Trusts':'pew.org','Robert Wood Johnson Foundation':'rwjf.org','United Food and Commercial Workers (UFCW)':'ufcw.org','Combined Jewish Philanthropies of Greater Boston':'cjp.org','America Votes':'americavotes.org','U.S. Department of Energy':'energy.gov','Crankstart Foundation':'crankstart.org','Peter G. Peterson Foundation':'pgpf.org','New Venture Fund':'newventurefund.org','King Philanthropies':'kingphilanthropies.org','International Brotherhood of Electrical Workers (IBEW)':'ibew.org','Doris Duke Foundation':'dorisduke.org','Sequoia Climate Foundation':'sequoiaclimate.org','David and Lucile Packard Foundation':'packard.org','Skyline Foundation':'skylinefoundation.org','Pivotal Philanthropies':'pivotalventures.org','Tides Foundation':'tides.org','W.K. Kellogg Foundation':'wkkf.org','Amalgamated Charitable Foundation':'amalgamatedfoundation.org','Kresge Foundation':'kresge.org','Windward Fund':'windwardfund.org','California Community Foundation':'calfund.org','Fred A. and Barbara M. Erb Family Foundation':'erbff.org','United Auto Workers (UAW)':'uaw.org','Communications Workers of America (CWA)':'cwa-union.org','Gordon and Betty Moore Foundation':'moore.org','United Steelworkers (USW)':'usw.org','JPMorgan Chase Foundation':'jpmorganchase.com','Santa Barbara Foundation':'sbfoundation.org','Schwab Charitable (DAFgiving360)':'schwabcharitable.org','Gates Foundation':'gatesfoundation.org','Helmsley Charitable Trust':'helmsleytrust.org','Arnold Ventures':'arnoldventures.org','The Lemelson Foundation':'lemelson.org','Oak Foundation':'oakfnd.org','The Kendeda Fund':'kendedafund.org','The Boston Foundation':'tbf.org','U.S. Department of the Interior, Bureau of Indian Affairs':'bia.gov','Orange County Community Foundation':'oc-cf.org','Park Foundation':'parkfoundation.org','Wyss Foundation':'wyssfoundation.org','Waverley Street Foundation':'waverleystreet.org','Arcus Foundation':'arcusfoundation.org','Open Society Foundations':'opensocietyfoundations.org','The Heinz Endowments':'heinz.org','Lumina Foundation':'luminafoundation.org','City Fund':'city-fund.org','Changing Markets Foundation':'changingmarkets.org','ImpactAssets':'impactassets.org','Pharmaceutical Research and Manufacturers of America (PhRMA)':'phrma.org','Rockefeller Brothers Fund':'rbf.org','Jewish Community Federation of San Francisco, the Peninsula, Marin and Sonoma Counties':'jewishfed.org','The Chicago Community Trust':'cct.org','Heising-Simons Foundation':'hsfoundation.org','Alfred P. Sloan Foundation':'sloan.org','Ewing Marion Kauffman Foundation':'kauffman.org','Society for Human Resource Management (SHRM)':'shrm.org','Smith Richardson Foundation':'srf.org','Foundation for American Innovation':'thefai.org','Raymond James Charitable Endowment Fund':'raymondjamescharitable.org','Valhalla Foundation':'valhalla.org','Quadrivium Foundation':'quadrivium.org','Multiplier':'multiplier.org','Fund for a Better Future':'fundforabetterfuture.org','Robertson Foundation':'robertsonfoundation.org','Climate and Clean Energy Equity Fund':'theequityfund.org',
}
S = 160

def clean(src, dst, whiten=None):
    im = Image.open(src).convert('RGBA'); bgc = im.getpixel((1, 1))
    sc = S / max(im.size); im = im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.LANCZOS if max(im.size) >= 64 else Image.BICUBIC)
    canvas = Image.new('RGBA', (S, S), bgc if bgc[3] > 200 else (0, 0, 0, 0)); canvas.paste(im, ((S - im.width) // 2, (S - im.height) // 2))
    a = np.array(canvas).astype(np.int32); h, w = a.shape[:2]; rgb = a[..., :3].copy(); alpha = a[..., 3].copy()
    corners = [a[1, 1], a[1, w - 2], a[h - 2, 1], a[h - 2, w - 2]]
    had_alpha = all(c[3] < 40 for c in corners); white_bg = all(c[3] > 200 and min(c[:3]) >= 235 for c in corners); mode = 'kept'
    if white_bg and not had_alpha:
        near = (rgb.min(axis=2) >= 222) & (alpha > 200); seen = np.zeros((h, w), bool); q = deque()
        for x in range(w):
            for y in (0, h - 1):
                if near[y, x] and not seen[y, x]: seen[y, x] = True; q.append((y, x))
        for y in range(h):
            for x in (0, w - 1):
                if near[y, x] and not seen[y, x]: seen[y, x] = True; q.append((y, x))
        while q:
            y, x = q.popleft()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < h and 0 <= xx < w and near[yy, xx] and not seen[yy, xx]: seen[yy, xx] = True; q.append((yy, xx))
        alpha = np.where(seen, 0, alpha)
        m = np.array(Image.fromarray((seen * 255).astype('uint8')).filter(ImageFilter.MaxFilter(3))) > 0
        alpha = np.where(m & ~seen, np.clip((255 - rgb.min(axis=2)) * 3, 0, 255), alpha); mode = 'white removed'
    op = alpha > 60
    if op.sum() == 0: return None
    lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2])[op]; sat = (rgb.max(axis=2) - rgb.min(axis=2))[op]
    if (not white_bg) and (not had_alpha):
        mask = Image.new('L', (w, h), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=int(w * 0.2), fill=255)
        alpha = np.minimum(alpha, np.array(mask)); mode = 'badge'
    elif whiten or (whiten is None and np.median(lum) < 95 and np.percentile(sat, 75) < 70):
        rgb = np.where(op[..., None], 255, rgb); mode += ' + white'
    out = Image.fromarray(np.dstack([rgb, alpha]).astype('uint8'), 'RGBA'); bb = out.getbbox()
    if bb and mode != 'badge':
        out = out.crop(bb); side = max(out.size); sq = Image.new('RGBA', (side, side), (0, 0, 0, 0)); sq.paste(out, ((side - out.width) // 2, (side - out.height) // 2)); out = sq.resize((S, S), Image.LANCZOS)
    out.save(dst); return mode

def main():
    out = {}
    for name, dom in DOM.items():
        slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')[:48]; src = 'logos-src/funders/%s.png' % slug
        if not os.path.exists(src):
            subprocess.run(['curl', '-sL', '-m', '25', '-o', src, 'https://www.google.com/s2/favicons?domain=%s&sz=128' % dom])
        try:
            im = Image.open(src); wpx = im.width
        except Exception:
            print('BAD', name); continue
        if wpx < 32:
            print('tiny, skipped', name, wpx); continue
        mode = clean(src, 'public/logos/f-%s.png' % slug)
        if mode: out[name] = 'logos/f-%s.png' % slug
    json.dump(out, open('funder-logos.json', 'w'), indent=1, ensure_ascii=False)
    print(len(out), 'of', len(DOM))

if __name__ == '__main__':
    main()
