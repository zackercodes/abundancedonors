#!/usr/bin/env python3
"""Put the analysis cards (public/analysis/index.html) into the Analysis tab of public/index.html.

The cards page is the source. Its styles are scoped under .ax so they cannot touch
the rest of the site. Rerun after build-age-cards.py or any edit to the cards page.
"""
import re

SRC, PAGE = 'public/analysis/index.html', 'public/index.html'
LEDE = 'Each card is one way to look at who funds each side of the permitting bill. Red is against the bill, blue is for it.'


def scope(css):
    out = []

    def rule(sel, body):
        sels = []
        for s in sel.split(','):
            s = s.strip()
            if s in (':root', 'body', 'main'):
                continue
            sels.append('.ax ' + s if s != '*' else '.ax *')
        return (','.join(sels) + '{' + body + '}') if sels else ''

    pos = 0
    for m in re.finditer(r'@media([^{]*)\{((?:[^{}]*\{[^}]*\})*)\}', css):
        for r in re.finditer(r'([^{}]+)\{([^}]*)\}', css[pos:m.start()]):
            out.append(rule(r.group(1), r.group(2)))
        inner = ''.join(rule(r.group(1), r.group(2)) for r in re.finditer(r'([^{}]+)\{([^}]*)\}', m.group(2)))
        out.append('@media%s{%s}' % (m.group(1), inner))
        pos = m.end()
    for r in re.finditer(r'([^{}]+)\{([^}]*)\}', css[pos:]):
        out.append(rule(r.group(1), r.group(2)))
    base = ('.ax{--panel:var(--bg);--gold:#d9b84a;font-variant-numeric:tabular-nums;line-height:1.5;min-width:0}'
            '.ax h2:first-of-type{margin-top:8px;padding-top:0;border-top:0}'
            '.ax nav{margin:4px 0 0}.ax nav a{cursor:pointer}')
    return base + ''.join(out)


def main():
    src = open(SRC).read()
    css = re.search(r'<style>(.*?)</style>', src, re.S).group(1)
    body = re.search(r'<main>(.*)</main>', src, re.S).group(1)
    body = re.sub(r'<h1>.*?</h1>', '', body, count=1, flags=re.S)
    body = re.sub(r'<p class="lede">.*?</p>', lambda m: '<p class="lede">' + LEDE + '</p>', body, count=1, flags=re.S)
    body = body.replace('<a href="/">Back to the site</a>', '')
    # The site footer already carries the 'Made by' line; one per page.
    body = re.sub(r'<p class="by">.*?</p>', '', body, flags=re.S)
    # In-tab jumps must not change the address: the address carries the tab.
    body = re.sub(r'<nav>(.*?)</nav>', lambda m: '<nav aria-label="Sections of the analysis">' + re.sub(r'<a href="#(\w+)">', r'<a role="button" tabindex="0" data-jump="\1">', m.group(1)) + '</nav>', body, count=1, flags=re.S)
    assert 'data-jump="split"' in body and '<article class="card">' in body
    js = re.search(r'<script id="ax-js">.*?</script>', src, re.S).group(0)
    # The main page has a sticky countdown header; the switch must sit below it (--cd-h is set by the page).
    tabcss = scope(css).replace('position:sticky;top:10px', 'position:sticky;top:calc(10px + var(--cd-h, 0px))')
    block = ('<!--AX-->\n<style>' + tabcss + '</style>\n<div class="ax" id="ax">' + body.strip() + '</div>\n'
             '<script>document.getElementById("ax").addEventListener("click",function(e){var a=e.target.closest("[data-jump]");if(!a)return;'
             'var t=document.getElementById(a.dataset.jump);if(t&&t.scrollIntoView)t.scrollIntoView({behavior:"smooth",block:"start"});});</script>\n' + js + '\n<!--/AX-->')
    s = open(PAGE).read()
    if '<!--AX-->' in s:
        s = re.sub(r'<!--AX-->.*?<!--/AX-->', lambda m: block, s, flags=re.S)
    else:
        old_open = '<section class="opt an" id="opt-an" data-view="analysis" hidden>\n    <div class="opt-head"><h2>Analysis: how these numbers were made</h2></div>'
        assert s.count(old_open) == 1
        new_open = ('<section class="opt" id="opt-an" data-view="analysis" hidden>\n    <div class="opt-head"><h2>Analysis: the ways to cut this data</h2></div>\n'
                    + block + '\n    <div class="an" id="an-method">\n    <div class="opt-head"><h2>How these numbers were made</h2></div>')
        s = s.replace(old_open, new_open)
        close = '    </form>\n  </section>'
        assert s.count(close) == 1
        s = s.replace(close, '    </form>\n    </div>\n  </section>')
    open(PAGE, 'w').write(s)
    print('cards in tab:', block.count('<article class="card">'))


if __name__ == '__main__':
    main()
