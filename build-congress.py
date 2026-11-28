#!/usr/bin/env python3
"""Put every member of Congress outside California into the page (const CONGRESS) and install the Congress view.

Inputs: research/congress-members.json (from the unitedstates/congress-legislators current list, with each
senator's vote on Senate Roll Call 270 from research/senate-vote-119-2-270.xml), congress-view.js, public/faces/.
California stays in const DELEG, with its researched positions.
"""
import datetime, json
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
    # The House roll call, once there is one (build-house-vote.py). A recorded vote replaces every statement.
    HV = json.load(open('research/house-vote.json')) if os.path.exists('research/house-vote.json') else None
    HV_DATE = datetime.datetime.strptime(HV['date'], '%d-%b-%Y').strftime('%B %-d, %Y') if HV else ''
    HV_WORD = {'Yea': 'Supports', 'Aye': 'Supports', 'Nay': 'Opposes', 'No': 'Opposes'}
    SKIP = {'J000299', 'F000482', 'P000609'}  # support known only through a reporter's post
    FOR = {x['bioguide']: x for x in json.load(open('research/house-supporters.json'))['for'] if x['bioguide'] not in SKIP and x['state'] != 'CA'} if os.path.exists('research/house-supporters.json') else {}
    # Second pass (research/house-positions-*.json): each member was re-checked against a primary source and given a class.
    # Only the two unambiguous classes are used: "for" (own words support passing it) and "against" (own words oppose it
    # or urge a no vote, or they signed a letter whose text urges opposition). "wants_changes", "favorable" and the rest stay unplaced.
    AGAINST = {}
    import glob
    # Researched as against, but held back from the chart: the evidence is not the member's own clear statement on the House vote.
    HOLD = {'M000312': 'McGovern: known only through a journalist\'s post quoting him',
            'V000136': 'Vasquez: signed the Nov. 24 letter, but his own statement says he cannot support it "at this time" and will work to improve it',
            'E000299': 'Escobar: urged the Senate to vote no on Nov. 8; nothing found on the House vote'}
    for f in sorted(glob.glob('research/house-positions-*.json')):
        for x in json.load(open(f)).get('members', []):
            b = x.get('bioguide'); st = x.get('state') or json.load(open(f)).get('state')
            if not b or st == 'CA' or not x.get('url') or b in SKIP: continue
            if x.get('class') == 'for' and b not in FOR: FOR[b] = x
            elif x.get('class') == 'against' and b not in HOLD: AGAINST[b] = x
    # Third source, on Zack's decision 2026-11-28: the BAAJA Tracker (alexepstein.ai), cited on each card. Used only for
    # House members outside California with no position from this site's own research above, which takes precedence.
    TRK = {}
    for f in sorted(glob.glob('research/baaja-tracker-*.json')):
        t = json.load(open(f))
        for b, x in t['members'].items():
            # Left out: the tracker places them only by caucus membership or a repost, not a statement of their own (Zack, 2026-11-28).
            if b in ('B000490', 'G000583', 'C001063', 'H001047'): continue
            if x['chamber'] != 'house' or x['state'] == 'CA' or x['position'] not in ('supports', 'opposes'): continue
            TRK[b] = dict(x, url=t['source'] + '/' + x['slug'], fetched=t['fetched'])
    both = set(FOR) & set(AGAINST)
    for b in both: print('CONFLICT, left unplaced:', b, FOR[b].get('name')); FOR.pop(b); AGAINST.pop(b)
    rows = []
    for m in members:
        if m['st'] == 'CA':
            continue
        r = {'d': m['d'], 'st': m['st'], 'name': m['name'], 'party': m['party']}
        if m['d'] == 'S':
            r['v'] = m['v']
        if os.path.exists('public/faces/%s.jpg' % m['b']):
            r['img'] = m['b']
        r['b'] = m['b']
        # House members outside California who are on record for the bill, from research/house-supporters.json.
        # Same list and same exclusions as the header's thank-you data (apply-house-supporters.py). The research
        # file's "against" list is not applied here: several of those entries ask for changes rather than oppose.
        x = FOR.get(m['b']) or AGAINST.get(m['b'])
        t = TRK.get(m['b']) if not x and m['d'] != 'S' else None
        if t:
            when = datetime.date.fromisoformat(t['fetched']).strftime('%B %-d, %Y')
            r['pos'] = 'Supports' if t['position'] == 'supports' else 'Opposes'
            r['basis'] = t['summary'].rstrip() + ' Source: BAAJA Tracker (alexepstein.ai), read ' + when + '.'
            r['src'] = t['url']
        if x and m['d'] != 'S':
            try: when = datetime.date.fromisoformat(x['date']).strftime('%B %-d, %Y')
            except Exception: when = ''
            r['pos'] = 'Supports' if m['b'] in FOR else 'Opposes'
            # For a member placed as against, the card carries the member's own words, so the reason for the placement is in view.
            said = ' In their words: \u201c' + x['quote'].strip().strip('"\u201c\u201d').rstrip('.') + '.\u201d' if m['b'] in AGAINST and x.get('quote') else ''
            r['basis'] = x['what'].rstrip('.') + '.' + said + ' ' + (x.get('form', 'statement').capitalize() + (', ' + when if when else '') + '.')
            r['src'] = x.get('url', '')
        if HV and m['d'] != 'S':
            v = HV['votes'].get(m['b'])
            r['pos'] = HV_WORD.get(v, "Don't know"); r['voted'] = v or 'Not a member at the time'
            r['basis'] = ('Voted ' + v if v in HV_WORD else 'Did not vote' if v else 'Not on the roll call') + ' on the ' + re.sub(r'^On\s+', '', HV['question']).lower() + ' (House Roll Call ' + str(HV['roll']) + ', ' + HV_DATE + ').'
            r['src'] = HV['url']
        rows.append(r)
    s = open(PAGE).read()
    consts = 'const CONGRESS = ' + json.dumps(rows, separators=(',', ':'), ensure_ascii=False) + ';\nconst ST_NAMES = ' + json.dumps(NAMES, separators=(',', ':')) + ';\n'
    roll = {k: HV[k] for k in ('roll', 'url', 'question', 'result', 'date', 'tally')} if HV else None
    consts += 'const HOUSE_ROLL = ' + json.dumps(roll, separators=(',', ':')) + ';\n'
    # California's members live in DELEG; after the House vote their recorded votes replace their statements there too.
    if HV:
        dm = re.search(r'const DELEG = (\[.*?\]);\n', s, re.S); deleg = json.loads(dm.group(1))
        for d in deleg:
            if d['d'] == 'S' or not d.get('img'): continue
            v = HV['votes'].get(d['img'])
            d['pos'] = HV_WORD.get(v, "Don't know"); d['voted'] = v or 'Not a member at the time'
            d['basis'] = ('Voted ' + v if v in HV_WORD else 'Did not vote' if v else 'Not on the roll call') + ' on the ' + re.sub(r'^On\s+', '', HV['question']).lower() + ' (House Roll Call ' + str(HV['roll']) + ', ' + HV_DATE + ').'
            d['src'] = HV['url']
        s = s[:dm.start(1)] + json.dumps(deleg, separators=(',', ':'), ensure_ascii=False) + s[dm.end(1):]
    if 'const CONGRESS = ' in s:
        s = re.sub(r'const CONGRESS = \[.*?\];\nconst ST_NAMES = \{.*?\};\n(?:const HOUSE_ROLL = .*?;\n)?', lambda m: consts, s, count=1, flags=re.S)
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
    # The share pages and preview cards repeat these positions, so rebuild them whenever this runs.
    if os.path.exists('build-share-pages.py'):
        import subprocess, sys
        subprocess.run([sys.executable, 'build-share-pages.py'], check=True)


if __name__ == '__main__':
    main()
