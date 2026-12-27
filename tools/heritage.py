# Places from the Hebrew Bible, for the map: where each one is, how sure the identification is,
# its Hebrew name, and the first verse that names it.
#
# Nothing here is typed by hand. Three open sources are joined in code:
#   - OpenBible.info Bible Geocoding Data (CC BY 4.0): the identification, its place and its confidence
#   - STEPBible TIPNR (CC BY 4.0, Tyndale House Cambridge): the Hebrew name of each place and every verse that names it
#   - Miqra according to the Masorah, Hebrew Wikisource (CC BY-SA 4.0), through MAM-simple: the text of the verse
# The name that is shown is the name as the verses themselves write it most often, and a place enters only if
# that name is found, letter for letter, in the verse that is shown for it.
#
# usage: python3 -I tools/heritage.py OPENBIBLE_DIR TIPNR_TXT MAM_DIR INSIDE_GEOJSON SEARCH_JSON OUT_JSON [GEOMETRY_DIR]
#   INSIDE_GEOJSON comes from tools/inside.py: the area the map serves, from the boundaries in the OpenStreetMap extract
import sys, os, re, json, math, collections, datetime, unicodedata

OB, TIPNR, MAM, INSIDE, SEARCH, OUT = sys.argv[1:7]
GEOM = sys.argv[7] if len(sys.argv) > 7 else None      # shapes of rivers, seas and lands, copied from the geocoding data: geometry/<id>.geojson
MIN_SCORE, FAIR, SURE = 300, 500, 700          # under 300 a place is left out; 300 to 499 comes in marked "not certain"; 500 and up is the accepted identification

# ---------------------------------------------------------------- the text
BOOKS = [  # MAM id, STEP id, Hebrew name; in the order of the Hebrew Bible
    ('Gen', 'Gen', 'בראשית'), ('Exod', 'Exo', 'שמות'), ('Lev', 'Lev', 'ויקרא'), ('Num', 'Num', 'במדבר'), ('Deut', 'Deu', 'דברים'),
    ('Josh', 'Jos', 'יהושע'), ('Judg', 'Jdg', 'שופטים'), ('1Sam', '1Sa', 'שמואל א'), ('2Sam', '2Sa', 'שמואל ב'), ('1Kgs', '1Ki', 'מלכים א'), ('2Kgs', '2Ki', 'מלכים ב'),
    ('Isa', 'Isa', 'ישעיהו'), ('Jer', 'Jer', 'ירמיהו'), ('Ezek', 'Ezk', 'יחזקאל'),
    ('Hos', 'Hos', 'הושע'), ('Joel', 'Jol', 'יואל'), ('Amos', 'Amo', 'עמוס'), ('Obad', 'Oba', 'עובדיה'), ('Jonah', 'Jon', 'יונה'), ('Mic', 'Mic', 'מיכה'),
    ('Nah', 'Nam', 'נחום'), ('Hab', 'Hab', 'חבקוק'), ('Zeph', 'Zep', 'צפניה'), ('Hag', 'Hag', 'חגי'), ('Zech', 'Zec', 'זכריה'), ('Mal', 'Mal', 'מלאכי'),
    ('Ps', 'Psa', 'תהלים'), ('Prov', 'Pro', 'משלי'), ('Job', 'Job', 'איוב'), ('Song', 'Sng', 'שיר השירים'), ('Ruth', 'Rut', 'רות'), ('Lam', 'Lam', 'איכה'),
    ('Eccl', 'Ecc', 'קהלת'), ('Esth', 'Est', 'אסתר'), ('Dan', 'Dan', 'דניאל'), ('Ezra', 'Ezr', 'עזרא'), ('Neh', 'Neh', 'נחמיה'), ('1Chr', '1Ch', 'דברי הימים א'), ('2Chr', '2Ch', 'דברי הימים ב')]
ORDER = {b[0]: i for i, b in enumerate(BOOKS)}
SEF = dict(zip([b[0] for b in BOOKS], 'Genesis Exodus Leviticus Numbers Deuteronomy Joshua Judges I_Samuel II_Samuel I_Kings II_Kings Isaiah Jeremiah Ezekiel Hosea Joel Amos Obadiah Jonah Micah Nahum Habakkuk Zephaniah Haggai Zechariah Malachi Psalms Proverbs Job Song_of_Songs Ruth Lamentations Ecclesiastes Esther Daniel Ezra Nehemiah I_Chronicles II_Chronicles'.split()))
assert len(SEF) == 39
def sefref(osis):
    b, c, v = osis.split('.'); return f'{SEF[b]}.{int(c)}.{int(v)}'
STEP2MAM = {b[1]: b[0] for b in BOOKS}
HEB = {b[0]: b[2] for b in BOOKS}

def gim(n):                                   # 15 -> טו, 16 -> טז, 33 -> לג, 119 -> קיט
    out = ''
    for v, c in ((400, 'ת'), (300, 'ש'), (200, 'ר'), (100, 'ק')):
        while n >= v: out += c; n -= v
    if n in (15, 16): return out + ('טו' if n == 15 else 'טז')
    for v, c in ((90, 'צ'), (80, 'פ'), (70, 'ע'), (60, 'ס'), (50, 'נ'), (40, 'מ'), (30, 'ל'), (20, 'כ'), (10, 'י')):
        if n >= v: out += c; n -= v
    return out + ('', 'א', 'ב', 'ג', 'ד', 'ה', 'ו', 'ז', 'ח', 'ט')[n]
def heref(osis):
    b, c, v = osis.split('.'); return f'{HEB[b]} {gim(int(c))}, {gim(int(v))}'

