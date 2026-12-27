"""python3 server/test_app.py  - the whole server against a played AWS"""
import os, sys, json, time
os.environ.update(AWS_DEFAULT_REGION='il-central-1', AWS_ACCESS_KEY_ID='x', AWS_SECRET_ACCESS_KEY='x', TABLE='masei-main', SITE='https://s/')
from moto import mock_aws
import boto3
bad = []
def ok(n, c, x=''):
    if not c: bad.append(n)
    print('PASS' if c else 'FAIL', n, '' if c else x)
with mock_aws():
    boto3.client('dynamodb').create_table(TableName='masei-main', BillingMode='PAY_PER_REQUEST', AttributeDefinitions=[{'AttributeName': a, 'AttributeType': 'S'} for a in ('pk', 'sk')], KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}])
    os.environ['TOPIC'] = boto3.client('sns').create_topic(Name='masei-notices')['TopicArn']
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import app
    mails = []; app.SNS = type('S', (), {'publish': staticmethod(lambda **k: mails.append(k))})
    def call(m, path, body=None, key=None):
        r = app.handler({'requestContext': {'http': {'method': m, 'sourceIp': '9.9.9.9'}}, 'rawPath': path, 'headers': {'authorization': 'Bearer ' + key} if key else {}, 'body': body if isinstance(body, str) else json.dumps(body) if body is not None else None}, None); return r['statusCode'], json.loads(r['body'])
    F = {'k': 0, 'what': 'מעיין', 'name': 'עין עקב', 'to': 'עין עקב עליון <b>', 'why': 'הייתי', 'p': [34.81, 30.82], 'ver': '0.13'}
    ok('a suggestion is taken', call('POST', '/fix', F) == (200, {'ok': 1})); ok('one mail, without the words of the user', len(mails) == 1 and 'עקב' not in str(mails), mails)
    call('POST', '/fix', F); ok('a second one in the same hours sends no mail', len(mails) == 1)
    for n, x in [('kind', {**F, 'k': 9}), ('bool kind', {**F, 'k': True}), ('empty', {**F, 'to': '', 'why': ' '}), ('place abroad', {**F, 'p': [2, 48]}), ('text type', {**F, 'to': {'a': 1}}), ('nan', '{"k":0,"name":"a","to":"b","p":[NaN,31]}')]: ok('refused: ' + n, call('POST', '/fix', x)[0] == 400, call('POST', '/fix', x))
    ok('refused: not json, a list, too long', [call('POST', '/fix', x)[0] for x in ('{', '[1]', '"' + 'x' * 7000 + '"')] == [400] * 3)
    ok('nothing is public before approval', call('GET', '/data')[1]['notes'] == [])
    key = mails[0]['Message'].split('#k=')[1].split()[0]
    ok('the approval page needs the key', [call('GET', '/admin', key=k)[0] for k in (None, key[:-1] + ('0' if key[-1] != '0' else '1'), str(int(key[:10]) + 9) + key[10:])] == [403] * 3)
    old = int(time.time()) - 5; ok('an expired key is refused', call('GET', '/admin', key=f'{old}.{app.sign(old)}')[0] == 403)
    s, a = call('GET', '/admin', key=key); ok('the list holds both', s == 200 and len(a['new']) == 2 and a['new'][0]['p'] == [34.81, 30.82], a)
    i = a['new'][0]['id' if 'id' in a['new'][0] else 'sk']
    ok('no decision without the key', call('POST', '/admin', {'id': i, 'from': 'new', 'to': 'ok', 'show': 'x'})[0] == 403)
    ok('approved with the words to show', call('POST', '/admin', {'id': i, 'from': 'new', 'to': 'ok', 'show': 'השם הנכון: עין עקב עליון'}, key)[0] == 200)
    n = call('GET', '/data')[1]['notes']; ok('only those words are public, not the reason', len(n) == 1 and n[0]['t'] == 'השם הנכון: עין עקב עליון' and 'הייתי' not in str(n), n)
    ok('it can be taken back', call('POST', '/admin', {'id': i, 'from': 'ok', 'to': 'no'}, key)[0] == 200 and call('GET', '/data')[1]['notes'] == [])
    rid = next(iter(app.KM)); mv = int(app.KM[rid] / 15 * 60)
    for d in (0, 30): call('POST', '/time', {'rid': rid, 'mov': mv + d, 'veh': '4'})
    ok('two drives: nothing is shown', call('GET', '/data')[1]['times'] == {}); call('POST', '/time', {'rid': rid, 'mov': mv + 60, 'veh': '4'})
    ok('three drives: a range', call('GET', '/data')[1]['times'] == {rid: {'4': [mv, mv + 60, 3]}}, call('GET', '/data'))
    ok('refused: unknown route, vehicle, impossible speed, text', [call('POST', '/time', x)[0] for x in ({'rid': 'zz', 'mov': 60, 'veh': '4'}, {'rid': rid, 'mov': mv, 'veh': '9'}, {'rid': rid, 'mov': 1, 'veh': '4'}, {'rid': rid, 'mov': 0, 'veh': '4'}, {'rid': rid, 'mov': '60', 'veh': '4'})] == [400] * 5)
    for _ in range(3): call('POST', '/count', {'e': 'open'})
    ok('counted by day', call('GET', '/admin', key=key)[1]['count'][0]['open'] == 3); ok('refused: unknown event', call('POST', '/count', {'e': 'pk'})[0] == 400)
    app.DAY_CAP['fix'] = 0; ok('a flood is stopped for the day', call('POST', '/fix', F)[0] == 429)
    dump = json.dumps(boto3.client('dynamodb').scan(TableName='masei-main')['Items']); ok('no address of a device anywhere in the table', '9.9.9.9' not in dump)
    ok('unknown path', call('GET', '/x')[0] == 404 and call('GET', '/fix')[0] == 404)
print('RESULT', 'all passed' if not bad else bad); sys.exit(bool(bad))
