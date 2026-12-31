"""Masei server: suggestions of corrections, drive times by vehicle, anonymous daily counts, points that users share, trips. Standard library and boto3 only.
What is kept, and nothing else: see README.md in this folder. Addresses of devices are neither kept nor written to a log."""
import base64, concurrent.futures, datetime, hashlib, hmac, html, json, os, re, secrets, time, urllib.error, urllib.request, xml.etree.ElementTree as ET
from decimal import Decimal
from zoneinfo import ZoneInfo
import boto3
from boto3.dynamodb.conditions import Key
from botocore.config import Config
from botocore.exceptions import ClientError

T = boto3.resource('dynamodb').Table(os.environ['TABLE'])
SNS, TOPIC, SITE = boto3.client('sns'), os.environ['TOPIC'], os.environ['SITE']
REGION, BUCKET = os.environ.get('AWS_REGION', 'il-central-1'), os.environ['BUCKET']
S3 = boto3.client('s3', region_name=REGION, endpoint_url=f'https://s3.{REGION}.amazonaws.com', config=Config(signature_version='s3v4', s3={'addressing_style': 'virtual'}))
KM = json.load(open(os.path.join(os.path.dirname(__file__), 'routes_km.json')))
KINDS, VEH, EVENTS = 5, ('3', '4', '5'), ('open', 'drive', 'listen', 'err-boot', 'err-tap', 'err-run', 'new', 'week', 'month', 'inst', 'reg', 'maps', 'game', 'task', 'pic', 'share', 'sos', 'from-site', 'from-game', 'from-google', 'from-social', 'from-link', 'grp', 'join', 'free', 'stop', 'stopgo', 'news', 'back', 'push', 'talk', 'job')
DAY_CAP = {'rate': 1500, 'fix': 200, 'time': 500, 'pt': 150, 'img': 200, 'vid': 25, 'trip': 40, 'rep': 300, 'repv': 600, 'tripme': 600, 'reg': 400, 'flag': 300, 'call': 2000, 'live': 20000, 'heart': 5000, 'near': 60000, 'nears': 400, 'hail': 1500, 'pass': 400, 'keep': 5000, 'ride': 2000, 'rides': 60, 'grpn': 200, 'grp': 150000, 'push': 800, 'talk': 2500, 'talkr': 60000}
TYPES = {'image/jpeg': (0, 4), 'image/png': (0, 8), 'image/webp': (0, 4), 'video/mp4': (1, 60), 'video/quicktime': (1, 60), 'video/webm': (1, 60)}   # what may be uploaded, and up to how many megabytes
IL = ZoneInfo('Asia/Jerusalem')
_secret = None

class Bad(Exception): pass
def now(): return datetime.datetime.now(IL)
def out(code, body, cache='no-store'):
    return {'statusCode': code, 'headers': {'content-type': 'application/json; charset=utf-8', 'cache-control': cache, 'x-content-type-options': 'nosniff'}, 'body': json.dumps(body, ensure_ascii=False, default=lambda x: float(x) if isinstance(x, Decimal) else str(x))}
def text(v, n):
    if v is None: return ''
    if not isinstance(v, str): raise Bad('text')
    return re.sub(r'[\u0000-\u0009\u000b-\u001f\u007f\u200e\u200f\u202a-\u202e\u2066-\u2069]', ' ', v).strip()[:n]
def query(pk, **kw):
    items, kw = [], dict(KeyConditionExpression=Key('pk').eq(pk), **kw)
    while True:
        r = T.query(**kw); items += r['Items']
        if 'LastEvaluatedKey' not in r or len(items) >= 5000: return items
        kw['ExclusiveStartKey'] = r['LastEvaluatedKey']
def bump(pk, sk, field, ttl=None):
    e, v, names = 'ADD #f :o', {':o': 1}, {'#f': field}
    if ttl: e += ' SET #t = :t'; v[':t'] = ttl; names['#t'] = 'ttl'
    return int(T.update_item(Key={'pk': pk, 'sk': sk}, UpdateExpression=e, ExpressionAttributeNames=names, ExpressionAttributeValues=v, ReturnValues='UPDATED_NEW')['Attributes'][field])
def cap(kind):
    if bump('CAP', now().strftime('%Y-%m-%d'), kind, int(time.time()) + 3 * 86400) > DAY_CAP[kind]: raise Bad('busy')

# ---- the key of the approval page: made here once, never shown to anyone; a link carries a dated signature of it
def secret():
    global _secret
    if _secret: return _secret
    try: T.put_item(Item={'pk': 'KEY', 'sk': 'admin', 'v': secrets.token_hex(32)}, ConditionExpression='attribute_not_exists(pk)')
    except ClientError as e:
        if e.response['Error']['Code'] != 'ConditionalCheckFailedException': raise
    _secret = T.get_item(Key={'pk': 'KEY', 'sk': 'admin'}, ConsistentRead=True)['Item']['v'].encode(); return _secret
def sign(exp): return hmac.new(secret(), b'admin:%d' % exp, hashlib.sha256).hexdigest()
def link(days=30): exp = int(time.time()) + days * 86400; return f'{SITE}admin.html#k={exp}.{sign(exp)}'
def is_admin(ev):
    m = re.fullmatch(r'Bearer (\d{10})\.([0-9a-f]{64})', (ev.get('headers') or {}).get('authorization', ''))
    return bool(m) and int(m[1]) > time.time() and hmac.compare_digest(sign(int(m[1])), m[2])
MAIL_EVERY = 86400
def notify():                                          # at most one mail in a day (30.12.2026: everything waits for approval, and a report from the road lives a few days), and nothing that a user wrote is in it
    t = int(time.time())
    try: T.put_item(Item={'pk': 'CAP', 'sk': 'mail', 'at': t}, ConditionExpression='attribute_not_exists(pk) OR #a < :x', ExpressionAttributeNames={'#a': 'at'}, ExpressionAttributeValues={':x': t - MAIL_EVERY})
    except ClientError as e:
        if e.response['Error']['Code'] == 'ConditionalCheckFailedException': return
        raise
    SNS.publish(TopicArn=TOPIC, Subject='Masei: waiting for your approval', Message='יש במסעי תיקונים, נקודות, תמונות או טיולים חדשים, והם מחכים לך.\n\nדף האישור:\n' + link() + '\n\nהקישור אישי ותקף 30 יום. לא מעבירים אותו הלאה.\nתיקון, תמונה או סרטון לא מוצגים לאף אחד לפני אישור.')

# ---- what anyone may send
def post_fix(b):
    k = b.get('k')
    if type(k) is not int or not 0 <= k < KINDS: raise Bad('k')
    it = {'what': text(b.get('what'), 40), 'name': text(b.get('name'), 120), 'to': text(b.get('to'), 600), 'why': text(b.get('why'), 600), 'detail': text(b.get('detail'), 200), 'ver': text(b.get('ver'), 12), 'rid': text(b.get('rid'), 80)}
    if not it['name'] or not (it['to'] or it['why']): raise Bad('empty')
    p = b.get('p')                                     # the place that is wrong on the map, not where the phone is
    if p is not None:
        if not (isinstance(p, list) and len(p) == 2 and all(type(x) in (int, float) for x in p) and 34 < p[0] < 36 and 29 < p[1] < 33.6): raise Bad('p')
        it['p'] = [Decimal('%.5f' % x) for x in p]
    cap('fix')
    T.put_item(Item={'pk': 'FIX#new', 'sk': now().strftime('%Y%m%d') + '-' + secrets.token_hex(8), 'k': k, **it, 'ttl': int(time.time()) + 365 * 86400})
    notify(); return out(200, {'ok': 1})
def post_time(b):
    rid, mov, veh = b.get('rid'), b.get('mov'), str(b.get('veh'))
    if not isinstance(rid, str) or rid not in KM or veh not in VEH or type(mov) is not int: raise Bad('time')
    if not 1.5 <= KM[rid] / (mov / 60 if mov > 0 else 1e-9) <= 80: raise Bad('speed')
    cap('time')
    T.put_item(Item={'pk': 'TIME', 'sk': f'{rid}#{veh}#{secrets.token_hex(8)}', 'mov': mov, 'm': now().strftime('%Y-%m')}); return out(200, {'ok': 1})
def post_count(b):
    if b.get('e') not in EVENTS: raise Bad('e')
    c = bump('COUNT', now().strftime('%Y-%m-%d'), b['e'])
    if b['e'] == 'err-boot' and c == 2: SNS.publish(TopicArn=TOPIC, Subject='Masei: did not open on two phones today', Message='היום היו שני טלפונים שבהם מסעי לא נפתחה כמו שצריך. אין כאן שום פרט על מי שהשתמש. כדאי לבדוק את הגרסה האחרונה.')      # once a day: the third and on are only counted
    return out(200, {'ok': 1})

# ---- how the drives went, so that the guidance can be put right. Of every drive: numbers only, without a place, an hour or who. The line itself, only when the driver chose to send it to us.
RIDE = {'km': 2000, 'min': 2880, 'off': 500, 're': 500, 'wild': 2000000, 'gap': 500, 'told': 5000, 'miss': 500, 'end': 1, 'wl': 100, 'bk': 100, 'pt': 86400, 'at': 86400, 'pr': 86400, 'ar': 86400, 'pd': 86400, 'ad': 86400}      # km, minutes, times off the way, ways worked out again, metres on roads the map does not know, times the position was lost, turns told, left the way right after a turn, came to the end, whole percents of the way driven, times led back to the way
RIDE_WHY = ('', 'turn', 'late', 'way', 'back', 'map', 'other')
def post_ride(b):
    n = int(time.time()); q = b.get('q')
    if q is not None:
        if not isinstance(q, dict) or b.get('k') not in ('to', 'tr') or b.get('os') not in ('a', 'i', 'c') or not re.fullmatch(r'\d\.\d{1,3}', str(b.get('v'))): raise Bad('ride')
        it = {}
        for k, m in RIDE.items():
            v = q.get(k, 0)
            if type(v) is not int or not 0 <= v <= m: raise Bad('ride')
            it[k] = v
        cap('ride'); T.put_item(Item={'pk': 'RIDE', 'sk': now().strftime('%Y-%m-%d') + '#' + rid(12), 'k': b['k'], 'os': b['os'], 'v': b['v'], **it, 'ttl': n + 180 * 86400}); return out(200, {'ok': 1})
    i, L, ev = b.get('id'), b.get('l'), b.get('ev') or []
    if not isinstance(i, str) or not re.fullmatch(r'[0-9a-f]{10}', i) or not isinstance(b.get('tok'), str) or not re.fullmatch(r'[0-9a-f]{32}', b['tok']): raise Bad('id')
    old = next((x for x in query('RIDES') if x['sk'].endswith(i)), None)
    if old and not same(b['tok'], old['h']): return out(403, {'error': 'key'})
    if b.get('del'):
        if old: T.delete_item(Key={'pk': 'RIDES', 'sk': old['sk']})
        return out(200, {'ok': 1})
    if not isinstance(L, str) or not re.fullmatch(r'r=[A-Za-z0-9_-]{8,2600}', L) or not isinstance(ev, list) or len(ev) > 40 or b.get('why', '') not in RIDE_WHY: raise Bad('ride')
    E = []
    for e in ev:
        if not (isinstance(e, list) and len(e) == 2 and e[0] in ('off', 're', 'wild', 'gap', 'miss')): raise Bad('ev')
        E.append([e[0], *place(e[1])])
    u = user(b); cap('rides'); T.put_item(Item={'pk': 'RIDES', 'sk': old['sk'] if old else now().strftime('%Y%m%d%H') + '-' + i, 'h': h(b['tok']), 'l': L, 'ev': E, 'why': b.get('why', ''), 'x': words(b.get('x'), 300), 'v': str(b.get('v') or '')[:6], 'ttl': n + 90 * 86400, **({'u': u['sk'], 'by': u['name']} if u and b.get('me') else {})})
    if not old: notify()
    return out(200, {'ok': 1})

# what the drives teach about time (0.49): seconds that were expected and seconds that it took, in town, on roads and on dirt. Sums only, from at least five drives and an hour of driving
PACE = {'t': 0, 'v': {}}
def pace():
    if time.time() - PACE['t'] < 600: return PACE['v']
    lo, v, L = (now() - datetime.timedelta(days=90)).strftime('%Y-%m-%d'), {}, []
    try: L = [x for x in query('RIDE') if x['sk'] >= lo]
    except Exception as e: print('pace', e); return PACE['v']
    for k in 'trd':
        q = [(int(x.get('p' + k, 0)), int(x.get('a' + k, 0))) for x in L]; q = [z for z in q if z[0] >= 60 and z[1] >= 60 and 0.33 <= z[1] / z[0] <= 3]; p = sum(z[0] for z in q)
        if len(q) >= 5 and p >= 3600: v[k] = round(max(0.7, min(1.5, sum(z[1] for z in q) / p)), 3)
    PACE.update(t=time.time(), v=v); return v

def words(v, n): return re.sub(r'(https?://|www\.)\S*', '', text(v, n), flags=re.I).strip()       # no links inside what others will read
def place(p):
    if not (isinstance(p, list) and len(p) == 2 and all(type(x) in (int, float) for x in p) and 34 < p[0] < 36 and 29 < p[1] < 33.6): raise Bad('p')
    return [Decimal('%.5f' % x) for x in p]
