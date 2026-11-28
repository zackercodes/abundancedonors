#!/usr/bin/env python3
"""Put every member of Congress outside California into the page (const CONGRESS) and install the Congress view.

Inputs: research/congress-members.json (from the unitedstates/congress-legislators current list, with each
senator's vote on Senate Roll Call 270 from research/senate-vote-119-2-270.xml), congress-view.js, public/faces/.
California stays in const DELEG, with its researched positions.
"""
import json
import os
import re

PAGE = 'public/index.html'
NAMES = {'AL': 'Alabama', 'AK': 'Alaska', 'AZ': 'Arizona', 'AR': 'Arkansas', 'CA': 'California', 'CO': 'Colorado', 'CT': 'Connecticut', 'DE': 'Delaware', 'FL': 'Florida', 'GA': 'Georgia', 'HI': 'Hawaii', 'ID': 'Idaho', 'IL': 'Illinois', 'IN': 'Indiana', 'IA': 'Iowa', 'KS': 'Kansas', 'KY': 'Kentucky', 'LA': 'Louisiana', 'ME': 'Maine', 'MD': 'Maryland', 'MA': 'Massachusetts', 'MI': 'Michigan', 'MN': 'Minnesota', 'MS': 'Mississippi', 'MO': 'Missouri', 'MT': 'Montana', 'NE': 'Nebraska', 'NV': 'Nevada', 'NH': 'New Hampshire', 'NJ': 'New Jersey', 'NM': 'New Mexico', 'NY': 'New York', 'NC': 'North Carolina', 'ND': 'North Dakota', 'OH': 'Ohio', 'OK': 'Oklahoma', 'OR': 'Oregon', 'PA': 'Pennsylvania', 'RI': 'Rhode Island', 'SC': 'South Carolina', 'SD': 'South Dakota', 'TN': 'Tennessee', 'TX': 'Texas', 'UT': 'Utah', 'VT': 'Vermont', 'VA': 'Virginia', 'WA': 'Washington', 'WV': 'West Virginia', 'WI': 'Wisconsin', 'WY': 'Wyoming', 'DC': 'District of Columbia', 'PR': 'Puerto Rico', 'GU': 'Guam', 'VI': 'U.S. Virgin Islands', 'AS': 'American Samoa', 'MP': 'Northern Mariana Islands'}
MARKUP = '''    <div class="opt-head"><h2 id="d-title">California's congressional delegation</h2></div>
    <div class="f-filters" id="d-filters" role="group" aria-label="Choose which members to show">
      <label class="d-pick">State <select id="d-state" aria-label="Choose a state"><option value="">Choose a state</option></select></label>
      <button type="button" class="btn" data-v="senate" aria-pressed="false">Full Senate</button>
      <button type="button" class="btn" data-v="house" aria-pressed="false">Full House</button>
    </div>
    <p class="verdict" id="d-verdict"></p>'''
CSS = '.d-pick { display: inline-flex; align-items: center; gap: 8px; font-size: 0.88rem; color: var(--muted); font-weight: 500; }\n.d-pick select { font: inherit; color: var(--fg); background: var(--bg); border: 1px solid var(--line); border-radius: 8px; padding: 7px 10px; }\n.d-pick.on { color: var(--fg); }\n.d-pick.on select { border-color: var(--fg); font-weight: 600; }\n'


def main():
    members = json.load(open('research/congress-members.json'))
    rows = []
    for m in members:
        if m['st'] == 'CA':
            continue
        r = {'d': m['d'], 'st': m['st'], 'name': m['name'], 'party': m['party']}
        if m['d'] == 'S':
            r['v'] = m['v']
        if os.path.exists('public/faces/%s.jpg' % m['b']):
            r['img'] = m['b']
        rows.append(r)
    s = open(PAGE).read()
    consts = 'const CONGRESS = ' + json.dumps(rows, separators=(',', ':'), ensure_ascii=False) + ';\nconst ST_NAMES = ' + json.dumps(NAMES, separators=(',', ':')) + ';\n'
    if 'const CONGRESS = ' in s:
        s = re.sub(r'const CONGRESS = \[.*?\];\nconst ST_NAMES = \{.*?\};\n', lambda m: consts, s, count=1, flags=re.S)
    else:
        m = re.search(r'const DELEG = \[.*?\];\n', s, re.S)
        s = s[:m.end()] + consts + s[m.end():]
    # the view code
    i = s.index('// D: ')
    j = s.index('})();', i) + 5
    s = s[:i] + open('congress-view.js').read().rstrip() + s[j:]
    # markup
    if 'id="d-filters"' not in s:
        m = re.search(r'    <div class="opt-head"><h2>California\'s congressional delegation</h2></div>\n    <p class="verdict">.*?</p>', s, re.S)
        assert m
        s = s[:m.start()] + MARKUP + s[m.end():]
        a = '.seat { cursor: pointer; outline: none; }'
        assert s.count(a) >= 1
        s = s.replace(a, CSS + a, 1)
    # tabs: the Congress tab keeps its view in the address
    a = "(view === 'funders' && window.FUNDING_HASH ? window.FUNDING_HASH() : "
    if 'CONGRESS_HASH() : view' not in s:
        assert s.count(a) == 1
        s = s.replace(a, "(view === 'congress' && window.CONGRESS_HASH ? window.CONGRESS_HASH() : view === 'funders' && window.FUNDING_HASH ? window.FUNDING_HASH() : ")
    open(PAGE, 'w').write(s)
    print(len(rows), 'members outside California;', sum('img' in r for r in rows), 'with a portrait')


if __name__ == '__main__':
    main()