class Skip(Exception): pass
PLAIN = {'text', 'letter-large', 'letter-small', 'letter-hung', 'kq-trivial', 'silluq-before-meteg', 'kq-q-velo-k'}
def el(x, flags):
    t = x['type']
    if t in PLAIN:
        if t == 'kq-q-velo-k': flags.add('kq')
        return x['text'] if 'text' in x else ''.join(el(c, flags) for c in x['contents'])
    if t in ('lp-legarmeih', 'lp-paseq', 'spi-samekh2', 'spi-samekh3', 'spi-pe2', 'spi-pe3', 'shirah-space'): return ' '
    if t == 'implicit-maqaf': return '\u05be'
    if t == 'slh-word': return ''.join(el(c, flags) for c in x['contents'])
    if t == 'kq':                              # what is read, not what is written
        flags.add('kq'); q = [c for c in x['contents'] if c['type'] == 'kq-q']
        if len(q) != 1: raise Skip('kq')
        return q[0]['text'] if 'text' in q[0] else ''.join(el(c, flags) for c in q[0]['contents'])
    if t in ('kq-k-velo-q', 'kq-k-velo-q-maq'): flags.add('kq'); return ''
    if t == 'scrdfftar':
        flags.add('note'); tg = [c for c in x['contents'] if c['type'] == 'sdt-target']
        if len(tg) != 1: raise Skip('scrdfftar')
        return tg[0]['text'] if 'text' in tg[0] else ''.join(el(c, flags) for c in tg[0]['contents'])
    if t in ('cant-all-three', 'good-ending', 'spi-invnun'): raise Skip(t)
    raise SystemExit('unknown element in the text: ' + t)            # a closed dispatch, as the source asks

CANT = re.compile('[\u0591-\u05af\u05bd\u05bf\u05c3\u05c4\u05c5\u05c6\u034f\u200d\u2060]')
MARKS = re.compile('[\u05b0-\u05bc\u05c1\u05c2\u05c7]')
OKCH = re.compile("^[\u05d0-\u05ea\u05b0-\u05bc\u05c1\u05c2\u05be ']+$")
def clean(s):                                  # the verse as it is shown: with its vowels, without the cantillation
    s = CANT.sub('', s).replace('\u05c0', ' ').replace('\u05c7', '\u05b8').replace('\u05ba', '\u05b9')
    return re.sub(r'\s+', ' ', s).strip()
letters = lambda s: MARKS.sub('', CANT.sub('', s))
NAME = re.compile('^([ובכלמהש]{0,3})יהוה$')
def shem(s):                                   # the four-letter name is shown as ה', and a prefix keeps its vowel
    out, n = [], 0
    for tok in re.split('([ \u05be])', s):
        m = NAME.match(letters(tok))
        if not m: out.append(tok); continue
        k, i = len(m.group(1)), 0             # walk past the prefix letters with their marks
        while k:
            i += 1
            while i < len(tok) and not ('\u05d0' <= tok[i] <= '\u05ea'): i += 1
            k -= 1
        out.append(tok[:i] + "ה'"); n += 1
    return ''.join(out), n

verses = {}
for f in sorted(os.listdir(MAM)):
    j = json.load(open(os.path.join(MAM, f), encoding='utf-8'))
    BREAK = ('spi-pe2', 'spi-pe3', 'spi-samekh2', 'spi-samekh3')           # the breaks between books, chapters and verses
    for book in j['contents']:
        if book['type'] in BREAK: continue
        assert book['type'] == 'book39', book['type']
        for ch in book['contents']:
            if ch['type'] in BREAK: continue
            assert ch['type'] == 'chapter', ch['type']
            for v in ch['contents']:
                if v['type'] in BREAK: continue
                assert v['type'] == 'verse', v['type']
                if v.get('contents-corresponds-to') == 'no verse in MAM': continue    # a number that this text leaves empty (Joshua 21:36-37)
                verses[v['osisID']] = v
print('verses in the text:', len(verses))
def verse_text(osis):
    v = verses.get(osis)
    if not v: return None
    flags = set()
    try: raw = v['text'] if 'text' in v else ''.join(el(c, flags) for c in v['contents'])
    except Skip: return None
    txt, n = shem(clean(raw))
    if not OKCH.match(txt): raise SystemExit(f'unexpected character in {osis}: ' + repr([c for c in txt if not OKCH.match(c)][:5]))
    return txt, flags

FIN = str.maketrans('ךםןףץ', 'כמנפצ')
cons = lambda s: letters(s).translate(FIN)
soft = lambda w: w.replace('ו', '').replace('י', '')
def skel(w):                                   # for spellings such as שלה, שילה, שלו and דאר, דור: without ו and י, without an א inside the word, and without a closing ה
    x = soft(w); x = x[:1] + x[1:].replace('א', '')
    return x[:-1] if len(x) >= 3 and x.endswith('ה') else x
def same(w, a):                                # one word of the verse against one word of the name: 1 the same letters, 2 the same without ו and י, 3 a looser spelling
    if w == a: return 1
    if not w or not a or w[0] != a[0]: return 0
    if len(soft(a)) >= 2 and soft(w) == soft(a) and w[-1] == a[-1] and abs(len(w) - len(a)) <= 2: return 2
    if len(skel(a)) >= 2 and skel(w) == skel(a) and abs(len(w) - len(a)) <= 2 and (w[-1] == a[-1] or (w[-1] in 'הוי' and a[-1] in 'הוי')): return 3      # not פרעתוני for פרעתון
    return 0
PRE = 'ובכלמהש'
GEN_BY = {'river': 'נחל נהר', 'wadi': 'נחל מעלה מי', 'valley': 'עמק גיא גי נחל בקעת', 'mountain': 'הר מעלה', 'hill': 'הר גבעת מעלה', 'mountain range': 'הר', 'cliff': 'סלע', 'rock': 'סלע',
          'mountain pass': 'מעלה', 'road': 'מעלה', 'region': 'מדבר', 'natural area': 'מדבר יער סלע', 'body of water': 'ים', 'spring': 'עין מי', 'well': 'באר בור', 'pool': 'ברכת מי',
          'tree': 'אלון אלוני', 'field': 'שדה', 'cave': 'מערת', 'stone heap': 'אבן'}        # the word that stands before a name must fit the kind of place: the Jordan is not "the waters of the Jordan"
