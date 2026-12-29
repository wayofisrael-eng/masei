"""Shem Tov, the study room: passes sealed notes between the phones of one room until they are connected directly.
The key of a room is in the part of the link after #, which never reaches a server. Everything a phone sends is encrypted with it,
so what is kept here cannot be read here: not names, not chat, not notes. No network address is kept or logged.
Reminders are in push.py: only for a phone that asked for them."""
import base64, datetime, hmac, json, os, re, secrets, time
from zoneinfo import ZoneInfo
import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
import push

T = boto3.resource('dynamodb').Table(os.environ['TABLE']); push.T = T
SNS = boto3.client('sns')
IL = ZoneInfo('Asia/Jerusalem')
MAX_PEERS, ALIVE, KEEP = 5, 45, 45 * 86400        # people in a room (the first five), seconds until a silent phone counts as gone, how long an unused room is kept
CAPS = {'rooms': 1500, 'kb': 1_500_000, 'say': 300, 'sig': 20000, 'push': 20000, 'test': 500}           # for one day, all rooms together
SIG = re.compile(r'(?:g[1-3][0-4]|r[1-3]|i[0-2]|s0|t\d{1,2})|c[01]|p0|n[01]|q0|f0|a0|l[0-5]')       # what is counted: a step reached, easy or hard, kind of invitation, a book finished, a story finished, a direct line or not, ״now?״ asked and answered
ID, AUTH, PID, SEAL = (re.compile(p) for p in (r'[A-Za-z0-9_-]{14}', r'[A-Za-z0-9_-]{22}', r'[A-Za-z0-9_-]{8,16}', r'[A-Za-z0-9_-]+'))

class Bad(Exception):
    def __init__(self, what, code=400): super().__init__(what); self.code = code
