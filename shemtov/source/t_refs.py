# כל פסוק שמוצג בכלי, מול התנ״ך במספור העברי: האם הוא באמת נמצא במקום שכתוב
import json,re,glob
K=json.load(open('tnk.json'));T=K['t'].split('\n');X={};i=0
L=lambda s:re.sub('[^א-ת]','',re.sub(r'\[[^\]]*\]','',s).replace('יְיָ','יהוה').replace('יְיָ','יהוה'))
Lq=lambda s:re.sub('[^א-ת]','',re.sub(r'[א-ת]+ \[([^\]]*)\]',r'\1',s).replace('יְיָ','יהוה'))
for he,en,sh in K['b']:
    X[he]=[]
    for n in sh:X[he].append(T[i:i+n]);i+=n
def num(s):
    s=re.sub('[״׳"\']','',s);v=dict(zip('אבגדהוזחטיכלמנסעפצקרשת',[1,2,3,4,5,6,7,8,9,10,20,30,40,50,60,70,80,90,100,200,300,400]))
    return sum(v[c] for c in s)
ok=bad=0;B=[]
def chk(t,b,c,v,w):
    global ok,bad
    b={'תהלים':'תהילים','ירמיה':'ירמיהו','ישעיה':'ישעיהו','עבדיה':'עובדיה','שיר':'שיר השירים'}.get(b,b)
    try:a=X[b][c-1][v-1]
    except Exception as e:bad+=1;B.append((w,'no such',b,c,v));return
    l=re.sub('[^א-ת]','',re.sub('[\u0591-\u05c7]','',t.replace('יְיָ','יהוה')));l=l.replace('ייי','יי')
    if len(l)<4:return
    f=lambda s:re.sub('[וי]','',s)
    ks=[L(a),Lq(a),f(L(a)),f(Lq(a))]
    if l in ks[0] or l in ks[1] or f(l) in ks[2] or f(l) in ks[3]:ok+=1
    else:bad+=1;B.append((w,b,c,v,t[:50],a[:50]))
def walk(o,w):
    if isinstance(o,dict):
        for k,v in o.items():walk(v,w+'.'+str(k)[:12])
    elif isinstance(o,list):
        if len(o)>=4 and isinstance(o[0],str) and isinstance(o[1],str) and type(o[2]) is int and type(o[3]) is int and re.search('[א-ת]',o[1]):chk(o[0],o[1],o[2],o[3],w)
        elif len(o)==2 and isinstance(o[0],str) and isinstance(o[1],str) and re.fullmatch(r'[א-ת ]+ \d+:\d+',o[1]):
            m=re.fullmatch(r'([א-ת ]+) (\d+):(\d+)',o[1]);chk(o[0],m[1],int(m[2]),int(m[3]),w)
        for x in o:walk(x,w)
for f in ('data.json','names_v3.json','names_all.json','fam.json','dream_v4.json','verses.json','fam_mam.json','ov.json','v3.json'):
    a=ok,bad;d=json.load(open(f));walk(d,f)
    if f=='data.json':
        for c,l in enumerate(d['koh']):
            for v,t in enumerate(l):chk(t,'קהלת',c+1,v+1,'koh')
        for c,l in enumerate(d['ps']):chk(l[0],'תהילים',c+1,l[1],'ps')
    if f.startswith('names'):
        for x in d:
            if len(x)>5 and type(x[4]) is int:chk(x[2],x[3],x[4],x[5],'name '+x[1])
    print(f,ok-a[0],bad-a[1],str(d)[:160] if ok==a[0] else '')
print(ok,bad);[print(b) for b in B[:40]]
