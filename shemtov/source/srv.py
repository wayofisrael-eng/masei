# שרת בדיקה: האתר והחדר, כמו בשרת האמיתי
import os,sys,json,threading,http.server,re,urllib.parse
os.environ.update(AWS_DEFAULT_REGION='il-central-1',AWS_ACCESS_KEY_ID='x',AWS_SECRET_ACCESS_KEY='x',TABLE='masei-room',TOPIC='t')
from moto import mock_aws
import boto3
R='/home/claude/masei/shemtov';m=mock_aws();m.start()
boto3.client('dynamodb').create_table(TableName='masei-room',BillingMode='PAY_PER_REQUEST',AttributeDefinitions=[{'AttributeName':a,'AttributeType':'S'} for a in('pk','sk')],KeySchema=[{'AttributeName':'pk','KeyType':'HASH'},{'AttributeName':'sk','KeyType':'RANGE'}])
sys.path.insert(0,R+'/api');import app
MAIL=[];app.SNS=type('S',(),{'publish':staticmethod(lambda **k:MAIL.append(k))})
KNOCK=[];app.push.post=lambda e,ttl:KNOCK.append((e,ttl)) or 201
L=threading.Lock();N=[0]
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=R+'/site',**k)
    def log_message(s,*a): pass
    def do_POST(s):
        b=s.rfile.read(int(s.headers['content-length'])).decode()
        with L: N[0]+=1;r=app.handler({'body':b,'rawPath':s.path},None)
        if r['statusCode']>=500: print('SERVER',r)
        s.send_response(r['statusCode']);s.send_header('content-type','application/json');s.end_headers();s.wfile.write(r['body'].encode())
def start(port=8123):
    s=http.server.ThreadingHTTPServer(('127.0.0.1',port),H);threading.Thread(target=s.serve_forever,daemon=True).start();return s
if __name__=='__main__': start();import time;time.sleep(1e6)
