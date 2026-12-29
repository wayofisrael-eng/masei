// דפיקה על הטלפון: ההודעה מגיעה ריקה. הטלפון קורא את החדר המוצפן עם המפתח שנמצא רק אצלו, וכותב את המילים בעצמו
const TE=new TextEncoder(),b64=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,''),un64=s=>Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0));
self.addEventListener('install',()=>self.skipWaiting());self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
const box=()=>caches.open('st'),get=async(k,d)=>{try{const r=await (await box()).match('/_'+k);return r?await r.json():d}catch{return d}},set=async(k,v)=>{try{await (await box()).put('/_'+k,new Response(JSON.stringify(v)))}catch{}};
const cut=(s,n)=>String(s??'').replace(/[\u0000-\u001f\u200e\u200f\u202a-\u202e\u2066-\u2069]/g,' ').slice(0,n).trim();
async function look(x){const k=un64(x.k),a=b64(await crypto.subtle.digest('SHA-256',TE.encode('auth'+x.k))).slice(0,22),p=b64(crypto.getRandomValues(new Uint8Array(6)));
 const r=await fetch('/api/room',{method:'POST',body:JSON.stringify({id:x.id,a,p,peek:true,after:0}),signal:AbortSignal.timeout(6000)}),j=await r.json();if(!r.ok||!j.snap)return null;
 const u=un64(j.snap),key=await crypto.subtle.importKey('raw',k,'AES-GCM',false,['decrypt']);return {x,s:JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:u.subarray(0,12)},key,u.subarray(12)))),peers:j.peers||[]}}
// הטלפון מתעורר, והרשת עוד לא תמיד איתו: עד שלוש פעמים
const look3=async x=>{for(let n=0;;n++)try{return await look(x)}catch(e){if(n>1)throw e;await new Promise(r=>setTimeout(r,900*(n+1)))}};
const SAY={p:()=>'הצעה למועד לימוד. נוגעים כדי לענות.',y:()=>'מתאים לי. המועד נקבע.',1:()=>'קודם פעם אחת, ונראה איך זה.',n:()=>'כרגע לא מתאים לי.',m:()=>'',h:()=>'אפשר ללמוד עכשיו?',s:()=>'לא אוכל בפעם הקרובה.',c:()=>'המועד בוטל.'};
const ilday=()=>new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Jerusalem'}).format(new Date());
const ilm=()=>{const [h,m]=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Jerusalem',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).format(new Date()).split(':');return +h*60+ +m};
// מה יש לומר: תשובה חדשה מחבר, או לימוד שמתחיל עוד מעט. ״אפשר עכשיו?״ מלפני שעה כבר לא נכון, ולא מסתיר תזכורת
function words({x,s},seen){if(!s||s.del)return [];const o=[],f=(Array.isArray(s.nm)?s.nm:x.n||[]).map(n=>cut(n,20)).filter(n=>n&&n!==x.u).slice(-3),w=f.length?' עם '+f.join(' ו'):'',url='/heder/#r='+x.id+'.'+x.k,l=(Array.isArray(s.th)?s.th:[]).filter(e=>e&&SAY[e.k]&&cut(e.n,20)!==x.u&&e.t>Math.max(x.sn||0,seen[x.id]||0)&&(e.k!=='h'||s.hm!==e.i&&Date.now()-e.t<18e5)).sort((a,b)=>a.t-b.t).pop();
 if(l)o.push({id:x.id,t:l.t,title:cut(l.n,20)||'חבר ללימוד',body:cut([SAY[l.k](),l.x].filter(Boolean).join(' '),140),tag:'n'+x.id,url});
 const p=s.pl&&(s.pl.ok||[]).length>1?s.pl:s.pl&&s.pl.pv;if(p&&/^\d\d:\d\d$/.test(p.t)&&(p.f!=='o'||p.s===new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Jerusalem'}).format(new Date()))){const d=(+p.t.slice(0,2)*60+ +p.t.slice(3)-ilm()+1440)%1440;if(d<=20||d>=1435)o.push({id:x.id,rem:1,d,k:x.id+p.t+ilday(),title:'לומדים'+(w||' ביחד')+(d&&d<=20?` בעוד ${d===1?'דקה':d+' דקות'}`:' עכשיו'),body:`השעה שקבעתם: ${p.t}. נוגעים, ונכנסים ישר לחדר.`,tag:'t'+x.id,url})}
 return o}
const show=n=>self.registration.showNotification(n.title,{body:n.body,tag:n.tag,renotify:true,lang:'he',dir:'rtl',icon:'/icon-192.png',badge:'/badge.png',data:{url:n.url||'/heder/'}});
self.addEventListener('push',e=>e.waitUntil((async()=>{
 const t=await get('try',0);if(Date.now()-t<120000){await set('try',0);return show({title:'זה עובד',body:'כך תיראה תזכורת לפני לימוד, או תשובה מחבר.',tag:'try'})}
 const L=(await get('rooms',[])).filter(x=>x.pu),seen=await get('seen',{});let o=[];
 try{for(const r of await Promise.allSettled(L.map(look3)))if(r.status==='fulfilled'&&r.value)o.push(...words(r.value,seen))}catch{}
 // תשובה שעוד לא ראו לא מסתירה תזכורת. הגיע הזמן (רבע שעה) והתזכורת עוד לא הוצגה: היא ראשונה
 const nw=o.filter(n=>!n.rem),rem=o.filter(n=>n.rem&&(!nw.length||(n.d<=15||n.d>=1435)&&seen['r'+n.id]!==n.k));o=[...rem,...nw];for(const n of rem)seen['r'+n.id]=n.k;
 if(!o.length)return show({title:'חדר הלימוד שלכם',body:'יש שם משהו חדש. נוגעים כדי לראות.',tag:'any',url:L.length===1?'/heder/#r='+L[0].id+'.'+L[0].k:'/heder/'});
 for(const n of nw)seen[n.id]=n.t;await set('seen',seen);await Promise.all(o.slice(0,3).map(show))})()));
self.addEventListener('notificationclick',e=>{e.notification.close();const u=new URL(e.notification.data?.url||'/heder/',self.location.origin).href;e.waitUntil((async()=>{for(const c of await self.clients.matchAll({type:'window',includeUncontrolled:true}))if(c.url===u&&'focus' in c)return c.focus();return self.clients.openWindow(u)})())});