GEN_BY = {k: {cons(x) for x in v.split()} for k, v in GEN_BY.items()}
def split(txt):                                # the words of a verse as they are written, what stands between them, and their letters alone
    parts = re.split('([ \u05be])', txt)
    T, S = parts[0::2], parts[1::2] + ['']
    return T, S, [cons(t) for t in T]
def matches(L, C, art2=False):                 # every place in the verse where the name stands: (start, prefix letters, closing ה of direction, how exact)
    out = []
    for i in range(len(C) - len(L) + 1):
        best = None
        for k in range(0, 4):
            w0 = C[i]
            if k and not (len(w0) > k + 1 and all(c in PRE for c in w0[:k])): break
            for dirh in (0, 1, 2):
                mode = 0
                for j, a in enumerate(L):
                    w = C[i + j]
                    if j == 0: w = w[k:]
                    elif art2 and w[:1] == 'ה' and len(w) > 2 and a[:1] != 'ה': w = w[1:]
                    if j == len(L) - 1 and dirh == 1:                             # "to Shechem": שכמה
                        if not (w.endswith('ה') and len(w) > 2): mode = 0; break
                        w = w[:-1]
                    if j == len(L) - 1 and dirh == 2:                             # "to Timnah": תמנתה
                        if not (w.endswith('תה') and len(w) > 3 and a.endswith('ה')): mode = 0; break
                        w = w[:-2] + 'ה'
                    m = same(w, a)
                    if not m: mode = 0; break
                    mode = max(mode, m)
                if mode and (best is None or (mode, k, dirh) < best): best = (mode, k, dirh)
        if best: out.append((i, best[1], best[2], best[0]))
    return out
VOW = '\u05b0\u05b1\u05b2\u05b3\u05b4\u05b5\u05b6\u05b7\u05b8\u05b9\u05bb'
def first_marks(tok):                          # the marks on the first letter of a word
    m = re.match('[\u05d0-\u05ea]([^\u05d0-\u05ea]*)', tok)
    return m.group(1) if m else ''
def is_article(tok): return tok[:1] == 'ה' and any(v in first_marks(tok) for v in '\u05b7\u05b8\u05b6')
def unprefix(tok):                             # בְּעֵמֶק -> עֵמֶק, מִגִּבְעַת -> גִּבְעַת, מֵהַר -> הַר: only where the word that is left is whole
    m = re.match('([בלכומ])([^\u05d0-\u05ea]*)(.+)$', tok)
    if not m: return None
    pv = [v for v in m.group(2) if v in VOW]; rest = m.group(3); nm = first_marks(rest)
    if m.group(1) != 'מ':
        if pv != ['\u05b0']: return None                                         # a sheva alone: no article is folded into it
        if rest[0] in 'בגדכפת' and '\u05bc' not in nm: rest = rest[0] + '\u05bc' + rest[1:]
        return rest
    if pv == ['\u05b4'] and '\u05bc' in nm:                                      # מִ doubles the next letter; alone, only a בגדכפת letter keeps its dagesh
        return rest if rest[0] in 'בגדכפת' else rest[0] + nm.replace('\u05bc', '') + rest[1 + len(nm):]
    if pv == ['\u05b5'] and rest[0] in 'אהחער': return rest
    return None
def phrase(T, S, a, b): return ''.join(T[i] + (S[i] if i < b else '') for i in range(a, b + 1))
def alone(ph):                                 # the name as it stands alone: a dagesh on the בגדכפת letter that opens it, which a vowel before it in the verse had taken away
    if ph[0] in 'בגדכפת' and '\u05bc' not in first_marks(ph): ph = ph[0] + '\u05bc' + ph[1:]
    return unicodedata.normalize('NFC', ph)
def lm(tok): return [(c.translate(FIN), m) for c, m in re.findall('([\u05d0-\u05ea])([^\u05d0-\u05ea]*)', tok)]
def plene_of(tok, modern):                     # today's spelling adds only vowel letters that the pointing of the biblical word carries: ו after a holam or a qubuts, י after a hiriq or a tsere
    L, mod, i, prev = lm(tok), cons(modern), 0, None
    for ch in mod:
        if i < len(L) and ch == L[i][0]: prev = L[i]; i += 1; continue
        if prev is None: return False
        if ch == 'ו' and ('\u05b9' in prev[1] or '\u05bb' in prev[1] or prev[0] == 'ו'): continue
        if ch == 'י' and ('\u05b4' in prev[1] or '\u05b5' in prev[1] or prev[0] == 'י'): continue
        return False
    return i == len(L) and mod != ''.join(c for c, _ in L)

