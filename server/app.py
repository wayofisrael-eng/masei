"""Masei server: suggestions of corrections, drive times by vehicle, anonymous daily counts. Standard library and boto3 only.
What is kept, and nothing else: see README.md in this folder. Addresses of devices are neither kept nor written to a log."""
import base64, datetime, hashlib, hmac, json, os, re, secrets, time
from decimal import Decimal
from zoneinfo import ZoneInfo
import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

T = boto3.resource('dynamodb').Table(os.environ['TABLE'])
SNS, TOPIC, SITE = boto3.client('sns'), os.environ['TOPIC'], os.environ['SITE']
KM = json.load(open(os.path.join(os.path.dirname(__file__), 'routes_km.json')))
KINDS, VEH, EVENTS = 5, ('3', '4', '5'), ('open', 'drive', 'listen')
DAY_CAP = {'fix': 200, 'time': 500}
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
def notify():                                          # at most one mail in six hours, and nothing that a user wrote is in it
    t = int(time.time())
    try: T.put_item(Item={'pk': 'CAP', 'sk': 'mail', 'at': t}, ConditionExpression='attribute_not_exists(pk) OR #a < :x', ExpressionAttributeNames={'#a': 'at'}, ExpressionAttributeValues={':x': t - 6 * 3600})
    except ClientError as e:
        if e.response['Error']['Code'] == 'ConditionalCheckFailedException': return
        raise
    SNS.publish(TopicArn=TOPIC, Subject='Masei: new correction suggestions', Message='יש הצעות תיקון חדשות במסעי, והן מחכות לאישור שלך.\n\nדף האישור:\n' + link() + '\n\nהקישור אישי ותקף 30 יום. לא מעבירים אותו הלאה.\nשום תיקון לא מוצג למשתמשים לפני אישור.')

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
    bump('COUNT', now().strftime('%Y-%m-%d'), b['e']); return out(200, {'ok': 1})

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
def get_data():
    notes = [{'rid': n.get('rid', ''), 'name': n['name'], 'p': n.get('p'), 't': n['show'], 'm': n['m']} for n in query('FIX#ok') if n.get('show')]
    return out(200, {'times': times(), 'notes': notes[-2000:]}, 'public, max-age=900')

# ---- the approval page
def admin(ev, method, b):
    if not is_admin(ev): return out(403, {'error': 'key'})
    if method == 'GET':
        f = lambda s: [{k: v for k, v in x.items() if k not in ('pk', 'ttl')} for x in reversed(query('FIX#' + s))][:300]
        return out(200, {'new': f('new'), 'ok': f('ok')[:50], 'no': f('no')[:50], 'count': query('COUNT', ScanIndexForward=False, Limit=31)[:31], 'times': times(), 'drives': len(query('TIME'))})
    sk, to = b.get('id'), b.get('to')
    if not isinstance(sk, str) or not re.fullmatch(r'\d{8}-[0-9a-f]{16}', sk) or to not in ('ok', 'no', 'new') or b.get('from') not in ('ok', 'no', 'new') or to == b['from']: raise Bad('move')
    it = T.get_item(Key={'pk': 'FIX#' + b['from'], 'sk': sk}).get('Item')
    if not it: return out(404, {'error': 'gone'})
    it.update(pk='FIX#' + to, m=now().strftime('%Y-%m')); it.pop('show', None)
    if to == 'ok':
        it['show'] = text(b.get('show'), 300); it.pop('ttl', None)
    else: it['ttl'] = int(time.time()) + 365 * 86400
    T.put_item(Item=it); T.delete_item(Key={'pk': 'FIX#' + b['from'], 'sk': sk}); return out(200, {'ok': 1})

def handler(ev, ctx):
    try:
        if ev.get('masei') == 'link': SNS.publish(TopicArn=TOPIC, Subject='Masei: your approval page', Message='דף האישור של מסעי:\n' + link() + '\n\nהקישור אישי ותקף 30 יום. לא מעבירים אותו הלאה.'); return {'ok': 1}
        method, path = ev['requestContext']['http']['method'], ev.get('rawPath', '')
        raw = ev.get('body') or ''
        if ev.get('isBase64Encoded'): raw = base64.b64decode(raw).decode('utf-8')
        if len(raw) > 6000: raise Bad('long')
        b = json.loads(raw) if raw else {}
        if not isinstance(b, dict): raise Bad('body')
        if path == '/data' and method == 'GET': return get_data()
        if path == '/admin': return admin(ev, method, b)
        f = {'/fix': post_fix, '/time': post_time, '/count': post_count}.get(path)
        return f(b) if f and method == 'POST' else out(404, {'error': 'path'})
    except Bad as e: return out(429 if str(e) == 'busy' else 400, {'error': str(e)})
    except (ValueError, UnicodeDecodeError, RecursionError): return out(400, {'error': 'json'})
    except Exception as e:
        print('ERROR', type(e).__name__, getattr(e, 'response', {}).get('Error', {}).get('Code', ''))   # never the content of a request
        return out(500, {'error': 'server'})
