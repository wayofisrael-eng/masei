# דרישות בסיס של כל אתר: נגישות (axe), גודל אות בשדות, גודל לחיצה, שוכב, בלי JavaScript, תחתית עם קשר, פרטיות ונגישות
import srv,json,sys
from playwright.sync_api import sync_playwright
exec(open('tm.py').read().split("words=")[0])
PG=('/','/shem/','/bohrim/','/mishpacha/','/bracha/','/halom/','/azkara/','/seder-azkara/','/kohelet/','/shemot/','/halom/shinayim/','/sipurim/','/sipurim/regel/','/hatchala/','/heder/','/heder/regel/','/404.html')+tuple(sys.argv[1:])
AX=open('node_modules/axe-core/axe.min.js').read()
JS='''()=>{const o=[];for(const e of document.querySelectorAll('input,select,textarea')){const s=getComputedStyle(e);if(e.checkVisibility()&&parseFloat(s.fontSize)<16&&!['checkbox','radio','range'].includes(e.type))o.push('small field '+e.id+' '+s.fontSize)}
for(const e of document.querySelectorAll('a,button,input,select,summary,[role=button]')){if(!e.checkVisibility())continue;const r=e.getBoundingClientRect(),d=getComputedStyle(e).display;if(!r.width||d==='inline')continue;if(r.height<32||r.width<24)o.push('small target '+e.tagName+' '+(e.textContent||e.id).trim().slice(0,24)+' '+Math.round(r.width)+'x'+Math.round(r.height))}
for(const e of document.querySelectorAll('select option'))if(e.parentElement.checkVisibility()){const s=getComputedStyle(e),b=getComputedStyle(e.parentElement);if(s.backgroundColor==='rgba(0, 0, 0, 0)'){o.push('option no bg '+(e.parentElement.id||e.parentElement.getAttribute('aria-label'))+' text '+s.color+' sel '+b.backgroundColor);break}}
const h=[...document.querySelectorAll('a')].map(a=>a.getAttribute('href')||'');if(!h.some(x=>/negishut|odot/.test(x)))o.push('no accessibility/privacy link');if(!h.some(x=>/wa\\.me|mailto|tel:|odot/.test(x)))o.push('no contact');if(!document.querySelector('noscript')&&document.querySelector('form,input'))o.push('no noscript');if(!document.querySelector('meta[name=color-scheme]'))o.push('no color-scheme meta');return [...new Set(o)]}'''
srv.start(8131);U='http://localhost:8131';n=0
with sync_playwright() as p:
    br=p.chromium.launch();c=br.new_context(viewport={'width':360,'height':740},bypass_csp=True);g=c.new_page();g.route('https://www.sefaria.org.il/**',mock)
    for u in PG:
        g.goto(U+u);g.wait_for_timeout(300);g.evaluate(AX)
        r=g.evaluate("async()=>(await axe.run(document,{resultTypes:['violations'],runOnly:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice']})).violations.map(v=>v.id+' ['+v.impact+'] ×'+v.nodes.length+' '+v.nodes.slice(0,2).map(n=>n.target+' :: '+n.html.slice(0,90)).join(' || '))")
        for x in r+g.evaluate(JS): print(u,x);n+=1
    # שוכב: כמה מהמסך תפוס בפסים קבועים
    c=br.new_context(viewport={'width':740,'height':340});g=c.new_page()
    for u in PG:
        g.goto(U+u);g.wait_for_timeout(150);g.mouse.wheel(0,600);g.wait_for_timeout(150)
        h=g.evaluate("()=>{let s=0;for(const e of document.querySelectorAll('body *')){const p=getComputedStyle(e).position;if((p==='fixed'||p==='sticky')&&e.checkVisibility()){const r=e.getBoundingClientRect();if(r.width>400&&r.top<340&&r.bottom>0&&(p==='fixed'||r.top<=1||r.bottom>=339))s+=Math.min(340,r.bottom)-Math.max(0,r.top)}}return Math.round(s)}")
        if h>110: print(u,'landscape bars take',h,'of 340');n+=1
    c=br.new_context(viewport={'width':360,'height':740},java_script_enabled=False);g=c.new_page()
    for u in PG:
        g.goto(U+u);t=g.inner_text('body');
        if len(t)<250: print(u,'no JS: only',len(t),'chars');n+=1
print('RESULT',n)