# ---------------------------------------------------------------- verse numbers
# The two sources number verses as English Bibles do; the text is numbered as Hebrew Bibles are (here: the numbering of Sefaria).
# Each rule: book, English chapter, first and last verse, Hebrew chapter, Hebrew verse of the first. Checked below against the text itself.
V = """Gen 31 55 55 32 1|Gen 32 1 32 32 2|Exod 8 1 4 7 26|Exod 8 5 32 8 1|Exod 22 1 1 21 37|Exod 22 2 31 22 1|Exod 20 14 16 20 13 =|Exod 20 17 26 20 14
Lev 6 1 7 5 20|Lev 6 8 30 6 1|Num 16 36 50 17 1|Num 17 1 13 17 16|Num 29 40 40 30 1|Num 30 1 16 30 2
Deut 12 32 32 13 1|Deut 13 1 18 13 2|Deut 22 30 30 23 1|Deut 23 1 25 23 2|Deut 29 1 1 28 69|Deut 29 2 29 29 1|Deut 5 18 20 5 17 =|Deut 5 21 33 5 18
1Sam 21 1 15 21 2|1Sam 23 29 29 24 1|1Sam 24 1 22 24 2|2Sam 18 33 33 19 1|2Sam 19 1 43 19 2
1Kgs 4 21 34 5 1|1Kgs 5 1 18 5 15|1Kgs 22 44 53 22 45|2Kgs 11 21 21 12 1|2Kgs 12 1 21 12 2
1Chr 6 1 15 5 27|1Chr 6 16 81 6 1|1Chr 12 5 40 12 6|2Chr 2 1 1 1 18|2Chr 2 2 18 2 1|2Chr 14 1 1 13 23|2Chr 14 2 15 14 1
Neh 4 1 6 3 33|Neh 4 7 23 4 1|Neh 9 38 38 10 1|Neh 10 1 39 10 2|Job 41 1 8 40 25|Job 41 9 34 41 1
Eccl 5 1 1 4 17|Eccl 5 2 20 5 1|Song 6 13 13 7 1|Song 7 1 13 7 2|Isa 9 1 1 8 23|Isa 9 2 21 9 1|Isa 64 1 1 63 19|Isa 64 2 12 64 1
Jer 9 1 1 8 23|Jer 9 2 26 9 1|Ezek 20 45 49 21 1|Ezek 21 1 32 21 6|Dan 4 1 3 3 31|Dan 4 4 37 4 1|Dan 5 31 31 6 1|Dan 6 1 28 6 2
Hos 1 10 11 2 1|Hos 2 1 23 2 3|Hos 11 12 12 12 1|Hos 12 1 14 12 2|Hos 13 16 16 14 1|Hos 14 1 9 14 2|Joel 2 28 32 3 1|Joel 3 1 21 4 1
Jonah 1 17 17 2 1|Jonah 2 1 10 2 2|Mic 5 1 1 4 14|Mic 5 2 15 5 1|Nah 1 15 15 2 1|Nah 2 1 13 2 2|Zech 1 18 21 2 1|Zech 2 1 13 2 5|Mal 4 1 6 3 19"""
RULES = collections.defaultdict(list)
for x in V.replace('\n', '|').split('|'):
    f = x.split(); RULES[(f[0], int(f[1]))].append((int(f[2]), int(f[3]), int(f[4]), int(f[5]), len(f) > 6))
PS1 = {3, 4, 5, 6, 7, 8, 9, 12, 13, 18, 19, 20, 21, 22, 30, 31, 34, 36, 38, 39, 40, 41, 42, 44, 45, 46, 47, 48, 49, 53, 55, 56, 57, 58, 59, 61, 62, 63, 64, 65, 67, 68, 69, 70, 75, 76, 77, 80, 81, 83, 84, 85, 88, 89, 92, 102, 108, 140, 142}
PS2 = {51, 52, 54, 60}                                                           # a psalm whose heading is a verse of its own, or two
ruled = set()
def he(ref):
    b, c, v = ref.split('.'); c, v = int(c), int(v)
    if b == 'Ps' and (c in PS1 or c in PS2): out = f'Ps.{c}.{v + (2 if c in PS2 else 1)}'; ruled.add(out); return out
    for a, z, hc, hv, flat in RULES.get((b, c), ()):
        if a <= v <= z: out = f'{b}.{hc}.{hv if flat else hv + v - a}'; ruled.add(out); return out
    return ref

# ---------------------------------------------------------------- the names (TIPNR)
norm = lambda x: re.sub(r'[^a-z]', '', re.sub(r'^mount ', '', re.sub(r'\s+', ' ', x.replace('/', ' ')).strip().lower()))
t = open(TIPNR, encoding='utf-8', errors='replace').read()
tip = {}
for blk in re.split(r'\n\$=+ ?', t):
    if not (blk.startswith('PLACE\t') or blk.startswith('PLACE+PERSON\t')): continue
    lines = blk.split('\n')
    if len(lines) < 3: continue
    head = [c.strip() for c in lines[1].split('\t')]
    uniq = head[0].split('=')[0].strip()
    if '@' not in uniq: continue
    key = uniq.split('@')[0] + '@' + uniq.split('@')[1].split('-')[0].replace('(?)', '')
    forms = []
    for ln in lines[2:]:
        if not ln.startswith('– Named') and not ln.startswith('– Spelled') and not ln.startswith('– Name combined'): continue
        cells = [c.strip() for c in ln.split('\t') if c.strip()]
        if len(cells) < 5 or '=' not in cells[2]: continue
        parts = [[h.strip() for h in CANT.sub('', x.split('=', 1)[1]).split(',') if re.search('[\u05d0-\u05ea]', h) and not re.search('[A-Za-z]', h)] for x in cells[2].split('+') if '=' in x]
        if not parts or not all(parts): continue                                 # a Greek name: not from the Hebrew Bible
        hebs = parts[0]
        pair = [parts[0][0], parts[1][0]] if ln.startswith('– Name combined') and len(parts) == 2 else None
        refs = []
        for r in cells[4].split(';'):
            m = re.match(r'\s*([1-3]?[A-Za-z]{2,3})\.(\d+)\.(\d+)', r)
            if m and m.group(1) in STEP2MAM: refs.append(he(f'{STEP2MAM[m.group(1)]}.{int(m.group(2))}.{int(m.group(3))}'))
        eng = {norm(y) for x in cells[3].split(';') for y in [x.split('=')[0], re.sub(r'\([^)]*\)', '', x.split('=')[0])]} | {norm(cells[1].split('|')[0].split('@')[0])}
        if refs: forms.append({'hebs': hebs, 'refs': refs, 'main': '|' not in cells[1] or ln.startswith('– Spelled'), 'eng': eng, 'pair': pair})
    words_of = lambda x: frozenset(w for w in re.findall('[a-z]+', re.sub(r'=.*', '', x).lower()) if w not in ('of', 'the'))
    if forms: tip[key] = {'forms': forms, 'names': {norm(uniq.split('@')[0]), norm(re.sub(r'=.*', '', head[1]) if len(head) > 1 else '')} | {e for f in forms for e in f['eng']},
                          'sets': {words_of(uniq.split('@')[0].replace('_', ' ')), words_of(head[1] if len(head) > 1 else '')}, 'all': {r for f in forms for r in f['refs']}}
