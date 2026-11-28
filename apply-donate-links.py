#!/usr/bin/env python3
"""Put campaign donation links (research/donate-links-*.json, each read from the member's own campaign site)
onto the members in the header's thank-you data (var T in public/index.html), as field "d"."""
import glob, json, re
PAGE = 'public/index.html'
links = {}
# Held back on purpose: the link exists but is not clearly the member's own live campaign committee.
#   Collins: site now shows only a concession statement. Marshall: campaign domain no longer resolves.
#   Daines: button goes to a joint fundraising fund. Hickenlooper: button goes to his leadership PAC.
SKIP = {'C001035', 'M001198', 'D000618', 'H000273'}
for path in sorted(glob.glob('research/donate-links-*.json')):
    for b, v in json.load(open(path))['links'].items():
        u = v.get('donate_url')
        if b not in SKIP and u and re.match(r'^https://[^\s"<>]+$', u): links[b] = u
s = open(PAGE).read(); i = s.index('var T = ') + 8
T, end = json.JSONDecoder().raw_decode(s[i:]); n = 0; missing = []
for v in T.values():
    for x in v['yes']:
        if x['b'] in links: x['d'] = links[x['b']]
        if x.get('d'): n += 1
        else: missing.append(x['n'])
open(PAGE, 'w').write(s[:i] + json.dumps(T, separators=(',', ':'), ensure_ascii=False) + s[i + end:])
print(n, 'supporters with a donate link; without:', missing)