def out(code, body):
    return {'statusCode': code, 'headers': {'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'x-content-type-options': 'nosniff'}, 'body': json.dumps(body, default=int)}
def day(): return datetime.datetime.now(IL).strftime('%Y-%m-%d')
def add(pk, sk, field, n=1, ttl=None):
    e, v, names = 'ADD #f :n', {':n': n}, {'#f': field}
    if ttl: e += ' SET #t = :t'; v[':t'] = ttl; names['#t'] = 'ttl'
    return int(T.update_item(Key={'pk': pk, 'sk': sk}, UpdateExpression=e, ExpressionAttributeNames=names, ExpressionAttributeValues=v, ReturnValues='UPDATED_NEW')['Attributes'][field])
def cap(kind, n=1):
    if add('CAP', day(), kind, n, int(time.time()) + 3 * 86400) > CAPS[kind]: raise Bad('busy', 429)
def field(b, k, rx):
    v = b.get(k)
    if not isinstance(v, str) or not rx.fullmatch(v): raise Bad(k)
    return v
def number(b, k, lo, hi):
    v = b.get(k, lo)
    if type(v) is not int or not lo <= v <= hi: raise Bad(k)
    return v

def room(b):
    now = int(time.time()); rid, auth, pid = field(b, 'id', ID), field(b, 'a', AUTH), field(b, 'p', PID)
    after, sv = number(b, 'after', -1, 10**9), number(b, 'sv', 0, 10**15)
    notes, snap = b.get('out') or [], b.get('snap')
    if not isinstance(notes, list) or len(notes) > 24 or any(not isinstance(x, str) or len(x) > 32000 or not SEAL.fullmatch(x) for x in notes): raise Bad('out')
    if snap is not None and (not isinstance(snap, str) or len(snap) > 60000 or not SEAL.fullmatch(snap)): raise Bad('snap')
    ttl = number(b, 'ring', 60, 14400) if b.get('ring') is not None else 0; kept = False
    pk = 'R#' + rid
    m = T.get_item(Key={'pk': pk, 'sk': 'meta'}, ConsistentRead=True).get('Item')
    if not m:
        if b.get('new') is not True: raise Bad('none', 404)
        cap('rooms'); m = {'pk': pk, 'sk': 'meta', 'a': auth, 'n': 0, 'sv': 0, 'ttl': now + KEEP}
        try: T.put_item(Item=m, ConditionExpression='attribute_not_exists(pk)')
        except ClientError as e:
            if e.response['Error']['Code'] != 'ConditionalCheckFailedException': raise
            m = T.get_item(Key={'pk': pk, 'sk': 'meta'}, ConsistentRead=True)['Item']
        add('COUNT', day(), 'rooms')
    if not hmac.compare_digest(m['a'], auth): raise Bad('key', 401)            # not 403: the site answers that with its own page

    # in one read: the notes that this phone has not seen, and who is here
    n0 = int(m['n']); lo = (after if after >= 0 else n0) + 1
    got = T.query(KeyConditionExpression=Key('pk').eq(pk) & Key('sk').between('M#%09d' % lo, 'P#~'), ConsistentRead=True)['Items']
    here = [x['sk'][2:] for x in got if x['sk'][0] == 'P' and int(x['at']) > now - ALIVE and x['sk'][2:] != pid]
    res = {'peers': here, 'sv': int(m['sv'])}
    if b.get('peek') is True: return out(200, {**res, 'snap': m.get('snap')})
    if b.get('bye') is True:
        T.put_item(Item={'pk': pk, 'sk': 'P#' + pid, 'at': 0, 'left': 1, 'ttl': now + 86400})      # a mark, not a deletion: a call that was already on its way must not bring the phone back
    else:
        if len(here) >= MAX_PEERS: raise Bad('full', 409)
        try: T.put_item(Item={'pk': pk, 'sk': 'P#' + pid, 'at': now, 'ttl': now + 86400}, ConditionExpression='attribute_not_exists(#l)', ExpressionAttributeNames={'#l': 'left'})
        except ClientError as e:
            if e.response['Error']['Code'] != 'ConditionalCheckFailedException': raise
        if here and m.get('met') != day():
            T.update_item(Key={'pk': pk, 'sk': 'meta'}, UpdateExpression='SET met = :d', ExpressionAttributeValues={':d': day()}); add('COUNT', day(), 'meets')
    if notes or snap: cap('kb', 1 + sum(map(len, notes)) // 1024 + len(snap or '') // 1024)
    if notes:
        top = add(pk, 'meta', 'n', len(notes))
        for i, x in enumerate(notes): T.put_item(Item={'pk': pk, 'sk': 'M#%09d' % (top - len(notes) + 1 + i), 'f': pid, 'b': x, 'at': now, 'ttl': now + 900})
    if snap and sv > m['sv']:
        try: T.update_item(Key={'pk': pk, 'sk': 'meta'}, UpdateExpression='SET snap = :s, sv = :v, #t = :t', ConditionExpression='sv < :v', ExpressionAttributeNames={'#t': 'ttl'}, ExpressionAttributeValues={':s': snap, ':v': sv, ':t': now + KEEP}); res['sv'] = sv; kept = True
        except ClientError as e:
            if e.response['Error']['Code'] != 'ConditionalCheckFailedException': raise
    elif int(m['ttl']) < now + KEEP - 86400: T.update_item(Key={'pk': pk, 'sk': 'meta'}, UpdateExpression='SET #t = :t', ExpressionAttributeNames={'#t': 'ttl'}, ExpressionAttributeValues={':t': now + KEEP})
    if ttl and kept:                                  # what is new is kept, so whoever asked for reminders may be told. In this same call: the phone that sent it is already on its way to WhatsApp
        try: ring(rid, b.get('e'), ttl, now)
        except Bad: pass                              # enough knocks for today; the change itself is kept
    msgs, want = [], lo                               # a number that is missing for a moment is still being written: wait for it, so that nothing is skipped
    for x in got:
        if x['sk'][0] != 'M': continue
        i = int(x['sk'][2:])
        if i != want and int(x['at']) > now - 4: break
        msgs.append([i, x['f'], x['b']]); want = i + 1
    res['n'] = max([n0 if after < 0 else after] + [x[0] for x in msgs])
    res['msgs'] = [x for x in msgs if x[1] != pid]
    if after < 0 or sv < int(m['sv']): res['snap'] = m.get('snap')
    return out(200, res)

# what learners say about the tool itself. This is for the nonprofit to read, so it is not sealed, and the page says so. No name is asked for
# once a week the nonprofit gets the counts, so that whoever keeps the tool knows what to improve: where learners stop, what is too hard, which stories are finished.
# Every Tuesday at eight in the morning, the seven days until Monday. Always the same hour: no day is left out, and it is there before somebody comes to read it
def week(d):
    mark = {'pk': 'CAP', 'sk': 'digest-' + d.strftime('%Y-%m-%d')}
    try: T.put_item(Item={**mark, 'ttl': int(time.time()) + 40 * 86400}, ConditionExpression='attribute_not_exists(pk)')
    except ClientError as e:
        if e.response['Error']['Code'] != 'ConditionalCheckFailedException': raise
        return None
    a, z = ((d - datetime.timedelta(days=n)).strftime('%Y-%m-%d') for n in (7, 1)); c = {}
    for x in T.query(KeyConditionExpression=Key('pk').eq('COUNT') & Key('sk').between(a, z))['Items']:
        for k, v in x.items():
            if k not in ('pk', 'sk', 'ttl'): c[k] = c.get(k, 0) + int(v)
    if not c: return None
    g = lambda k: c.get(k, 0)
    m = ['שם טוב, חדר הלימוד: %s עד %s' % (a, z), 'ספירות בלבד, בלי שמות ובלי תוכן.', '', 'חדרים חדשים: %d. ימים שבהם נפגשו בחדר: %d.' % (g('rooms'), g('meets'))]
    m += ['הובלה, %s: הגיעו לצעדים 1 עד 5: %s' % (n, ', '.join(str(g('g%d%d' % (l, k))) for k in range(5))) for l, n in ((1, 'אף פעם לא למדתי'), (2, 'למדתי פה ושם'), (3, 'לומדים קבוע'))]
    m += ['איך היה: קל %d, בדיוק %d, קשה %d.' % (g('r1'), g('r2'), g('r3')), 'הזמנות: למי שלא למד %d, לחבר שלומד %d, למשפחה %d.' % (g('i0'), g('i1'), g('i2'))]
    m.append('חיבור בין טלפונים: ישיר, עם אפשרות לווידאו %d. בלי חיבור ישיר, רק הודעות קוליות %d. מיקרופון או מצלמה שלא נפתחו: %d.' % (g('c0'), g('c1'), g('p0')))
    m.append('שאלו ״אפשר עכשיו?״: %d. נפגשו תוך חצי שעה: %d.' % (g('n0'), g('n1')))
    m.append('לומדים לבד, הגיעו לצעדים 1 עד 5: %s. משם פנו לחבר: %d.' % (', '.join(str(g('l%d' % k)) for k in range(5)), g('l5')))
    m.append('ענו בסתר וגילו ביחד: %d פעמים.' % g('q0'))
    m.append('שיתפו תמונת סיום: %d. נכנסו מכאן לאתר העמותה: %d.' % (g('f0'), g('a0')))
    s = sorted(((v, k) for k, v in c.items() if re.fullmatch(r't\d+', k)), reverse=True)[:8]
    if s: m.append('סיפורים שהושלמו (מספר הסיפור ברשימה): ' + ', '.join('%d: %d' % (int(k[1:]) + 1, v) for v, k in s))
    m = '\n'.join(m)
    try: SNS.publish(TopicArn=os.environ['TOPIC'], Subject='Shem Tov: the week in numbers', Message=m)
    except ClientError: print('ERROR mail'); T.delete_item(Key=mark); return None                # the next look tries again
    return m

def say(b):
    if 'e' in b:
        if not isinstance(b['e'], str) or not SIG.fullmatch(b['e']): raise Bad('e')
        cap('sig'); add('COUNT', day(), b['e'])
        return out(200, {'ok': 1})
    r, x = number(b, 'r', 0, 3), b.get('x')
    if not isinstance(x, str) or len(x) > 600 or (not r and not x.strip()): raise Bad('say')
    x, w = (re.sub(r'[\x00-\x1f\x7f\u200e\u200f\u202a-\u202e\u2066-\u2069]', ' ', str(v or ''))[:n].strip() for v, n in ((x, 600), (b.get('w'), 80)))
    cap('say'); add('COUNT', day(), 'say')
    T.put_item(Item={'pk': 'SAY', 'sk': day() + '-' + secrets.token_hex(6), 'r': r, 'x': x, 'w': w, 'ttl': int(time.time()) + 365 * 86400})
    if x and add('CAP', day(), 'mail', 1, int(time.time()) + 3 * 86400) <= 20:
        try: SNS.publish(TopicArn=os.environ['TOPIC'], Subject='Shem Tov: a word from a learner', Message='מישהו שלמד בחדר של ״שם טוב״ כתב מה כדאי לשפר.\nאיך היה: %s\n\n%s\n\n(%s. זה טקסט של משתמש, בלי שם.)' % (['לא סומן', 'קל', 'בדיוק', 'קשה'][r], x, w))
        except ClientError: print('ERROR mail')
    return out(200, {'ok': 1})

def ring(rid, e, ttl, now):                                      # ttl: for how many seconds it is worth telling. ״Now?״ is not worth much after half an hour
    if add('CAP', day(), 'ring-' + rid, 1, now + 3 * 86400) > 60: raise Bad('busy', 429)
    cap('push'); return push.knock(rid, ttl, push.mark(e) if isinstance(e, str) else '')

def bell(b):
    if b.get('k') is True: return out(200, {'k': push.keys()['k']})
    now = int(time.time()); e = b.get('e')
    if e is not None and not push.good(e): raise Bad('e')
    if b.get('test') is True:                                    # to the phone that asks, so that its owner sees that it works
        if e is None: raise Bad('e')
        if add('CAP', day(), 'test-' + push.mark(e), 1, now + 3 * 86400) > 10: raise Bad('busy', 429)
        cap('test'); s = push.post(e, 300); return out(200, {'ok': int(200 <= s < 300), 's': s})
    rid, auth = field(b, 'id', ID), field(b, 'a', AUTH); pk = 'R#' + rid
    m = T.get_item(Key={'pk': pk, 'sk': 'meta'}, ConsistentRead=True).get('Item')
    if not m: raise Bad('none', 404)
    if not hmac.compare_digest(m['a'], auth): raise Bad('key', 401)
    if b.get('wipe') is True: push.wipe(rid, now); return out(200, {'ok': 1})
    at = b.get('at')
    if at is not None and (not isinstance(at, list) or len(at) > 60 or any(type(t) is not int or not now - 90 * 86400 < t < now + 800 * 86400 for t in at)): raise Bad('at')
    if e and b.get('on') is not None:
        w = {'pk': pk, 'sk': 'W#' + push.mark(e)}
        if b['on'] is True:
            L = push.subs(rid)
            if len(L) >= 10 and w['sk'] not in [x['sk'] for x in L]: raise Bad('full', 409)
            cap('push'); T.put_item(Item={**w, 'e': e, 'ttl': now + KEEP})
        else:
            T.delete_item(Key=w)
            if not push.subs(rid): push.due(rid, [], now)
    # the hours are kept only while somebody in the room wants a reminder
    if at is not None and push.subs(rid): cap('push'); push.due(rid, at, now)
    return out(200, {'ok': 1, 'n': ring(rid, e, 14400, now) if b.get('ring') is True else 0})      # a page that was opened before 29.12.2026 still knocks from here

def clock(d=None):                                               # once a minute
    d = d or datetime.datetime.now(IL); n = push.tick()
    if d.weekday() == 1 and d.hour >= 8 and d.minute % 10 == 0: week(d)       # from eight on, until it went out: a server that slept at eight sends it later
    return n

def handler(ev, ctx):
    if ev.get('source') == 'aws.events' and 'rawPath' not in ev: return clock()
    try:
        raw = ev.get('body') or ''
        if ev.get('isBase64Encoded'): raw = base64.b64decode(raw).decode('utf-8')
        if len(raw) > 200_000: raise Bad('long')
        b = json.loads(raw)
        if not isinstance(b, dict): raise Bad('body')
        return {'/api/say': say, '/api/push': bell}.get(ev.get('rawPath'), room)(b)
    except Bad as e: return out(e.code, {'error': str(e)})
    except (ValueError, UnicodeDecodeError, RecursionError): return out(400, {'error': 'json'})
    except Exception as e:
        print('ERROR', type(e).__name__, getattr(e, 'response', {}).get('Error', {}).get('Code', ''))   # never the content of a request
        return out(500, {'error': 'server'})
