"""python3 server/test_app.py  - the whole server against a played AWS"""
import os, sys, json, time
os.environ.update(AWS_DEFAULT_REGION='il-central-1', AWS_ACCESS_KEY_ID='x', AWS_SECRET_ACCESS_KEY='x', TABLE='masei-main', BUCKET='masei-media-x', AWS_REGION='il-central-1', SITE='https://s/')
from moto import mock_aws
import boto3
bad = []
def ok(n, c, x=''):
    if not c: bad.append(n)
    print('PASS' if c else 'FAIL', n, '' if c else x)
with mock_aws():
    boto3.client('dynamodb').create_table(TableName='masei-main', BillingMode='PAY_PER_REQUEST', AttributeDefinitions=[{'AttributeName': a, 'AttributeType': 'S'} for a in ('pk', 'sk')], KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}])
    boto3.client('s3').create_bucket(Bucket='masei-media-x', CreateBucketConfiguration={'LocationConstraint': 'il-central-1'})
    os.environ['TOPIC'] = boto3.client('sns').create_topic(Name='masei-notices')['TopicArn']
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import app
    mails = []; app.SNS = type('S', (), {'publish': staticmethod(lambda **k: mails.append(k))})
    def call(m, path, body=None, key=None, q=None, ip='9.9.9.9'):
        r = app.handler({'queryStringParameters': q, 'requestContext': {'http': {'method': m, 'sourceIp': ip}}, 'rawPath': path, 'headers': {'authorization': 'Bearer ' + key} if key else {}, 'body': body if isinstance(body, str) else json.dumps(body) if body is not None else None}, None); return r['statusCode'], json.loads(r['body'] or '{}') if r['statusCode'] != 302 else r['headers']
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
    ok('the new counts are known', [call('POST', '/count', {'e': e})[0] for e in ('new', 'week', 'month', 'game', 'task', 'pic', 'sos', 'from-site')] == [200] * 8)
    # ---- registration: a name, a key on the phone, and nothing else
    ok('no registration without consent, or with a broken name', [call('POST', '/reg', x)[0] for x in ({'name': 'דור'}, {'name': 'א', 'ok': True}, {'name': 'דור', 'ok': True, 'veh': '9'}, {'name': 'דור', 'ok': True, 'area': 'zz'}, {'name': 5, 'ok': True})] == [400] * 5)
    s, U = call('POST', '/reg', {'name': 'דור', 'veh': '5', 'area': 's', 'ok': True}); me = {'uid': U['id'], 'utok': U['tok']}; ok('registered', s == 200 and len(U['tok']) == 32)
    ok('the key opens it on another phone; a wrong key does not', call('POST', '/reg', me)[1].get('name') == 'דור' and call('POST', '/reg', {**me, 'utok': 'x' * 32})[0] == 403 and call('POST', '/reg', {'uid': U['id']})[0] == 403)
    ok('he changes his name', call('POST', '/reg', {**me, 'name': 'דור ע', 'veh': '4'})[0] == 200 and call('POST', '/reg', me)[1]['name'] == 'דור ע')
    more = [(lambda j: {'uid': j['id'], 'utok': j['tok']})(call('POST', '/reg', {'name': 'נהג %d' % k, 'ok': True})[1]) for k in range(4)]
    A = call('GET', '/admin', key=key)[1]['users']; ok('the administrator sees how many registered, by month, vehicle and area', A['all'] == 5 and A['veh'] == {'-': 4, '4': 1} and sum(A['m'].values()) == 5 and 'h' not in A['last'][0], A)
    i4 = [x['id'] for x in A['last'] if x['name'] == 'דור ע'][0]; ok('no words beside someone who did not ask to be in touch', call('POST', '/admin', {'memo': i4, 't': 'x'}, key)[0] == 404 and call('POST', '/admin', {'memo': i4, 't': 'x'})[0] == 403)
    call('POST', '/reg', {**me, 'name': 'דור ע', 'veh': '4', 'news': True, 'tel': '0501234567'}); ok('beside someone who did, yes', call('POST', '/admin', {'memo': i4, 't': 'דיברנו, רוצה לערבה', 'step': 'trip'}, key)[0] == 200 and [(x['memo'], x['step'], x['tel']) for x in call('GET', '/admin', key=key)[1]['users']['last'] if x['id'] == i4] == [('דיברנו, רוצה לערבה', 'trip', '0501234567')]); ok('a step that is not in the list is refused', call('POST', '/admin', {'memo': i4, 't': '', 'step': 'zz'}, key)[0] == 404)
    call('POST', '/reg', {**me, 'name': 'דור ע', 'veh': '4'}); ok('a change of his name keeps them', [x['memo'] for x in call('GET', '/admin', key=key)[1]['users']['last'] if x['id'] == i4] == ['דיברנו, רוצה לערבה'])
    call('POST', '/reg', {**me, 'name': 'דור ע', 'veh': '4', 'news': False}); x = app.T.get_item(Key={'pk': 'USR', 'sk': i4})['Item']; ok('he asks not to hear from us: the number and the words go', not {'tel', 'memo', 'step', 'news'} & set(x), x)
    K = {'n': 990001, 'st': 'open', 'area': 'אזור בדיקה', 'p': [34.8123, 30.6123], 'car': 'גיפ', 'what': 'שקע בחול 0501234567', 'need': 'כננת'}; ok('a call by hand needs the key', call('POST', '/admin', {'callset': K})[0] == 403); ok('and is on the map, rounded, without a telephone', call('POST', '/admin', {'callset': K}, key)[0] == 200 and [(x['p'], x['what']) for x in call('GET', '/data')[1]['calls'] if x['n'] == 990001] == [([34.82, 30.62], 'שקע בחול')], call('GET', '/data')[1]['calls'])
    call('POST', '/admin', {'callset': {'n': 990001, 'st': 'taken'}}, key); call('POST', '/admin', {'callset': {'n': 990001, 'st': 'done'}}, key); L = [x for x in call('GET', '/admin', key=key)[1]['callog'] if x['n'] == 990001]; ok('the list of the year keeps the area and the days, and nothing else', len(L) == 1 and L[0]['st'] == 'done' and L[0]['end'] > 0 and set(L[0]) == {'n', 'area', 'st', 'at', 'end'}, L); call('POST', '/admin', {'call': 990001}, key)
    ok('the weekly mail', app.handler({'masei': 'week'}, None) == {'ok': 1})
    # ---- points and media
    N = {'name': 'נקודה של אורח', 'note': 'x', 'by': 'אורח', 'p': [34.8, 30.6]}; s, a = call('POST', '/pt', N); ok('whoever is not registered: the point waits, and no one sees it', s == 200 and a['wait'] == 1 and call('GET', '/data')[1]['pts'] == [])
    call('POST', '/admin', {'pt': a['id'], 'do': 'on'}, key); ok('after approval it is seen', [x['name'] for x in call('GET', '/data')[1]['pts']] == [N['name']])
    call('POST', '/pt', {**N, 'id': a['id'], 'tok': a['tok'], 'name': 'מילים אחרות'}); ok('and a change of its words waits again', call('GET', '/data')[1]['pts'] == []); call('POST', '/pt', {'id': a['id'], 'tok': a['tok'], 'del': 1})
    def AP():                                          # the administrator says yes to everything that waits
        d = call('GET', '/admin', key=key)[1]
        for x in d['pts']:
            if x['wait'] and not x['off']: call('POST', '/admin', {'pt': x['id'], 'do': 'on'}, key)
        for x in d['reps']:
            if x['wait']: call('POST', '/admin', {'rep': x['id'], 'do': 'ok'}, key)
        for x in d['pass']: call('POST', '/admin', {'pass': x['sk'], 'w': x['w'], 'do': 'ok'}, key)
        return True
    P = {**me, 'name': 'חניה ללילה', 'note': 'שטוח. www.spam.co עוד', 'by': 'דור', 'p': [34.8, 30.6], 'files': [{'ct': 'image/jpeg', 'size': 1000}, {'ct': 'video/mp4', 'size': 5000000}]}
    s, a = call('POST', '/pt', P); i, tok = a['id'], a['tok']; ok('a point is taken, with a place to upload each file', s == 200 and len(a['up']) == 2 and a['up'][0]['fields']['Content-Type'] == 'image/jpeg', a)
    ok('registered: its point waits too', a['wait'] == 1 and call('GET', '/data')[1]['pts'] == []); AP(); d = call('GET', '/data')[1]['pts']; ok('approved: its words are public, under the registered name, without a link and without the files', len(d) == 1 and d[0]['by'] == 'דור ע' and 'u' not in d[0] and 'spam' not in d[0]['note'] and d[0]['med'] == [] and 'h' not in d[0], d)
    n = a['up'][0]['n']; ok('a file that was not approved is not served', call('GET', f'/m/{i}/{n}')[0] == 404)
    ok('approving a file that never arrived fails', call('POST', '/admin', {'pt': i, 'n': n, 'do': 'ok'}, key)[0] == 404)
    s3 = boto3.client('s3'); s3.put_object(Bucket='masei-media-x', Key=f'new/{i}/{n}', Body=b'x')
    ok('no approval without the key', call('POST', '/admin', {'pt': i, 'n': n, 'do': 'ok'})[0] == 403); ok('approved', call('POST', '/admin', {'pt': i, 'n': n, 'do': 'ok'}, key)[0] == 200)
    ok('now it is served by a short link, and the other is not', call('GET', f'/m/{i}/{n}')[0] == 302 and call('GET', '/data')[1]['pts'][0]['med'] == [{'n': n, 'v': 0}] and call('GET', f"/m/{i}/{a['up'][1]['n']}")[0] == 404)
    ok('the approval list shows it', [x['id'] for x in call('GET', '/admin', key=key)[1]['pts']] == [i])
    ok('only its owner edits it', call('POST', '/pt', {**P, 'files': [], 'id': i, 'tok': 'z' * 32})[0] == 403 and call('POST', '/pt', {**P, 'files': [], 'id': i, 'tok': tok, 'name': 'חדש'})[0] == 200 and call('GET', '/data')[1]['pts'] == [] and call('GET', f'/m/{i}/{n}')[0] == 404 and AP() and call('GET', '/data')[1]['pts'][0]['name'] == 'חדש' and len(call('GET', '/data')[1]['pts'][0]['med']) == 1)
    s3.put_object(Bucket='masei-media-x', Key=f"new/{i}/{a['up'][1]['n']}", Body=b'v'); call('POST', '/pt', {**P, 'files': [], 'id': i, 'tok': tok, 'rm': [a['up'][1]['n']]}); ok('and takes off one file', [o['Key'] for o in s3.list_objects_v2(Bucket='masei-media-x')['Contents']] == [f'ok/{i}/{n}'])
    ok('refused: file type, size, abroad, no name', [call('POST', '/pt', {**P, **x})[0] for x in ({'files': [{'ct': 'text/html', 'size': 5}]}, {'files': [{'ct': 'image/jpeg', 'size': 5 << 20}]}, {'p': [2, 48]}, {'name': ' '}, {'files': [{'ct': ['a'], 'size': 5}]})] == [400] * 5)
    call('POST', '/admin', {'pt': i, 'do': 'off'}, key); ok('the administrator can take it off', call('GET', '/data')[1]['pts'] == [] and call('GET', f'/m/{i}/{n}')[0] == 404); call('POST', '/admin', {'pt': i, 'do': 'on'}, key)
    ok('its owner can delete it, with the files', call('POST', '/pt', {'id': i, 'tok': tok, 'del': 1})[0] == 200 and call('GET', '/data')[1]['pts'] == [] and not s3.list_objects_v2(Bucket='masei-media-x').get('Contents'))
    s, a = call('POST', '/pt', {**P, 'files': []}); AP(); fl = lambda w: call('POST', '/pt/flag', {**w, 'id': a['id']})
    ok('"not right" is for registered users only', call('POST', '/pt/flag', {'id': a['id']})[0] == 401); fl(more[0]); fl(more[0]); fl(more[1]); ok('one user counts once, and two are not enough', len(call('GET', '/data')[1]['pts']) == 1)
    ok('three, and it waits for the administrator', fl(more[2])[1]['off'] == 1 and call('GET', '/data')[1]['pts'] == []); call('POST', '/pt', {**P, 'files': [], 'id': a['id'], 'tok': a['tok'], 'name': 'שוב'}); ok('its owner cannot bring it back alone', call('GET', '/data')[1]['pts'] == [])
    call('POST', '/admin', {'pt': a['id'], 'do': 'on'}, key); ok('the administrator can', len(call('GET', '/data')[1]['pts']) == 1)
    call('POST', '/admin', {'user': U['id'], 'do': 'off'}, key); ok('a blocked user: his points are off, and what he adds waits', call('GET', '/data')[1]['pts'] == [] and call('POST', '/pt', {**P, 'files': []})[1]['wait'] == 1); call('POST', '/admin', {'user': U['id'], 'do': 'on'}, key)
    for x in call('GET', '/admin', key=key)[1]['pts']: call('POST', '/admin', {'pt': x['id'], 'do': 'on'}, key)
    k = len(call('GET', '/data')[1]['pts']); z = more[3]; call('POST', '/pt', {**P, **z, 'files': []}); AP(); ok('leaving: the record goes, and what he added stays without his name', call('POST', '/reg', {**z, 'del': 1})[0] == 200 and call('POST', '/reg', z)[0] == 403 and [x['by'] for x in call('GET', '/data')[1]['pts']].count('') >= 1 and len(call('GET', '/data')[1]['pts']) == k + 1)
    s, j = call('POST', '/reg', {'name': 'זמני', 'ok': True}); z = {'uid': j['id'], 'utok': j['tok']}; call('POST', '/pt', {**P, **z, 'files': []}); AP(); call('POST', '/reg', {**z, 'del': 1, 'all': 1}); ok('or goes with him, if he asks', len(call('GET', '/data')[1]['pts']) == k + 1)
    for x in boto3.resource('dynamodb').Table('masei-main').scan()['Items']:
        if x['pk'] == 'PT': app.drop(x)
    # ---- reports from the road
    import time; g = {'k': 'gate', 'p': [35.1, 30.9], 't': int(time.time())}; call('POST', '/rep', g); ok('a report of someone who is not registered is seen by the administrator only', call('GET', '/data')[1]['reps'] == [] and call('GET', '/admin', key=key)[1]['reps'][0]['wait'] == 1)
    call('POST', '/admin', {'rep': call('GET', '/admin', key=key)[1]['reps'][0]['id'], 'do': 'ok'}, key); ok('and by all after approval', len(call('GET', '/data')[1]['reps']) == 1); call('POST', '/admin', {'rep': call('GET', '/admin', key=key)[1]['reps'][0]['id']}, key)
    import time; n0 = int(time.time()); R = {**me, 'k': 'gate', 'p': [35.1, 30.9], 't': n0}; ok('a report is seen by all after approval, with the hour and without who', call('POST', '/rep', R)[0] == 200 and call('GET', '/data')[1]['reps'] == [] and AP() and sorted(call('GET', '/data')[1]['reps'][0]) == ['id', 'k', 'p', 't', 'y'])
    ok('one that is already over is not kept; broken ones are refused', call('POST', '/rep', {**R, 'k': 'water', 't': n0 - 90000})[0] == 200 and len(call('GET', '/data')[1]['reps']) == 1 and [call('POST', '/rep', {**R, **x})[0] for x in ({'k': 'ranger'}, {'t': n0 - 999999}, {'t': 'x'}, {'p': [1, 1]}, {'k': []})] == [400] * 5)
    call('POST', '/admin', {'rep': call('GET', '/admin', key=key)[1]['reps'][0]['id']}, key); ok('the administrator can remove it', call('GET', '/data')[1]['reps'] == [])
    Q = {**R, 'id': 'ab12cd34ef', 'tok': 'a' * 32}; L = lambda: call('GET', '/data')[1]['reps']; rp = lambda **x: call('POST', '/rep', {**Q, **x})[0]
    ok('the same report sent twice is one report', rp() == 200 and L() == [] and AP() and rp() == 200 and len(L()) == 1); ok('its sender changes the kind', rp(k='fence') == 200 and L() == [] and AP() and L()[0]['k'] == 'fence'); ok('no one else can change it or take it off', [rp(tok='b' * 32), rp(tok='b' * 32, **{'del': 1}), rp(tok=None, k='mud')] == [403] * 3 and L()[0]['k'] == 'fence')
    ok('the key is never shown', 'h' not in L()[0] and 'tok' not in json.dumps(L())); voters = [(lambda j: {'uid': j['id'], 'utok': j['tok']})(call('POST', '/reg', {'name': 'מצביע %d' % q, 'ok': True})[1]) for q in range(9)]; V = lambda v, i='ab12cd34ef', ip=[0]: (ip.__setitem__(0, ip[0] + 1), call('POST', '/rep', {**voters[ip[0] % 9], 'id': i, 'v': v}))[1]
    ok('"still there" is counted; one "gone" changes nothing', V(1)[0] == 200 and L()[0]['y'] == 1 and V(0)[0] == 200 and len(L()) == 1); V(0); ok('it goes off when two more say it is gone', len(L()) == 1 and V(0)[1].get('off') == 1 and L() == [])
    ok('a word on a report that is not there', V(1)[0] == 404 and V(1, 'zz')[0] == 400 and V(5)[0] == 404); rp(); AP(); ok('a word of someone who is not registered changes nothing', call('POST', '/rep', {'id': 'ab12cd34ef', 'v': 0})[0] == 401); one = [call('POST', '/rep', {**voters[8], 'id': 'ab12cd34ef', 'v': 0}) for _ in range(6)]; ok('one person who insists does not take a report off', one[0][1] == {'ok': 1} and one[5][1].get('again') == 1 and len(L()) == 1 and '7.7.7.7' not in json.dumps(L())); ok('its sender takes it off, and doing it twice is fine', rp(**{'del': 1}) == 200 and rp(**{'del': 1}) == 200 and L() == [])
    ok('all the kinds that the app offers are taken', [call('POST', '/rep', {**R, 'k': k})[0] for k in ('sand', 'slide', 'hole', 'works', 'animal', 'fire')] == [200] * 6); ok('errors of the app are counted by kind only', call('POST', '/count', {'e': 'err-boot'})[0] == 200 and call('POST', '/count', {'e': 'err-x'})[0] == 400)
    k0 = len(mails); ok('a mail when something is down, once in six hours', app.handler({'masei': 'down', 'what': 'x'}, None) == {'ok': 1} and app.handler({'masei': 'down', 'what': 'x'}, None) == {'ok': 0} and len(mails) == k0 + 1)
    # ---- a trip
    import datetime; D = (datetime.date.today() + datetime.timedelta(days=9)).isoformat(); TR = {'name': 'טיול', 'date': D, 'days': 2, 'hour': '08:00', 'plan': ['א', 'ב'], 'names': ['גל', 'אבי'], 'routes': [{'l': 't=adasha', 'n': 'עדשה'}], 'mp': [35, 30], 'lat': [29.7, 30.9]}
    s, a = call('POST', '/trip', TR); ti, tk = a['id'], a['key']; g = call('GET', '/trip', q={'id': ti}); ok('a trip is made and read by its link, without the key', s == 200 and g[1]['trip']['names'] == ['גל', 'אבי'] and tk not in str(g) and 'h' not in g[1]['trip'], g)
    ok('only the organizer changes it', call('POST', '/trip', {**TR, 'id': ti, 'key': 'x'})[0] == 403 and call('POST', '/trip', {**TR, 'id': ti, 'key': tk, 'meet': 'צומת'})[0] == 200 and call('GET', '/trip', q={'id': ti})[1]['trip']['meet'] == 'צומת')
    s, me = call('POST', '/trip/me', {'id': ti, 'name': 'גל', 'veh': '4', 'role': 'd', 'ready': 0}); ok('a participant signs in', s == 200)
    ok('changes only his own line', call('POST', '/trip/me', {'id': ti, 'name': 'גל', 'ready': 1, 'pid': me['pid'], 'tok': 'x'})[0] == 403 and call('POST', '/trip/me', {'id': ti, 'name': 'גל', 'veh': '4', 'role': 'd', 'ready': 1, 'pid': me['pid'], 'tok': me['tok']})[0] == 200 and call('GET', '/trip', q={'id': ti})[1]['people'] == [{'name': 'גל', 'veh': '4', 'role': 'd', 'ready': 1}])
    call('POST', '/pt', {**P, 'files': [], 'trip': ti}); ok('a point of the trip is seen in the trip only', len(call('GET', '/trip', q={'id': ti})[1]['pts']) == 1 and call('GET', '/data')[1]['pts'] == [])
    PB = {'id': ti, 'key': tk, 'on': 1, 'area': 'מדבר יהודה', 'join': 'https://chat.whatsapp.com/AbCdEf123456', 'board': 1}
    s, g = call('POST', '/trip/pub', PB); go = g.get('go'); v = call('GET', '/go', q={'id': go}); ok('a public page: no names, no meeting point, no key, no link of the group page', s == 200 and v[0] == 200 and not any(x in json.dumps(v[1], ensure_ascii=False) for x in ('אבי', 'צומת', tk, ti)), v)
    ok('not on the board before approval', call('GET', '/data')[1]['go'] == [] and call('GET', '/admin', key=key)[1]['go'][0]['board'] == 'new')
    ok('approved, and it is', call('POST', '/admin', {'go': go, 'do': 'ok'}, key)[0] == 200 and [x['id'] for x in call('GET', '/data')[1]['go']] == [go])
    call('POST', '/trip', {**TR, 'id': ti, 'key': tk, 'meet': 'אחר'}); ok('a change of the meeting point keeps the approval', len(call('GET', '/data')[1]['go']) == 1); call('POST', '/trip', {**TR, 'id': ti, 'key': tk, 'name': 'שם חדש'}); ok('new words wait for approval again', call('GET', '/data')[1]['go'] == [])
    ok('only the organizer, and only a WhatsApp group link', [call('POST', '/trip/pub', {**PB, **x})[0] for x in ({'key': 'x'}, {'join': 'https://evil.example/a'}, {'area': ''})] == [403, 400, 400])
    call('POST', '/admin', {'go': go, 'do': 'no'}, key); ok('refused by the administrator: the page closes', call('GET', '/go', q={'id': go})[0] == 404); call('POST', '/trip/pub', {'id': ti, 'key': tk, 'on': 0}); ok('closed by the organizer', call('GET', '/go', q={'id': go})[0] == 404 and 'go' not in call('GET', '/trip', q={'id': ti})[1]['trip'])
    ok('refused: broken trips', [call('POST', '/trip', {**TR, **x})[0] for x in ({'date': '2020-01-01'}, {'date': 'x'}, {'hour': '25:00'}, {'routes': [{'l': 'javascript:1'}]}, {'names': 'a'}, {'days': True}, {'lat': [1, 2]})] == [400] * 7, [call('POST', '/trip', {**TR, **x}) for x in ({'days': True},)])
    ok('no trip without its link', [call('GET', '/trip', q=x)[0] for x in (None, {'id': 'x'}, {'id': '0' * 12})] == [404] * 3)
    ok('he can leave, and the organizer can delete it all', call('POST', '/trip/me', {'id': ti, 'del': 1, 'pid': me['pid'], 'tok': me['tok']})[0] == 200 and call('POST', '/trip', {'id': ti, 'key': tk, 'del': 1})[0] == 200 and call('GET', '/trip', q={'id': ti})[0] == 404)
    k = len(mails); ok('the nonprofit\'s trip is made once, and its links go by mail', app.handler({'masei': 'seed'}, None) == {'ok': 1} and app.handler({'masei': 'seed'}, None) == {'ok': 0} and len(mails) == k + 1 and '&k=' in mails[-1]['Message'])
    ti = mails[-1]['Message'].split('#trip=')[1][:12]; ok('and it opens', call('GET', '/trip', q={'id': ti})[1]['trip']['date'] == '2027-01-14')
    # ---- the warnings of the Meteorological Service (its files are played here from a sample)
    FEED = lambda n: ('<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel><title>x</title>' + ''.join('<item><guid>g</guid><title>עודכן 09:33</title><description>&lt;p&gt;אזהרה &lt;b&gt;כתומה&lt;/b&gt; על שיטפונות&lt;script&gt;x&lt;/script&gt;&lt;/p&gt;</description></item>' for _ in range(n)) + '</channel></rss>').encode()
    F0 = '/sites/default/files/ims_data/rss/alert/'; IDX = {'data': {'alert': {'south': {'flood': {'file_path': F0 + 'a.xml'}, 'sea': {'file_path': F0 + 's.xml'}}, 'north': {'flood': {'file_path': F0 + 'b.xml'}, 'storm': {'file_path': 'https://evil.example/x.xml'}}}}}
    seen, files = [], {'/he/rss_data': json.dumps(IDX).encode(), F0 + 'a.xml': FEED(1), F0 + 'b.xml': FEED(0)}; real = app.grab
    def play(u): seen.append(u); v = files[u[len(app.IMS):]]; return v
    app.grab = lambda u: (_ for _ in ()).throw(OSError()); ok('no source and nothing kept: an error, not "no warnings"', call('GET', '/warn')[0] == 503)
    back = lambda: app.T.update_item(Key={'pk': 'WARN', 'sk': 'ims'}, UpdateExpression='SET #y = :z', ExpressionAttributeNames={'#y': 'try'}, ExpressionAttributeValues={':z': 1}); back(); app.grab = play; s, w = call('GET', '/warn')
    ok('a warning is passed on as plain words, with its area, kind and hour', s == 200 and len(w['w']) == 1 and w['w'][0]['a'] == 'south' and w['w'][0]['k'] == 'flood' and w['w'][0]['x'] == 'אזהרה כתומה על שיטפונות x' and w['at'] > 0)
    n = len(seen); call('GET', '/warn'); ok('the source is asked once for everyone', len(seen) == n == 3); back(); files[F0 + 'a.xml'] = b'<html>'; ok('a broken file: the last good answer stays, with its own hour', call('GET', '/warn')[1] == w)
    back(); files[F0 + 'a.xml'] = b'<!DOCTYPE x [<!ENTITY a "b">]><rss/>'; ok('a file with entities is refused', call('GET', '/warn')[1] == w); back(); files[F0 + 'a.xml'] = FEED(0); ok('no warnings is an answer', call('GET', '/warn')[1]['w'] == [])
    app.grab = real
    try: real('https://evil.example/'); ok('another address is refused', False)
    except ValueError: ok('another address is refused', True)
    US = [(lambda j: {'uid': j['id'], 'utok': j['tok']})(call('POST', '/reg', {'name': 'מדרג %d' % k, 'ok': True})[1]) for k in range(4)]; Q = {'p': [34.81234, 30.82], 'name': 'עין עקב', 'v': 5}; K = '34.8123,30.8200'
    ok('stars only from a registered user', call('POST', '/rate', Q)[0] == 401 and call('POST', '/rate', {**Q, **US[0], 'utok': 'x'})[0] == 401)
    ok('refused: 6, a half, true, abroad, no name', [call('POST', '/rate', {**Q, **US[0], **x})[0] for x in ({'v': 6}, {'v': 4.5}, {'v': True}, {'p': [10, 10]}, {'name': ''})] == [400] * 5)
    for k in (0, 1, 0): call('POST', '/rate', {**Q, **US[k]})
    ok('two people, one of them twice: nothing is shown', call('GET', '/data')[1]['rates'] == {}); call('POST', '/rate', {**Q, **US[2], 'v': 2}); ok('three people: the average and how many', call('GET', '/data')[1]['rates'] == {K: [4.0, 3]}, call('GET', '/data')[1]['rates'])
    call('POST', '/rate', {**Q, **US[2], 'v': 4}); ok('a mark is changed, not added', call('GET', '/data')[1]['rates'] == {K: [4.7, 3]}); call('POST', '/rate', {**Q, **US[3], 'v': 1}); call('POST', '/rate', {**Q, **US[3], 'v': 0}); ok('and can be taken back', call('GET', '/data')[1]['rates'] == {K: [4.7, 3]})
    ok('who gave it is not in the table', all(u['uid'] not in json.dumps([x for x in boto3.client('dynamodb').scan(TableName='masei-main')['Items'] if x['pk']['S'] == 'RATE']) for u in US)); call('POST', '/reg', {**US[0], 'del': 1}); ok('whoever leaves takes his marks', call('GET', '/data')[1]['rates'] == {})
    PS = {'r': 'to-12ab34cd', 'name': 'מסלול', 'lv': 4, 'm': '2026-11', 'c': 1, 'o': [0, 1]}; PU = [(lambda j: {'uid': j['id'], 'utok': j['tok']})(call('POST', '/reg', {'name': 'נהג %d' % k, 'ok': True})[1]) for k in range(3)]; gp = lambda: call('GET', '/data')[1]['passes']
    # ---- the private copy
    K = lambda **x: call('POST', '/keep', {**PU[0], **x}); doc = lambda n: json.dumps({'masei': 1, 'pts': [{'id': n}], 'mine': []})
    ok('a private copy: only with the key', call('POST', '/keep', {'a': 'get'})[0] == 401 and call('POST', '/keep', {**PU[0], 'utok': '0' * 32, 'a': 'get'})[0] == 401)
    ok('kept, and read back', K(a='get')[1] == {'ok': 1, 'v': 0, 'd': ''} and K(a='put', v=0, d=doc('a'))[1]['v'] == 1 and json.loads(K(a='get')[1]['d'])['pts'] == [{'id': 'a'}])
    ok('an old phone does not write over a newer copy', K(a='put', v=0, d=doc('b'))[0] == 409 and json.loads(K(a='get')[1]['d'])['pts'] == [{'id': 'a'}] and K(a='put', v=1, d=doc('b'))[1]['v'] == 2 and K(a='get', v=2)[1]['d'] == '')
    ok('refused: not ours', [K(a='put', v=2, d=x)[0] for x in ('', 'x', '[]', '{"masei":1}', 5)] == [400] * 5); ok('another user sees his own only, and nothing is public', call('POST', '/keep', {**PU[1], 'a': 'get'})[1]['v'] == 0 and '"id": "b"' not in json.dumps(call('GET', '/data')[1]) and '"id": "b"' not in json.dumps(call('GET', '/admin', key=key)[1]))
    ok('taken off', K(a='del')[0] == 200 and K(a='get')[1]['v'] == 0 and K(a='put', v=0, d=doc('c'))[0] == 200)
    ok('who drove here: registered only', call('POST', '/pass', PS)[0] == 401); ok('refused: a car of no kind, a month to come, a broken key, too many, a word', [call('POST', '/pass', {**PS, **PU[0], **x})[0] for x in ({'lv': 6}, {'lv': True}, {'m': '2099-01'}, {'r': '../x'}, {'r': None, 'p': [2, 48]}, {'o': [11]}, {'o': 'x'}, {'c': 4}, {'name': ''})] == [400] * 9)
    call('POST', '/pass', {**PS, **PU[0]}); ok('what a user tells waits for approval', gp() == {}); call('POST', '/pass', {**PS, **PU[1], 'lv': 3, 'm': '2026-12', 'c': 2, 'o': [1]}); call('POST', '/pass', {**PS, **PU[2], 'c': 2, 'o': []}); AP(); ok('three drives: how many, the simplest car, the last month, the reception, what stood in the way', gp() == {'r:to-12ab34cd': [3, 3, '2026-12', 2, [[1, 2], [0, 1]]]}, gp())
    call('POST', '/pass', {**PS, **PU[1], 'lv': 5}); AP(); ok('told again: changed, not added', gp()['r:to-12ab34cd'][:3] == [3, 4, '2026-11'], gp()); call('POST', '/pass', {**PU[2], 'r': PS['r'], 'del': 1}); ok('taken back', gp()['r:to-12ab34cd'][0] == 2)
    call('POST', '/pass', {**{k: v for k, v in PS.items() if k != 'r'}, **PU[0], 'p': [34.70123, 30.87456], 'c': 3}); AP(); ok('a climb, by its place; reception not remembered', gp()['p:30.875,34.701'] == [1, 4, '2026-11', 3, [[0, 1], [1, 1]]], gp()); ok('no name of a user there', all(u['uid'] not in json.dumps([x for x in boto3.client('dynamodb').scan(TableName='masei-main')['Items'] if x['pk']['S'] == 'PASS']) for u in PU))
    for u in PU: call('POST', '/reg', {**u, 'del': 1})
    ok('whoever leaves takes his drives', gp() == {}, gp())
    R = {'name': 'דנה', 'ok': True}; ok('a contact is refused when it is broken or empty', [call('POST', '/reg', {**R, 'news': True, **x})[0] for x in ({}, {'tel': '123'}, {'mail': 'x'}, {'tel': '0541234567', 'mail': 'a@b'})] == [400] * 4)
    j = call('POST', '/reg', {**R, 'news': True, 'tel': '+972 54-123 4567', 'mail': 'Dana@Example.com'})[1]; u = {'uid': j['id'], 'utok': j['tok']}; un = lambda: call('POST', '/admin', {'users': 1}, key)[1].get('users', call('GET', '/admin', None, key)[1].get('users', {})) if 0 else app.users()['news']
    ok('a phone and a mail, only by choice, seen by the administrator', [(x['tel'], x['mail']) for x in un()] == [('0541234567', 'dana@example.com')], un()); ok('never in what everyone reads', 'dana@' not in json.dumps(call('GET', '/data')[1]) and '0541234567' not in json.dumps(call('GET', '/data')[1])); ok('the phone is told only that there is one', call('POST', '/reg', u)[1]['news'] == 1 and 'tel' not in call('POST', '/reg', u)[1])
    call('POST', '/reg', {**u, 'name': 'דנה ל'}); ok('a new name leaves it as it is', len(un()) == 1); call('POST', '/reg', {**u, 'name': 'דנה', 'news': False}); ok('no longer wanted: gone at once', un() == [] and 'dana@' not in json.dumps(boto3.client('dynamodb').scan(TableName='masei-main')['Items'])); call('POST', '/reg', {**u, 'del': 1})
    j = call('POST', '/reg', R)[1]; ok('without it nothing is asked', 'id' in j and un() == []); call('POST', '/reg', {'uid': j['id'], 'utok': j['tok'], 'del': 1})
    CK = call('POST', '/admin', {'callkey': 1}, key)[1]['key']; ok('the key for Liri: only from the approval page', len(CK) == 64 and call('POST', '/admin', {'callkey': 1})[0] == 403)
    C = {'n': 110, 'st': 'open', 'area': 'אזור גניגר', 'p': [35.2571, 32.6613], 'car': 'קורולה, לא 4X4', 'what': 'שקועה בבוץ. טלפון 054-1234567', 'need': 'רכב 4X4 ורצועה', 'at': int(time.time()) - 600, 'name': 'ישראל ישראלי', 'phone': '0541234567'}
    ok('a call without the key, or with the key of the administrator, is refused', [call('POST', '/call', C, k)[0] for k in (None, 'x' * 64, key)] == [403] * 3)
    ok('a call arrives', call('POST', '/call', C, CK) == (200, {'ok': 1})); c = call('GET', '/data')[1]['calls']
    ok('an area, a rounded point, and nothing that points at a person', len(c) == 1 and c[0]['p'] == [35.26, 32.66] and set(c[0]) == {'n', 'st', 'area', 'p', 'car', 'what', 'need', 'at', 'pri'} and '1234567' not in json.dumps(c), c)
    raw = json.dumps([x for x in boto3.client('dynamodb').scan(TableName='masei-main')['Items'] if x['pk']['S'] == 'CALL']); ok('the exact place, a name and a phone are not kept either', all(z not in raw for z in ('1234567', '35.2571', '32.6613', '\\u05d9\\u05e9\\u05e8\\u05d0\\u05dc\\u05d9')), raw)
    call('POST', '/call', {'n': 110, 'st': 'taken'}, CK); c = call('GET', '/data')[1]['calls']; ok('a volunteer took it: only the state is sent', c[0]['st'] == 'taken' and c[0]['area'] == 'אזור גניגר'); call('POST', '/call', {'n': 110, 'st': 'open'}, CK); ok('and gave it back', call('GET', '/data')[1]['calls'][0]['st'] == 'open')
    call('POST', '/call', {'n': 110, 'st': 'done'}, CK); ok('closed: for three hours', call('GET', '/data')[1]['calls'][0]['st'] == 'done' and 0 < int(app.T.get_item(Key={'pk': 'CALL', 'sk': '110'})['Item']['ttl']) - time.time() < 10900)
    ok('refused: no such state, no area, abroad, a number that is text, an hour from last month', [call('POST', '/call', x, CK)[0] for x in ({**C, 'st': 'saved'}, {'n': 7, 'st': 'open'}, {**C, 'p': [2, 48]}, {**C, 'n': '110'}, {**C, 'at': 1})] == [400] * 5)
    ok('closing what never came is no error', call('POST', '/call', {'n': 999, 'st': 'done'}, CK) == (200, {'ok': 1, 'gone': 1})); app.T.update_item(Key={'pk': 'CALL', 'sk': '110'}, UpdateExpression='SET #t = :t', ExpressionAttributeNames={'#t': 'ttl'}, ExpressionAttributeValues={':t': 5}); ok('past its time it is gone', call('GET', '/data')[1]['calls'] == [])
    call('POST', '/call', {**C, 'n': 121, 'pri': 1, 'why': 'סיבה'}, CK); c = call('GET', '/data')[1]['calls'][0]; ok('a call that comes first: the mark, never the reason', c['pri'] == 1 and 'סיבה' not in str(c), c); call('POST', '/call', {'n': 121, 'st': 'done'}, CK); app.T.delete_item(Key={'pk': 'CALL', 'sk': '121'})
    call('POST', '/call', {**C, 'n': 120, 'what': 'הנהגת לבד', 'need': 'רצועה'}, CK); c = call('GET', '/data')[1]['calls'][0]; ok('who is there alone is not said', c['what'] == '' and c['need'] == 'רצועה', c); call('POST', '/call', {**C, 'n': 120, 'what': 'הנהג לבד ליד הרכב'}, CK); ok('a driver alone may be said', call('GET', '/data')[1]['calls'][0]['what'] == 'הנהג לבד ליד הרכב')
    ok('a volunteer is taken off only by the administrator', call('POST', '/admin', {'hid': 'israel', 'do': 'off'})[0] == 403 and call('GET', '/data')[1]['hid'] == [] and call('POST', '/admin', {'hid': 'israel', 'do': 'off'}, key)[0] == 200 and call('GET', '/data')[1]['hid'] == ['israel'])
    call('POST', '/admin', {'hid': 'israel', 'do': 'on'}, key); ok('and put back', call('GET', '/data')[1]['hid'] == [])
    hg = lambda i: app.handler({'requestContext': {'http': {'method': 'GET'}}, 'rawPath': '/heart', 'queryStringParameters': {'id': i}}, None); hr = 'ab12' * 3; call('POST', '/heart', {'id': hr, 'w': 'h', 'text': 'מילים', 'p': [35, 31]}); call('POST', '/heart', {'id': hr, 'w': 'h'}); call('POST', '/heart', {'id': hr, 'w': 'c'})
    ok('hearts: two numbers, and nothing else is kept', json.loads(hg(hr)['body']) == {'h': 2, 'c': 1} and set(app.T.get_item(Key={'pk': 'HEART', 'sk': hr})['Item']) == {'pk', 'sk', 'h', 'c', 'ttl'}, hg(hr)); ok('a link that nobody sent a heart to: none', json.loads(hg('0' * 12)['body']) == {'h': 0, 'c': 0}); ok('refused: a broken mark, another kind', hg('zz')['statusCode'] == 400 and call('POST', '/heart', {'id': hr, 'w': 'x'})[0] == 400)
    j = call('POST', '/live', {'p': [35.12345, 30.98765], 'name': 'x'})[1]; g = lambda i: call('GET', '/live', None, None, {'id': i}) if 0 else app.handler({'requestContext': {'http': {'method': 'GET'}}, 'rawPath': '/live', 'queryStringParameters': {'id': i}}, None)
    b1 = json.loads(g(j['id'])['body']); ok('the driver shares: one rounded place and its time, no more', b1['p'] == [35.123, 30.988] and set(b1) == {'p', 't'}, b1); it = app.T.get_item(Key={'pk': 'LIVE', 'sk': j['id']})['Item']; ok('nothing else is kept', set(it) == {'pk', 'sk', 'h', 'p', 't', 'ttl'} and it['h'] != j['tok'] and int(it['ttl']) - time.time() < 21700)
    ok('only his phone moves it or stops it', call('POST', '/live', {'id': j['id'], 'tok': 'x', 'p': [35, 31]})[0] == 403 and call('POST', '/live', {'id': j['id'], 'tok': 'x', 'del': 1})[0] == 403); call('POST', '/live', {'id': j['id'], 'tok': j['tok'], 'p': [35.2, 31.1]}); ok('the last place replaces the one before', json.loads(g(j['id'])['body'])['p'] == [35.2, 31.1])
    call('POST', '/live', {'id': j['id'], 'tok': j['tok'], 'del': 1}); ok('stopped: gone', g(j['id'])['statusCode'] == 404 and call('POST', '/live', {'id': j['id'], 'tok': j['tok'], 'p': [35, 31]})[0] == 404); ok('refused: abroad, a broken link', call('POST', '/live', {'p': [2, 48]})[0] == 400 and g('../x')['statusCode'] == 404 and g(None)['statusCode'] == 404)
    # ---- who is near me: only between two who both turned it on
    R = {}
    for n in ('דנה', 'יוסי', 'גיל', 'רון', 'שי', 'טל'): q = call('POST', '/reg', {'ok': True, 'name': n})[1]; R[n] = {'uid': q['id'], 'utok': q['tok']}
    P1, P2 = [34.79123, 30.60456], [34.80987, 30.61234]; N = lambda n, **k: call('POST', '/near', {**R[n], **k})
    ok('near: not registered, no consent, abroad: refused', [call('POST', '/near', {'p': P1, 'ok': True})[0], N('דנה', p=P1)[0], N('דנה', p=[2, 48], ok=True)[0]] == [401, 400, 400])
    a = N('דנה', p=P1, ok=True, veh='4')[1]; ok('alone: nobody is seen', a['l'] == [] and a['tok'], a); A = {'id': a['id'], 'tok': a['tok']}
    b2 = N('יוסי', p=P2, ok=True, veh='5')[1]; B = {'id': b2['id'], 'tok': b2['tok']}; x = b2['l'][0]
    ok('the second sees the first: a car, a square of 300 metres, no name', len(b2['l']) == 1 and x['v'] == '4' and 'n' not in x and x['p'] != P1 and app.kmof(x['p'], P1) < .3 and 'דנה' not in str(b2) and R['דנה']['uid'] not in str(b2), b2)
    x = N('דנה', **A, p=P1)[1]['l']; ok('and the first sees the second', len(x) == 1 and x[0]['id'] == B['id'])
    ok('his key only', N('יוסי', **A, p=P1)[0] == 403 and N('דנה', id=A['id'], tok='x', p=P1)[0] == 403)
    ok('refused: words of his own, an answer to nothing', [N('דנה', **A, to=B['id'], k=v)[0] for v in (9, 'בוא', True)] == [400] * 3 and N('דנה', **A, to=B['id'], a=1)[0] == 400)
    ok('invited to a coffee', N('דנה', **A, to=B['id'], k=1)[0] == 200); x = N('יוסי', **B, p=P2)[1]['l'][0]; ok('the other sees the invitation, still without a name', x['inv'] == 1 and 'n' not in x, x); ok('who invited sees that it waits', N('דנה', **A, p=P1)[1]['l'][0].get('sent') == 1)
    N('יוסי', **B, to=A['id'], a=1); x, y = N('יוסי', **B, p=P2)[1]['l'][0], N('דנה', **A, p=P1)[1]['l'][0]; ok('both said yes: the name and the exact place, on both sides', x['n'] == 'דנה' and x['p'] == P1 and x['ok'] == 1 and y['n'] == 'יוסי' and y['p'] == P2 and 'inv' not in x, (x, y))
    c = N('גיל', p=P2, ok=True)[1]; C = {'id': c['id'], 'tok': c['tok']}; ok('a third sees two, and no name', len(c['l']) == 2 and not any('n' in q for q in c['l']))
    N('גיל', **C, to=A['id'], k=0); N('דנה', **A, to=C['id'], a=0); N('גיל', **C, to=A['id'], k=2); x = [q for q in N('דנה', **A, p=P1)[1]['l'] if q['id'] == C['id']][0]; ok('"no thanks" is the end of it', 'inv' not in x and [q for q in N('גיל', **C, p=P2)[1]['l'] if q['id'] == A['id']][0].get('no') == 1, x)
    N('דנה', **A, to=C['id'], block=1, rep=1); ok('hidden from each other, both ways, and in a new drive too', C['id'] not in str(N('דנה', **A, p=P1)) and A['id'] not in str(N('גיל', **C, p=P2)) and len(N('גיל', p=P2, ok=True)[1]['l']) == 1)
    g2 = N('גיל', p=P2, ok=True)[1]; G2 = {'id': g2['id'], 'tok': g2['tok']}; ok('one car to one person', N('גיל', **C, p=P2)[0] == 404)
    ok('far away: not seen', N('רון', p=[35.2, 31.5], ok=True)[1]['l'] == []); r1 = N('רון', p=[35.2, 31.5], ok=True)[1]; ok('a leap over the country is not a car', N('רון', id=r1['id'], tok=r1['tok'], p=P1)[0] == 404)
    for n in ('יוסי', 'שי'): z = N(n, p=P2, ok=True)[1]; N(n, id=z['id'], tok=z['tok'], to=G2['id'], block=1, rep=1)
    ok('three who reported: he is out of it', N('גיל', p=P2, ok=True) == (403, {'error': 'off'}) and N('גיל', **G2, p=P2)[0] == 404, N('גיל', p=P2, ok=True))
    app.T.update_item(Key={'pk': 'NEAR', 'sk': A['id']}, UpdateExpression='SET #t = :o', ExpressionAttributeNames={'#t': 't'}, ExpressionAttributeValues={':o': int(time.time()) - 700}); ok('silent for ten minutes: off the screens', A['id'] not in str(N('טל', p=P2, ok=True)))
    ok('turned off: gone', N('דנה', **A, **{'del': 1})[0] == 200 and N('דנה', **A, p=P1)[0] == 404 and 'Item' not in app.T.get_item(Key={'pk': 'NEAR', 'sk': A['id']}))
    call('POST', '/reg', {**R['טל'], 'del': 1}); ok('who deletes his registration is gone from here too', not [q for q in app.query('NEAR') if q['u'] == R['טל']['uid']])
    app.DAY_CAP['fix'] = 0; ok('a flood is stopped for the day', call('POST', '/fix', F)[0] == 429)
    dump = json.dumps(boto3.client('dynamodb').scan(TableName='masei-main')['Items']); ok('no address of a device anywhere in the table', '9.9.9.9' not in dump)
    ok('unknown path', call('GET', '/x')[0] == 404 and call('GET', '/fix')[0] == 404)
print('RESULT', 'all passed' if not bad else bad); sys.exit(bool(bad))
