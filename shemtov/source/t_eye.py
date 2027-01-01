# קריאות: כל טקסט, כפתור, שדה (גם אחרי שכותבים בו) ורמז בשדה, מול הרקע שלו באמת. לפי WCAG: 4.5, ובאותיות גדולות 3
import srv,json,sys
from playwright.sync_api import sync_playwright
exec(open('tm.py').read().split("words=")[0])
JS=r'''()=>{const P=c=>{const m=c.match(/[\d.]+/g).map(Number);return m.length<4?[...m,1]:m},mix=(a,b)=>[0,1,2].map(i=>a[i]*a[3]+b[i]*(1-a[3])).concat(1),L=c=>{const f=c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]},R=(a,b)=>{const x=L(a),y=L(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
const bgs=e=>{const st=[];let img=0;for(let n=e;n;n=n.parentElement){const s=getComputedStyle(n);if(s.backgroundImage!=='none'){const g=[...s.backgroundImage.matchAll(/rgba?\([^)]+\)/g)].map(m=>P(m[0])).filter(c=>c[3]>.6);if(g.length){st.push(n.classList.contains('scn')?g.slice(0,2):g);break}img=1;const b=P(s.backgroundColor);if(b[3]>.02)st.push([b]);if(b[3]>.98)break;continue}const b=P(s.backgroundColor);if(b[3]>.02){st.push([b]);if(b[3]>.98)break}}let base=[[255,255,255,1]];for(const l of st.reverse())base=l.flatMap(c=>base.map(b=>mix(c,b)));return {c:base,img}};
const out=[],seen=new Set();const rep=(e,k,t,r)=>{const id=`${k}|${e.tagName}${e.id?'#'+e.id:''}.${String(e.className).slice(0,30)}|${t.slice(0,26)}`;const q=`${k}|${e.tagName}|${e.id}|${e.className}`;if(seen.has(q))return;seen.add(q);out.push([+r.toFixed(2),id])};
for(const e of document.querySelectorAll('body *')){const r=e.getBoundingClientRect();if(!r.width||!r.height||['SCRIPT','STYLE','SVG','VIDEO','CANVAS','OPTION'].includes(e.tagName.toUpperCase()))continue;const s=getComputedStyle(e);if(s.visibility==='hidden'||!e.checkVisibility({checkOpacity:true}))continue;
 const own=[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()),inp=/^(INPUT|TEXTAREA|SELECT)$/.test(e.tagName)&&!['checkbox','radio','range'].includes(e.type);if(!own&&!inp)continue;const b=bgs(e),big=parseFloat(s.fontSize)>=24||parseFloat(s.fontSize)>=18.6&&+s.fontWeight>=700,need=big?3:4.5;const T=(col,k,t)=>{const f=P(col),m=Math.min(...b.c.map(x=>R(mix(f,x),x)));if(m<need&&!e.disabled)rep(e,k,t,m)};
 const fill=s.webkitTextFillColor||s.color;T(fill===s.color?s.color:fill,inp?'input':'text',inp?(e.value||e.id):e.textContent.trim());if(inp&&e.placeholder){const p=getComputedStyle(e,'::placeholder');T(p.webkitTextFillColor||p.color,'placeholder',e.placeholder)}
 if((e.tagName==='BUTTON'||e.tagName==='A'&&e.className.includes('btn'))&&e.scrollWidth>e.clientWidth+2)out.push([0,'cut|'+e.textContent.trim().slice(0,30)])}
return out}'''
bad=[]
if __name__=='__main__':
    srv.start(8125);U='http://localhost:8125'
    with sync_playwright() as p:
        br=p.chromium.launch()
        for sch,w in (('light',360),('dark',360),('light',1300)):
            if 1:
                c=br.new_context(viewport={'width':w,'height':780},color_scheme=sch);g=c.new_page();g.route('https://www.sefaria.org.il/**',mock)
                def look(n):
                    g.wait_for_timeout(120)
                    for x in g.evaluate(JS): bad.append((sch,w,n,*x))
                for u in ('/','/shem/','/bohrim/','/mishpacha/','/bracha/','/halom/','/azkara/','/seder-azkara/','/kohelet/','/shemot/','/halom/shinayim/','/sipurim/','/sipurim/regel/','/sipurim/even/','/hatchala/','/madrich/','/hipus/','/hipus/#q=%D7%9C%D7%91%20%D7%98%D7%95%D7%91','/odot/','/heder/','/heder/regel/','/404.html'):
                    g.goto(U+u);g.wait_for_timeout(250);look(u)
                    for i in g.query_selector_all('details'): i.evaluate('e=>e.open=true')
                    for i in g.query_selector_all('input,textarea'):
                        if not i.is_visible(): continue
                        t=i.get_attribute('type') or 'text'
                        try: i.fill(timeout=800,value={'date':'1985-03-14','number':'14','time':'20:30'}.get(t,'אור')) if t not in('checkbox','radio','range') else i.check(timeout=800)
                        except Exception: pass
                    g.wait_for_timeout(500);look(u+' typed')
                    if u=='/halom/':
                        g.fill('#dt, textarea','חלמתי על נחש ומים') if g.locator('#dt').count() else None;g.wait_for_timeout(900);look(u+' result')
                    for t in g.query_selector_all('main .on button, main section.on button, #s-shem button'):
                        pass
                c.close()
    print(len(bad))
    seen=set()
    for x in sorted(bad,key=lambda x:x[3]):
        if x[4] in seen: continue
        seen.add(x[4]);print(*x)