byverse = collections.defaultdict(set)
for k, T_ in tip.items():
    for r in T_['all']: byverse[r].add(k)
print('places with a Hebrew name:', len(tip))
chk = collections.defaultdict(lambda: [0, 0]); missing = collections.Counter()
for k, T_ in tip.items():
    for f in T_['forms']:
        if f['pair']: continue
        Ls = [[cons(w) for w in re.split('[ \u05be]', hv) if cons(w)] for hv in f['hebs']]
        for ref in set(f['refs']):
            vt = verse_text(ref) if ref in verses else None
            if ref not in verses: missing[ref] += 1; continue
            if not vt: continue
            hit = any(matches(L, split(vt[0])[2]) for L in Ls if L)
            g = ('moved by a rule' if ref in ruled else 'not moved'); chk[g][0] += hit; chk[g][1] += 1
            chk[tuple(ref.split('.')[:2])][0] += hit; chk[tuple(ref.split('.')[:2])][1] += 1
print('the name is found in its verse: ' + ' | '.join(f'{g}: {a} of {b} ({100 * a // max(1, b)}%)' for g, (a, b) in chk.items() if isinstance(g, str)))
weak = sorted((f'{g[0]} {g[1]}: {a}/{b}' for g, (a, b) in chk.items() if not isinstance(g, str) and b >= 4 and a * 2 < b))
print('chapters where the name is found in under half of the verses (a rule may be missing):', weak or 'none')
print('verse numbers that the text does not have:', sorted(missing)[:30], len(missing))

# ---------------------------------------------------------------- where (OpenBible)
import shapely, shapely.geometry, shapely.ops
G = {f['properties']['k']: shapely.geometry.shape(f['geometry']) for f in json.load(open(INSIDE, encoding='utf-8'))['features']}
INNER = G['served'].buffer(-0.01)                                              # about a kilometre in from the border
shapely.prepare(G['served']); shapely.prepare(G['gaza'])

S_ = json.load(open(SEARCH, encoding='utf-8')); KINDS = S_['k']; ENT = S_['e']
cells = collections.defaultdict(list)
for e in ENT: cells[(int(e[2] * 20), int(e[3] * 20))].append(e)
def near(lon, lat, km):
    out = []
    r = int(km / 5) + 1
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            for e in cells.get((int(lon * 20) + dx, int(lat * 20) + dy), ()):
                d = math.hypot((e[2] - lon) * 111.32 * math.cos(math.radians(lat)), (e[3] - lat) * 110.57)
                if d <= km: out.append((d, e))
    return sorted(out, key=lambda x: x[0])

KIND = {'settlement': 's', 'fortification': 's', 'campsite': 's',
        'mountain': 'm', 'hill': 'm', 'mountain range': 'm', 'cliff': 'm', 'rock': 'm',
        'spring': 'w', 'well': 'w', 'pool': 'w',
        'river': 'v', 'wadi': 'v', 'valley': 'v',
        'mountain pass': 'p', 'road': 'p',
        'region': 'r', 'natural area': 'o', 'body of water': 'r',
        'tree': 'o', 'field': 'o', 'cave': 'o', 'stone heap': 'o'}
# a wide land of a people or a kingdom is not a place on a trip map; a natural land is. By the English id of the source.
LANDS = {'Arabah', 'Negeb', 'Shephelah', 'Sharon', 'Galilee', 'Engedi', 'Salt Sea', 'Sea of Galilee', 'Paran', 'Zin'}
SKIP = {'Jeshua', 'Harod 2', 'Esek'}                              # a town of Nehemiah 11:26 whose name reads today as a person's name
ENG_GENERIC = re.compile(r'^(Valley|Wilderness|Brook|Sea|Waters|Ascent|Plain|Plains|Forest|Pool|Field|Oak|Rock|Stone|Hill|Tower|Wadi|Desert) of ')
LISTS = {('Josh', c) for c in (12, 13, 15, 16, 17, 18, 19, 21)} | {('Num', 33), ('Num', 34), ('Ezra', 2), ('Neh', 3), ('Neh', 7), ('Neh', 11), ('Neh', 12)} | {('1Chr', c) for c in range(1, 10)}
def vkey(ref):
    b, c, v = ref.split('.'); return (ORDER[b], int(c), int(v))

