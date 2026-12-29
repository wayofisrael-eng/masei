"""Shem Tov, knocks on a phone: a friend answered, or the lesson is about to begin. A phone gets them only after its owner asked, room by room.
A knock is empty. The phone wakes, reads the sealed state of the room with the key that only it has, and writes the words itself.
So neither this server nor Google, Apple or Mozilla sees a name or a word. What is kept here: the address for knocking, and the hours of the lessons."""
import base64, concurrent.futures, hashlib, hmac, json, re, secrets, time, urllib.error, urllib.parse, urllib.request
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

# ---- the signature that push services ask for (ES256 on P-256), without a library
P = 2**256 - 2**224 + 2**192 + 2**96 - 1
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296, 0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)
def dbl(p):
    x, y, z = p
    if not y or not z: return 0, 1, 0
    s, m = 4 * x * y * y % P, 3 * (x - z * z) * (x + z * z) % P
    u = (m * m - 2 * s) % P; return u, (m * (s - u) - 8 * y**4) % P, 2 * y * z % P
def plus(p, q):
    if not p[2]: return q
    if not q[2]: return p
    a, b = p[2] * p[2] % P, q[2] * q[2] % P; u, v, s, t = p[0] * b % P, q[0] * a % P, p[1] * b * q[2] % P, q[1] * a * p[2] % P
    if u == v: return dbl(p) if s == t else (0, 1, 0)
    h, r = (v - u) % P, (t - s) % P; h2 = h * h % P; h3 = h * h2 % P; x = (r * r - h3 - 2 * u * h2) % P
    return x, (r * (u * h2 - x) - s * h3) % P, h * p[2] * q[2] % P
def mul(k, g=G):
    r, q = (0, 1, 0), (*g, 1)
    for i in range(255, -1, -1):
        r = dbl(r); t = plus(r, q)
        if k >> i & 1: r = t
    i = pow(r[2], -1, P); return r[0] * i * i % P, r[1] * i * i * i % P
b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b'=').decode()
def sign(d, msg):
    h = hashlib.sha256(msg).digest(); e = int.from_bytes(h, 'big')
    while True:
        k = int.from_bytes(hmac.new(d.to_bytes(32, 'big'), h + secrets.token_bytes(32), hashlib.sha512).digest(), 'big') % N
        if not k: continue
        r = mul(k)[0] % N; s = pow(k, -1, N) * (e + r * d) % N
        if r and s: return r.to_bytes(32, 'big') + s.to_bytes(32, 'big')

T = None                                       # the table, given by app.py
KEYS, JWT = {}, {}
def keys():                                    # made here once, on the first need. It never leaves the table and this function
    if not KEYS:
        i = T.get_item(Key={'pk': 'KEY', 'sk': 'push'}, ConsistentRead=True).get('Item')
        if not i:
            i = {'pk': 'KEY', 'sk': 'push', 'd': '%064x' % (secrets.randbelow(N - 1) + 1)}
            try: T.put_item(Item=i, ConditionExpression='attribute_not_exists(pk)')
            except ClientError as e:
                if e.response['Error']['Code'] != 'ConditionalCheckFailedException': raise
                i = T.get_item(Key={'pk': 'KEY', 'sk': 'push'}, ConsistentRead=True)['Item']
        d = int(i['d'], 16); x, y = mul(d); KEYS.update(d=d, k=b64(b'\4' + x.to_bytes(32, 'big') + y.to_bytes(32, 'big')))
    return KEYS
def ticket(o):
    now = int(time.time())
    if o not in JWT or JWT[o][1] < now + 3600:
        k = keys(); m = b64(b'{"typ":"JWT","alg":"ES256"}') + '.' + b64(json.dumps({'aud': o, 'exp': now + 43200, 'sub': 'mailto:wayofisrael@gmail.com'}).encode())
        JWT[o] = (m + '.' + b64(sign(k['d'], m.encode())), now + 43200)
    return 'vapid t=%s, k=%s' % (JWT[o][0], keys()['k'])

