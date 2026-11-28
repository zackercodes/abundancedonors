#!/usr/bin/env python3
"""Add House members outside California who are on record for the bill (research/house-supporters.json)
to the header's thank-you data (var T in public/index.html), with X handle and campaign donation link."""
import json, os, re
PAGE = 'public/index.html'
# Left out: support known only through a reporter's post, not the member's own words.
SKIP = {'J000299': 'Mike Johnson', 'F000482': 'Fedorchak', 'P000609': 'Palmer'}
# Listed, but without a donation link: the link on file is not the member's own House campaign.
NO_LINK = {'H001096': 'Hageman, Senate fund', 'J000301': 'Dusty Johnson, governor campaign', 'J000304': 'Ronny Jackson, joint committee'}
tw = {}
if os.path.exists('/tmp/cl-social/social.yaml'):
    for blk in re.split(r'\n- id:\n', '\n' + open('/tmp/cl-social/social.yaml').read())[1:]:
        b = re.search(r'bioguide: (\w+)', blk); t = re.search(r'\n\s+twitter: (\S+)', blk)
        if b and t and re.fullmatch(r'\w{1,15}', t.group(1).strip('\'"')): tw[b.group(1)] = t.group(1).strip('\'"')
s = open(PAGE).read(); i = s.index('var T = ') + 8
T, end = json.JSONDecoder().raw_decode(s[i:]); added = 0
for x in json.load(open('research/house-supporters.json'))['for']:
    b, st = x['bioguide'], x['state']
    if b in SKIP or st == 'CA' or st not in T: continue
    row = next((m for m in T[st]['yes'] if m['b'] == b), None)
    if row is None: row = {'n': x['name'], 'b': b, 'r': 'Rep.'}; T[st]['yes'].append(row); added += 1
    row['f'] = 1 if os.path.exists('public/faces/%s.jpg' % b) else 0
    if b in tw: row['x'] = tw[b]
    if b == 'G000600': row['ln'] = 'Gluesenkamp Perez'  # two-word surname
    u = x.get('donate_url')
    if u and b not in NO_LINK and re.match(r'^https://[^\s"<>]+$', u): row['d'] = u
open(PAGE, 'w').write(s[:i] + json.dumps(T, separators=(',', ':'), ensure_ascii=False) + s[i + end:])
print('added', added, '| House supporters now listed:', sum(1 for v in T.values() for m in v['yes'] if m['r'] == 'Rep.'))
