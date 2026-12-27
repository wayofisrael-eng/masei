import sys, json, math, glob, os
import xml.etree.ElementTree as ET
NAMES = {1:"ממעלה יאיר לעין פלוטית",2:"מעלה רחף וירידה במעלה יאיר",3:"מעין סהרונים לנקרות",4:"מעבר מכשפות",5:"מאשתאול לעין כרם, בעקבות הנביא יחזקאל חגי",6:"נחל עדשה: מכפר הנוקדים ועד כביש 31 (א)",7:"נחל עדשה: מכפר הנוקדים ועד כביש 31 (ב)",8:"מסלול מותאם מחלב",9:"משורה, מעלה 57, מעלה רמון, עין עקב"}
def hav(a,b):
    R=6371008.8; p1,p2=math.radians(a[1]),math.radians(b[1]); dl=math.radians(b[0]-a[0]); dp=p2-p1
    h=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))
def loc(t): return t.split('}')[-1]
out=[]
for path in sorted(glob.glob(sys.argv[1]+"/r*.gpx"), key=lambda p:int(os.path.basename(p)[1:-4])):
    idx=int(os.path.basename(path)[1:-4])
    root=ET.parse(path).getroot()
    creator=root.attrib.get('creator','')
    names=[e.text for e in root.iter() if loc(e.tag)=='name' and e.text][:3]
    segs=[]; wpts=[]; rte=0
    for e in root.iter():
        t=loc(e.tag)
        if t=='trkseg':
            s=[]
            for p in e:
                if loc(p.tag)!='trkpt': continue
                ele=None; tm=None
                for c in p:
                    if loc(c.tag)=='ele' and c.text: ele=float(c.text)
                    if loc(c.tag)=='time' and c.text: tm=c.text
                s.append((float(p.attrib['lon']),float(p.attrib['lat']),ele,tm))
            segs.append(s)
        elif t=='wpt':
            nm=[c.text for c in e if loc(c.tag)=='name']
            wpts.append((float(e.attrib['lon']),float(e.attrib['lat']),nm[0] if nm else ''))
        elif t=='rtept': rte+=1
    pts=[p for s in segs for p in s]
    n_raw=len(pts)
    d=[pts[0]] if pts else []
    for p in pts[1:]:
        if p[0]!=d[-1][0] or p[1]!=d[-1][1]: d.append(p)
    dist=0; gaps=[]
    for a,b in zip(d,d[1:]):
        g=hav(a,b); dist+=g; gaps.append(g)
    eles=[p[2] for p in d if p[2] is not None]
    asc=desc=0
    if eles:
        ref=eles[0]
        for e in eles[1:]:
            if e-ref>=5: asc+=e-ref; ref=e
            elif ref-e>=5: desc+=ref-e; ref=e
    times=[p[3] for p in pts if p[3]]
    synth=False; dur=None
    if len(times)>10:
        import datetime
        def pt(s): return datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
        dur=(pt(times[-1])-pt(times[0])).total_seconds()
        synth = abs(dur-(len(times)-1))<2 or (dist/max(dur,1))>40
    xs=[p[0] for p in d]; ys=[p[1] for p in d]
    info=dict(i=idx,name=NAMES[idx],creator=creator,gpxnames=names,n_raw=n_raw,n=len(d),segs=len(segs),wpts=len(wpts),rtept=rte,km=round(dist/1000,2),
              max_gap_m=round(max(gaps)) if gaps else 0, gaps_over_300=sum(1 for g in gaps if g>300), med_gap_m=round(sorted(gaps)[len(gaps)//2],1) if gaps else 0,
              ele=[min(eles),max(eles)] if eles else None, asc=round(asc), desc=round(desc), t0=times[0] if times else None, dur_s=dur, synthetic_time=synth,
              bbox=[round(min(xs),4),round(min(ys),4),round(max(xs),4),round(max(ys),4)], start=[round(d[0][0],5),round(d[0][1],5)], end=[round(d[-1][0],5),round(d[-1][1],5)])
    out.append(info)
    print(json.dumps(info,ensure_ascii=False))
    if wpts: print("   wpts:", [w[2] for w in wpts][:12])
json.dump(out,open(sys.argv[2],'w'),ensure_ascii=False,indent=1)