# only the push services of the browsers: this server never turns to an address that somebody made up
HOSTS = re.compile(r'fcm\.googleapis\.com|updates\.push\.services\.mozilla\.com|([a-z0-9-]+\.)+push\.apple\.com|([a-z0-9-]+\.)+notify\.windows\.com')
def good(e):
    if not isinstance(e, str) or not 20 < len(e) < 1000 or not re.fullmatch(r'[!-~]+', e): return False
    try: u = urllib.parse.urlsplit(e); return u.scheme == 'https' and bool(HOSTS.fullmatch(u.netloc)) and not u.fragment
    except ValueError: return False
class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None
WEB = urllib.request.build_opener(Stay)
def post(e, ttl):                              # a push service that was busy, or a line that fell: up to three times. A refusal is final
    end = time.monotonic() + 6                 # the function itself lives ten seconds
    for n in range(3):
        s = once(e, ttl, max(1, min(3, end - time.monotonic())))
        if s and s != 429 and s < 500 or n == 2 or time.monotonic() + .4 + n > end - 1: break
        time.sleep(.4 + n)
    return s
def once(e, ttl, wait=3):
    u = urllib.parse.urlsplit(e); q = urllib.request.Request(e, data=b'', method='POST', headers={'TTL': str(ttl), 'Urgency': 'high', 'Authorization': ticket('https://' + u.netloc), 'Content-Length': '0'})
    try:
        with WEB.open(q, timeout=wait) as r: return r.status
    except urllib.error.HTTPError as x: return x.code
    except Exception: return 0
def mark(e): return hashlib.sha256(e.encode()).hexdigest()[:20]

def subs(rid): return T.query(KeyConditionExpression=Key('pk').eq('R#' + rid) & Key('sk').begins_with('W#'), ConsistentRead=True)['Items']
def knock(rid, ttl, skip=''):
    L = [x for x in subs(rid) if x['sk'][2:] != skip]
    if not L: return 0
    ticket('https://' + urllib.parse.urlsplit(L[0]['e']).netloc)
    with concurrent.futures.ThreadPoolExecutor(5) as X: S = list(X.map(lambda x: post(x['e'], ttl), L))
    for x, s in zip(L, S):
        if s in (404, 410): T.delete_item(Key={'pk': x['pk'], 'sk': x['sk']})       # the owner closed it on the phone
        elif not 200 <= s < 300: print('ERROR push', s)
    return sum(200 <= s < 300 for s in S)

# ---- the hours of the lessons of a room. In DUE there is only the nearest one of each room
def due(rid, at, now):
    old = T.get_item(Key={'pk': 'R#' + rid, 'sk': 'T'}, ConsistentRead=True).get('Item') or {}
    at = sorted({t for t in at if t > now}); nxt = at[0] if at else 0
    if old.get('due') and int(old['due']) != nxt: T.delete_item(Key={'pk': 'DUE', 'sk': '%010d#%s' % (int(old['due']), rid)})
    if not nxt: old and T.delete_item(Key={'pk': 'R#' + rid, 'sk': 'T'}); return
    T.put_item(Item={'pk': 'R#' + rid, 'sk': 'T', 'at': at, 'due': nxt, 'ttl': at[-1] + 86400})
    T.put_item(Item={'pk': 'DUE', 'sk': '%010d#%s' % (nxt, rid), 'ttl': nxt + 86400})
def tick(now=None):
    now = now or int(time.time()); n = 0
    for x in T.query(KeyConditionExpression=Key('pk').eq('DUE') & Key('sk').lt('%010d' % (now + 1)), ConsistentRead=True, Limit=40)['Items']:
        t, rid = x['sk'].split('#', 1)
        try: T.delete_item(Key={'pk': 'DUE', 'sk': x['sk']}, ConditionExpression='attribute_exists(pk)')          # one of two runs takes it
        except ClientError as e:
            if e.response['Error']['Code'] != 'ConditionalCheckFailedException': raise
            continue
        i = T.get_item(Key={'pk': 'R#' + rid, 'sk': 'T'}, ConsistentRead=True).get('Item')
        if not i or int(i['due']) != int(t): continue
        due(rid, [int(y) for y in i['at'] if int(y) > int(t)], now)
        if now - int(t) < 900: n += knock(rid, 900)                                       # too late is worse than nothing
    return n
def wipe(rid, now):
    due(rid, [], now)
    for x in subs(rid): T.delete_item(Key={'pk': x['pk'], 'sk': x['sk']})
