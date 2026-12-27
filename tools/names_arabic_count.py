import osmium, re, sys, collections
HEB = re.compile(r'[\u05d0-\u05ea]'); BAD = re.compile(r'[^\u0020-\u007e\u00a0-\u00ff\u0590-\u05ff\u2010-\u2027]'); AR = re.compile(r'[\u0600-\u06ff]')
def clean(s):
    if not s: return None
    s = s.replace('\u05f4', '"').replace('\u05f3', "'").strip(); t = BAD.sub('', s).strip()
    if not t or len(t) < len(s) * 0.7: return None
    return t[:60]
def pick(tags):
    n = tags.get('name:he')
    if n: return clean(n)
    n = tags.get('name')
    if n and (HEB.search(n) or not BAD.search(n)): return clean(n)
    return clean(tags.get('name:en'))
tot = collections.Counter(); lost = collections.Counter(); heb = collections.Counter(); ex = collections.defaultdict(list)
def cat(t):
    if 'place' in t: return 'place'
    if t.get('natural') in ('spring', 'peak', 'cave_entrance', 'saddle') or t.get('waterway') == 'waterfall': return 'natural point'
    if 'waterway' in t: return 'waterway'
    if t.get('highway') in ('track', 'path'): return 'track/path'
    if t.get('tourism') in ('camp_site', 'viewpoint', 'picnic_site') or 'historic' in t: return 'tourism/historic'
    return None
for o in osmium.FileProcessor(sys.argv[1]).with_filter(osmium.filter.KeyFilter('name')):
    if o.is_relation(): continue
    t = dict(o.tags); c = cat(t)
    if not c: continue
    tot[c] += 1; n = pick(t)
    if n is None:
        lost[c] += 1
        if len(ex[c]) < 3: ex[c].append(t.get('name'))
    elif HEB.search(n): heb[c] += 1
for c in tot: print(c.ljust(18), 'named', tot[c], '| shown in Hebrew', heb[c], '| shown in Latin letters', tot[c] - heb[c] - lost[c], '| not shown (Arabic only)', lost[c], f'({lost[c] / tot[c]:.0%})', ex[c])