rows = [json.loads(l) for l in open(os.path.join(OB, 'data', 'ancient.jsonl'), encoding='utf-8')]
DEBUG = set(filter(None, os.environ.get('HERITAGE_DEBUG', '').split('|')))
stat = collections.Counter(); left = []; cands = []; need_geom = set()
def out(r, why, extra=None): stat[why] += 1; left.append((r['friendly_id'], why, extra))
for r in rows:
    stat['all'] += 1
    fid = r['friendly_id']; base_en = re.sub(r' \d+$', '', fid); base = norm(base_en)
    base_set = frozenset(w for w in re.findall('[a-z]+', base_en.lower()) if w not in ('of', 'the'))
    bases = {base} | ({norm(ENG_GENERIC.sub('', base_en))} if ENG_GENERIC.match(base_en) else set())      # "Wilderness of Ziph" is named in the verses of Ziph
    dbg = fid in DEBUG
    mine = {he(v['osis']) for v in r.get('verses') or [] if v.get('osis', '').split('.')[0] in ORDER}
    # where, and how sure: an identification that only says "another name for" is as sure as the place it points to
    best = None
    for i in r.get('identifications') or []:
        si = (i.get('score') or {}).get('time_total', 0)
        al = re.search(r'another name for <ancient id="([^"]+)"', i.get('description', ''))
        for res in i.get('resolutions') or []:
            if not res.get('lonlat'): continue
            sc = min(si, res['best_time_score']) if res.get('best_time_score') is not None else si
            lon, lat = [float(x) for x in res['lonlat'].split(',')]
            if best is None or sc > best[0]: best = (sc, lon, lat, res.get('type') or (i.get('types') or [''])[0], al.group(1) if al else None, res.get('geojson_roles'))
    if not best: out(r, 'no point'); continue
    if fid in SKIP: out(r, 'left out by name'); continue
    sc, lon, lat, typ, alias_of = best[:5]
    pt = shapely.Point(lon, lat)
    kind = KIND.get(typ)
    moved = 0
    if not G['served'].contains(pt):
        # a river, a sea or a land that the border crosses is marked on its part inside the map; so is a mountain whose top is just across
        q = shapely.ops.nearest_points(G['served'], pt)[0]
        dkm = math.hypot((q.x - lon) * 111.32 * math.cos(math.radians(lat)), (q.y - lat) * 110.57)
        new = None
        if kind in ('r', 'v') and sc >= FAIR and dkm <= 40:
            gf = os.path.join(GEOM, r.get('geojson_file') or '-') if GEOM else None
            if gf and os.path.exists(gf):
                want = {v['id'] for k_, v in (best[5] or {}).items() if k_ in ('geometry', 'precise')}
                shp = [shapely.geometry.shape(ft['geometry']) for ft in json.load(open(gf, encoding='utf-8'))['features'] if ft['properties'].get('id') in want and ft['geometry']['type'] != 'Point']
                whole = shapely.unary_union(shp) if shp else None
                part = whole.intersection(G['served']) if shp else None
                if part is not None and not part.is_empty:
                    if part.geom_type in ('Polygon', 'MultiPolygon'):
                        if part.area >= 0.1 * whole.area: new = part.representative_point()
                    else:
                        lines = [g for g in getattr(part, 'geoms', [part]) if g.geom_type == 'LineString']
                        if lines and sum(g.length for g in lines) >= max(0.03, 0.1 * whole.length): new = max(lines, key=lambda g: g.length).interpolate(0.5, normalized=True)
            elif GEOM and r.get('geojson_file'): need_geom.add(r['geojson_file'])
        elif typ in ('mountain', 'mountain range') and dkm <= 10: new = q
        if new is not None:
            if not G['served'].contains(new):                                     # on the border line itself: a short step in
                new = shapely.ops.nearest_points(INNER, new)[0]
            if G['served'].contains(new): lon, lat, pt, moved = new.x, new.y, new, 1
        if not moved: out(r, 'in the Gaza Strip' if G['gaza'].contains(pt) else 'outside the area the map serves', round(dkm, 1)); continue
    if sc < MIN_SCORE: out(r, 'identification too unsure', sc); continue
    if not kind or (typ in ('region', 'body of water') and base_en not in LANDS and not base_en.startswith('Wilderness of ')): out(r, 'a kind that is not shown', typ); continue
    # the Hebrew name: the entry of the names source that shares the most verses with this one and carries its name
    votes = collections.Counter()
    for osis in mine:
        for k in byverse.get(osis, ()): votes[k] += 1
    ks = sorted((k for k in votes if (bases & tip[k]['names']) or base_set in tip[k]['sets']), key=lambda k: -votes[k])
    if not ks: out(r, 'no Hebrew name'); continue
    bk = (0, ks[0])
    sel = []                                                                      # the forms that carry this entry's own name; a name of two words is tried in both orders
    for k in ks:
        s1 = [f for f in tip[k]['forms'] if bases & f['eng']]
        if not s1 or any(f['main'] for f in s1): s1 = s1 + [f for f in tip[k]['forms'] if f['main'] and f not in s1]
        sel += s1
    sel.sort(key=lambda f: -len(set(f['refs']) & mine))
    lemmas = []
    def lemma(hv, art2=False):
        L = [cons(w) for w in re.split('[ \u05be]', hv) if cons(w)]
        if L and not any(NAME.match(w) for w in L) and (hv, L, art2) not in lemmas: lemmas.append((hv, L, art2))
    for f in sel:
        if f['eng'] and all(re.search(r'(ite|ites|itess)$', e) for e in f['eng'] if e): continue      # the people of the place, not the place
        if f['pair']:
            lemma(f['pair'][0] + ' ' + f['pair'][1], True); lemma(f['pair'][1] + ' ' + f['pair'][0], True)
            if kind != 's' or len(cons(f['pair'][0]).split()) > 1: lemma(f['pair'][0])
        else:
            for hv in f['hebs']: lemma(hv)
    refs = set().union(*(set(f['refs']) for f in sel)) & mine
    if not lemmas or not refs: out(r, 'no Hebrew name'); continue
    needs_full = bool(ENG_GENERIC.match(base_en)) or typ in ('valley', 'wadi', 'mountain pass', 'natural area')
    # every verse of this place in which the name is found, and how it is written there
    found = []; plain_c = collections.Counter(); gen_c = collections.Counter(); first_seen = {}; shown = collections.defaultdict(collections.Counter); info = {}
    def count(c_, ph, ref, n, lem0):                                              # the same name with a space or a maqaf, with or without the opening dagesh, is one name
        k_ = alone(ph).replace('\u05be', ' '); c_[k_] += 1; shown[k_][alone(ph)] += 1; first_seen.setdefault(k_, vkey(ref)); info.setdefault(k_, (n, lem0))
    for ref in sorted(refs, key=vkey):
        vt = verse_text(ref)
        if not vt: continue
        T, S, C = split(vt[0])
        seen_p, seen_g, any_hit = {}, {}, False
        allm = [(i, i + len(L) - 1, k, dirh, L, pair, mode) for hv, L, pair in lemmas for i, k, dirh, mode in matches(L, C, pair)]
        allm = [m_ for m_ in allm if not any(o[0] <= m_[0] and m_[1] <= o[1] and (o[1] - o[0]) > (m_[1] - m_[0]) for o in allm)]
        if allm: allm = [m_ for m_ in allm if m_[6] == min(x[6] for x in allm)]          # where the verse writes the name exactly, a looser likeness in the same verse is not the name
        for i, j_, k, dirh, L, pair, mode in allm:
            n = len(L)
            if True:
                any_hit = True
                if dirh: continue
                if k == 0 or (k == 1 and is_article(T[i])): ph = phrase(T, S, i, i + n - 1)
                elif pair and k == 1 and unprefix(T[i]) and cons(unprefix(T[i])) == L[0]: ph = unprefix(T[i]) + S[i] + phrase(T, S, i + 1, i + n - 1)      # בְּעֵמֶק הָאֵלָה
                else: continue
                seen_p.setdefault(ph, (n, L[0]))
                if pair: seen_g.setdefault(ph, (n, L[0])); continue                # a name of two words is the full name already
                if i > 0 and kind != 's' and (n == 1 or needs_full):              # הַר הַכַּרְמֶל, נַחַל קִישׁוֹן, מִדְבַּר פָּארָן
                    g = C[i - 1]; gt = T[i - 1]; GENERIC = GEN_BY.get(typ, ())
                    if g in GENERIC or (g[:1] == 'ה' and g[1:] in GENERIC and is_article(gt)): seen_g.setdefault(phrase(T, S, i - 1, i + n - 1), (n, L[0]))
                    elif g[1:] in GENERIC and unprefix(gt): seen_g.setdefault(unprefix(gt) + S[i - 1] + ph, (n, L[0]))
        if not any_hit: continue
        found.append(ref)
        for ph, (n, l0) in seen_p.items(): count(plain_c, ph, ref, n, l0)
        for ph, (n, l0) in seen_g.items(): count(gen_c, ph, ref, n, l0)
        if dbg: print('   ', ref, '|', list(seen_p), '|', list(seen_g))
    if dbg: print('  ', fid, '| kind', kind, typ, '| sc', sc, '| tip', ks, '| lemmas', [l[0] for l in lemmas], '| refs', len(refs), '| found', len(found), '\n   plain', dict(plain_c), '\n   gen', dict(gen_c))
    if not found: out(r, 'name not found in its verses', bk[1]); continue
    pool = gen_c if gen_c and (needs_full or kind in ('m', 'v', 'p') or sum(gen_c.values()) * 3 >= sum(plain_c.values())) else plain_c
    if needs_full and pool is plain_c and (all(len(l[1]) == 1 for l in lemmas if not l[2]) or ENG_GENERIC.match(base_en)): out(r, 'its full name is not found in its verses', bk[1]); continue
    if pool:
        k_ = sorted(pool, key=lambda p: (-pool[p], first_seen[p]))[0]
        for hv, L, a2 in lemmas:                                                  # the form at a pause (בֵּית לָחֶם) gives way to the plain form when the verses write that one about as often
            kl = alone(hv).replace('\u05be', ' ')
            if kl in pool and kl != k_ and pool[kl] * 2 >= pool[k_] and len(cons(kl).split()) == len(cons(k_).split()) and all(same(a_, b_) in (1, 2) for a_, b_ in zip(cons(kl).split(), cons(k_).split())): k_ = kl; break
        name = sorted(shown[k_], key=lambda d: (-shown[k_][d], '\u05be' in d))[0]
        n_name, lem0 = info[k_]
    else:                                                                         # every mention carries a preposition: the dictionary form, if the verses write it so
        hit = next(((hv, L) for hv, L, a2 in lemmas if not a2 and any(mt[3] == 1 for ref in found[:60] for mt in matches(L, split(verse_text(ref)[0])[2]))), None)
        if not hit: out(r, 'name not found in its verses', bk[1]); continue
        name = unicodedata.normalize('NFC', hit[0].replace('\u05c7', '\u05b8')); n_name, lem0 = len(hit[1]), hit[1][0]
    # the verse: one that holds the name exactly as shown; a telling verse before a list of towns, a plain verse before one with a reading note
    NL = [cons(w) for w in re.split('[ \u05be]', name) if cons(w)]
    ranked = []
    for ref in found:
        txt, flags = verse_text(ref)
        T, S, C = split(txt)
        ms = [mt for mt in matches(NL, C) if mt[3] == 1]
        if not ms: continue
        i, k, dirh, _ = ms[0]
        a = sum(len(T[x]) + len(S[x]) for x in range(i)); b = a + len(phrase(T, S, i, i + len(NL) - 1))
        b_, c_, v_ = ref.split('.')
        ranked.append((((b_, int(c_)) in LISTS, len(flags) > 0, len(txt) > 260, len(txt) > 170, vkey(ref)), ref, txt, [a, b]))      # a verse that fits a phone card comes first
    if not ranked: out(r, 'name not found in its verses', bk[1]); continue
    ranked.sort(key=lambda x: x[0])
    if dbg: print('   verses, best first:', [(x[1], x[0][:3]) for x in ranked[:8]], '| OB∩TIP has Gen.13.11:', 'Gen.13.11' in refs, '| in found:', 'Gen.13.11' in found)
    _, ref, txt, span = ranked[0]
    cands.append({'id': 'h' + r['id'], 'rid': r['id'], 'en': fid, 'sc': sc, 'lon': lon, 'lat': lat, 'kind': kind, 'typ': typ,
                  'h': name, 'NL': NL, 'ref': ref, 'x': txt, 'k': span, 'm': len(refs), 'o': [x[1] for x in ranked[1:6]], 'lemma': lemmas[0][0], 'z': moved, 'nn': n_name, 'lem0': lem0})

