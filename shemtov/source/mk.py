import json,re,verses
v=json.load(open('v.json'))
I={(x[0],x[2],x[3]):x for x in v}
def strip(s): return re.sub('[\u0591-\u05c7]','',s)
out=[]
for l in verses.V.strip().split('\n'):
    n,a,r=l.split('|'); qs=[]
    for ref in r.split(';'):
        b,cv=ref.split(' ');b={'Ex':'Exod'}.get(b,b);c,vv=map(int,cv.split(':'));x=I[(b,c,vv)]
        qs.append([x[4],x[1],c,vv]); 
    out.append([n,a,qs])
for o in out: print(o[0],'::',' ## '.join(strip(q[0]) for q in o[2]))
json.dump(out,open('verses.json','w'),ensure_ascii=False,separators=(',',':'))
