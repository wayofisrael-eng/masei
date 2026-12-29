"""python3 shemtov/api/test_api.py  - the room server against a played AWS"""
import os, sys, json, time
os.environ.update(AWS_DEFAULT_REGION='il-central-1', AWS_ACCESS_KEY_ID='x', AWS_SECRET_ACCESS_KEY='x', TABLE='masei-room', TOPIC='t')
from moto import mock_aws
import boto3
bad = []
def ok(n, c, x=''):
    if not c: bad.append(n)
    print('PASS' if c else 'FAIL', n, '' if c else x)
with mock_aws():
    db = boto3.client('dynamodb')
    db.create_table(TableName='masei-room', BillingMode='PAY_PER_REQUEST', AttributeDefinitions=[{'AttributeName': a, 'AttributeType': 'S'} for a in ('pk', 'sk')], KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}])
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import app
    R, A = 'r' * 14, 'k' * 22
    def call(p='phone_aa', **k):
        body = k.pop('raw', None) or json.dumps({'id': R, 'a': A, 'p': p, **k})
        r = app.handler({'requestContext': {'http': {'method': 'POST', 'sourceIp': '9.9.9.9'}}, 'body': body}, None); return r['statusCode'], json.loads(r['body'])
    ok('a room that was not opened', call() == (404, {'error': 'none'}))
    ok('peeking does not open one', call(peek=True)[0] == 404)
    s, a = call(new=True, after=-1); ok('opened, alone', s == 200 and a['peers'] == [] and a['n'] == 0 and a['msgs'] == [], a)
    ok('another key does not enter', call('phone_xx', a='z' * 22) == (401, {'error': 'key'}))
    ok('peek: who is here, without entering', call('phone_bb', peek=True)[1]['peers'] == ['phone_aa'] and call(after=0)[1]['peers'] == [])
    s, b = call('phone_bb', after=-1); ok('the friend sees the first', b['peers'] == ['phone_aa'], b)
    call('phone_bb', after=0, out=['one', 'two']); s, a = call(after=0)
    ok('notes arrive in order, with who sent them', a['msgs'] == [[1, 'phone_bb', 'one'], [2, 'phone_bb', 'two']] and a['n'] == 2, a)
    ok('once only', call(after=2)[1]['msgs'] == []); ok('not back to the sender', call('phone_bb', after=0)[1]['msgs'] == [] and call('phone_bb', after=0)[1]['n'] == 2)
    s, a = call(after=2, out=['three']); ok('sending does not skip what came in between', a['n'] == 2, a); call('phone_bb', after=2, out=['four'])
    a = call(after=2)[1]; ok('own note is passed over', [x[2] for x in a['msgs']] == ['four'] and a['n'] == 4, a)
    call(after=4, snap='state1', sv=100); call('phone_bb', after=4, snap='older', sv=50)
    ok('the newest state stays', call('phone_cc', peek=True)[1] == {'peers': ['phone_aa', 'phone_bb'], 'sv': 100, 'snap': 'state1'} )
    ok('state is sent only to who lacks it', 'snap' not in call(after=4, sv=100)[1] and call('phone_bb', after=4, sv=50)[1]['snap'] == 'state1')
    ok('a late friend starts from now, with the state', (lambda c: c['msgs'] == [] and c['n'] == 4 and c['snap'] == 'state1')(call('phone_cc', after=-1)[1]))
    call('phone_dd', after=-1); ok('a fifth person enters', call('phone_e5', after=-1)[0] == 200); ok('a sixth does not', call('phone_ee', after=-1) == (409, {'error': 'full'}))
    call('phone_dd', bye=True, after=4); ok('leaving frees the place', call('phone_ee', after=-1)[0] == 200 and 'phone_dd' not in call(after=4)[1]['peers'])
    call('phone_dd', after=4); ok('a late call does not bring back who left', 'phone_dd' not in call(after=4)[1]['peers'])
    app.add('R#' + R, 'meta', 'n'); call('phone_bb', after=4, out=['six']); ok('a note that is still being written is waited for', call(after=4)[1]['msgs'] == [] and call(after=4)[1]['n'] == 4)
    boto3.resource('dynamodb').Table('masei-room').put_item(Item={'pk': 'R#' + R, 'sk': 'M#000000005', 'f': 'phone_bb', 'b': 'five', 'at': int(time.time())}); ok('and then both arrive', [x[2] for x in call(after=4)[1]['msgs']] == ['five', 'six'])
    app.ALIVE = -5; ok('a silent phone is gone', call(after=4)[1]['peers'] == []); app.ALIVE = 45
    for n, k in [('room id', {'id': 'x/../y'}), ('phone', {'p': 'é' * 9}), ('note type', {'out': [1]}), ('note with other characters', {'out': ['<b>']}), ('too many', {'out': ['a'] * 25}), ('a long note', {'out': ['a' * 32001]}), ('after', {'after': '3'}), ('bool after', {'after': True}), ('state', {'snap': 'a' * 60001})]: ok('refused: ' + n, call(**{'after': 0, **k})[0] == 400, call(**{'after': 0, **k}))
    mails = []; app.SNS = type('S', (), {'publish': staticmethod(lambda **k: mails.append(k))})
    def tell(**k): r = app.handler({'rawPath': '/api/say', 'body': json.dumps(k)}, None); return r['statusCode']
    ok('a word from a learner is kept and mailed', tell(r=2, x='אותיות\u202e גדולות', w='390px') == 200 and len(mails) == 1 and 'אותיות  גדולות' in mails[0]['Message'], mails)
    ok('only a mark: kept, no mail', tell(r=1, x='') == 200 and len(mails) == 1); ok('refused: nothing, too long, not a mark', [tell(**k) for k in ({'x': ' '}, {'x': 'a' * 601}, {'r': 9, 'x': 'a'}, {'r': 1})] == [400] * 4)
    ok('a step is counted, with nothing about the learner', [tell(e=x) for x in ('g10', 'r3', 't12', 'i0', 'c0', 'c1', 'p0', 'n0', 'n1')] == [200] * 9 and [tell(e=x) for x in ('g99', 'c2', 'n2', 'x', 5, 't1234', 'שם')] == [400] * 7)
    # the week in numbers: every Tuesday from eight in the morning, once, the seven days until Monday
    at = lambda *a: app.datetime.datetime(*a, tzinfo=app.IL); C = lambda day, **k: app.T.put_item(Item={'pk': 'COUNT', 'sk': day, **k})
    C('2027-03-01', rooms=100); C('2027-03-02', g10=7, g14=3, r3=2, t0=4, rooms=9); C('2027-03-05', n0=6, n1=5); C('2027-03-08', rooms=2, g10=1); C('2027-03-09', rooms=50); n = len(mails)
    for d in (at(2027, 3, 8, 8, 0), at(2027, 3, 9, 7, 50), at(2027, 3, 9, 8, 1), at(2027, 3, 10, 8, 0)): app.clock(d)
    ok('not on another day, not before eight', len(mails) == n); boom = lambda **k: (_ for _ in ()).throw(app.ClientError({'Error': {'Code': 'x'}}, 'Publish')); keep = app.SNS; app.SNS = type('S', (), {'publish': staticmethod(boom)})
    app.clock(at(2027, 3, 9, 8, 0)); app.SNS = keep; ok('a mail that failed is not forgotten', len(mails) == n); app.clock(at(2027, 3, 9, 8, 10)); w = mails[-1]['Message']
    ok('the week in numbers, Tuesday to Monday', len(mails) == n + 1 and '2027-03-02 עד 2027-03-08' in w and 'חדרים חדשים: 11.' in w and 'הגיעו לצעדים 1 עד 5: 8, 0, 0, 0, 3' in w and 'קשה 2' in w and '1: 4' in w and '״אפשר עכשיו?״: 6. נפגשו תוך חצי שעה: 5.' in w, w)
    for d in (at(2027, 3, 9, 8, 20), at(2027, 3, 9, 23, 50)): app.clock(d)
    ok('once', len(mails) == n + 1); app.clock(at(2027, 3, 16, 8, 0)); ok('and the next one starts where it ended', len(mails) == n + 2 and '2027-03-09 עד 2027-03-15' in mails[-1]['Message'] and 'חדרים חדשים: 50.' in mails[-1]['Message'], mails[-1]); app.clock(at(2027, 3, 30, 8, 0)); ok('a week without use: no mail', len(mails) == n + 2)
    tell(e='g10'); ok('a step at a phone does not send it', len(mails) == n + 2); [app.T.delete_item(Key={'pk': 'COUNT', 'sk': '2027-03-%02d' % x}) for x in (1, 2, 5, 8, 9)]
    ok('refused: not json, a list', [call(raw=x)[0] for x in ('{', '[1]')] == [400] * 2)
    # ---- reminders
    import base64, hashlib, push
    real, once, nap, TRY = push.post, push.once, push.time.sleep, []; push.time.sleep = lambda s: None
    def play(*c): TRY.clear(); L = list(c); push.once = lambda e, ttl, wait=3: TRY.append(e) or L.pop(0); return real('x', 60)
    ok('a busy push service: again, up to three times', (play(503, 0, 201), len(TRY)) == (201, 3) and (play(500, 429, 0), len(TRY)) == (0, 3) and (play(201), len(TRY)) == (201, 1))
    ok('a refusal is final', (play(410), len(TRY)) == (410, 1) and (play(403), len(TRY)) == (403, 1))
    clk = push.time.monotonic; T0 = [0]; push.time.monotonic = lambda: T0[0]
    def slow(e, ttl, wait=3): T0[0] += wait; TRY.append(wait); return 0
    TRY.clear(); push.once = slow; real('x', 60); ok('and never longer than the function lives', T0[0] <= 7 and len(TRY) > 1, (T0, TRY)); push.once, push.time.sleep, push.time.monotonic = once, nap, clk
    GOT = []; push.post = lambda e, ttl: GOT.append((e, ttl)) or (410 if 'gone' in e else 201)
    def bell(**k): r = app.handler({'rawPath': '/api/push', 'body': json.dumps({'id': R, 'a': A, **k})}, None); return r['statusCode'], json.loads(r['body'])
    E1, E2, E3 = 'https://fcm.googleapis.com/fcm/send/abcdefgh', 'https://web.push.apple.com/QHhhhhhhhhhh', 'https://updates.push.services.mozilla.com/wpush/v2/gone'
    now = int(time.time()); pub = bell(k=True)[1]['k']; ok('a public key, the same each time', len(base64.urlsafe_b64decode(pub + '==')) == 65 and bell(k=True)[1]['k'] == pub)
    ok('only push services, only https', [bell(e=x, on=True)[0] for x in ('http://fcm.googleapis.com/fcm/send/abcdefgh', 'https://169.254.169.254/latest/meta-data/', 'https://fcm.googleapis.com.evil.com/aaaaaaa', 'https://a@fcm.googleapis.com/aaaaaaaaaaa', 'https://fcm.googleapis.com:81/aaaaaaaaaa', 'https://evilpush.apple.com/aaaaaaaaaaaa', 5)] == [400] * 7)
    ok('another key does not listen', bell(a='z' * 22, e=E1, on=True)[0] == 401); bell(at=[now + 60]); ok('no hours without a listener', not [x for x in db.scan(TableName='masei-room')['Items'] if x['sk']['S'] == 'T'])
    ok('two listen', bell(e=E1, on=True, at=[now + 60, now + 700000])[0] == 200 and bell(e=E2, on=True)[0] == 200 and bell(e=E3, on=True)[0] == 200)
    ok('a knock: all but who sent', bell(e=E1, ring=True)[1]['n'] == 1 and {x[0] for x in GOT} == {E2, E3}, GOT); GOT.clear(); bell(e=E1, ring=True); ok('a closed one is forgotten', [x[0] for x in GOT] == [E2], GOT); GOT.clear()
    sv = call(peek=True)[1]['sv']; r = call(after=0, snap='state2', sv=sv + 1, ring=1800, e=E1); ok('one call keeps the state and knocks, not at who sent it', r[0] == 200 and call(peek=True)[1]['snap'] == 'state2' and GOT == [(E2, 1800)], (r, GOT)); GOT.clear()
    call(after=0, snap='late', sv=sv, ring=1800, e=E1); call(after=0, ring=1800, e=E1); call(after=0, snap='state3', sv=sv + 2); ok('nothing new was kept, or nobody asked: no knock', GOT == [] and call(peek=True)[1]['snap'] == 'state3', GOT)
    ok('refused: a strange number of seconds', [call(after=0, snap='x', sv=sv + 9, ring=x)[0] for x in (5, 99999, '60', True, -1)] == [400] * 5 and call(peek=True)[1]['snap'] == 'state3' and GOT == [])
    add0 = app.CAPS['push']; app.CAPS['push'] = 0; r = call(after=0, snap='state4', sv=sv + 10, ring=1800); app.CAPS['push'] = add0; ok('enough knocks for today: the state is kept all the same', r[0] == 200 and call(peek=True)[1]['snap'] == 'state4' and GOT == [], (r, GOT))
    tick = lambda t: push.tick(t); ok('not before time', tick(now + 30) == 0 and not GOT); ok('in time, to both, once', tick(now + 61) == 2 and tick(now + 62) == 0 and len(GOT) == 2, GOT); GOT.clear()
    ok('the next one waits', [x['sk']['S'][:10] for x in db.scan(TableName='masei-room')['Items'] if x['pk']['S'] == 'DUE'] == [str(now + 700000)])
    bell(at=[now + 5000]); ok('a changed hour replaces', tick(now + 4000) == 0 and tick(now + 5001) == 2, GOT); GOT.clear(); bell(at=[now + 100]); ok('too late is silent, and goes', tick(now + 5000) == 0 and not GOT and tick(now + 5001) == 0)
    bell(at=[now + 90]); bell(at=[]); ok('a cancelled hour', tick(now + 91) == 0 and not GOT); bell(at=[now + 90]); bell(e=E1, on=False); bell(e=E2, on=False); ok('nobody listens: nothing kept', not [x for x in db.scan(TableName='masei-room')['Items'] if x['pk']['S'] == 'DUE' or x['sk']['S'][:2] in ('W#', 'T')])
    bell(e=E1, on=True, at=[now + 90]); bell(wipe=True); ok('a deleted room', tick(now + 91) == 0 and not GOT); ok('a try goes to who asked', bell(e=E2, test=True)[1]['ok'] == 1 and GOT == [(E2, 300)]); ok('and not without end', [bell(e=E2, test=True)[0] for _ in range(10)][-1] == 429)
    ok('the minute', app.handler({'source': 'aws.events'}, None) == 0 and app.handler({'source': 'aws.events', 'rawPath': '/api/room', 'body': '{}'}, None)['statusCode'] == 400)
    ok('bad hours', [bell(at=x)[0] for x in ('5', [now] * 61, ['1'], [5], [True])] == [400] * 5)
    try:
        from cryptography.hazmat.primitives.asymmetric import ec, utils; from cryptography.hazmat.primitives import hashes
        q = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), base64.urlsafe_b64decode(pub + '=='))
        for o in ('https://fcm.googleapis.com', 'https://web.push.apple.com') * 5:
            push.JWT.clear(); t = push.ticket(o).split('t=')[1].split(',')[0]; m, s = t.rsplit('.', 1); s = base64.urlsafe_b64decode(s + '=='); q.verify(utils.encode_dss_signature(int.from_bytes(s[:32], 'big'), int.from_bytes(s[32:], 'big')), m.encode(), ec.ECDSA(hashes.SHA256()))
        ok('signed as the standard asks', json.loads(base64.urlsafe_b64decode(m.split('.')[1] + '=='))['aud'] == o)
    except ImportError: print('no cryptography here, the signature was not checked')
    I = db.scan(TableName='masei-room')['Items']; dump = json.dumps(I); ok('no address of a device anywhere', '9.9.9.9' not in dump)
    ok('everything has an end', all('ttl' in x for x in I if x['pk']['S'] not in ('COUNT', 'KEY') and x.get('b', {}).get('S') != 'five'), I)
    c = [x for x in I if x['pk']['S'] == 'COUNT' and 'meets' in x][0]; ok('counted: one room, one meeting', c['rooms']['N'] == '1' and c['meets']['N'] == '1', c)
    app.CAPS['kb'] = 0; ok('a flood is stopped for the day', call(after=4, out=['x'])[0] == 429); app.CAPS['rooms'] = 0; ok('also of rooms', call(id='q' * 14, new=True)[0] == 429)
print('RESULT', 'all passed' if not bad else bad); sys.exit(bool(bad))