# one site, one mark: where several entries stand on the same spot, the one the verses name most stays, and another name for it is kept beside it
by_spot = collections.defaultdict(list)
for c in cands: by_spot[(round(c['lon'], 3), round(c['lat'], 3), c['kind'] == 'r')].append(c)
places = []
for spot, grp in by_spot.items():
    grp.sort(key=lambda c: (-(c['sc'] >= FAIR), -c['m'], -c['sc'], c['en']))          # an accepted identification before a weak one on the same spot
    for c in grp[1:]: stat['on the same spot as another'] += 1; left.append((c['en'], 'on the same spot as another', grp[0]['en']))
    places.append(grp[0])

for p in places:
    # the spelling people know today, when a place that stands there now writes the same name with more vowel letters
    ptoks = [w for w in re.split('[ \u05be]', p['h']) if cons(w)]
    raw = [letters(w) for w in ptoks]
    n = p['nn']
    tail = ptoks[len(ptoks) - n:]
    art = cons(tail[0])[:1] == 'ה' and cons(tail[0])[1:] == p['lem0'] and p['lem0'][:1] != 'ה'
    if art: tail = [re.sub('^ה[^\u05d0-\u05ea]*', '', tail[0])] + tail[1:]
    exact = False; modern = None
    for d, e in near(p['lon'], p['lat'], 5.0):
        ws = [w for w in re.split(r'[ \-\u05be]', letters(e[0])) if w]
        for i in range(len(ws) - n + 1):
            for strip in (False, True):
                seg = ws[i:i + n]
                if strip:
                    if not (seg[0][:1] == 'ה' and len(seg[0]) > 2): continue
                    seg = [seg[0][1:]] + seg[1:]
                if [cons(w) for w in seg] == [cons(letters(w)) for w in tail]: exact = True
                elif modern is None and all(cons(seg[j]) == cons(letters(tail[j])) or plene_of(tail[j], seg[j]) for j in range(n)): modern = seg
    if modern and not exact: raw = raw[:len(raw) - n] + [('ה' if art else '') + modern[0]] + modern[1:]
    p['n'] = ' '.join(raw)
    site = next((e[0] for d, e in near(p['lon'], p['lat'], 0.5) if re.match("(תל|חורבת|חרבת|ח'רבת|ח׳רבת|עיי|מצד|מצודת) [\u05d0-\u05ea]", e[0]) and e[0] != p['n']), None)      # the mound or the ruin that stands at the mark today
    if site: p['s'] = site
    p['c'] = 2 if p['sc'] >= SURE else 1 if p['sc'] >= FAIR else 0
    stat['in'] += 1
