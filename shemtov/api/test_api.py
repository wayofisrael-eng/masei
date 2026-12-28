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
    ok('a step is counted, with nothing about the learner', [tell(e=x) for x in ('g10', 'r3', 't12', 'i0', 'c0', 'c1', 'p0')] == [200] * 7 and [tell(e=x) for x in ('g99', 'c2', 'x', 5, 't1234', 'שם')] == [400] * 6)
    app.T.put_item(Item={'pk': 'COUNT', 'sk': (app.datetime.datetime.now(app.IL) - app.datetime.timedelta(days=2)).strftime('%Y-%m-%d'), 'g10': 7, 'g14': 3, 'r3': 2, 't0': 4, 'rooms': 9}); n = len(mails); w = app.week(app.datetime.datetime.now(app.IL) + app.datetime.timedelta(days=3 if app.datetime.datetime.now(app.IL).weekday() > 3 else 0)); w = w or app.T.delete_item(Key={'pk': 'CAP', 'sk': 'week-%d-%02d' % app.datetime.datetime.now(app.IL).isocalendar()[:2]}) and app.week()
    ok('the week in numbers, once', 'הגיעו לצעדים 1 עד 5: 7, 0, 0, 0, 3' in w and 'קשה 2' in w and '1: 4' in w and len(mails) == n + 1 and app.week() is None, w)
    ok('refused: not json, a list', [call(raw=x)[0] for x in ('{', '[1]')] == [400] * 2)
    I = db.scan(TableName='masei-room')['Items']; dump = json.dumps(I); ok('no address of a device anywhere', '9.9.9.9' not in dump)
    ok('everything has an end', all('ttl' in x for x in I if x['pk']['S'] != 'COUNT' and x.get('b', {}).get('S') != 'five'), I)
    c = [x for x in I if x['pk']['S'] == 'COUNT' and 'meets' in x][0]; ok('counted: one room, one meeting', c['rooms']['N'] == '1' and c['meets']['N'] == '1', c)
    app.CAPS['kb'] = 0; ok('a flood is stopped for the day', call(after=4, out=['x'])[0] == 429); app.CAPS['rooms'] = 0; ok('also of rooms', call(id='q' * 14, new=True)[0] == 429)
print('RESULT', 'all passed' if not bad else bad); sys.exit(bool(bad))
