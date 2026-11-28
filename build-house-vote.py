#!/usr/bin/env python3
"""Load the House roll call on BAAJA and put every House member's vote on the site.

The bill reaches the House as the Senate amendment to H.R. 2347. On vote day:

    python3 build-house-vote.py            # find the vote, write research/house-vote.json, rebuild
    python3 build-house-vote.py --roll 412 # use a known roll-call number
    python3 build-house-vote.py --check    # only report what it finds; change nothing

It reads the House Clerk's roll-call files (clerk.house.gov/evs/<year>/rollNNN.xml) one at a time with a pause,
starting after the last roll it has already seen, and picks the last recorded vote on H.R. 2347 whose question is
about concurring in the Senate amendment or passing the bill. A recorded vote then replaces statements: Yea is
for, Nay is against, Present and Not Voting are shown as "did not vote". build-congress.py does the placing and
rebuilds the share pages."""
import json, os, re, subprocess, sys, time, urllib.request

YEAR = 2026
BILL = re.compile(r'^\s*H\s*R\s*2347\s*$', re.I)
FINAL = re.compile(r'concur|pass', re.I)
OUT = 'research/house-vote.json'
SCAN = 'research/house-vote-scan.json'
UA = 'abundancedonors.org site build (House roll call reader)'


def fetch(n):
    url = 'https://clerk.house.gov/evs/%d/roll%03d.xml' % (YEAR, n)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as f: body = f.read().decode('utf-8', 'replace')
    except Exception:
        return url, None
    return url, (body if '<rollcall-vote>' in body else None)


def parse(url, x):
    g = lambda tag: (re.search(r'<%s>(.*?)</%s>' % (tag, tag), x, re.S) or [None, ''])[1].strip()
    votes = {m.group(1): m.group(2).strip() for m in re.finditer(r'<legislator name-id="([A-Z]\d{6})"[^>]*>.*?</legislator>\s*<vote>([^<]*)</vote>', x, re.S)}
    tally = {}
    for v in votes.values(): tally[v] = tally.get(v, 0) + 1
    return {'roll': int(g('rollcall-num')), 'url': url, 'legis': g('legis-num'), 'question': g('vote-question'), 'result': g('vote-result'),
            'date': g('action-date'), 'desc': g('vote-desc'), 'tally': tally, 'votes': votes}


def main():
    args = sys.argv[1:]
    check = '--check' in args
    if '--roll' in args:
        n = int(args[args.index('--roll') + 1]); url, x = fetch(n)
        if not x: sys.exit('roll %d not found' % n)
        found = parse(url, x)
    else:
        start = json.load(open(SCAN))['last_seen'] + 1 if os.path.exists(SCAN) else 1
        found, n, misses, last = None, start, 0, start - 1
        while misses < 3:  # three missing numbers in a row means we are past the newest roll call
            url, x = fetch(n); time.sleep(1)
            if not x: misses += 1; n += 1; continue
            misses, last = 0, n
            v = parse(url, x)
            if BILL.match(v['legis']) and FINAL.search(v['question']): found = v
            n += 1
        print('scanned to roll', last)
        if not check: json.dump({'year': YEAR, 'last_seen': last}, open(SCAN, 'w'))
        if not found:
            print('no recorded vote on H.R. 2347 yet'); return
    print('found roll %d, %s: %s (%s) %s' % (found['roll'], found['date'], found['question'], found['result'], found['tally']))
    if found['tally'].get('Yea', 0) + found['tally'].get('Nay', 0) < 300:
        sys.exit('fewer than 300 yea/nay votes; not a recorded vote on the bill, stopping')
    if check: return
    json.dump(found, open(OUT, 'w'), indent=1, sort_keys=True)
    subprocess.run([sys.executable, 'build-congress.py'], check=True)


if __name__ == '__main__':
    main()