print(dict(stat))
if need_geom: print('shapes still to copy from the geocoding data:', ' '.join(sorted(need_geom)))
places.sort(key=lambda p: (-p['lat'], p['lon']))

# ---------------------------------------------------------------- checks on what goes out
for p in places:
    assert not any(NAME.match(w) for w in re.split('[ \u05be]', letters(p['x']) + ' ' + letters(p['h']) + ' ' + p['n'])), ('the four-letter name was left in', p['en'])
    assert '\u05c7' not in p['h'] + p['x'], ('qamats qatan sign', p['en'])
    assert OKCH.match(p['x']) and not CANT.search(p['x']) and not CANT.search(p['h']), p['en']
    T, S, C = split(p['x'])
    assert any(mt[3] == 1 for mt in matches(p['NL'], C)), ('the name is not in its verse', p['en'])
    assert cons(p['h']).replace('\u05be', ' ').split() == p['NL'] and unicodedata.normalize('NFC', p['h']) == p['h'], ('the name', p['en'])
    a, b = p['k']; assert 0 <= a < b <= len(p['x']) and any(mt[3] == 1 for mt in matches(p['NL'], split(p['x'][a:b])[2])), ('the marked words are not the name', p['en'], p['x'][a:b])
    assert re.fullmatch("[\u05d0-\u05ea '\"\\-]+", p['n']), ('label', p['n'])
ids = [p['id'] for p in places]; assert len(ids) == len(set(ids))
json.dump(left, open(OUT.replace('.json', '.left.json'), 'w', encoding='utf-8'), ensure_ascii=False)
json.dump([{k: p[k] for k in ('en', 'sc', 'typ', 'kind', 'n', 'h', 'lemma', 'ref', 'x', 'k', 'm', 'c', 'z', 'lon', 'lat')} | {'s': p.get('s')} for p in places],
          open(OUT.replace('.json', '.audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
res = {'v': 3, 'built': datetime.date.today().isoformat(),
       'src': {'places': 'OpenBible.info Bible Geocoding Data, CC BY 4.0', 'names': 'STEPBible.org TIPNR, Tyndale House Cambridge, CC BY 4.0',
               'text': 'מקרא על פי המסורה, ויקיטקסט, CC BY-SA 4.0. הוסרו טעמי המקרא, ושם ה\' מוצג כ-ה\'.'},
       'licence': 'The verses in this file are taken from Miqra according to the Masorah (Hebrew Wikisource), CC BY-SA 4.0, with the cantillation marks removed and the divine name shown as ה\'. They are offered here under the same licence, CC BY-SA 4.0: https://creativecommons.org/licenses/by-sa/4.0/',
       'places': [{'id': p['id'], 'n': p['n'], 'h': p['h'], 'p': [round(p['lon'], 5), round(p['lat'], 5)], 'c': p['c'], 't': p['kind'], 'r': heref(p['ref']), 'q': sefref(p['ref']), 'x': p['x'], 'k': p['k'], 'm': p['m'],
                   **({'o': [heref(x) for x in p['o']]} if p['o'] else {}), **({'z': 1} if p['z'] else {}), **({'s': p['s']} if p.get('s') else {})} for p in places]}
json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('wrote', OUT, round(os.path.getsize(OUT) / 1e6, 2), 'MB |', len(places), 'places | sure', sum(1 for p in places if p['c'] == 2), '| by kind', dict(collections.Counter(p['kind'] for p in places)),
      '| modern spelling used:', sum(1 for p in places if p['n'] != ' '.join(w for w in re.split('[ \u05be]', letters(p['h'])) if w)), '| marked on the part inside the map:', sum(1 for p in places if p['z']))