def rid(n=10): return secrets.token_hex(n // 2)
def h(tok): return hashlib.sha256(tok.encode()).hexdigest()
def same(tok, hh): return isinstance(tok, str) and len(tok) <= 80 and hmac.compare_digest(h(tok), hh)

# ---- a registered user (0.20): a name, and if he chose the kind of vehicle and an area. No phone, no mail, no password: his phone holds the key.
# Whoever did not register changes nothing on everyone's map before the administrator approved it.
AREAS = ('', 'n', 'c', 'j', 's', 'a')
USER_TTL = 730 * 86400                                 # two years without any sign of life, and the record goes by itself
def user(b):
    i = b.get('uid')
    if not isinstance(i, str) or not re.fullmatch(r'[0-9a-f]{12}', i): return None
    u = T.get_item(Key={'pk': 'USR', 'sk': i}).get('Item')
    return u if u and not u.get('off') and (same(b.get('utok'), u['h']) or any(same(b.get('utok'), x) for x in u.get('hs') or [])) else None
def contact(b, old):                                   # a phone or a mail, only from one who asked to hear from the nonprofit; {} when he did not, or no longer does
    if 'news' not in b: return {k: old[k] for k in ('tel', 'mail', 'news') if old and k in old}
    if b['news'] is not True: return {}
    tel, mail = re.sub(r'[\s-]', '', str(b.get('tel') or '')), str(b.get('mail') or '').strip().lower()
    tel = re.sub(r'^\+?972', '0', tel)
    if tel and not re.fullmatch(r'05\d{8}', tel): raise Bad('tel')
    if mail and (len(mail) > 80 or not re.fullmatch(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', mail)): raise Bad('mail')
    if not tel and not mail: raise Bad('contact')
    return {**({'tel': tel} if tel else {}), **({'mail': mail} if mail else {}), 'news': (old or {}).get('news') or now().strftime('%Y-%m-%d')}
# ---- the same person on another phone, by his Google account. Google sends the phone a signed note; we check it here, keep only a digest of the number of the account, and never a mail, a name or a picture from there.
GOOGLE = '131005623518-nspatnsq886dl0vm9b01qqdm2hrvkb7r.apps.googleusercontent.com'                                            # the client id of the nonprofit at Google. Empty: the button is not shown, and nothing comes in here
_gk = (0, {})
def google_keys():
    global _gk
    if time.time() - _gk[0] > 3600:
        with urllib.request.urlopen('https://www.googleapis.com/oauth2/v3/certs', timeout=5) as r: _gk = (time.time(), {k['kid']: k for k in json.loads(r.read(60000))['keys']})
    return _gk[1]
def unb64(x): return base64.urlsafe_b64decode(x + '=' * (-len(x) % 4))
def google_sub(tok, nonce):
    if not GOOGLE or not isinstance(tok, str) or len(tok) > 4000 or tok.count('.') != 2 or not isinstance(nonce, str) or len(nonce) < 20: raise Bad('google')
    try:
        a, c, g = tok.split('.'); hd = json.loads(unb64(a)); k = google_keys().get(hd.get('kid')); n = int.from_bytes(unb64(k['n']), 'big'); L = (n.bit_length() + 7) // 8; sig = unb64(g)
        good = hd.get('alg') == 'RS256' and len(sig) == L and pow(int.from_bytes(sig, 'big'), int.from_bytes(unb64(k['e']), 'big'), n).to_bytes(L, 'big') == b'\0\1' + b'\xff' * (L - 54) + b'\0' + bytes.fromhex('3031300d060960864801650304020105000420') + hashlib.sha256(f'{a}.{c}'.encode()).digest()
        d = json.loads(unb64(c))
    except (TypeError, KeyError, ValueError, OverflowError): raise Bad('google')
    if not good or d.get('aud') != GOOGLE or d.get('iss') not in ('https://accounts.google.com', 'accounts.google.com') or not hmac.compare_digest(str(d.get('nonce')), nonce) or int(d.get('exp', 0)) < time.time() or not d.get('sub'): raise Bad('google')
    return hmac.new(secret(), f"google:{d['sub']}".encode(), hashlib.sha256).hexdigest()[:32]
def post_google(b):                                    # known already: his registration comes to this phone, with a key of its own. New and registered: the two are joined. New and not registered: told so, and the ordinary registration follows
    g = google_sub(b.get('g'), b.get('nonce')); it = T.get_item(Key={'pk': 'GID', 'sk': g}).get('Item'); me = user(b)
    old = T.get_item(Key={'pk': 'USR', 'sk': it['u']}).get('Item') if it else None
    if old and old.get('off'): return out(403, {'error': 'key'})
    if old and (not me or me['sk'] == old['sk']):
        if me: return out(200, {'ok': 1, 'same': 1})
        tok = secrets.token_hex(16); old['hs'] = ((old.get('hs') or []) + [h(tok)])[-5:]; old['seen'] = now().strftime('%Y-%m'); old['ttl'] = int(time.time()) + USER_TTL; T.put_item(Item=old)
        return out(200, {'ok': 1, 'id': old['sk'], 'tok': tok, 'name': old['name'], 'veh': old.get('veh', ''), 'area': old.get('area', ''), 'news': 1 if old.get('news') else 0})
    if old: return out(409, {'error': 'other'})        # that account is joined to another registration: nothing is mixed
    if not me: return out(200, {'ok': 1, 'new': 1})
    T.put_item(Item={'pk': 'GID', 'sk': g, 'u': me['sk'], 'ttl': int(time.time()) + USER_TTL}); return out(200, {'ok': 1, 'linked': 1})

# ---- notices to a phone that asked for them, for three things only: a call near its area, what happened after him, and "are you back?". The message that goes through Google, Apple or Mozilla is empty: the phone wakes up and asks us what it is. Never on Shabbat or a festival.
P256 = (0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff, 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551, (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296, 0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5))
def ec_add(a, b):
    p = P256[0]
    if a is None: return b
    if b is None: return a
    if a[0] == b[0]:
        if (a[1] + b[1]) % p == 0: return None
        m = (3 * a[0] * a[0] - 3) * pow(2 * a[1], -1, p) % p
    else: m = (b[1] - a[1]) * pow(b[0] - a[0], -1, p) % p
    x = (m * m - a[0] - b[0]) % p; return x, (m * (a[0] - x) - a[1]) % p
def ec_mul(k, q):
    r = None
    while k:
        if k & 1: r = ec_add(r, q)
        q = ec_add(q, q); k >>= 1
    return r
b64 = lambda x: base64.urlsafe_b64encode(x).rstrip(b'=').decode()
_vk, _vj = None, {}
def vapid_key():
    global _vk
    if not _vk: d = int.from_bytes(hmac.new(secret(), b'push:1', hashlib.sha512).digest(), 'big') % (P256[1] - 1) + 1; q = ec_mul(d, P256[2]); _vk = (d, b64(b'\4' + q[0].to_bytes(32, 'big') + q[1].to_bytes(32, 'big')))
    return _vk
def vapid(aud):                                        # one signed line for each push service, good for some hours
    t = int(time.time()); j = _vj.get(aud)
    if j and j[0] > t + 3600: return j[1]
    d, pub = vapid_key(); n = P256[1]; e = t + 12 * 3600; m = b64(b'{"typ":"JWT","alg":"ES256"}') + '.' + b64(json.dumps({'aud': aud, 'exp': e, 'sub': 'mailto:wayofisrael@gmail.com'}, separators=(',', ':')).encode()); z = int.from_bytes(hashlib.sha256(m.encode()).digest(), 'big')
    while True:
        k = secrets.randbelow(n - 1) + 1; r = ec_mul(k, P256[2])[0] % n; s = pow(k, -1, n) * (z + r * d) % n
        if r and s: break
    v = f"vapid t={m}.{b64(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}, k={pub}"; _vj[aud] = (e, v); return v
REST = json.load(open(os.path.join(os.path.dirname(__file__), 'rest.json')))      # Shabbat and festivals until 2030, from the clock of the app itself (tools/rest_table.mjs)
def resting(t): return any(a <= t < z for a, z in REST) or t > REST[-1][1]        # with no table left, silence
PUSHER = re.compile(r'https://(fcm\.googleapis\.com|updates\.push\.services\.mozilla\.com|[a-z0-9-]+\.push\.apple\.com|[a-z0-9.-]+\.notify\.windows\.com)/[\x21-\x7e]{10,900}')
class NoMove(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None
OPENER = urllib.request.build_opener(NoMove)
def knock(x):                                          # an empty message; a phone that is gone is forgotten
    try:
        rq = urllib.request.Request(x['e'], data=b'', method='POST', headers={'Authorization': vapid(re.match(r'https://[^/]+', x['e'])[0]), 'TTL': '7200', 'Urgency': 'high', 'Content-Length': '0'})
        with OPENER.open(rq, timeout=4) as r: return r.status
    except urllib.error.HTTPError as e:
        if e.code in (404, 410): T.delete_item(Key={'pk': 'PUSH', 'sk': x['sk']})
        return e.code
    except OSError: return 0
def tell(L, k, title, body, url):                      # L: the phones. What is waiting for a phone is kept two hours, three things at most, ten a day
    t, day = int(time.time()), now().strftime('%m-%d')
    if resting(t): return 0
    go = []
    for x in L:
        c = int(x.get('c', 0)) if x.get('cd') == day else 0
        if c >= 10: continue
        x['q'] = [m for m in x.get('q') or [] if int(m['t']) > t - 7200][-2:] + [{'k': k, 't': t, 'a': title[:80], 'b': body[:160], 'u': url}]; x['c'], x['cd'] = c + 1, day
        try: T.update_item(Key={'pk': 'PUSH', 'sk': x['sk']}, UpdateExpression='SET q = :q, c = :c, cd = :d', ConditionExpression='attribute_exists(pk)', ExpressionAttributeValues={':q': x['q'], ':c': x['c'], ':d': day}); go.append(x)
        except ClientError: pass
    if go: vapid_key(); [vapid(a) for a in {re.match(r'https://[^/]+', x['e'])[0] for x in go}]
    with concurrent.futures.ThreadPoolExecutor(20) as ex: list(ex.map(knock, go[:400]))
    return len(go)
def quiet(f):                                          # a notice that fails never fails what it tells about
    try: return f()
    except Exception as e: print('PUSH', type(e).__name__)
def far(a, b): return ((float(a[0]) - float(b[0])) * 94.6) ** 2 + ((float(a[1]) - float(b[1])) * 110.6) ** 2
def tell_call(it):                                     # a new open call: once for each number, within forty kilometres, between half past six in the morning and eleven at night
    H = now(); m = H.hour * 60 + H.minute
    if int(it['sk']) == TEST_CALL or not 390 <= m < 1380: return
    L = [x for x in query('PUSH') if x['w'].get('call') and x.get('p') and far(x['p'], it['p']) <= 1600]
    tell(L, 'call', 'קריאת חילוץ באזור שלכם', f"{it['area']}{'. ' + it['what'] if it.get('what') else ''}. יכולים לצאת?", './#rescues')
def tell_user(is_him, title, body, url):
    L = [x for x in query('PUSH') if x['w'].get('me') and is_him(x['u'])]
    if L: tell(L, 'me', title, body, url)
def push_tick():                                       # every five minutes: whoever told home when he would be back, and has not said that he is
    t = int(time.time()); n = 0
    for x in query('PUSH'):
        a = int(x.get('bk', 0))
        if not a or a > t: continue
        T.update_item(Key={'pk': 'PUSH', 'sk': x['sk']}, UpdateExpression='REMOVE bk')
        if a > t - 6 * 3600 and x['w'].get('back'): n += tell([x], 'back', 'חזרתם?', f"אמרתם בבית: עד {datetime.datetime.fromtimestamp(a, now().tzinfo).strftime('%H:%M')}. הודעה אחת, ולא דואגים לכם.", './#back')
    return {'ok': 1, 'n': n}
def post_push(b):
    a = b.get('a')
    if a == 'key': return out(200, {'key': vapid_key()[1]})
    if a == 'get':                                     # from the phone that was woken: its own key, and what waits for it
        x = T.get_item(Key={'pk': 'PUSH', 'sk': text(b.get('i'), 24)}).get('Item') if b.get('i') else None
        if not x or not same(b.get('tok'), x['h']): return out(403, {'error': 'key'})
        q = [m for m in x.get('q') or [] if int(m['t']) > time.time() - 7200]; T.update_item(Key={'pk': 'PUSH', 'sk': x['sk']}, UpdateExpression='REMOVE q'); return out(200, {'q': [{'k': m['k'], 'a': m['a'], 'b': m['b'], 'u': m['u']} for m in q]})
    u = user(b)
    if not u: return out(401, {'error': 'reg'})
    e = b.get('e')
    if not isinstance(e, str) or not PUSHER.fullmatch(e): raise Bad('e')
    sk = hashlib.sha256(e.encode()).hexdigest()[:24]; k = {'pk': 'PUSH', 'sk': sk}; old = T.get_item(Key=k).get('Item')
    if old and old['u'] != u['sk']: old = None         # the phone was registered to someone else: a new beginning
    if a == 'off': T.delete_item(Key=k); return out(200, {'ok': 1})
    if a == 'back':
        if not old: return out(404, {'error': 'gone'})
        at = b.get('at')
        if type(at) is not int or at and not time.time() - 60 < at < time.time() + 8 * 86400: raise Bad('at')
        if at: T.update_item(Key=k, UpdateExpression='SET bk = :a', ExpressionAttributeValues={':a': at})
        else: T.update_item(Key=k, UpdateExpression='REMOVE bk')
        return out(200, {'ok': 1})
    if a == 'try':                                     # an example, for his own phone only
        if not old: return out(404, {'error': 'gone'})
        if resting(time.time()): return out(409, {'error': 'rest'})
        cap('push'); return out(200, {'ok': 1}) if tell([old], 'try', 'ההתראות עובדות', 'זאת התראה לדוגמה ממסעי. מעכשיו רק מה שביקשתם.', './#news') else out(429, {'error': 'busy'})
    if a != 'on' or not isinstance(b.get('w'), dict): raise Bad('a')
    w = {q: 1 for q in ('call', 'me', 'back') if b['w'].get(q)}
    if not w: T.delete_item(Key=k); return out(200, {'ok': 1})
    cap('push'); tok = secrets.token_hex(16); it = {**(old or {}), **k, 'u': u['sk'], 'e': e, 'h': h(tok), 'w': w, 'ttl': int(time.time()) + 400 * 86400}; it.pop('p', None)
    if w.get('call'): it['p'] = [(x * 10).quantize(Decimal(1)) / 10 for x in place(b.get('p'))]      # about ten kilometres, not where he lives
    T.put_item(Item=it); return out(200, {'ok': 1, 'i': sk, 'tok': tok})

def post_reg(b):
    if b.get('g') is not None: return post_google(b)
    old = None
    if b.get('uid') is not None:
        old = user(b)
        if not old: return out(403, {'error': 'key'})
        if b.get('del'):                               # his record goes; what he added stays without his name, or goes too if he asks
            for x in query('PT'):
                if x.get('u') != old['sk']: continue
                if b.get('all'): drop(x)
                else: x.pop('u', None); x['by'] = ''; T.put_item(Item=x)
            for x in query('NEAR'):
                if x['u'] == old['sk']: T.delete_item(Key={'pk': 'NEAR', 'sk': x['sk']})
            for k in ('PUSH', 'GID'):
                for x in query(k):
                    if x.get('u') == old['sk']: T.delete_item(Key={'pk': k, 'sk': x['sk']})
            for x in query('RIDES'):
                if x.get('u') == old['sk']: T.delete_item(Key={'pk': 'RIDES', 'sk': x['sk']})
            unrate(old['sk']); S3.delete_object(Bucket=BUCKET, Key=f"keep/{old['sk']}.json"); T.delete_item(Key={'pk': 'USR', 'sk': old['sk']}); return out(200, {'ok': 1})
        if b.get('goff'):                              # the account of Google is taken off; the registration and all that he saved stay
            for x in query('GID'):
                if x.get('u') == old['sk']: T.delete_item(Key={'pk': 'GID', 'sk': x['sk']})
            return out(200, {'ok': 1, 'g': 0})
        if b.get('name') is None:                      # a sign of life, or a move to another phone
            old['seen'] = now().strftime('%Y-%m'); old['ttl'] = int(time.time()) + USER_TTL; T.put_item(Item=old)
            return out(200, {'ok': 1, 'name': old['name'], 'veh': old.get('veh', ''), 'area': old.get('area', ''), 'm': old['m'], 'news': 1 if old.get('news') else 0, 'kv': int(old.get('kv', 0)), 'g': 1 if any(x.get('u') == old['sk'] for x in query('GID')) else 0})
    name, veh, area = words(b.get('name'), 30), str(b.get('veh') or ''), b.get('area') or ''
    if len(name) < 2 or veh not in ('', *VEH) or area not in AREAS: raise Bad('reg')
    if not old and b.get('ok') is not True: raise Bad('consent')
    m = now().strftime('%Y-%m'); ct = contact(b, old)
    if old: tok = None; it = {**{k: v for k, v in old.items() if k not in ('tel', 'mail', 'news') and (k not in ('memo', 'step') or ct.get('news'))}, 'name': name, 'veh': veh, 'area': area, 'seen': m, **ct}
    else: cap('reg'); tok = secrets.token_hex(16); it = {'pk': 'USR', 'sk': rid(12), 'h': h(tok), 'name': name, 'veh': veh, 'area': area, 'm': m, 'seen': m, 'n': 0, **ct}
    it['ttl'] = int(time.time()) + USER_TTL; T.put_item(Item=it)
    return out(200, {'ok': 1, 'id': it['sk'], **({'tok': tok} if tok else {})})
# ---- what a registered user saved for himself (routes, points): one private file, only with his key. It is on no page, and the approval page does not show it.
# 'v' is the number of the last copy: a phone that did not see it is told so (409), joins the two and sends again.
def post_keep(b):
    u = user(b)
    if not u: return out(401, {'error': 'reg'})
    key, v, a = f"keep/{u['sk']}.json", int(u.get('kv', 0)), b.get('a')
    if a == 'get': return out(200, {'ok': 1, 'v': v, 'd': S3.get_object(Bucket=BUCKET, Key=key)['Body'].read().decode() if v and b.get('v') != v else ''})
    if a == 'del': S3.delete_object(Bucket=BUCKET, Key=key); T.update_item(Key={'pk': 'USR', 'sk': u['sk']}, UpdateExpression='REMOVE kv'); return out(200, {'ok': 1})
    d = b.get('d')
    if a != 'put' or not isinstance(d, str) or type(b.get('v')) is not int: raise Bad('keep')
    try: j = json.loads(d)
    except ValueError: raise Bad('keep')
    if not isinstance(j, dict) or j.get('masei') != 1 or not all(isinstance(j.get(k), list) for k in ('pts', 'mine')): raise Bad('keep')
    if b['v'] != v: return out(409, {'error': 'old', 'v': v})
    cap('keep')
    try: T.update_item(Key={'pk': 'USR', 'sk': u['sk']}, UpdateExpression='SET kv = :n', ConditionExpression='attribute_exists(pk) AND (kv = :v OR (attribute_not_exists(kv) AND :v = :z))', ExpressionAttributeValues={':n': v + 1, ':v': v, ':z': 0})
    except ClientError as e:
        if e.response['Error']['Code'] == 'ConditionalCheckFailedException': return out(409, {'error': 'old'})
        raise
    S3.put_object(Bucket=BUCKET, Key=key, Body=d.encode(), ContentType='application/json'); return out(200, {'ok': 1, 'v': v + 1})
def did(u):                                            # one more thing that he gave the others
    try: T.update_item(Key={'pk': 'USR', 'sk': u['sk']}, UpdateExpression='ADD n :o', ConditionExpression='attribute_exists(pk)', ExpressionAttributeValues={':o': 1})
    except ClientError as e:
        if e.response['Error']['Code'] != 'ConditionalCheckFailedException': raise
def post_flag(b):                                      # "this is not right": when three registered users say so, the point waits for the administrator
    u, pid = user(b), b.get('id')
    if not u: return out(401, {'error': 'reg'})
    x = isinstance(pid, str) and re.fullmatch(r'[0-9a-f]{10}', pid) and T.get_item(Key={'pk': 'PT', 'sk': pid}).get('Item')
    if not x: return out(404, {'error': 'gone'})
    w, said = hmac.new(secret(), f"flag:{pid}:{u['sk']}".encode(), hashlib.sha256).hexdigest()[:12], list(x.get('fl') or [])
    if w in said: return out(200, {'ok': 1, 'again': 1})
    cap('flag'); x['fl'] = (said + [w])[-20:]
    if len(x['fl']) >= 3 and not x.get('wait'): x['wait'] = 1; x.pop('yes', None); notify()
    T.put_item(Item=x); return out(200, {'ok': 1, 'off': 1 if x.get('wait') else 0})

# ---- points that users share: nothing is shown to all before the administrator said yes (Idan, 30.12.2026), whoever sent it. 'yes' is his word; a change of the words takes it off. The phone that added a point holds its key.
def post_pt(b):
    pid = b.get('id'); old = None
    if pid is not None:
        if not isinstance(pid, str) or not re.fullmatch(r'[0-9a-f]{10}', pid): raise Bad('id')
        old = T.get_item(Key={'pk': 'PT', 'sk': pid}).get('Item')
        if not old: return out(404, {'error': 'gone'})
        if not same(b.get('tok'), old['h']): return out(403, {'error': 'key'})
        if b.get('del'): drop(old); return out(200, {'ok': 1})
        if old.get('off'): return out(410, {'error': 'removed'})
    name = words(b.get('name'), 60)
    if not name: raise Bad('empty')
    files = b.get('files') or []
    if not isinstance(files, list) or len(files) > 6: raise Bad('files')
    med = dict((old or {}).get('med') or {})
    for n in (b.get('rm') if isinstance(b.get('rm'), list) else [])[:12]:                    # its owner takes a file off
        if isinstance(n, str) and n in med:
            med.pop(n)
            for d in ('new', 'ok'): S3.delete_object(Bucket=BUCKET, Key=f'{d}/{pid}/{n}')
    if len(med) + len(files) > 12: raise Bad('files')
    for f in files:
        if not isinstance(f, dict) or not isinstance(f.get('ct'), str) or f['ct'] not in TYPES or type(f.get('size')) is not int or not 0 < f['size'] <= TYPES[f['ct']][1] << 20: raise Bad('file')
    u = user(b); trip = b.get('trip') if old is None else old.get('trip')
    if trip and not get_trip(trip): raise Bad('trip')
    cap('pt')
    for f in files: cap('vid' if TYPES[f['ct']][0] else 'img')
    tok = b['tok'] if old else secrets.token_hex(16); pid = pid or rid()
    it = dict(old or {}, pk='PT', sk=pid, h=h(tok), name=name, note=words(b.get('note'), 400), by=words(b.get('by'), 30), p=place(b.get('p')), m=(old or {}).get('m') or now().strftime('%Y-%m'))
    if trip: it['trip'] = trip
    else:
        if u:
            it['u'] = u['sk']; it['by'] = u['name']
            if old is None: did(u)
        if old is None or any(it[k] != old.get(k) for k in ('name', 'note', 'by', 'p')): it['wait'] = 1; it.pop('yes', None)
    up = []
    for f in files:
        n = rid(8); key = f'new/{pid}/{n}'; med[n] = {'v': TYPES[f['ct']][0], 'ct': f['ct'], 'st': 'new'}
        q = S3.generate_presigned_post(BUCKET, key, Fields={'Content-Type': f['ct']}, Conditions=[{'Content-Type': f['ct']}, ['content-length-range', 1, TYPES[f['ct']][1] << 20]], ExpiresIn=1800)
        up.append({'url': q['url'], 'fields': q['fields'], 'n': n})
    it['med'] = med; T.put_item(Item=it)
    if files or it.get('wait'): notify()
    return out(200, {'ok': 1, 'id': pid, 'tok': tok, 'up': up, 'wait': 0 if trip or it.get('yes') else 1})
# ---- stars for a place (0.21): one mark from 1 to 5 from each registered user, no words. Kept under the place, with a keyed digest in place of the user.
# The average is shown only from three marks up, so that no single person decides, and nobody can tell who gave what.
def post_rate(b):
    u = user(b)
    if not u: return out(401, {'error': 'reg'})
    p, v, name = b.get('p'), b.get('v'), words(b.get('name'), 60); place(p); sk = '%.4f,%.4f' % (p[0], p[1])
    if type(v) is not int or not 0 <= v <= 5: raise Bad('v')
    w = rater(sk, u['sk'])
    if v == 0:
        x = T.get_item(Key={'pk': 'RATE', 'sk': sk}).get('Item')
        if x and w in x['v']: T.update_item(Key={'pk': 'RATE', 'sk': sk}, UpdateExpression='REMOVE #v.#w', ExpressionAttributeNames={'#v': 'v', '#w': w})
        return out(200, {'ok': 1})
    if not name: raise Bad('empty')
    cap('rate')
    try: T.put_item(Item={'pk': 'RATE', 'sk': sk, 'name': name, 'v': {}}, ConditionExpression='attribute_not_exists(pk)')
    except ClientError as e:
        if e.response['Error']['Code'] != 'ConditionalCheckFailedException': raise
    T.update_item(Key={'pk': 'RATE', 'sk': sk}, UpdateExpression='SET #v.#w = :n', ExpressionAttributeNames={'#v': 'v', '#w': w}, ExpressionAttributeValues={':n': v}); return out(200, {'ok': 1})
# ---- who already drove here: the car, the month, the reception and what stood in the way. Facts of one drive, by registered users; shown to all without a name
def passkey(b):
    if b.get('r') is not None:
        if not isinstance(b['r'], str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,40}', b['r']): raise Bad('r')
        return 'r:' + b['r']
    p = b.get('p'); place(p); return 'p:%.3f,%.3f' % (p[1], p[0])
def post_pass(b):
    u = user(b)
    if not u: return out(401, {'error': 'reg'})
    sk = passkey(b); w = rater('pass:' + sk, u['sk'])
    if b.get('del'):
        x = T.get_item(Key={'pk': 'PASS', 'sk': sk}).get('Item')
        if x and w in x['v']: T.update_item(Key={'pk': 'PASS', 'sk': sk}, UpdateExpression='REMOVE #v.#w', ExpressionAttributeNames={'#v': 'v', '#w': w})
        return out(200, {'ok': 1})
    lv, m, c, o, name = b.get('lv'), b.get('m'), b.get('c'), b.get('o', []), words(b.get('name'), 80); t = now().strftime('%Y-%m')
    if type(lv) is not int or not 1 <= lv <= 5 or type(c) is not int or not 0 <= c <= 3: raise Bad('v')
    if not isinstance(m, str) or not re.fullmatch(r'20(1[5-9]|[2-9]\d)-(0[1-9]|1[0-2])', m) or m > t: raise Bad('m')
    if not isinstance(o, list) or len(o) > 9 or not all(type(k) is int and 0 <= k <= 9 for k in o): raise Bad('o')
    if not name: raise Bad('empty')
    cap('pass')
    try: T.put_item(Item={'pk': 'PASS', 'sk': sk, 'name': name, 'v': {}}, ConditionExpression='attribute_not_exists(pk)')
    except ClientError as e:
        if e.response['Error']['Code'] != 'ConditionalCheckFailedException': raise
    T.update_item(Key={'pk': 'PASS', 'sk': sk}, UpdateExpression='SET #v.#w = :n', ExpressionAttributeNames={'#v': 'v', '#w': w}, ExpressionAttributeValues={':n': {'lv': lv, 'm': m, 'c': c, 'o': sorted(set(o))}}); notify(); return out(200, {'ok': 1})      # without 'a' it is not shown: the administrator adds it
def passes():                                          # per place: how many, the simplest car, the last month, the reception that most of them met, and what stood in the way (how many said so)
    r = {}
    for x in query('PASS'):
        V = [v for v in x['v'].values() if v.get('a')]
        if not V: continue
        C = [int(v['c']) for v in V if int(v['c']) < 3]; O = {}
        for v in V:
            for k in v['o']: O[int(k)] = O.get(int(k), 0) + 1
        r[x['sk']] = [len(V), min(int(v['lv']) for v in V), max(v['m'] for v in V), max(sorted(set(C)), key=C.count) if C else 3, sorted(([k, n] for k, n in O.items()), key=lambda q: (-q[1], q[0]))]
    return r
def rater(sk, i): return hmac.new(secret(), f'rate:{sk}:{i}'.encode(), hashlib.sha256).hexdigest()[:12]
def unrate(i):                                         # a user who leaves, or was taken off: his marks go with him
    for x in query('RATE'):
        w = rater(x['sk'], i)
        if w in x['v']: T.update_item(Key={'pk': 'RATE', 'sk': x['sk']}, UpdateExpression='REMOVE #v.#w', ExpressionAttributeNames={'#v': 'v', '#w': w})
    for x in query('PASS'):
        w = rater('pass:' + x['sk'], i)
        if w in x['v']: T.update_item(Key={'pk': 'PASS', 'sk': x['sk']}, UpdateExpression='REMOVE #v.#w', ExpressionAttributeNames={'#v': 'v', '#w': w})
def rates(): return {x['sk']: [round(sum(int(n) for n in x['v'].values()) / len(x['v']), 1), len(x['v'])] for x in query('RATE') if len(x['v']) >= 3}
# ---- what is on the road now: the kind, the place and the hour. It goes off by itself. Rangers are not reported here.
# The phone chooses the report's number and holds its key, so sending the same one again changes nothing, and only its sender can change its kind, move it or take it off.
# Others can say "still there" (it lives on) or "gone": it goes off when two more say "gone" than "still there".
BLOCK = ('blocked', 'gate', 'slide', 'water', 'fire', 'fence')
REP_D = {'blocked': 7, 'gate': 7, 'mud': 4, 'sand': 7, 'danger': 4, 'water': 1, 'slide': 7, 'hole': 7, 'fence': 7, 'works': 7, 'animal': 1, 'fire': 1}
REP_FX, REP_WAIT = ('blocked', 'gate', 'fence'), 14 * 86400          # what may be there for good (boulders, a bank of earth, a trench); a report that still waits for approval does not go off before it was seen
def rep_life(k, fx, yes=0): return 365 * 86400 if fx else 60 * 86400 if yes >= 3 and k in REP_FX else REP_D[k] * 86400
def rep_ways(x): return {k: int(x[k]) for k in ('way', 'high') if x.get(k)}      # 'there is a way round it', 'only a high vehicle passes'
def voter(i, sk): return hmac.new(secret(), f'vote:{sk}:{i}'.encode(), hashlib.sha256).hexdigest()[:12]      # one word from one user on one report: a keyed digest that means nothing outside this report, and goes with it
def post_rep(b):
    n, sk, u = int(time.time()), b.get('id'), user(b)
    if sk is not None and not (isinstance(sk, str) and re.fullmatch(r'[0-9a-f]{10}', sk)): raise Bad('id')
    old = T.get_item(Key={'pk': 'REP', 'sk': sk}).get('Item') if sk else None
    if 'v' in b:                                       # a word from someone who passed there
        if b['v'] not in (0, 1) or not old or old['ttl'] <= n or not old.get('yes'): return out(404, {'error': 'gone'})
        if not u: return out(401, {'error': 'reg'})
        w = voter(u['sk'], sk); said = list(old.get('w') or [])
        if w and w in said: return out(200, {'ok': 1, 'again': 1})
        if w: old['w'] = (said + [w])[-60:]
        cap('repv'); f = 'y' if b['v'] else 'n'; old[f] = int(old.get(f, 0)) + 1
        if int(old.get('n', 0)) - int(old.get('y', 0)) >= 2: T.delete_item(Key={'pk': 'REP', 'sk': sk}); return out(200, {'ok': 1, 'off': 1})
        if b['v'] and b.get('how') in ('way', 'high') and old['k'] in BLOCK: old[b['how']] = int(old.get(b['how'], 0)) + 1
        if b['v']: e = n + rep_life(old['k'], old.get('fx'), int(old.get('y', 0))); old['ttl'] = max(int(old['ttl']), e if old.get('fx') or old['k'] in REP_FX else min(e, int(old['t']) + 30 * 86400)); old['s'] = n // 3600 * 3600
        T.put_item(Item=old)
        if b['v'] and old.get('o') and int(old['y']) == 1: quiet(lambda: tell_user(lambda i: voter(i, sk) == old['o'] and i != u['sk'], 'מישהו עבר אחריכם', 'ואישר שהדיווח שלכם נכון.', './#news'))
        return out(200, {'ok': 1})
    if 'say' in b:                                     # a word about a report that is on the map: shown after approval, without who wrote it
        w = words(b['say'], 120)
        if not old or old['ttl'] <= n or not old.get('yes'): return out(404, {'error': 'gone'})
        if not u: return out(401, {'error': 'reg'})
        if len(w) < 2: raise Bad('say')
        cap('repv'); L = list(old.get('cm') or []); w0 = voter(u['sk'], sk)
        if sum(1 for c in L if c.get('w') == w0) >= 3: raise Bad('busy')
        old['cm'] = (L + [{'i': rid(6), 'x': w, 't': n // 3600 * 3600, 'w': w0}])[-12:]; T.put_item(Item=old); notify(); return out(200, {'ok': 1})
    if old and not same(b.get('tok'), old.get('h', '')): return out(403, {'error': 'key'})
    if b.get('del'):
        if old: T.delete_item(Key={'pk': 'REP', 'sk': sk})
        return out(200, {'ok': 1})
    k, t = b.get('k'), b.get('t')
    if not isinstance(k, str) or k not in REP_D or type(t) is not int or not n - 172800 - (691200 if old else 0) < t <= n + 300: raise Bad('rep')
    if sk and not (isinstance(b.get('tok'), str) and re.fullmatch(r'[0-9a-f]{32}', b['tok'])): raise Bad('tok')
    p = place(b.get('p')); cap('rep'); fx = 1 if b.get('fx') and k in REP_FX else 0; end = t + rep_life(k, fx)
    it = {'pk': 'REP', 'sk': sk or rid(), 'k': k, 'p': p, 't': t // 3600 * 3600, 'ttl': end}
    if fx: it['fx'] = 1
    if sk: it['h'] = h(b['tok'])
    if u: it['o'] = voter(u['sk'], it['sk'])           # so that he can be told what happened after him; it means nothing to anyone else
    if old and old.get('yes') and old['k'] == k and old['p'] == p and bool(old.get('fx')) == bool(fx): it.update({q: old[q] for q in ('yes', 'y', 'n', 'w', 'cm', 'way', 'high', 's') if q in old}); it['ttl'] = max(end, int(old['ttl']))      # the same report again: the approval stays, and what others said of it
    elif end > n and REP_D[k] >= 7: it['ttl'] = max(end, n + REP_WAIT)
    elif end > n: notify()
    if u and not old: did(u)
    if end > n: T.put_item(Item=it)
    return out(200, {'ok': 1})
def reps(): n = int(time.time()); return [{'id': x['sk'], 'k': x['k'], 'p': x['p'], 't': x['t'], 'y': int(x.get('y', 0)), 'u': int(x['ttl']), **({'fx': 1} if x.get('fx') else {}), **({'s': int(x['s'])} if x.get('s') else {}), **rep_ways(x), **({'cm': [[c['x'], int(c['t'])] for c in x['cm'] if c.get('ok')][-5:]} if any(c.get('ok') for c in x.get('cm') or []) else {})} for x in query('REP') if x['ttl'] > n and x.get('yes')][-500:]
def drop(it):
    for n, f in (it.get('med') or {}).items():
        for d in ('new', 'ok'): S3.delete_object(Bucket=BUCKET, Key=f"{d}/{it['sk']}/{n}")
    T.delete_item(Key={'pk': 'PT', 'sk': it['sk']})
def pub(it): return {'id': it['sk'], 'name': it['name'], 'note': it.get('note', ''), 'by': it.get('by', ''), 'p': it['p'], 'm': it['m'], 'med': [{'n': n, 'v': f['v']} for n, f in (it.get('med') or {}).items() if f['st'] == 'ok']}
def get_media(path):
    m = re.fullmatch(r'/m/([0-9a-f]{10})/([0-9a-f]{8})', path); it = m and T.get_item(Key={'pk': 'PT', 'sk': m[1]}).get('Item'); f = it and not it.get('off') and (it.get('yes') or it.get('trip')) and (it.get('med') or {}).get(m[2])
    if not f or f['st'] != 'ok': return out(404, {'error': 'gone'})
    return {'statusCode': 302, 'headers': {'location': S3.generate_presigned_url('get_object', Params={'Bucket': BUCKET, 'Key': f'ok/{m[1]}/{m[2]}'}, ExpiresIn=3600), 'cache-control': 'private, max-age=1800'}, 'body': ''}

# ---- a trip: one link for everyone. Whoever holds the organizer's key changes it; a participant writes only his own line.
def get_trip(i):
    if not isinstance(i, str) or not re.fullmatch(r'[0-9a-f]{12}', i): return None
    return T.get_item(Key={'pk': 'TRIP', 'sk': i}).get('Item')
def lines(v, n, each):
    if v is None: return []
    if not isinstance(v, list) or len(v) > n: raise Bad('list')
    return [x for x in (words(q, each) for q in v) if x]
def put_trip(b, i, hh, old=None):
    try: d = datetime.date.fromisoformat(text(b.get('date'), 10))
    except ValueError: raise Bad('date')
    if not -400 < (d - now().date()).days < 400: raise Bad('date')
    name, days = words(b.get('name'), 70), b.get('days', 1)
    if not name or type(days) is not int or not 1 <= days <= 10: raise Bad('trip')
    rts = b.get('routes') or []
    if not isinstance(rts, list) or len(rts) > 6: raise Bad('routes')
    routes = []
    for r in rts:
        if not isinstance(r, dict) or not re.fullmatch(r'(t=[\w.:-]{1,64}|r=[A-Za-z0-9_-]{8,2600})', str(r.get('l', ''))): raise Bad('routes')
        routes.append({'l': r['l'], 'n': words(r.get('n'), 60)})
    hour = text(b.get('hour'), 5)
    if hour and not re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d', hour): raise Bad('hour')
    it = {'pk': 'TRIP', 'sk': i, 'h': hh, 'name': name, 'date': d.isoformat(), 'days': days, 'hour': hour, 'meet': words(b.get('meet'), 120), 'stay': words(b.get('stay'), 160), 'car': words(b.get('car'), 200), 'lead': words(b.get('lead'), 60),
          'plan': lines(b.get('plan'), 40, 160), 'bring': lines(b.get('bring'), 40, 80), 'names': lines(b.get('names'), 40, 30), 'routes': routes, 'hard': 1 if b.get('hard') else 0, 'up': int(time.time()), 'ttl': int(time.mktime((d + datetime.timedelta(days=days + 60)).timetuple()))}
    if b.get('mp') is not None: it['mp'] = place(b['mp'])
    if b.get('lat') is not None:
        q = b['lat']
        if not (isinstance(q, list) and len(q) == 2 and all(type(x) in (int, float) and 29 < x < 33.6 for x in q)): raise Bad('lat')
        it['lat'] = [Decimal('%.2f' % x) for x in q]
    for k in ('go', 'area', 'join', 'board', 'org', 'site'):                                  # what the public page holds is changed in post_pub, not here
        if old and k in old: it[k] = old[k]
    if old and old.get('board') == 'ok' and any(it.get(k) != old.get(k) for k in PUBLIC): it['board'] = 'new'; notify()      # approved words that changed wait for approval again
    T.put_item(Item=it); return it
PUBLIC = ('name', 'car', 'lead')                      # what a user wrote and the board shows; dates and hours may move freely
def post_trip(b):
    if b.get('id') is not None:
        old = get_trip(b['id'])
        if not old: return out(404, {'error': 'gone'})
        if not same(b.get('key'), old['h']): return out(403, {'error': 'key'})
        if b.get('del'):
            if old.get('go'): T.delete_item(Key={'pk': 'GO', 'sk': old['go']})
            for x in query('TRIP#' + old['sk']): T.delete_item(Key={'pk': x['pk'], 'sk': x['sk']})
            T.delete_item(Key={'pk': 'TRIP', 'sk': old['sk']}); return out(200, {'ok': 1})
        put_trip(b, old['sk'], old['h'], old); return out(200, {'ok': 1, 'id': old['sk']})
    cap('trip'); key, i = secrets.token_hex(16), rid(12); put_trip(b, i, h(key)); return out(200, {'ok': 1, 'id': i, 'key': key})
def post_me(b):
    t = get_trip(b.get('id'))
    if not t: return out(404, {'error': 'gone'})
    pid, tok = b.get('pid'), b.get('tok'); old = None
    if pid is not None:
        if not isinstance(pid, str) or not re.fullmatch(r'[0-9a-f]{10}', pid): raise Bad('pid')
        old = T.get_item(Key={'pk': 'TRIP#' + t['sk'], 'sk': pid}).get('Item')
        if old and not same(tok, old['h']): return out(403, {'error': 'key'})
    if b.get('del'):
        if old: T.delete_item(Key={'pk': old['pk'], 'sk': pid})
        return out(200, {'ok': 1})
    name = words(b.get('name'), 30)
    if not name or str(b.get('veh', '')) not in ('', *VEH) or b.get('role', '') not in ('', 'd', 'n', 'p'): raise Bad('me')
    if not old and len(query('TRIP#' + t['sk'])) >= 80: raise Bad('full')
    cap('tripme')
    if not old: pid, tok = rid(), secrets.token_hex(16)
    T.put_item(Item={'pk': 'TRIP#' + t['sk'], 'sk': pid, 'h': h(tok), 'name': name, 'veh': str(b.get('veh', '')), 'role': b.get('role', ''), 'ready': 1 if b.get('ready') else 0, 'ttl': int(t['ttl']) - 46 * 86400}); return out(200, {'ok': 1, 'pid': pid, 'tok': tok})
def read_trip(ev):
    t = get_trip((ev.get('queryStringParameters') or {}).get('id'))
    if not t: return out(404, {'error': 'gone'})
    return out(200, {'trip': {k: v for k, v in t.items() if k not in ('pk', 'sk', 'h', 'ttl', 'board')} | {'id': t['sk']}, 'people': [{'name': x['name'], 'veh': x['veh'], 'role': x['role'], 'ready': x['ready']} for x in query('TRIP#' + t['sk'])], 'pts': [pub(x) for x in query('PT') if x.get('trip') == t['sk'] and not x.get('off')]})
def post_pub(b):                                       # the organizer opens a public page for his trip, and may ask for a place on the board
    t = get_trip(b.get('id'))
    if not t: return out(404, {'error': 'gone'})
    if not same(b.get('key'), t['h']): return out(403, {'error': 'key'})
    if not b.get('on'):
        if t.get('go'): T.delete_item(Key={'pk': 'GO', 'sk': t['go']})
        for k in ('go', 'board'): t.pop(k, None)
        T.put_item(Item=t); return out(200, {'ok': 1})
    area, join = words(b.get('area'), 60), text(b.get('join'), 80)
    if not area or join and not re.fullmatch(r'https://chat\.whatsapp\.com/[A-Za-z0-9]{10,40}', join): raise Bad('join' if area else 'area')
    cap('trip'); changed = t.get('area') != area or t.get('join', '') != join
    if not t.get('go'): t['go'] = rid(); T.put_item(Item={'pk': 'GO', 'sk': t['go'], 'trip': t['sk'], 'ttl': t['ttl']})
    t['area'], t['join'] = area, join
    if not b.get('board'): t.pop('board', None)
    elif t.get('board') not in ('ok', 'no') or changed: t['board'] = 'new'; notify()
    T.put_item(Item=t); return out(200, {'ok': 1, 'go': t['go'], 'board': t.get('board', '')})
def go_pub(t): return {'id': t['go'], 'name': t['name'], 'date': t['date'], 'days': t['days'], 'area': t.get('area', ''), 'car': t.get('car', ''), 'lead': t.get('lead', ''), 'hard': t.get('hard', 0), 'join': t.get('join', ''), 'org': t.get('org', 0), 'site': t.get('site', ''), 'routes': [r['n'] for r in t.get('routes', []) if r.get('n')]}   # no names of participants, no meeting point
def read_go(ev):
    i = (ev.get('queryStringParameters') or {}).get('id')
    g = isinstance(i, str) and re.fullmatch(r'[0-9a-f]{10}', i) and T.get_item(Key={'pk': 'GO', 'sk': i}).get('Item'); t = g and get_trip(g['trip'])
    return out(200, {'go': go_pub(t)}) if t and t.get('go') == i and t.get('board') != 'no' else out(404, {'error': 'gone'})
def board(): d = (now() - datetime.timedelta(days=1)).date().isoformat(); return sorted((go_pub(t) for t in query('TRIP') if t.get('go') and t.get('board') == 'ok' and t['date'] >= d), key=lambda x: (not x['org'], x['date']))[:40]
def seed():                                            # the nonprofit's own trip: made once, and its two links go only to the nonprofit's mailbox
    b = json.load(open(os.path.join(os.path.dirname(__file__), 'seed_trip.json'), encoding='utf-8')); mark = {'pk': 'SEED', 'sk': b['seed']}
    if T.get_item(Key=mark).get('Item'): return {'ok': 0}
    key, i = secrets.token_hex(16), rid(12); go = rid(); t = put_trip(b, i, h(key), {'org': 1, 'site': b['site'], 'area': b['area'], 'go': go, 'board': 'new', 'join': ''}); T.put_item(Item={'pk': 'GO', 'sk': go, 'trip': i, 'ttl': t['ttl']}); T.put_item(Item={**mark, 'id': i})
    SNS.publish(TopicArn=TOPIC, Subject='Masei: the trip page is ready', Message=f"דף הטיול במסעי מוכן: {b['name']}\n\n1. הקישור שלך כמארגן. בו משנים מפגש, לינה, מסלול ומשתתפים. לא מעבירים אותו:\n{SITE}#trip={i}&k={key}\n\n2. הקישור לקבוצה, לכל המשתתפים:\n{SITE}#trip={i}\n\nכל שינוי שלך מופיע אצל כולם בפתיחה הבאה עם קליטה.\n\nדף האישור של תיקונים, נקודות ותמונות:\n" + link()); return {'ok': 1}

# ---- what the app reads: times from three drives up, and corrections that were approved
def times():
    by = {}
    for it in query('TIME'): rid, veh, _ = it['sk'].rsplit('#', 2); by.setdefault((rid, veh), []).append(int(it['mov']))
    res = {}
    for (rid, veh), a in by.items():
        if len(a) < 3: continue
        a.sort(); n = len(a); cut = n // 8             # from eight drives up the farthest ones on each side are left out
        res.setdefault(rid, {})[veh] = [a[cut], a[n - 1 - cut], n]
    return res
# ---- open rescue calls, as Liri's own server tells them (0.23). Kept: a number, a state, an area, a point rounded to about two kilometers, the car, what happened, what is needed, the hour.
# Never a name, a phone, the exact place or a word about how long; whatever else is sent is dropped here. A call goes by itself a day after its last sign of life, a closed one after three hours.
CALLS = ('open', 'taken', 'done')
def call_key(): return hmac.new(secret(), b'liri:calls:1', hashlib.sha256).hexdigest()
def bare(v, n): return re.sub(r'[\d\-+() ]{7,}', ' ', words(v, n)).strip()           # no telephone numbers
ALONE = re.compile(r'לבדה|אישה|נהגת|נערה|נערות|ילד|תינוק|נטוש|בלי השגחה')      # a public screen does not say that a woman or children are there, or that a car stands with nobody in it ("the driver is alone" may be said: Idan, 30.12)
def post_call(ev, b):
    m = re.fullmatch(r'Bearer ([0-9a-f]{64})', (ev.get('headers') or {}).get('authorization', ''))
    if not m or not hmac.compare_digest(call_key(), m[1]): return out(403, {'error': 'key'})
    try:
        r = put_call(liri_call(b), 'liri'); c = T.get_item(Key={'pk': 'CALL', 'sk': str(int(num(b.get('n')) or 0))}).get('Item')
        if c and c['st'] != 'done' and r['statusCode'] == 200: r = out(200, {'ok': 1, 'vol': job_link(c), 'guest': f"{SITE}#call={c['sk']}.{guest(int(c['sk']))}"})      # Liri adds them to the messages that she sends anyway: one to the volunteer who took it, one to whoever is stuck
        return r
    except Bad as e: print('CALL refused', str(e), {k: type(v).__name__ for k, v in list(b.items())[:12] if re.fullmatch(r'[a-z_]{1,12}', k)}); raise      # which field and of what kind, never what was in it
# ---- the page of the volunteer who took a call (0.45; Idan, 31.12.2026). His link holds a key for this call only, and it changes when he lets the call go. The exact place and the telephone of the caller are added to it by Liri after the # sign,
# so they reach his phone and never this server. What he marks there is shown at once on the map, and Liri takes it from here (GET /call) and goes on as if he had written it to her.
JOB = {'out': ('יצאתי לדרך', 'taken'), 'there': ('הגעתי לרכב', 'taken'), 'help': ('צריך כאן עוד רכב', None), 'done': ('החילוץ הסתיים', None), 'self': ('הפונה הסתדר', None), 'off': ('לא אגיע', 'open')}
def job_key(c): return hmac.new(secret(), f"vol:{c['sk']}:{int(c.get('vn', 0))}".encode(), hashlib.sha256).hexdigest()[:32]
def job_link(c): return f"{SITE}#job={c['sk']}.{job_key(c)}"
def is_job(c, k): return isinstance(k, str) and hmac.compare_digest(k.encode(), job_key(c).encode())
def liri_on():                                         # does Liri take the marks from here? If she did not ask in the last ten minutes, the phone opens WhatsApp with the words instead
    x = T.get_item(Key={'pk': 'CAP', 'sk': 'liri'}).get('Item'); return bool(x and int(x['at']) > time.time() - 600)
def get_events(ev):
    m = re.fullmatch(r'Bearer ([0-9a-f]{64})', (ev.get('headers') or {}).get('authorization', ''))
    if not m or not hmac.compare_digest(call_key(), m[1]): return out(403, {'error': 'key'})
    T.put_item(Item={'pk': 'CAP', 'sk': 'liri', 'at': int(time.time())}); a = str((ev.get('queryStringParameters') or {}).get('after') or '')
    return out(200, {'ok': 1, 'ev': [{'id': x['sk'], 'n': int(x['n']), 's': x['s'], 'w': JOB[x['s']][0], 't': int(x['t'])} for x in query('JOBEV') if x['sk'] > a and x['ttl'] > time.time()][:100]})
def post_job(b):
    n, t = b.get('n'), int(time.time())
    if type(n) is not int or not 0 < n < 1000000: raise Bad('n')
    c = T.get_item(Key={'pk': 'CALL', 'sk': str(n)}).get('Item')
    if not c or c['ttl'] <= t: return out(404, {'error': 'gone'})
    if not is_job(c, b.get('k')): return out(403, {'error': 'key'})
    v = lambda c: out(200, {'ok': 1, 'n': n, 'st': c['st'], 'js': c.get('js', ''), 'jt': int(c.get('jt', 0)), 'area': c['area'], 'car': c.get('car', ''), 'what': c.get('what', ''), 'need': c.get('need', ''), 'at': int(c['at']), 'p': c['p'], 'liri': 1 if liri_on() else 0})
    s = b.get('s')
    if s is None or c['st'] == 'done': return v(c)
    if s not in JOB: raise Bad('s')
    if s == c.get('js') and s != 'help': return v(c)
    if s == 'help' and any(y['u'] == 'v' and y.get('k') == 'more' and y['t'] > t - 600 for y in query(f'TALK#{n}')): return v(c)
    cap('talk')
    if s != 'help': c['js'] = s; c['jt'] = t
    if JOB[s][1]: c['st'] = JOB[s][1]
    if s == 'off': c.pop('js'); c['vn'] = int(c.get('vn', 0)) + 1
    by_hand = c.get('src') == 'admin' and s in ('done', 'self'); T.put_item(Item=c); T.put_item(Item={'pk': 'JOBEV', 'sk': f'{time.time_ns() // 1000000:013d}-{rid(6)}', 'n': n, 's': s, 't': t, 'ttl': t + 2 * 86400})
    if s in ('out', 'there', 'help'): T.put_item(Item={'pk': f'TALK#{n}', 'sk': f'{time.time_ns() // 1000000:013d}-{rid(6)}', 'u': 'v', 'by': 'המתנדב', 't': t, 'ttl': t + 2 * 86400, **({'k': 'more'} if s == 'help' else {'x': JOB[s][0]})})
    if by_hand: put_call({'n': n, 'st': 'done'}, 'admin'); c['st'] = 'done'      # a call that was put here by hand has nobody else to close it
    return v(c)
TEST_CALL = 99999                                      # the test call of Liri's dashboard: said to be one on the screen, and gone the moment it is taken off
def num(v):
    if isinstance(v, str) and re.fullmatch(r' *-?\d{1,14}(\.\d{1,12})? *', v): v = float(v)
    return v if type(v) in (int, float) else None
def liri_call(b):                                      # the same facts in the forms they may come in: numbers as text, a time in milliseconds or as a date, a place the other way round. What is kept and what is thrown away does not change here
    b = dict(b); n = num(b.get('n')); b['n'] = int(n) if n is not None and n == int(n) else b.get('n'); t = int(time.time()); test = b['n'] == TEST_CALL
    a = b.get('at')
    if a is not None:
        x = num(a)
        if x is None and isinstance(a, str):
            try: d = datetime.datetime.fromisoformat(a.strip().replace('Z', '+00:00')); x = (d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)).timestamp()
            except ValueError: pass
        if x is not None and x > 1e11: x /= 1000
        if x is None or test and not t - 7 * 86400 < x < t + 600: b.pop('at')
        else: b['at'] = int(x)
    p = b.get('p')
    if isinstance(p, dict): p = [p.get('lng', p.get('lon')), p.get('lat')]
    if isinstance(p, str): p = p.split(',')
    if isinstance(p, list) and len(p) == 2:
        p = [num(v) for v in p]
        if None not in p and 29 < p[0] < 33.6 and 34 < p[1] < 36: p.reverse()
    b['p'] = p
    for k in ('area', 'car', 'what', 'need'):
        if k in b and not isinstance(b[k], str): b[k] = ' '.join(x for x in b[k] if isinstance(x, str)) if isinstance(b[k], list) else ''
    if test and b.get('st') != 'done':
        try: place(p)
        except Bad: b['p'] = [34.84, 31.94]
        b['area'] = 'קריאת בדיקה, לא לצאת'
    return b
def put_call(b, src):                                  # from Liri, or by hand from the management page: the same rules for both
    n, st, at = b.get('n'), b.get('st'), b.get('at')
    if type(n) is not int or not 0 < n < 1000000 or st not in CALLS: raise Bad('call')
    t = int(time.time()); old = T.get_item(Key={'pk': 'CALL', 'sk': str(n)}).get('Item'); cap('call')
    if st == 'done' and not old: return out(200, {'ok': 1, 'gone': 1})
    if st == 'done': talk_clear(n)
    if n == TEST_CALL and st == 'done': T.delete_item(Key={'pk': 'CALL', 'sk': str(n)}); return out(200, {'ok': 1, 'gone': 1})
    it = dict(old or {'pk': 'CALL', 'sk': str(n), 'at': t}, st=st)
    if at is not None:
        if type(at) is not int or not t - 7 * 86400 < at < t + 600: raise Bad('at')
        it['at'] = at
    for k, ln in (('area', 60), ('car', 60), ('what', 160), ('need', 120)):
        if k in b: v = bare(b[k], ln); it[k] = '' if k != 'area' and ALONE.search(v) else v
    if b.get('p') is not None: it['p'] = [(x * 50).quantize(Decimal(1)) / 50 for x in place(b['p'])]
    if 'pri' in b: it['pri'] = 1 if b['pri'] in (1, True) else 0      # a call that comes first; why it does is told by Liri, and only to an approved volunteer
    if not it.get('area') or not it.get('p'): raise Bad('area')
    if old and old['st'] == 'taken' and st == 'open': it['vn'] = int(it.get('vn', 0)) + 1      # let go: the link of the one who had it stops working
    if st == 'open' or old and old['st'] != st and it.get('js') in ('done', 'self'): it.pop('js', None)
    it['ttl'] = t + (3 * 3600 if st == 'done' else 86400); it['src'] = src; new = st == 'open' and not it.get('pn'); it['pn'] = 1 if new else it.get('pn', 0); T.put_item(Item=it)
    if new: quiet(lambda: tell_call(it))
    if n != TEST_CALL and (not old or old['st'] != st):   # the list of the year: the number, the area and the days. No car, no words, nothing about the caller
        T.update_item(Key={'pk': 'CALLOG', 'sk': str(n)}, UpdateExpression='SET area = :a, st = :s, #a = if_not_exists(#a, :o), #t = :l, #k = :n', ExpressionAttributeNames={'#a': 'at', '#t': 'ttl', '#k': 't_' + st}, ExpressionAttributeValues={':a': it['area'], ':s': st, ':o': int(it['at']), ':l': t + 400 * 86400, ':n': t})
    return out(200, {'ok': 1})
def calls(): t = int(time.time()); return [{'n': int(x['sk']), 'st': 'done' if x.get('js') in ('done', 'self') else x['st'], 'area': x['area'], 'p': x['p'], 'car': x.get('car', ''), 'what': x.get('what', ''), 'need': x.get('need', ''), 'at': int(x['at']), 'pri': int(x.get('pri', 0)), 'm': sum(1 for y in query('TALK#' + x['sk']) if not y.get('off')) if x['st'] != 'done' else 0} for x in query('CALL') if x['ttl'] > t]
# ---- the talk about an open call (0.44; Idan, 31.12.2026): whoever is near may ask, help and answer, and the one who is stuck comes in by a link of his own. Read by all, written by registered users only, and shown at once,
# since a rescue cannot wait for an approval. So: ready words first, a short line second; no telephone, link or place; "I am coming" only through Liri, so that nobody waits for someone who was never sent;
# a report hides a message at once, until the administrator looks. It all goes when the call is closed.
TALK = {'near': ('אני קרוב לאזור', 'u'), 'winch': ('יש לי כננת', 'u'), 'strap': ('יש לי רצועה ושאקלים', 'u'), 'more': ('צריך כאן עוד רכב', 'u'), 'how': ('איך הדרך לשם?', 'u'), 'good': ('הדרך לשם נוחה', 'ug'), 'only': ('רק רכב 4X4 מגיע לשם', 'ug'), 'here': ('אנחנו עדיין כאן', 'g'), 'free': ('הרכב השתחרר', 'g')}
COMING = re.compile(r'(?:^|[\s,.!])(?:אני|אנחנו|אנו)\s+(?:כבר\s+|ממש\s+)?(?:מגיע|בדרך|יוצא|בא(?:ה|ים|ות)?(?:\s|$|[,.!])|נוסע)|(?:מגיע|יוצא|בדרך|נוסע)(?:ה|ים|ות|ת)?\s+(?:אליך|אליכם|אליו|אליהם)|^(?:בדרך|מגיע|מגיעה|מגיעים|יוצא|יוצאת|יוצאים)[\s,.!]*$')
def guest(n): return hmac.new(secret(), f'guest:{n}'.encode(), hashlib.sha256).hexdigest()[:32]
def talk_clear(n):
    for x in query(f'TALK#{n}'): T.delete_item(Key={'pk': f'TALK#{n}', 'sk': x['sk']})
def post_talk(b):
    n, t = b.get('n'), int(time.time())
    if type(n) is not int or not 0 < n < 1000000: raise Bad('n')
    c = T.get_item(Key={'pk': 'CALL', 'sk': str(n)}).get('Item')
    if not c or c['st'] == 'done' or c['ttl'] <= t: return out(404, {'error': 'gone'})
    g = b.get('g') is not None
    if g and not (isinstance(b['g'], str) and hmac.compare_digest(b['g'].encode(), guest(n).encode())): return out(403, {'error': 'key'})
    w = b.get('v') is not None
    if w and not is_job(c, b['v']): return out(403, {'error': 'key'})
    u = None if g or w else user(b); me = 'g' if g else 'v' if w else u['sk'] if u else ''; pk = f'TALK#{n}'
    def view(L): return out(200, {'ok': 1, 'st': c['st'], 'm': [{'i': x['sk'], 'by': x['by'], 'k': x.get('k', ''), 'x': x.get('x') or TALK[x['k']][0], 't': int(x['t']), **({'g': 1} if x['u'] == 'g' else {'v': 1} if x['u'] == 'v' else {}), **({'me': 1} if me and x['u'] == me else {})} for x in L if not x.get('off')][-100:]})
    a = b.get('a')
    if a is None: cap('talkr'); return view(query(pk))
    if not me: return out(401, {'error': 'reg'})
    L = query(pk)
    if a in ('rep', 'del'):
        x = next((x for x in L if x['sk'] == b.get('i')), None)
        if not x: return view(L)
        if a == 'del' and x['u'] == me: T.delete_item(Key={'pk': pk, 'sk': x['sk']}); return view([y for y in L if y is not x])
        if a == 'rep' and x['u'] != me and not x.get('ok') and not x.get('off'):
            if sum(1 for y in L if y.get('rb') == me) >= 3: raise Bad('busy')
            x['off'] = 1; x['rb'] = me; T.put_item(Item=x); quiet(notify)
        return view(L)
    if a != 'say': raise Bad('a')
    if resting(t): return out(200, {'no': 'rest'})
    k, x = b.get('k'), None
    if k is not None:
        if not isinstance(k, str) or k not in TALK or ('g' if g else 'u') not in TALK[k][1]: raise Bad('k')
    else:
        x = re.sub(r'\s+', ' ', re.sub(r'\d{1,3}\.\d{3,}|\d{5,}|\S+@\S+', ' ', bare(b.get('x'), 160))).strip()
        if len(x) < 2: return out(200, {'no': 'empty'})
        if not g and not w and COMING.search(x): return out(200, {'no': 'come'})
    mine = [y for y in L if y['u'] == me]
    if mine and (mine[-1].get('k', ''), mine[-1].get('x')) == (k or '', x): return view(L)
    if len(L) >= 300 or len(mine) >= 30 or sum(1 for y in mine if y['t'] > t - 300) >= 6: raise Bad('busy')
    cap('talk'); it = {'pk': pk, 'sk': f'{time.time_ns() // 1000000:013d}-{rid(6)}', 'u': me, 'by': 'מי שתקוע' if g else 'המתנדב' if w else u['name'], 't': t, 'ttl': t + 2 * 86400, **({'k': k} if k else {'x': x})}; T.put_item(Item=it)
    last = {y['u']: i for i, y in enumerate(L)}; who = {q for q, i in last.items() if q not in ('g', 'v', me) and all(y['u'] == q for y in L[i:])}      # whoever wrote is told once, of the first answer after his last word
    if who: quiet(lambda: tell_user(lambda i: i in who, 'יש תשובה בשיחה על הקריאה', c['area'], f'./#call={n}'))
    return view(L + [it])
# ---- the driver shares where he is with those at home (0.26): only when he chose to, for one drive. One place is kept, the last one, rounded to about a hundred metres; no way that was driven,
# no name, no car. Whoever has the link sees it. It goes when he stops, and by itself six hours after the last word from him.
def post_live(b):
    i, tok = b.get('id'), b.get('tok'); old = None
    if i is not None:
        if not isinstance(i, str) or not re.fullmatch(r'[0-9a-f]{12}', i): raise Bad('id')
        old = T.get_item(Key={'pk': 'LIVE', 'sk': i}).get('Item')
        if not old or old['ttl'] <= time.time(): return out(404, {'error': 'gone'})
        if not same(tok, old['h']): return out(403, {'error': 'key'})
        if b.get('del'): T.delete_item(Key={'pk': 'LIVE', 'sk': i}); return out(200, {'ok': 1})
    p = place(b.get('p')); cap('live'); t = int(time.time())
    if not old: i, tok = rid(12), secrets.token_hex(16)
    T.put_item(Item={'pk': 'LIVE', 'sk': i, 'h': h(tok), 'p': [Decimal('%.3f' % c) for c in p], 't': t, 'ttl': t + 6 * 3600}); return out(200, {'ok': 1, 'id': i} | ({} if old else {'tok': tok}))
def read_live(ev):
    i = (ev.get('queryStringParameters') or {}).get('id')
    x = T.get_item(Key={'pk': 'LIVE', 'sk': i}).get('Item') if isinstance(i, str) and re.fullmatch(r'[0-9a-f]{12}', i) else None
    return out(200, {'p': x['p'], 't': int(x['t'])}) if x and x['ttl'] > time.time() else out(404, {'error': 'gone'})
# ---- who is near me on the trail (0.28): two registered drivers who both turned it on, each for his own drive, see that the other is there and can invite him to a coffee, to go on together, or just say hello. Ready words only.
# Before both agreed: the place is given in squares of about 300 metres, and without a name. After both agreed: the exact place and the name, for two hours. Whoever stopped sending is off the others' screens in ten minutes, and nothing of the way is kept.
NEAR_KM, NEAR_OFF, NEAR_TTL, NEAR_OK = 12, 600, 3 * 3600, 2 * 3600
def kmof(a, b): return (((float(a[0]) - float(b[0])) * 95.5) ** 2 + ((float(a[1]) - float(b[1])) * 110.9) ** 2) ** .5
def square(p): return [Decimal('%.4f' % (round(float(c) / .003) * .003)) for c in p]
def near_set(i, m, k, v):                              # one entry in one of the small maps of a row, so that two phones at once do not write over each other
    try: T.update_item(Key={'pk': 'NEAR', 'sk': i}, UpdateExpression='SET #m.#k = :v' if v is not None else 'REMOVE #m.#k', ConditionExpression='attribute_exists(pk)', ExpressionAttributeNames={'#m': m, '#k': k}, **({'ExpressionAttributeValues': {':v': v}} if v is not None else {})); return True
    except ClientError as e:
        if e.response['Error']['Code'] == 'ConditionalCheckFailedException': return False
        raise
def post_near(b):
    u = user(b); t = int(time.time())
    if not u: return out(401, {'error': 'reg'})
    i, me = b.get('id'), None
    if i is not None:
        if not isinstance(i, str) or not re.fullmatch(r'[0-9a-f]{12}', i): raise Bad('id')
        me = T.get_item(Key={'pk': 'NEAR', 'sk': i}, ConsistentRead=True).get('Item')
        if me and (me['u'] != u['sk'] or not same(b.get('tok'), me['h'])): return out(403, {'error': 'key'})
        if b.get('del'):
            if me: T.delete_item(Key={'pk': 'NEAR', 'sk': i})
            return out(200, {'ok': 1})
        if not me or me['ttl'] <= t: return out(404, {'error': 'gone'})
    if u.get('noff'): return out(403, {'error': 'off'})      # three different drivers reported him
    A = [x for x in query('NEAR') if x['ttl'] > t]; mine = set(u.get('nb') or [])
    if b.get('to') is not None:                        # an invitation, an answer, or "do not show him to me"
        o = next((x for x in A if x['sk'] == b['to']), None) if me else None
        if not o or o['u'] in mine or u['sk'] in (T.get_item(Key={'pk': 'USR', 'sk': o['u']}).get('Item') or {}).get('nb', []): return out(404, {'error': 'gone'})
        if b.get('block'):
            nb = [x for x in (u.get('nb') or []) if x != o['u']][-199:] + [o['u']]; T.update_item(Key={'pk': 'USR', 'sk': u['sk']}, UpdateExpression='SET nb = :v', ExpressionAttributeValues={':v': nb})
            if b.get('rep'):
                x = T.get_item(Key={'pk': 'USR', 'sk': o['u']}).get('Item'); w = hmac.new(secret(), f"near:{o['u']}:{u['sk']}".encode(), hashlib.sha256).hexdigest()[:12]
                if x and w not in (x.get('nfl') or []):
                    fl = (x.get('nfl') or []) + [w]; T.update_item(Key={'pk': 'USR', 'sk': x['sk']}, UpdateExpression='SET nfl = :f' + (', noff = :o' if len(fl) >= 3 else ''), ExpressionAttributeValues={':f': fl[-20:], **({':o': 1} if len(fl) >= 3 else {})})
                    if len(fl) >= 3: T.delete_item(Key={'pk': 'NEAR', 'sk': o['sk']}); notify()
            for a, z in ((me['sk'], o['sk']), (o['sk'], me['sk'])):
                for m in ('inv', 'ok'): near_set(a, m, z, None)
            return out(200, {'ok': 1})
        if t - int(o['t']) > NEAR_OFF or kmof(me['p'], o['p']) > NEAR_KM: return out(404, {'error': 'gone'})
        if 'a' in b:                                   # an answer only to an invitation that is there
            v = me['inv'].get(o['sk'])
            if b['a'] not in (0, 1) or not v: raise Bad('a')
            near_set(me['sk'], 'inv', o['sk'], None)
            if b['a']: near_set(me['sk'], 'ok', o['sk'], {'t': t, 'k': v['k']}); near_set(o['sk'], 'ok', me['sk'], {'t': t, 'k': v['k']})
            else: near_set(o['sk'], 'no', me['sk'], t)
            return out(200, {'ok': 1})
        if type(b.get('k')) is not int or not 0 <= b['k'] <= 4: raise Bad('k')
        if me['sk'] in o['inv'] or o['sk'] in me['no'] or len(o['inv']) >= 12: return out(200, {'ok': 1, 'again': 1})      # one invitation to one car, and "no thanks" is the end of it
        cap('hail'); near_set(o['sk'], 'inv', me['sk'], {'k': b['k'], 't': t}); near_set(me['sk'], 'sent', o['sk'], {'k': b['k'], 't': t}); return out(200, {'ok': 1})
    p = place(b.get('p')); veh = str(b.get('veh') or '')
    if veh not in ('', *VEH): raise Bad('veh')
    cap('near')
    if not me:
        if b.get('ok') is not True: raise Bad('consent')
        cap('nears')
        for x in A:
            if x['u'] == u['sk']: T.delete_item(Key={'pk': 'NEAR', 'sk': x['sk']})      # one car to one person
        tok = secrets.token_hex(16); me = {'pk': 'NEAR', 'sk': rid(12), 'h': h(tok), 'u': u['sk'], 'n': u['name'], 'veh': veh, 'p': p, 't': t, 'ttl': t + NEAR_TTL, 'inv': {}, 'ok': {}, 'no': {}, 'sent': {}}; T.put_item(Item=me)
    else:
        tok = None
        if kmof(me['p'], p) > 3 and kmof(me['p'], p) / max(1, t - int(me['t'])) * 3600 > 220: T.delete_item(Key={'pk': 'NEAR', 'sk': me['sk']}); return out(404, {'error': 'jump'})      # a car does not leap from place to place: that is someone looking around from home
        T.update_item(Key={'pk': 'NEAR', 'sk': me['sk']}, UpdateExpression='SET p = :p, #t = :t', ExpressionAttributeNames={'#t': 't'}, ExpressionAttributeValues={':p': p, ':t': t})
    L = []
    for x in A:
        if x['u'] == u['sk'] or x['u'] in mine or t - int(x['t']) > NEAR_OFF or kmof(p, x['p']) > NEAR_KM: continue
        o = T.get_item(Key={'pk': 'USR', 'sk': x['u']}).get('Item')
        if not o or o.get('off') or o.get('noff') or u['sk'] in (o.get('nb') or []): continue
        ok = me['ok'].get(x['sk']); ok = ok if ok and t - int(ok['t']) < NEAR_OK else None; q = x['p'] if ok else square(x['p']); e = {'id': x['sk'], 'v': x['veh'], 'p': q, 't': int(x['t'])}
        if ok: e.update(n=x['n'], ok=int(ok['k']))
        elif x['sk'] in me['inv']: e['inv'] = int(me['inv'][x['sk']]['k'])
        elif x['sk'] in me['no']: e['no'] = 1
        elif x['sk'] in me['sent']: e['sent'] = int(me['sent'][x['sk']]['k'])
        L.append(e)
    return out(200, {'ok': 1, 'id': me['sk'], 'end': int(me['ttl']), 'l': sorted(L, key=lambda e: kmof(p, e['p']))[:20], **({'tok': tok} if tok else {})})
# ---- one drive, one leader (0.35): the leader makes a group for the drive he leads, and sends each one a link of his own kind: to the other vehicles, to whoever navigates beside him, to the children, and home.
# He sees who opened and who joined. The vehicles of the group see each other's exact place and a few ready words, only between "setting out" and "we finished". Home and the children see about where the leader is (a hundred metres), and nothing of the others.
# Only the last place and the last word of each are kept. When the leader finishes, every place is wiped at once; the group itself goes a day after that, or two weeks after it was made.
GRP_ROLE, GRP_ST, GRP_MAX = ('car', 'nav', 'kid', 'home'), 9, 40
def grp_id(v, n):
    if not isinstance(v, str) or not re.fullmatch(r'[0-9a-f]{%d}' % n, v): raise Bad('id')
    return v
def grp_up(i, sets, rm=(), cond='attribute_exists(pk)'):      # several entries of the row in one write: {'m.<id>.p': value}; every part of a path is a name of its own, so nothing a user sent becomes an expression
    N, V, S, R = {}, {}, [], []
    def path(k):
        out_ = []
        for q in k.split('.'): a = '#n%d' % len(N) if q not in N.values() else next(x for x, y in N.items() if y == q); N[a] = q; out_.append(a)
        return '.'.join(out_)
    for j, (k, v) in enumerate(sets.items()): S.append(f'{path(k)} = :v{j}'); V[f':v{j}'] = v
    for k in rm: R.append(path(k))
    e = ('SET ' + ', '.join(S) if S else '') + (' REMOVE ' + ', '.join(R) if R else '')
    try: return T.update_item(Key={'pk': 'GRP', 'sk': i}, UpdateExpression=e.strip(), ConditionExpression=cond, ExpressionAttributeNames=N, **({'ExpressionAttributeValues': V} if V else {}), ReturnValues='ALL_NEW')['Attributes']
    except ClientError as x:
        if x.response['Error']['Code'] in ('ConditionalCheckFailedException', 'ValidationException'): return None
        raise
def grp_view(g, me, lead):                             # what each one is given, by who he is
    t = int(time.time()); role = 'lead' if lead else me['r']; r = {'ok': 1, 'on': int(g['on']), 'n': g['n'], 'by': g['by'], 'role': role, 'v': int(g.get('ver', 1)), 'call': g.get('call', '') if role in ('lead', 'car', 'nav') else '', 'cars': int(g.get('cars', 0))}
    L = g['m'].get('L') or {}
    if role in ('kid', 'home'):
        if g['on'] == 1 and L.get('p') and t - int(L['pt']) < 6 * 3600: r.update(p=[Decimal('%.3f' % c) for c in L['p']], t=int(L['pt']))
        if L.get('st') is not None and g['on'] == 1: r['st'] = int(L['st']); r['stt'] = int(L['stt'])
        r['t1'] = int(g.get('t1', 0)); r['t2'] = int(g.get('t2', 0)); return r
    r['m'] = []
    for k, x in g['m'].items():
        if x['r'] not in ('car', 'nav', 'lead') and not lead: continue
        e = {'id': k, 'r': x['r'], 'n': x['n'], 'v': x.get('v', ''), 's': int(x['s']), 'rd': int(x.get('rd', 0))}
        if x.get('p') and g['on'] == 1 and t - int(x['pt']) < 6 * 3600: e.update(p=x['p'], pt=int(x['pt']))
        if x.get('st') is not None: e.update(st=int(x['st']), stt=int(x['stt']))
        if x.get('x') and t - int(x['xt']) < 6 * 3600: e.update(x=x['x'], xt=int(x['xt']))
        if x.get('i') and lead: e['i'] = x['i']
        r['m'].append(e)
    r['sw'] = g.get('sw', '')
    if lead: r['inv'] = [{'i': k, 'r': x['r'], 'n': x['n'], 'o': int(x.get('o', 0)), 'k': int(x.get('k', 0)), 'l': int(x.get('l', 0)), 't': int(x['t'])} for k, x in g['inv'].items()]
    return r
def post_grp(b):
    t = int(time.time())
    if b.get('new'):
        by, n = words(b.get('by'), 30), words(b.get('n'), 60)
        if len(by) < 2: raise Bad('name')
        cap('grpn'); i, key = rid(12), secrets.token_hex(16); veh = str(b.get('veh') or '')
        if veh not in ('', *VEH): raise Bad('veh')
        g = {'pk': 'GRP', 'sk': i, 'h': h(key), 'n': n or 'נסיעה בלי מסלול', 'by': by, 'on': 0, 'cars': 0, 'ver': 1, 'inv': {}, 'm': {'L': {'r': 'lead', 'n': by, 'v': veh, 's': t, 't': t}}, 't': t, 'ttl': t + 14 * 86400}
        T.put_item(Item=g); grp_way(i, b, g['ttl']); return out(200, grp_view(g, None, True) | {'id': i, 'key': key})
    i = grp_id(b.get('id'), 12); g = T.get_item(Key={'pk': 'GRP', 'sk': i}, ConsistentRead=True).get('Item')
    if not g or g['ttl'] <= t: return out(404, {'error': 'gone'})
    if b.get('way'):                                   # the way itself, for whoever holds a link or is in the group already
        if not (b.get('i') in g['inv'] or same(b.get('key'), g['h']) or (b.get('m') in g['m'] and same(b.get('tok'), g['m'][b['m']].get('h')))): return out(403, {'error': 'key'})
        w = T.get_item(Key={'pk': 'GRPW', 'sk': i}).get('Item') or {}; return out(200, {'l': w.get('l', ''), 'pk': w.get('w', ''), 'n': g['n'], 'by': g['by'], 'km': w.get('km', 0), 'v': int(g.get('ver', 1))})
    if b.get('key') is not None:
        if not same(b['key'], g['h']): return out(403, {'error': 'key'})
        return grp_lead(i, g, b, t)
    if b.get('i') is not None and b.get('m') is None:  # a link was opened, or its holder joins
        k = grp_id(b['i'], 8); v = g['inv'].get(k)
        if not v: return out(410, {'error': 'link'})
        if not b.get('join'):
            cap('grp'); g2 = grp_up(i, {f'inv.{k}.o': int(v.get('o', 0)) or t, f'inv.{k}.l': t, f'inv.{k}.k': min(999, int(v.get('k', 0)) + 1)}) or g
            return out(200, {'ok': 1, 'role': v['r'], 'n': g['n'], 'by': g['by'], 'to': v['n'], 'on': int(g['on']), 'in': sum(1 for x in g['m'].values() if x['r'] in ('car', 'lead')), 'cars': int(g.get('cars', 0))})
        if len(g['m']) >= GRP_MAX: raise Bad('many')
        n = words(b.get('n'), 30); veh = str(b.get('veh') or ''); role = v['r']
        if role in ('car', 'nav') and len(n) < 2: raise Bad('name')
        if role == 'kid': n = ''                       # a child is not asked for a name
        if veh not in ('', *VEH): raise Bad('veh')
        cap('grp'); m, tok = rid(8), secrets.token_hex(16); g = grp_up(i, {f'm.{m}': {'r': role, 'n': n, 'v': veh, 'i': k, 'h': h(tok), 't': t, 's': t}})
        return out(200, grp_view(g, g['m'][m], False) | {'m': m, 'tok': tok}) if g else out(404, {'error': 'gone'})
    m = grp_id(b.get('m'), 8); me = g['m'].get(m)
    if not me: return out(410, {'error': 'out'})
    if not same(b.get('tok'), me.get('h')): return out(403, {'error': 'key'})
    if b.get('out'): grp_up(i, {}, [f'm.{m}']); return out(200, {'ok': 1})
    return grp_tick(i, g, m, me, b, t, False)
def grp_way(i, b, ttl):                                # the route: its link in the app, and the thinned line for the page of home and the children. Kept apart, so that the row that changes every few seconds stays small
    l, w, km = str(b.get('l') or ''), str(b.get('pk') or ''), b.get('km') or 0
    if l and not re.fullmatch(r'(t=[\w.:-]{1,64}|r=[A-Za-z0-9_-]{8,2600}|ln=(ln|osm|to)-[\w-]{1,40}(&d=[01])?)', l): raise Bad('l')
    if w and not re.fullmatch(r'[\w-]{8,4000}', w): raise Bad('w')
    if type(km) not in (int, float) or not 0 <= km < 2000: raise Bad('km')
    T.put_item(Item={'pk': 'GRPW', 'sk': i, 'l': l, 'w': w, 'km': Decimal('%.1f' % km), 'ttl': ttl})
def grp_tick(i, g, m, me, b, t, lead):
    cap('grp'); S = {}
    if t - int(me['s']) >= 15 or b.get('p') is not None: S[f'm.{m}.s'] = t
    if b.get('p') is not None and g['on'] == 1 and me['r'] in ('lead', 'car'): S[f'm.{m}.p'] = [Decimal('%.5f' % c) for c in place(b['p'])]; S[f'm.{m}.pt'] = t
    if b.get('st') is not None and me['r'] in ('lead', 'car', 'nav'):
        if type(b['st']) is not int or not 0 <= b['st'] < GRP_ST: raise Bad('st')
        S[f'm.{m}.st'] = b['st']; S[f'm.{m}.stt'] = t
    if b.get('x') is not None and me['r'] in ('lead', 'car', 'nav'): S[f'm.{m}.x'] = words(b['x'], 80); S[f'm.{m}.xt'] = t
    if b.get('rd') is not None: S[f'm.{m}.rd'] = 1 if b['rd'] in (1, True) else 0
    if S: g = grp_up(i, S, cond='attribute_exists(pk)') or T.get_item(Key={'pk': 'GRP', 'sk': i}, ConsistentRead=True).get('Item')
    if not g: return out(404, {'error': 'gone'})
    if m not in g['m']: return out(410, {'error': 'out'})
    return out(200, grp_view(g, g['m'][m], lead))
def grp_lead(i, g, b, t):
    do, S, R, extra = b.get('do'), {}, [], {}
    if not do: return grp_tick(i, g, 'L', g['m']['L'], b, t, True)
    cap('grp')
    if do == 'del': T.delete_item(Key={'pk': 'GRP', 'sk': i}); T.delete_item(Key={'pk': 'GRPW', 'sk': i}); return out(200, {'ok': 1})
    if do == 'inv':                                    # a new link, of one kind. A name only beside it, for the leader himself
        r = b.get('r')
        if r not in GRP_ROLE: raise Bad('r')
        if len(g['inv']) >= 16: raise Bad('many')
        k = rid(8); S[f'inv.{k}'] = {'r': r, 'n': words(b.get('n'), 30), 't': t}; extra['i'] = k
    elif do == 'drop':                                 # a link that stops working, with whoever came by it; or one who joined
        if b.get('i') is not None:
            k = grp_id(b['i'], 8)
            if k in g['inv']: R.append(f'inv.{k}'); R += [f'm.{m}' for m, x in g['m'].items() if x.get('i') == k]
        else:
            m = grp_id(b.get('m'), 8)
            if m in g['m']: R.append(f'm.{m}')
            if g.get('sw') == m: S['sw'] = ''
    elif do == 'sweep':
        m = b.get('m') or ''
        if m and (grp_id(m, 8) not in g['m'] or g['m'][m]['r'] != 'car'): raise Bad('m')
        S['sw'] = m
    elif do == 'set':
        if 'cars' in b:
            if type(b['cars']) is not int or not 0 <= b['cars'] <= 30: raise Bad('cars')
            S['cars'] = b['cars']
        if 'call' in b:
            c = str(b['call'] or '')
            if c and not re.fullmatch(r'https://(call\.whatsapp\.com/(voice|video)|chat\.whatsapp\.com)/[\w-]{8,60}', c): raise Bad('call')
            S['call'] = c
        if 'n' in b: S['n'] = words(b['n'], 60) or 'נסיעה בלי מסלול'; S['ver'] = int(g.get('ver', 1)) + 1; grp_way(i, b, int(g['ttl']))
    elif do == 'go': S.update({'on': 1, 't1': t, 'ttl': t + 86400}); R.append('t2')
    elif do == 'end':
        S.update({'on': 2, 't2': t, 'ttl': t + 86400})
        for m, x in g['m'].items(): R += [f'm.{m}.{f}' for f in ('p', 'pt', 'st', 'stt', 'x', 'xt') if f in x]
    else: raise Bad('do')
    if S or R: g = grp_up(i, S, R)
    return out(200, grp_view(g, None, True) | extra) if g else out(404, {'error': 'gone'})
# ---- a heart from home to the car, and back (0.26): two numbers under a random mark that is in the family's own link. No place, no name, no words; gone after twelve hours.
def heart_id(i):
    if not isinstance(i, str) or not re.fullmatch(r'[0-9a-f]{12}', i): raise Bad('id')
    return {'pk': 'HEART', 'sk': i}
def post_heart(b):
    k, w = heart_id(b.get('id')), b.get('w')
    if w not in ('h', 'c'): raise Bad('w')
    x = T.get_item(Key=k).get('Item') or {}
    if x.get('ttl', 0) > time.time() and int(x.get(w, 0)) >= 100: return out(200, {'ok': 1})      # a hundred is love enough for one drive
    cap('heart'); fresh = x.get('ttl', 0) > time.time(); y = {**k, 'h': int(x.get('h', 0)) if fresh else 0, 'c': int(x.get('c', 0)) if fresh else 0, 'ttl': int(time.time()) + 12 * 3600}; y[w] += 1
    T.put_item(Item=y); return out(200, {'ok': 1})
def read_heart(ev):
    x = T.get_item(Key=heart_id((ev.get('queryStringParameters') or {}).get('id'))).get('Item') or {}; ok = x.get('ttl', 0) > time.time()
    return out(200, {'h': int(x.get('h', 0)) if ok else 0, 'c': int(x.get('c', 0)) if ok else 0})
def hidden(): return [x['sk'] for x in query('HID')]      # volunteers who asked not to appear: off the screens of everyone within minutes, before the next version
def get_data():
    notes = [{'rid': n.get('rid', ''), 'name': n['name'], 'p': n.get('p'), 't': n['show'], 'm': n['m']} for n in query('FIX#ok') if n.get('show')]
    return out(200, {'times': times(), 'notes': notes[-2000:], 'go': board(), 'reps': reps(), 'calls': calls(), 'hid': hidden(), 'rates': rates(), 'passes': passes(), 'pace': pace(), 'pts': [pub(x) for x in query('PT') if x.get('yes') and not x.get('trip') and not x.get('off')][-3000:]}, 'public, max-age=45')

# ---- the warnings of the Israel Meteorological Service, as they stand in its public RSS files: read here at most once in ten minutes for everyone, and passed on with the source and the hour, unchanged
IMS, W_AREA, W_TYPE = 'https://ims.gov.il', ('country', 'north', 'center', 'south'), ('flood', 'storm', 'general', 'visibility', 'fire')
def grab(url):                                          # one address only, no redirect to another, and no more than 300 KB
    if not url.startswith(IMS + '/'): raise ValueError('host')
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'masei-wayofisrael/1.0 (+' + SITE + ')'}), timeout=5) as r:
        if not r.geturl().startswith(IMS + '/'): raise ValueError('host')
        d = r.read(300001)
        if len(d) > 300000: raise ValueError('size')
        return d
def plain(v): return re.sub(r'\s+', ' ', re.sub(r'<[^>]*>', ' ', html.unescape(v or ''))).strip()
def read_feed(area, kind, path):
    d = grab(IMS + path)
    if b'<!DOCTYPE' in d or b'<!ENTITY' in d: raise ValueError('xml')
    root = ET.fromstring(d); ch = root.find('channel')
    if root.tag != 'rss' or ch is None: raise ValueError('rss')
    return [{'a': area, 'k': kind, 't': text(plain(i.findtext('title')), 160), 'x': text(plain(i.findtext('description')), 900)} for i in ch.findall('item')[:12]]
def fetch_warn():
    idx, jobs = json.loads(grab(IMS + '/he/rss_data'))['data']['alert'], []
    for a in W_AREA:
        for k, m in (idx.get(a) or {}).items():
            path = str((m or {}).get('file_path', ''))
            if k in W_TYPE and re.fullmatch(r'/sites/default/files/ims_data/rss/alert/[\w.-]+\.xml', path): jobs.append((a, k, path))
    if not jobs: raise ValueError('index')
    with concurrent.futures.ThreadPoolExecutor(8) as ex: got = list(ex.map(lambda j: read_feed(*j), jobs[:24]))       # one file that fails fails them all: "no warning" is never said by mistake
    return [w for g in got for w in g if w['t'] or w['x']][:40]
def get_warn():
    t, it = int(time.time()), T.get_item(Key={'pk': 'WARN', 'sk': 'ims'}).get('Item') or {}
    if t - int(it.get('try', 0)) >= 600:
        try:
            T.update_item(Key={'pk': 'WARN', 'sk': 'ims'}, UpdateExpression='SET #y = :t', ConditionExpression='attribute_not_exists(#y) OR #y < :o', ExpressionAttributeNames={'#y': 'try'}, ExpressionAttributeValues={':t': t, ':o': t - 590})
            try: w = fetch_warn()
            except Exception as e: print('WARN', type(e).__name__)
            else:
                T.update_item(Key={'pk': 'WARN', 'sk': 'ims'}, UpdateExpression='SET #a = :t, w = :w', ExpressionAttributeNames={'#a': 'at'}, ExpressionAttributeValues={':t': t, ':w': json.dumps(w, ensure_ascii=False)}); it = {'at': t, 'w': json.dumps(w)}
        except ClientError as e:
            if e.response['Error']['Code'] != 'ConditionalCheckFailedException': raise
    if not it.get('at'): return out(503, {'error': 'source'})
    return out(200, {'at': int(it['at']), 'w': json.loads(it['w'])}, 'public, max-age=120')

# ---- the approval page
def admin_pt(x): return {'id': x['sk'], 'name': x['name'], 'note': x.get('note', ''), 'by': x.get('by', ''), 'p': x['p'], 'm': x['m'], 'trip': 1 if x.get('trip') else 0, 'wait': 0 if x.get('yes') or x.get('trip') else 1, 'reg': 1 if x.get('u') else 0, 'u': x.get('u', ''), 'fl': len(x.get('fl') or []), 'off': 1 if x.get('off') else 0,
    'med': [{'n': n, 'v': f['v'], 'st': f['st'], 'url': S3.generate_presigned_url('get_object', Params={'Bucket': BUCKET, 'Key': f"{'ok' if f['st'] == 'ok' else 'new'}/{x['sk']}/{n}"}, ExpiresIn=3600)} for n, f in (x.get('med') or {}).items() if f['st'] != 'no']}
def admin_media(b):
    it = T.get_item(Key={'pk': 'PT', 'sk': text(b['pt'], 10)}).get('Item'); do, n = b.get('do'), b.get('n')
    if not it: return out(404, {'error': 'gone'})
    was = bool(it.get('yes')) and any(f['st'] == 'ok' for f in (it.get('med') or {}).values()) or bool(it.get('yes')) and do == 'on'
    if do in ('off', 'on'):
        it.pop('off', None)
        if do == 'on': it['yes'] = 1; it.pop('wait', None); it.pop('fl', None)      # the administrator's word is the last
        if do == 'off': it['off'] = 1
    elif do in ('ok', 'no') and n in it.get('med', {}):
        a, z = f"new/{it['sk']}/{n}", f"ok/{it['sk']}/{n}"
        if do == 'ok' and it['med'][n]['st'] != 'ok':
            try: S3.copy_object(Bucket=BUCKET, Key=z, CopySource={'Bucket': BUCKET, 'Key': a}, ContentType=it['med'][n]['ct'], MetadataDirective='REPLACE')
            except ClientError: return out(404, {'error': 'file'})
        if do == 'no': S3.delete_object(Bucket=BUCKET, Key=z)
        S3.delete_object(Bucket=BUCKET, Key=a); it['med'][n]['st'] = do
    else: raise Bad('do')
    T.put_item(Item=it)
    if do in ('on', 'ok') and not was and it.get('yes') and it.get('u') and not it.get('trip'): quiet(lambda: tell_user(lambda i: i == it['u'], 'מה שהוספתם מוצג לכולם', it['name'], './#news'))
    return out(200, {'ok': 1})
def users():                                           # how many registered, by month, vehicle and area; and the last ones, by name
    U = query('USR'); by = lambda k: dict(sorted(__import__('collections').Counter(str(x.get(k) or '-') for x in U).items()))
    return {'all': len(U), 'gave': sum(1 for x in U if x.get('n')), 'news': [{'name': x['name'], 'tel': x.get('tel', ''), 'mail': x.get('mail', ''), 'veh': x.get('veh', ''), 'area': x.get('area', ''), 'on': x['news']} for x in sorted(U, key=lambda x: str(x.get('news', '')), reverse=True) if x.get('news') and not x.get('off')], 'm': by('m'), 'seen': by('seen'), 'veh': by('veh'), 'area': by('area'), 'last': [{'id': x['sk'], 'name': x['name'], 'm': x['m'], 'seen': x.get('seen', ''), 'veh': x.get('veh', ''), 'area': x.get('area', ''), 'n': x.get('n', 0), 'kv': 1 if x.get('kv') else 0, **({'tel': x.get('tel', ''), 'mail': x.get('mail', ''), 'news': x['news'], 'memo': x.get('memo', ''), 'step': x.get('step', '')} if x.get('news') else {}), 'off': 1 if x.get('off') else 0} for x in sorted(U, key=lambda x: (x['m'], x.get('n', 0)), reverse=True)[:1000]]}
STEPS = ('', 'talk', 'trip', 'vol', 'no')                # with whom we spoke: only for someone who asked to hear from the nonprofit
def admin(ev, method, b):
    if not is_admin(ev): return out(403, {'error': 'key'})
    if method == 'GET':
        f = lambda s: [{k: v for k, v in x.items() if k not in ('pk', 'ttl')} for x in reversed(query('FIX#' + s))][:300]
        return out(200, {'calls': [{**c, 'gl': f"{SITE}#call={c['n']}.{guest(c['n'])}", 'vl': job_link(T.get_item(Key={'pk': 'CALL', 'sk': str(c['n'])}).get('Item') or {'sk': c['n']}), 'talk': [{'i': x['sk'], 'by': x['by'], 'g': 1 if x['u'] == 'g' else 0, 'x': x.get('x') or TALK[x['k']][0], 't': int(x['t']), 'off': int(x.get('off', 0))} for x in query(f"TALK#{c['n']}")]} for c in calls()], 'callog': [{'n': int(x['sk']), 'area': x['area'], 'st': x['st'], 'at': int(x['at']), 'end': int(x.get('t_done', 0))} for x in sorted(query('CALLOG'), key=lambda x: int(x['at']), reverse=True)[:300]], 'hid': hidden(), 'new': f('new'), 'ok': f('ok')[:50], 'no': f('no')[:50], 'count': query('COUNT', ScanIndexForward=False, Limit=95)[:95], 'times': times(), 'drives': len(query('TIME')), 'pass': [{'sk': x['sk'], 'name': x.get('name', ''), 'w': w, **{k: v[k] for k in ('lv', 'm', 'c', 'o')}} for x in query('PASS') for w, v in x['v'].items() if not v.get('a')][-200:], 'pts': [admin_pt(x) for x in query('PT')][-300:], 'go': [{**go_pub(t), 'board': t['board']} for t in query('TRIP') if t.get('go') and t.get('board')][-100:], 'reps': [{'id': x['sk'], 'k': x['k'], 'p': x['p'], 't': x['t'], 'wait': 0 if x.get('yes') else 1, 'fx': int(x.get('fx', 0)), 'y': int(x.get('y', 0)), 'n': int(x.get('n', 0)), 'u': int(x['ttl']), **rep_ways(x), 'cm': [{'i': c['i'], 'x': c['x'], 't': int(c['t']), 'ok': int(c.get('ok', 0))} for c in x.get('cm') or []]} for x in query('REP') if x['ttl'] > time.time()][-100:], 'rides': [{k: v for k, v in x.items() if k not in ('pk', 'ttl')} for x in query('RIDE', ScanIndexForward=False, Limit=2000)[:2000]], 'shared': [{k: v for k, v in x.items() if k not in ('pk', 'ttl', 'u', 'h')} for x in query('RIDES', ScanIndexForward=False)][:100], 'users': users()})
    if b.get('memo'):                                  # a few words beside someone who asked us to be in touch
        x = T.get_item(Key={'pk': 'USR', 'sk': text(b['memo'], 12)}).get('Item')
        if not x or not x.get('news') or b.get('step', '') not in STEPS: return out(404, {'error': 'gone'})
        T.update_item(Key={'pk': 'USR', 'sk': x['sk']}, UpdateExpression='SET memo = :m, step = :s', ExpressionAttributeValues={':m': text(b.get('t'), 300), ':s': b.get('step', '')}); return out(200, {'ok': 1})
    if b.get('user'):                                  # a user who spoils the map: his words come off, and he adds no more
        x = T.get_item(Key={'pk': 'USR', 'sk': text(b['user'], 12)}).get('Item')
        if not x or b.get('do') not in ('off', 'on'): return out(404, {'error': 'gone'})
        x.pop('off', None)
        if b['do'] == 'on': x.pop('noff', None); x.pop('nfl', None)
        if b['do'] == 'off':
            x['off'] = 1; unrate(x['sk'])
            for q in query('PT'):
                if q.get('u') == x['sk']: q['off'] = 1; T.put_item(Item=q)
        T.put_item(Item=x); return out(200, {'ok': 1})
    if b.get('callkey'): return out(200, {'key': call_key()})
    if b.get('hid'):
        k = {'pk': 'HID', 'sk': text(b['hid'], 40)}
        if not k['sk'] or b.get('do') not in ('off', 'on'): raise Bad('hid')
        T.put_item(Item=k) if b['do'] == 'off' else T.delete_item(Key=k); return out(200, {'ok': 1})
    if b.get('callset'):
        if not isinstance(b['callset'], dict): raise Bad('call')
        return put_call({k: v for k, v in b['callset'].items() if k in ('n', 'st', 'area', 'p', 'car', 'what', 'need', 'pri')}, 'admin')
    if b.get('talk'):                                  # one message on a call: away, or shown again after someone reported it
        n, i = str(b['talk'])[:7], text(b.get('m'), 20); k = {'pk': 'TALK#' + n, 'sk': i}; x = T.get_item(Key=k).get('Item')
        if not x or b.get('do') not in ('no', 'ok'): return out(404, {'error': 'gone'})
        if b['do'] == 'no': T.delete_item(Key=k)
        else: x.pop('off', None); x['ok'] = 1; T.put_item(Item=x)
        return out(200, {'ok': 1})
    if b.get('call'): talk_clear(str(b['call'])[:7]); T.delete_item(Key={'pk': 'CALL', 'sk': str(b['call'])[:7]}); return out(200, {'ok': 1})
    if b.get('pass'):                                  # one "I drove here": shown, or gone
        k, w = {'pk': 'PASS', 'sk': text(b['pass'], 60)}, text(b.get('w'), 12); x = T.get_item(Key=k).get('Item')
        if not x or w not in x['v'] or b.get('do') not in ('ok', 'no'): return out(404, {'error': 'gone'})
        n = {'#v': 'v', '#w': w}
        if b['do'] == 'ok':
            T.update_item(Key=k, UpdateExpression='SET #v.#w.#a = :o', ExpressionAttributeNames={**n, '#a': 'a'}, ExpressionAttributeValues={':o': 1}); P = T.get_item(Key=k).get('Item') or {}
            quiet(lambda: tell_user(lambda i: (r := rater('pass:' + k['sk'], i)) != w and (P['v'].get(r) or {}).get('a'), 'עוד רכב עבר אחריכם', P['name'], './#news'))
        else: T.update_item(Key=k, UpdateExpression='REMOVE #v.#w', ExpressionAttributeNames=n)
        return out(200, {'ok': 1})
    if b.get('rep') and b.get('do') == 'ok':
        x = T.get_item(Key={'pk': 'REP', 'sk': text(b['rep'], 10)}).get('Item')
        if not x: return out(404, {'error': 'gone'})
        x['yes'] = 1; x['ttl'] = max(int(x['t']) + rep_life(x['k'], x.get('fx')), int(time.time()) + (rep_life(x['k'], x.get('fx')) if REP_D[x['k']] >= 7 else 0)); T.put_item(Item=x); return out(200, {'ok': 1})
    if b.get('rep') and b.get('do') in ('fx', 'unfx'):   # the administrator knows that it is there for good, or that it is not
        x = T.get_item(Key={'pk': 'REP', 'sk': text(b['rep'], 10)}).get('Item')
        if not x or x['k'] not in REP_FX: return out(404, {'error': 'gone'})
        if b['do'] == 'fx': x['fx'] = 1
        else: x.pop('fx', None)
        x['ttl'] = int(time.time()) + rep_life(x['k'], x.get('fx')); T.put_item(Item=x); return out(200, {'ok': 1})
    if b.get('rep') and b.get('cm'):
        x = T.get_item(Key={'pk': 'REP', 'sk': text(b['rep'], 10)}).get('Item'); L = list((x or {}).get('cm') or [])
        if not any(c['i'] == b['cm'] for c in L) or b.get('do') not in ('say', 'no'): return out(404, {'error': 'gone'})
        x['cm'] = [{**c, 'ok': 1} if c['i'] == b['cm'] else c for c in L] if b['do'] == 'say' else [c for c in L if c['i'] != b['cm']]; T.put_item(Item=x); return out(200, {'ok': 1})
    if b.get('ride'): T.delete_item(Key={'pk': 'RIDES', 'sk': text(b['ride'], 24)}); return out(200, {'ok': 1})
    if b.get('rep'): T.delete_item(Key={'pk': 'REP', 'sk': text(b['rep'], 10)}); return out(200, {'ok': 1})
    if b.get('go'):                                    # a trip that asks for the board
        g = T.get_item(Key={'pk': 'GO', 'sk': text(b['go'], 10)}).get('Item'); t = g and get_trip(g['trip'])
        if not t or b.get('do') not in ('ok', 'no'): return out(404, {'error': 'gone'})
        t['board'] = b['do']; T.put_item(Item=t); return out(200, {'ok': 1})
    if b.get('pt'): return admin_media(b)
    sk, to = b.get('id'), b.get('to')
    if not isinstance(sk, str) or not re.fullmatch(r'\d{8}-[0-9a-f]{16}', sk) or to not in ('ok', 'no', 'new') or b.get('from') not in ('ok', 'no', 'new') or to == b['from']: raise Bad('move')
    it = T.get_item(Key={'pk': 'FIX#' + b['from'], 'sk': sk}).get('Item')
    if not it: return out(404, {'error': 'gone'})
    it.update(pk='FIX#' + to, m=now().strftime('%Y-%m')); it.pop('show', None)
    if to == 'ok':
        it['show'] = text(b.get('show'), 300); it.pop('ttl', None)
    else: it['ttl'] = int(time.time()) + 365 * 86400
    T.put_item(Item=it); T.delete_item(Key={'pk': 'FIX#' + b['from'], 'sk': sk}); return out(200, {'ok': 1})

def week_mail():                                       # Sunday morning: the week in a few numbers, what waits, and a fresh link to the management page
    C, t = query('COUNT', ScanIndexForward=False, Limit=15)[:15], now().date(); s = lambda e, a, z: sum(int(x.get(e, 0)) for x in C if a <= (t - datetime.date.fromisoformat(x['sk'])).days <= z)
    line = lambda n, e: f'{n}: {s(e, 1, 7)} (בשבוע שלפני: {s(e, 8, 14)})'; U = query('USR'); wait = len(query('FIX#new')) + sum(1 for x in query('PT') if not x.get('off') and (not (x.get('yes') or x.get('trip')) or any(f['st'] == 'new' for f in (x.get('med') or {}).values()))) + sum(1 for x in query('PASS') for v in x['v'].values() if not v.get('a')) + sum(1 for x in query('REP') if x['ttl'] > time.time() and (not x.get('yes') or any(not c.get('ok') for c in x.get('cm') or [])))
    a7 = (t - datetime.timedelta(days=7)).isoformat(); R = [x for x in query('RIDE', ScanIndexForward=False, Limit=2000) if a7 <= x['sk'][:10] < t.isoformat()]; km = sum(int(x['km']) for x in R); g = lambda k: sum(int(x[k]) for x in R)
    rd = f'\n\nאיך עבד הניווט: {len(R)} נסיעות, {km} ק"מ. ירדו מהמסלול {g("off")} פעמים, מתוכן {g("miss")} מיד אחרי פנייה. חישובים מחדש: {g("re")}. ק"מ בדרכים שלא במפה: {round(g("wild") / 1000, 1)}. אובדן מיקום: {g("gap")}. נסיעות שנשלחו לבדיקה: {sum(1 for x in query("RIDES") if x["sk"][:8] >= a7.replace("-", ""))}.' if R else ''
    SNS.publish(TopicArn=TOPIC, Subject='Masei: your week in numbers', Message='מסעי, שבעת הימים האחרונים:\n\n' + '\n'.join([line('טלפונים חדשים', 'new'), line('פתיחות (טלפון ביום)', 'open'), line('נסיעות', 'drive'), line('קבוצות שנפתחו', 'grp'), line('הצטרפו לקבוצה', 'join'), line('נסעו בלי מסלול', 'free'), line('ראו עצירה אפשרית', 'stop'), line('נסעו לעצירה', 'stopgo'), line('פתחו "מה חדש באזור"', 'news'), line('תמונות שנשלחו', 'pic'), line('לחצו על חילוץ', 'sos')]) + f'\nנרשמים עד היום: {len(U)}\nמחכים לאישור שלך: {wait}{rd}\n\nהדשבורד והאישורים:\n{link()}\n\nהקישור אישי ותקף 30 יום. לא מעבירים אותו הלאה.'); return {'ok': 1}
def handler(ev, ctx):
    try:
        if ev.get('masei') == 'seed': return seed()
        if ev.get('masei') == 'down':                  # the outside watch (.github/workflows/watch.yml) found something wrong: one mail in six hours at most
            t = int(time.time())
            try: T.put_item(Item={'pk': 'CAP', 'sk': 'down', 'at': t}, ConditionExpression='attribute_not_exists(pk) OR #a < :x', ExpressionAttributeNames={'#a': 'at'}, ExpressionAttributeValues={':x': t - 6 * 3600})
            except ClientError as e:
                if e.response['Error']['Code'] == 'ConditionalCheckFailedException': return {'ok': 0}
                raise
            SNS.publish(TopicArn=TOPIC, Subject='Masei: something is down', Message='הבדיקה האוטומטית של מסעי נכשלה שלוש פעמים ברצף:\n\n' + str(ev.get('what', ''))[:600] + '\n\nהכתובת: ' + SITE); return {'ok': 1}
        if ev.get('masei') == 'week': return week_mail()
        if ev.get('masei') == 'tick': return push_tick()
        if ev.get('masei') == 'link': SNS.publish(TopicArn=TOPIC, Subject='Masei: your approval page', Message='דף האישור של מסעי:\n' + link() + '\n\nהקישור אישי ותקף 30 יום. לא מעבירים אותו הלאה.'); return {'ok': 1}
        method, path = ev['requestContext']['http']['method'], ev.get('rawPath', '')
        raw = ev.get('body') or ''
        if ev.get('isBase64Encoded'): raw = base64.b64decode(raw).decode('utf-8')
        if len(raw) > (4500000 if path == '/keep' else 20000 if path == '/trip' else 9000 if path == '/grp' else 6000): raise Bad('long')
        b = json.loads(raw) if raw else {}
        if not isinstance(b, dict): raise Bad('body')
        if path == '/data' and method == 'GET': return get_data()
        if path == '/warn' and method == 'GET': return get_warn()
        if method == 'GET' and path.startswith('/m/'): return get_media(path)
        if path == '/trip' and method == 'GET': return read_trip(ev)
        if path == '/go' and method == 'GET': return read_go(ev)
        if path == '/admin': return admin(ev, method, b)
        if path == '/call': return post_call(ev, b) if method == 'POST' else get_events(ev)
        if path == '/live': return post_live(b) if method == 'POST' else read_live(ev)
        if path == '/heart': return post_heart(b) if method == 'POST' else read_heart(ev)
        f = {'/talk': post_talk, '/job': post_job, '/fix': post_fix, '/time': post_time, '/count': post_count, '/pt': post_pt, '/trip': post_trip, '/trip/me': post_me, '/trip/pub': post_pub, '/rep': post_rep, '/reg': post_reg, '/pt/flag': post_flag, '/rate': post_rate, '/pass': post_pass, '/ride': post_ride, '/near': post_near, '/grp': post_grp, '/keep': post_keep, '/push': post_push}.get(path)
        return f(b) if f and method == 'POST' else out(404, {'error': 'path'})
    except Bad as e: return out(429 if str(e) == 'busy' else 400, {'error': str(e)})
    except (ValueError, UnicodeDecodeError, RecursionError): return out(400, {'error': 'json'})
    except Exception as e:
        print('ERROR', type(e).__name__, getattr(e, 'response', {}).get('Error', {}).get('Code', ''))   # never the content of a request
        return out(500, {'error': 'server'})
