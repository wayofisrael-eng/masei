(()=>{'use strict';
const $=i=>document.getElementById(i),el=(t,x,c)=>{const e=document.createElement(t);if(x!=null)e.textContent=x;if(c)e.className=c;return e},btn=(x,f,c)=>{const b=el('button',x,c);b.type='button';b.onclick=f;return b};
const mem={get(k,d){try{return JSON.parse(localStorage.getItem('st_'+k))??d}catch{return d}},set(k,v){try{localStorage.setItem('st_'+k,JSON.stringify(v))}catch{}}};
const num=(n,g=1)=>{let s='';while(n>=400){s+='ת';n-=400}if(n>=100){s+='קרש'[Math.floor(n/100)-1];n%=100}if(n===15)s+='טו';else if(n===16)s+='טז';else{if(n>=10){s+='יכלמנסעפצ'[Math.floor(n/10)-1];n%=10}if(n)s+='אבגדהוזחט'[n-1]}return !g?s:s.length<2?s+'׳':s.slice(0,-1)+'״'+s.slice(-1)};
const pre=(l,n)=>l+(/^[א-ת]/.test(n)?'':'-')+n,cut=(s,n)=>String(s??'').replace(/[\u0000-\u001f\u202a-\u202e\u2066-\u2069]/g,' ').slice(0,n);
const HC=(()=>{const leap=y=>(7*y+1)%19<7;
const elapsed=y=>{const m=Math.floor((235*y-234)/19),p=12084+13753*m;let d=m*29+Math.floor(p/25920);if((3*(d+1))%7<3)d++;return d};
const ny=y=>{const a=elapsed(y-1),b=elapsed(y),c=elapsed(y+1);return b+((c-b===356)?2:(b-a===382)?1:0)};
const EPOCH=-1373428; // rd of 1 Tishrei 1 minus 1
const len=y=>ny(y+1)-ny(y);
const mlen=(y,m)=>{ // m: 0 Tishrei..; list
 const L=len(y);const a=[30,L%10===5?30:29,L%10===3?29:30,29,30];return a};
const months=y=>{const L=len(y),a=[['תשרי',30],['חשוון',L%10===5?30:29],['כסלו',L%10===3?29:30],['טבת',29],['שבט',30]];
 if(leap(y))a.push(['אדר א׳',30],['אדר ב׳',29]);else a.push(['אדר',29]);
 a.push(['ניסן',30],['אייר',29],['סיוון',30],['תמוז',29],['אב',30],['אלול',29]);return a};
const rd=(Y,M,D)=>Math.floor(Date.UTC(2000,0,1)/864e5)&&Math.round((Date.UTC(Y,M-1,D)-Date.UTC(1970,0,1))/864e5)+719163;
const g=r=>{const d=new Date((r-719163)*864e5);return [d.getUTCFullYear(),d.getUTCMonth()+1,d.getUTCDate(),d.getUTCDay()]};
const toRD=(y,mn,d)=>{let r=ny(y)+EPOCH;for(const [n,l] of months(y)){if(n===mn)return r+d;r+=l}return null};
const from=r=>{let y=Math.floor((r-EPOCH)/365.2468)+1;while(ny(y)+EPOCH>=r)y--;while(ny(y+1)+EPOCH<r)y++;let k=r-ny(y)-EPOCH;for(const [n,l] of months(y)){if(k<=l)return {y,m:n,d:k};k-=l}};
// anniversary in year y of birth b
const anniv=(b,y)=>{let {m,d}=b;const ms=months(y),has=n=>ms.some(x=>x[0]===n);
 if(m==='אדר'&&leap(y))m='אדר ב׳';else if(/^אדר /.test(m)&&!leap(y))m='אדר';
 const L=ms.find(x=>x[0]===m)[1];
 if(d>L){return toRD(y,m,L)+1}
 return toRD(y,m,d)};
return{from,toRD,anniv,rd,g,leap,months}})();
// ---- שבת וחג: החדר נח. לפי שקיעה בירושלים: 40 דקות לפניה, ועד 45 דקות אחריה
const ilNow=()=>{const p=Object.fromEntries(new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Jerusalem',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(new Date()).map(x=>[x.type,+x.value]));return {r:HC.rd(p.year,p.month,p.day),t:p.hour*60+p.minute}};
const YT=['תשרי1','תשרי2','תשרי10','תשרי15','תשרי22','ניסן15','ניסן21','סיוון6'],holy=r=>{const h=HC.from(r);return HC.g(r)[3]===6||YT.includes(h.m+h.d)};
const sunset=r=>{const D=Math.PI/180,g=HC.g(r),n=r-HC.rd(g[0],1,1)+1,B=2*Math.PI/365*(n-81),eq=9.87*Math.sin(2*B)-7.53*Math.cos(B)-1.5*Math.sin(B),dc=Math.asin(.39782*Math.sin(D*(280.46+.9856474*(r-730120)+1.915*Math.sin(D*(357.528+.9856003*(r-730120)))))),H=Math.acos((Math.sin(-.833*D)-Math.sin(31.78*D)*Math.sin(dc))/(Math.cos(31.78*D)*Math.cos(dc)))/D;
 const off=(()=>{const s=new Intl.DateTimeFormat('en-US',{timeZone:'Asia/Jerusalem',timeZoneName:'shortOffset'}).format(new Date((r-719163)*864e5+432e5)).match(/GMT\+(\d)/);return s?+s[1]:2})();return Math.round(720-4*35.22-eq+4*H+off*60)};
const rest=({r,t}=ilNow())=>holy(r)&&!(t>=sunset(r)+45&&!holy(r+1))||holy(r+1)&&t>=sunset(r)-40;
const restIn=()=>{const {r,t}=ilNow();return holy(r+1)&&!holy(r)?sunset(r)-40-t:1e4};
// ---- הספרים
const BK={K:{he:'קהלת',en:'Ecclesiastes',n:12,u:'פסוק',cm:[['רש״י','Rashi_on_Ecclesiastes'],['אבן עזרא','Ibn_Ezra_on_Ecclesiastes'],['מצודת דוד','Metzudat_David_on_Ecclesiastes'],['קהלת רבה','Kohelet_Rabbah']]},
A:{he:'פרקי אבות',en:'Pirkei_Avot',n:6,u:'משנה',cm:[['ברטנורא','Bartenura_on_Pirkei_Avot'],['רמב״ם','Rambam_on_Pirkei_Avot'],['תוספות יום טוב','Tosafot_Yom_Tov_on_Pirkei_Avot']]},
W:{he:'פרשת השבוע',n:7,u:'פסוק'},
T:{he:'תהילים',en:'Psalms',n:150,u:'פסוק',cm:[['רש״י','Rashi_on_Psalms'],['אבן עזרא','Ibn_Ezra_on_Psalms'],['רד״ק','Radak_on_Psalms'],['מצודת דוד','Metzudat_David_on_Psalms']]},
M:{he:'משלי',en:'Proverbs',n:31,u:'פסוק',cm:[['רש״י','Rashi_on_Proverbs'],['אבן עזרא','Ibn_Ezra_on_Proverbs'],['מצודת דוד','Metzudat_David_on_Proverbs']]}};
const ALY=['ראשון','שני','שלישי','רביעי','חמישי','שישי','שביעי'],wcm=b=>[['רש״י','Rashi_on_'+b],['תרגום אונקלוס','Onkelos_'+b],['רמב״ן','Ramban_on_'+b],['אבן עזרא','Ibn_Ezra_on_'+b],['ספורנו','Sforno_on_'+b]];
const ASK=['קוראים את הפסוק בקול, כל אחד פעם אחת. איזו מילה עצרה כל אחד מכם?','בוחרים פסוק אחד מהפרק לשלוח למישהו. למי, ולמה דווקא הוא?','פותחים מפרש אחד. מה הוא ראה בפסוק שלא ראיתם לבד?','איזה פסוק הכי רחוק ממך היום? תסבירו אחד לשני.','מה כאן עוד לא ברור? סמנו ״לא הבנתי״, ונסו לענות אחד לשני.','אחד מסביר את הפסוק במילים שלו, והשני שואל רק שאלות.'];
const SEF='https://www.sefaria.org.il/',cache={};
const NIK='[\\u0591-\\u05c7]*',SHEM=new RegExp(`י(${NIK})ה${NIK}ו${NIK}ה${NIK}(?![א-ת])`,'g');
const tidy=h=>{const d=new DOMParser().parseFromString(String(h),'text/html');for(const x of d.querySelectorAll('sup,i.footnote,.footnote,.mam-kq-k,.mam-spi-pe,.mam-spi-samekh'))x.remove();for(const x of d.querySelectorAll('br'))x.replaceWith('\n');return d.body.textContent.replace(/\{[פסר]\}|[\u0591-\u05af\u05bd\u05c0\u05c3\u05c4\u05c5\u034f]|׀/g,'').replace(/\u05c7/g,'\u05b8').replace(SHEM,m=>/\u05b4/.test(m)?'יֱיִ':'יְיָ').replace(/[\[\]]/g,'').replace(/[ \t\u00a0\u2009]+/g,' ').replace(/ ?: ?$/,'.').trim()};
async function sef(ref){if(cache[ref])return cache[ref];const r=await fetch(SEF+'api/v3/texts/'+encodeURI(ref)+'?version=hebrew');if(r.status===404)return cache[ref]={t:[],none:1};if(!r.ok)throw 0;const j=await r.json(),w=j.versions&&j.versions[0];return cache[ref]={t:w?w.text:[],n:w?w.versionTitleInHebrew||w.versionTitle:'',l:w?w.license:''}}
let KOH=null;
async function week(){const r=await fetch(SEF+'api/calendars?diaspora=0');if(!r.ok)throw 0;const p=(await r.json()).calendar_items.find(x=>x.title.en==='Parashat Hashavua');return {n:cut(p.displayValue.he,30),al:p.extraDetails.aliyot.slice(0,7).map(x=>cut(x,60))}}
// פרק: רשימת פסוקים, לכל אחד המספר, הטקסט והכתובת המדויקת שלו
async function text(b,c,wk){
 if(b==='K'){KOH=KOH||await (await fetch('/a/kohelet.ca6e7a3a8a.json')).json();return {vs:KOH[c].map((t,i)=>({n:num(i+1,0),t,r:`${c+1}.${i+1}`})),cm:BK.K.cm,at:'נוסח המקרא: כתב יד לנינגרד (Open Scriptures Hebrew Bible, CC BY 4.0), בהשוואה ל״מקרא על פי המסורה״.',u:SEF+'Ecclesiastes.'+(c+1)+'?lang=he'}}
 if(b==='W'){const m=/^([A-Za-z]+) (\d+):(\d+)(?:-(?:(\d+):)?(\d+))?$/.exec(wk.al[c]);if(!m)throw 0;const ref=`${m[1]}.${m[2]}.${m[3]}${m[5]?'-'+(m[4]?m[4]+'.':'')+m[5]:''}`,x=await sef(ref),vs=[];if(!x.t.length)throw 0;(Array.isArray(x.t[0])?x.t:[x.t]).forEach((ch,i)=>[ch].flat().forEach((t,k)=>{const cc=+m[2]+i,v=(i?1:+m[3])+k;vs.push({n:num(v,0),t:tidy(t),r:`${cc}.${v}`,c:cc})}));return {vs,cm:wcm(m[1]),at:`הנוסח: ${x.n}, מתוך ספריא (${x.l}).`,u:SEF+ref+'?lang=he'}}
 const B=BK[b],ref=B.en+'.'+(c+1),x=await sef(ref);if(!x.t.length)throw 0;return {vs:x.t.map((t,i)=>({n:num(i+1,0),t:tidy(t),r:`${c+1}.${i+1}`})),cm:B.cm,at:`הנוסח: ${x.n}, מתוך ספריא (${x.l}).`,u:SEF+ref+'?lang=he'}}
const title=(b,c,wk)=>b==='W'?`${wk?'פרשת '+wk.n:'פרשת השבוע'}, ${ALY[c]}`:`${BK[b].he}, פרק ${num(c+1)}`;
// ---- הצפנה: המפתח נמצא רק בקישור, אחרי #
const b64=a=>{let s='';const u=new Uint8Array(a);for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode(...u.subarray(i,i+8192));return btoa(s).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'')},un64=s=>Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0)),rnd=n=>b64(crypto.getRandomValues(new Uint8Array(n))),TE=new TextEncoder(),TD=new TextDecoder();
const seal=async o=>{const iv=crypto.getRandomValues(new Uint8Array(12)),c=new Uint8Array(await crypto.subtle.encrypt({name:'AES-GCM',iv},R.aes,TE.encode(JSON.stringify(o)))),u=new Uint8Array(12+c.length);u.set(iv);u.set(c,12);return b64(u)};
const unseal=async s=>{try{const u=un64(s);return JSON.parse(TD.decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:u.subarray(0,12)},R.aes,u.subarray(12))))}catch{return null}};
// ---- מצב
const API='/api/room',ICE=[{urls:['stun:stun.l.google.com:19302','stun:stun.cloudflare.com:3478']}];
let R=null,me=cut(mem.get('me',''),20),P=new Map(),S=null,cur=null,my={v:-1,f:0},follow=0,open=null,un=0,log=[],T0=0,tog=0,ending=0,AC=null,wl=null,sheet=null,coach=mem.get('coach',0);
const fresh=(b,c,wk)=>({b,c,wk,nt:[],mk:{},days:[],nx:null,nm:[]});
async function mkroom(id,key){const k=un64(key);if(k.length!==16)throw 0;return {id,key,aes:await crypto.subtle.importKey('raw',k,'AES-GCM',false,['encrypt','decrypt']),a:b64(await crypto.subtle.digest('SHA-256',TE.encode('auth'+key))).slice(0,22),p:rnd(8),after:-1,sv:0,q:[],seen:new Set(),dirty:0}}
const link=()=>`${location.origin}/heder/#r=${R.id}.${R.key}`;
async function call(x){const c=new AbortController(),t=setTimeout(()=>c.abort(),12000);try{const r=await fetch(API,{method:'POST',body:JSON.stringify({id:R.id,a:R.a,p:R.p,...x}),signal:c.signal}),j=await r.json().catch(()=>({}));if(!r.ok)throw Object.assign(new Error(j.error||'net'),{code:r.status});return j}finally{clearTimeout(t)}}
// ---- תקשורת: דרך השרת עד שהטלפונים מחוברים ישירות, ואחר כך ישירות
let busy=0,again=0,tm=0,bad=0,sealing=Promise.resolve();
const live=()=>[...P.values()],near=()=>P.size>0&&live().every(p=>p.open);
function send(o,to){if(!R||R.gone)return;o={...o,i:rnd(6)};if(to)o.to=to;let http=0;const js=JSON.stringify(o);for(const p of live()){if(to&&p.id!==to)continue;if(p.open){try{p.dc.send(js);continue}catch{}}http=1}if(http){sealing=sealing.then(async()=>{R.q.push(await seal(o))});kick(120)}}
const kick=ms=>{clearTimeout(tm);tm=setTimeout(tick,ms)};
async function tick(){if(!R||R.gone)return;if(busy){again=1;return}busy=1;again=0;clearTimeout(tm);await sealing;const q=R.q.splice(0,20),x={after:R.after,sv:R.sv};if(q.length)x.out=q;let sn=0;if(R.dirty&&Date.now()-R.dirty>900){sn=Math.max(Date.now(),R.sv+1);x.snap=await seal(S);x.sv=sn}
 try{const j=await call(x);bad=0;if(sn){R.dirty=0;R.sv=Math.max(sn,j.sv)}else if(j.snap&&j.sv>R.sv){const s=await unseal(j.snap);R.sv=j.sv;if(s&&!R.dirty)adopt(s)}R.after=j.n;who(j.peers);for(const [,f,b] of j.msgs){const o=await unseal(b);if(o)got(f,o)}}
 catch(e){R.q.unshift(...q);bad++;if([401,404,409].includes(e.code))return out(e.code);if(bad>1)stat()}
 busy=0;kick(again||R.q.length?80:bad?Math.min(15000,800*2**bad):document.hidden&&near()?20000:!P.size?2500:near()?(R.dirty?1200:8000):1200)}
function who(ids){for(const id of ids)if(!P.has(id)){const p={id,nm:'',v:-1,open:0,at0:Date.now(),mic:0,cam:0,c:P.size,n:0,chain:Promise.resolve()};P.set(id,p);hi(id,1);if(R.p>id)rtc(p);setTimeout(()=>{if(P.get(id)===p&&!p.pc)rtc(p)},7000)}
 for(const p of live())if(!ids.includes(p.id)){if(!p.open)gone(p)}faces()}
function gone(p){if(!P.delete(p.id))return;try{p.pc&&p.pc.close()}catch{}p.a&&p.a.remove();p.vd&&p.vd.remove();if(p.nm)toast(`${p.nm} כבר לא בחדר`);if(TN)turnOff();follow=0;faces();eyes();pill();vids()}
const hi=(to,q)=>send({t:'hi',nm:me,v:my.v,f:my.f,b:S.b,c:S.c,mic:mic.on,cam:cam.on,q},to);
// ---- מה שמגיע מהחבר
function got(id,o){const p=P.get(id);if(!p||typeof o!=='object'||!o||(o.to&&o.to!==R.p))return;if(o.i){if(R.seen.has(o.i))return;R.seen.add(o.i)}
 const v=Number.isInteger(o.v)?o.v:-1;
 switch(o.t){
 case 'hi':{const first=!p.nm;p.nm=cut(o.nm,20)||'חבר';p.v=v;p.f=o.f;p.mic=o.mic;p.cam=o.cam;if(first)arrive(p);if(o.q)hi(id,0);break}
 case 'sig':p.chain=p.chain.then(()=>sig(p,o)).catch(()=>{});return;
 case 'at':p.v=v;p.f=o.f;if(follow===id&&v>=0)glide(v);eyes();pill();break;
 case 'go':if(BK[o.b]&&Number.isInteger(o.c)){toast(`עוברים אל ${title(o.b,o.c,o.wk)}`);show(o.b,o.c,o.wk,0)}break;
 case 'c':{const x=cut(o.x,500);log.push([p.nm,x,1]);if(sheet==='chat')chat();else{un++;$('un').hidden=false;$('un').textContent=un;toast(`${p.nm}: ${x}`,'c',['להשיב',chat])}ding(1);break}
 case 'cm':if(cur&&cur.vs[v]&&cur.cm[o.k]){if(follow===id||seen(v))panel(v,o.k,0);else toast(`${cur.cm[o.k][0]} על ${where(v)}, מ${/^[א-ת]/.test(p.nm)?'':'-'}${p.nm}`,'c',['לראות',()=>{glide(v);panel(v,o.k,0)}])}break;
 case 'come':if(cur&&cur.vs[v])toast(`${p.nm} מחכה לך ב${where(v)}`,'c',['באים',()=>{glide(v);point(v)}]);ding(1);break;
 case 'mk':mark(cut(o.k,24),o.m==='s'?'s':'q',p.nm,o.on,0);if(o.on)toast(o.m==='s'?`${pre('ל',p.nm)} יש פסוק`:`${p.nm}: לא הבנתי`,'c',v>=0?['לראות',()=>glide(v)]:null);break;
 case 'nt':note(o.n,o.del,0);if(!o.del)toast(`פתק חדש במחברת, ${pre('מ',p.nm)}`,'c',['לראות',notes]);break;
 case 'ask':if(ASK[o.k]){asked(o.k,p.nm)}break;
 case 'tn':TN=o.x&&Number.isInteger(o.x.v)?o.x:null;turn(1);break;
 case 'nx':S.nx=o.x?cut(o.x,20):null;toast(`הפעם הבאה: ${when(S.nx)}`);keep();break;
 case 'med':p.mic=o.mic;p.cam=o.cam;faces();vids();if(o.mic&&!mic.on){$('kmic').classList.add('hot');toast(`המיקרופון של ${p.nm} דולק. גם אתם יכולים`,'c',['לדבר',()=>mic.go()])}break;
 case 'bye':if(p.open||p.nm){p.open=0;gone(p)}}
}
function arrive(p){if(!S.nm.includes(p.nm)){S.nm=[...S.nm.filter(x=>x!==me),me,p.nm].slice(-6);dirty()}const d=new Date().toLocaleDateString('en-CA',{timeZone:'Asia/Jerusalem'});if(!S.days.includes(d)){S.days=[...S.days,d].slice(-400);dirty()}
 faces(p.id);ding(0);try{navigator.vibrate&&navigator.vibrate(60)}catch{}const k=S.days.length;toast(k>1?`${p.nm} כאן. זו הפעם ה-${k} שלכם בחדר הזה.`:`${p.nm} כאן. אפשר להתחיל.`,'c');$('kmic').classList.toggle('hot',!mic.on);$('wait').hidden=true;stat();eyes();save()}
// ---- חיבור ישיר (WebRTC): קול, וידאו ומה שקורה על הדף
function rtc(p){if(p.pc||!self.RTCPeerConnection)return;const pc=p.pc=new RTCPeerConnection({iceServers:ICE}),dc=p.dc=pc.createDataChannel('d',{negotiated:true,id:0});let cs=[],ct=0;p.polite=R.p<p.id;
 dc.onopen=()=>{p.open=1;stat();hi(p.id,0);kick(50)};dc.onclose=()=>{p.open=0;stat();kick(50)};dc.onmessage=e=>{let o;try{o=JSON.parse(e.data)}catch{return}got(p.id,o)};
 pc.onnegotiationneeded=async()=>{try{p.mk=1;await pc.setLocalDescription();send({t:'sig',d:pc.localDescription},p.id)}catch{}finally{p.mk=0}};
 pc.onicecandidate=e=>{if(!e.candidate)return;cs.push(e.candidate);clearTimeout(ct);ct=setTimeout(()=>{send({t:'sig',c:cs},p.id);cs=[]},180)};
 pc.ontrack=e=>{const s=new MediaStream([e.track]);if(e.track.kind==='audio'){p.a&&p.a.remove();p.a=el('audio');p.a.autoplay=true;p.a.srcObject=s;$('snd').append(p.a);p.a.play().catch(()=>toast('נגיעה אחת, והקול יישמע','',['להשמיע',()=>p.a.play()]));hear(p,s)}else{p.vd&&p.vd.remove();p.vd=vid(s);vids()}};
 pc.onconnectionstatechange=()=>{const c=pc.connectionState;if(c==='connected'){p.n=0;p.fail=0}if(c==='failed'){p.open=0;if(p.n++<2)pc.restartIce();else p.fail=1;kick(50)}stat()};
 for(const m of [mic,cam])if(m.tr)p[m.k]=pc.addTrack(m.tr,m.st)}
async function sig(p,o){if(!p.pc)rtc(p);const pc=p.pc;if(!pc)return;if(o.d){const cl=o.d.type==='offer'&&(p.mk||pc.signalingState!=='stable');p.ig=!p.polite&&cl;if(p.ig)return;await pc.setRemoteDescription(o.d);if(o.d.type==='offer'){await pc.setLocalDescription();send({t:'sig',d:pc.localDescription},p.id)}}
 if(o.c)for(const c of o.c)try{await pc.addIceCandidate(c)}catch(e){if(!p.ig)throw e}}
const vid=(s,m)=>{const v=el('video');v.autoplay=true;v.playsInline=true;v.muted=true;v.setAttribute('playsinline','');v.srcObject=s;if(m)v.className='me';v.play().catch(()=>{});return v};
// מיקרופון ומצלמה: נדלקים רק בנגיעה
const media=(k,btnId,want,on,off)=>({k,on:false,tr:null,st:null,async go(){const b=$(btnId);if(!this.tr){try{this.st=await navigator.mediaDevices.getUserMedia(want);this.tr=this.st.getTracks()[0];this.on=true;this.tr.onended=()=>{this.drop()};for(const p of live())if(p.pc)p[k]=p.pc.addTrack(this.tr,this.st);if(k==='sa')hear(null,this.st)}catch(e){toast(e.name==='NotAllowedError'?`הטלפון לא נתן רשות ל${k==='sa'?'מיקרופון':'מצלמה'}. מאשרים בהגדרות הדפדפן, ומנסים שוב.`:`לא הצלחנו להפעיל את ה${k==='sa'?'מיקרופון':'מצלמה'}.`);return}}
 else if(k==='sv')return this.drop();else this.on=this.tr.enabled=!this.on;this.ui();if(this.on&&live().some(p=>!p.open&&Date.now()-p.at0>12000)){for(const p of live())if(!p.open)p.fail=1;R.told=0;stat()}},drop(){for(const p of live())if(p.pc&&p[k]){try{p.pc.removeTrack(p[k])}catch{}p[k]=null}this.tr&&this.tr.stop();this.tr=this.st=null;this.on=false;this.ui()},
 ui(){const b=$(btnId);b.setAttribute('aria-pressed',this.on);b.classList.remove('hot');b.querySelector('span').textContent=this.on?on:off;send({t:'med',mic:mic.on,cam:cam.on});vids();faces()}});
const mic=media('sa','kmic',{audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true}},'מדברים','לדבר'),cam=media('sv','kcam',{video:{facingMode:'user',width:{ideal:480},height:{ideal:480},frameRate:{ideal:20}}},'מצולם','וידאו');
let ears=[];function hear(p,s){if(!AC)return;try{const a=AC.createAnalyser();a.fftSize=512;AC.createMediaStreamSource(s).connect(a);ears=ears.filter(x=>x.p!==p);ears.push({p,a,d:new Uint8Array(256)})}catch{}}
setInterval(()=>{if(document.hidden)return;for(const x of ears){x.a.getByteFrequencyData(x.d);let m=0;for(let i=3;i<60;i++)m+=x.d[i];const f=$('fc-'+(x.p?x.p.id:'me'));if(f)f.classList.toggle('spk',m/57>38&&(x.p?!!x.p.mic:mic.on))}},120);
function vids(){const b=$('vids');for(const p of live())if(p.vd){if(p.cam&&!p.vd.isConnected)b.prepend(p.vd);if(!p.cam)p.vd.remove()}const m=b.querySelector('.me');if(cam.on&&!m)b.append(vid(cam.st,1));if(!cam.on&&m)m.remove();b.hidden=!b.children.length}
function ding(k){if(!AC)return;try{const t=AC.currentTime;(k?[660]:[523,784]).forEach((f,i)=>{const o=AC.createOscillator(),g=AC.createGain();o.frequency.value=f;g.gain.setValueAtTime(0,t+i*.13);g.gain.linearRampToValueAtTime(k?.05:.09,t+i*.13+.02);g.gain.exponentialRampToValueAtTime(.0001,t+i*.13+.5);o.connect(g).connect(AC.destination);o.start(t+i*.13);o.stop(t+i*.13+.55)})}catch{}}
// ---- ראש החדר
const ini=n=>(String(n).trim()[0]||'?');
function faces(nw){const f=$('faces');f.textContent='';const a=el('span',ini(me),'fc');a.id='fc-me';a.title=me;f.append(a);live().forEach((p,i)=>{p.c=i%3+1;const x=el('span',ini(p.nm),'fc f'+p.c+(p.nm?'':' off')+(nw===p.id?' in':''));x.id='fc-'+p.id;x.title=p.nm;f.append(x)});if(!P.size)f.append(el('span','?','fc none'));stat()}
const names=()=>live().map(p=>p.nm).filter(Boolean).join(' ו');
function stat(){if(!R)return;const s=$('stat');s.textContent='';const n=names();if(bad>1){s.append('מתחברים מחדש…');return}if(!P.size){s.append('מחכים לחבר');return}if(!n){s.append('מישהו נכנס…');return}s.append(`${n} כאן`);const m=Math.floor(tog/60),x=el('small',live().some(p=>p.fail)?'הקול לא עובר ברשת הזאת':m?`${m===1?'דקה':m+' דקות'} ביחד`:near()||live().every(p=>p.open||Date.now()-p.at0>12000)?'מחוברים':'מתחברים…');s.append(x);if(live().some(p=>p.fail)&&!R.told){R.told=1;toast('ברשת הזאת הקול לא עובר ישירות. הדף והצ׳אט ממשיכים לעבוד, ואפשר לדבר בשיחת וואטסאפ רגילה.')}}
setInterval(()=>{if(!R||R.gone||!P.size||!names())return;tog++;if(tog%60===0)stat();if(tog%20===0){const x=restIn();if(x<=10&&x>0&&!R.wn){R.wn=1;toast('בעוד כמה דקות נכנסת השבת או החג, והחדר נח. מה שכתבתם נשמר.')}}if(rest())bye(2)},1000);
// ---- הדף
let sz=mem.get('kf',25);const zoom=d=>{sz=Math.min(38,Math.max(19,sz+d));mem.set('kf',sz);document.documentElement.style.setProperty('--kf',sz+'px')};
const where=v=>`${BK[S.b].u} ${cur.vs[v].n}`,key=v=>`${S.b==='W'?cur.cm[0][1].slice(9):S.b}.${cur.vs[v].r}`;
let sq=0;
async function show(b,c,wk,mine){const q=++sq;if(b==='W'&&!wk){try{wk=await week()}catch{return toast('הפרשה לא נטענה. בודקים את הקליטה, ומנסים שוב.')}}
 S.b=b;S.c=c;S.wk=b==='W'?wk:null;cur=null;open=null;my.v=-1;my.f=0;for(const p of live())p.v=-1;turnOff(1);if(mine){send({t:'go',b,c,wk:S.wk});dirty()}
 $('bk').textContent=title(b,c,S.wk)+' ▾';const V=$('vs');V.textContent='';V.append(el('p','הדף נטען…','src'));$('att').textContent='';$('cf').hidden=true;
 let t;try{t=await text(b,c,S.wk)}catch{if(q!==sq)return;V.textContent='';V.append(el('p','הדף לא נטען מספריא.'),btn('לנסות שוב',()=>show(b,c,wk,0)));return}if(q!==sq)return;cur=t;V.textContent='';
 t.vs.forEach((x,i)=>{const r=el('div',null,'pk'),p=el('p',x.t);r.dataset.i=i;r.append(el('b',x.n,'n'),p);r.tabIndex=0;r.setAttribute('role','button');r.setAttribute('aria-label',`${where(i)}: ${x.t}`);r.onclick=()=>tap(i);r.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();tap(i)}};const m=el('div',null,'mk');m.hidden=true;p.after(m);const w=el('div');w.append(p,m);r.append(w);V.append(r)});
 const a=el('a','לדף בספריא');a.href=t.u;a.target='_blank';a.rel='noopener';$('att').append(t.at+' ',a);$('cf').hidden=false;$('pv').disabled=c===0;$('nx').disabled=c===BK[b].n-1;marks();if(mine!==2)scrollTo(0,0);setTimeout(look,300);save()}
const row=i=>$('vs').querySelector(`.pk[data-i="${i}"]`);
function seen(i){const r=row(i);if(!r)return false;const b=r.getBoundingClientRect();return b.bottom>110&&b.top<innerHeight-170}
let quiet=0;function glide(i){const r=row(i);if(!r)return;quiet=Date.now()+900;const b=r.getBoundingClientRect(),t=scrollY+b.top-Math.max(130,(innerHeight-b.height)*.32);scrollTo({top:t,behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})}
function point(i){my.v=i;my.f=1;send({t:'at',v:i,f:1});eyes();pill()}
function tap(i){if(open&&open.i===i){shutp();my.f=0;send({t:'at',v:i,f:0});eyes();return}point(i);panel(i,-1,0);if(coach<3){mem.set('coach',++coach);hint()}}
// מה שעל המסך עכשיו נשלח לחבר, כדי שיראה איפה אני גם בלי נגיעה
let lk=0;function look(){if(!cur||!R)return;const y=innerHeight*.36;let b=-1;for(const r of $('vs').querySelectorAll('.pk')){if(r.getBoundingClientRect().top<=y)b=+r.dataset.i;else break}if(b<0)b=0;if(my.f&&seen(my.v))return;if(b!==my.v||my.f){my.v=b;my.f=0;send({t:'at',v:b,f:0});eyes()}pill()}
addEventListener('scroll',()=>{if(Date.now()>quiet){clearTimeout(lk);lk=setTimeout(look,220)}else{clearTimeout(lk);lk=setTimeout(()=>{look();pill()},950)}},{passive:true});
for(const e of ['touchmove','wheel'])addEventListener(e,()=>{if(follow&&Date.now()>quiet){follow=0;pill();toast('חזרתם לגלול לבד')}},{passive:true});
function eyes(){for(const e of $('vs').querySelectorAll('.eye'))e.remove();for(const r of $('vs').querySelectorAll('.pk'))r.classList.remove('me','fr');if(!cur)return;if(my.f&&row(my.v))row(my.v).classList.add('me');for(const p of live()){const r=row(p.v);if(!r||!p.nm)continue;if(p.f)r.classList.add('fr');let y=r.querySelector('.eye');if(!y){y=el('span',null,'eye');r.append(y)}const i=el('i',ini(p.nm),'f'+p.c);i.title=p.nm+' כאן';y.append(i)}}
function pill(){const b=$('pill');b.className='';b.textContent='';if(TN){turnPill(b);return}const p=follow?P.get(follow):live().find(p=>p.nm&&p.v>=0&&!seen(p.v));if(!cur||!p){b.hidden=true;return}b.hidden=false;if(follow){b.append(btn(`הדף שלכם הולך עם ${p.nm}`,()=>{}),btn('לעצור',()=>{follow=0;pill()}));return}b.append(btn(`${p.nm} ב${where(p.v)}. לקפוץ לשם`,()=>{glide(p.v);if(p.f)point(p.v)}),btn('להישאר ביחד',()=>{follow=p.id;glide(p.v);pill()}))}
// ---- פסוק פתוח: מפרשים, סימון ומחברת
function shutp(){if(open){open.e.remove();open=null}}
function panel(i,k,mine){shutp();const e=el('div',null,'pn'),t=el('div',null,'r'),box=el('div'),a=el('div',null,'r');cur.cm.forEach(([he],n)=>{t.append(btn(he,()=>pickc(n,1)))});e.append(t,box,a);row(i).after(e);open={i,e,k:-1};
 const ky=key(i),has=m=>(S.mk[ky]||{})[m]||[];const s=btn('הפסוק שלי',()=>{const on=!has('s').includes(me);mark(ky,'s',me,on,1,i);s.classList.toggle('on',on)},has('s').includes(me)?'on':''),q=btn('לא הבנתי',()=>{const on=!has('q').includes(me);mark(ky,'q',me,on,1,i);q.classList.toggle('on',on)},has('q').includes(me)?'on':'');a.append(s,q,btn('לכתוב במחברת',()=>notes(i)));if(P.size)a.append(btn('לקרוא לחבר לכאן',()=>{send({t:'come',v:i});toast('ההודעה נשלחה')}));
 async function pickc(n,m){open.k=n;[...t.children].forEach((b,x)=>b.classList.toggle('on',x===n));if(m)send({t:'cm',v:i,k:n});const [he,id]=cur.cm[n],ref=`${id}.${cur.vs[i].r}`,o=open;box.textContent='';box.append(el('p','טוען…','src'));
  try{const x=await sef(ref);if(open!==o||o.k!==n)return;box.textContent='';const T=[x.t].flat(9).filter(Boolean);if(!T.length)box.append(el('p',`${he}: אין פירוש על ${BK[S.b].u==='משנה'?'המשנה הזאת':'הפסוק הזה'} בספריא.`,'src'));else for(const h of T){const p=el('p',null,'kt'),s=String(h),m=/^\s*<b>(.*?)<\/b>([\s\S]*)$/.exec(s);if(m)p.append(el('b',tidy(m[1])),' ',tidy(m[2]));else p.textContent=tidy(s);box.append(p)}const l=el('a',`${he}, מתוך ספריא`),s=el('p',null,'src');l.href=SEF+ref+'?lang=he';l.target='_blank';l.rel='noopener';l.style.color='inherit';s.append(l);if(x.l)s.append(` · ${x.n} · ${x.l}`);box.append(s)}
  catch{if(open===o&&o.k===n){box.textContent='';box.append(btn('לא נטען. לנסות שוב',()=>pickc(n,0)))}}}
 if(k>=0)pickc(k,mine)}
function mark(ky,m,nm,on,mine,v){const x=S.mk[ky]=S.mk[ky]||{},l=(x[m]||[]).filter(y=>y!==nm);if(on)l.push(cut(nm,20));x[m]=l;if(!x.s?.length&&!x.q?.length)delete S.mk[ky];if(Object.keys(S.mk).length>400)delete S.mk[Object.keys(S.mk)[0]];marks();if(mine){send({t:'mk',k:ky,m,on,v});dirty()}}
function marks(){if(!cur)return;cur.vs.forEach((_,i)=>{const r=row(i);if(!r)return;const b=r.querySelector('.mk'),x=S.mk[key(i)]||{};b.textContent='';if(x.s?.length)b.append(el('span','הפסוק של '+x.s.join(' ושל '),'s'));if(x.q?.length)b.append(el('span','לא ברור '+x.q.map(n=>pre('ל',n)).join(' ו'),'q'));b.hidden=!b.children.length})}
// ---- קוראים בתורות
let TN=null;const order=()=>[R.p,...P.keys()].sort();
function turnOff(q){if(!TN)return;TN=null;turn(!q)}
function turn(mv){for(const r of $('vs').querySelectorAll('.tn'))r.classList.remove('tn');$('kturn').setAttribute('aria-pressed',!!TN);if(TN&&cur&&row(TN.v)){shutp();row(TN.v).classList.add('tn');if(mv)glide(TN.v)}pill()}
function turnPill(b){b.hidden=false;b.className='t';const mine=TN.p===R.p,p=P.get(TN.p);b.append(el('span',mine?'תורך לקרוא':`התור של ${p?p.nm:'החבר'}`));if(mine)b.append(btn(TN.v===cur.vs.length-1?'סיימנו את הפרק':'קראתי',()=>{if(TN.v>=cur.vs.length-1){send({t:'tn',x:null});TN=null;turn();toast('קראתם את כל הפרק ביחד.');return}const o=order();TN={v:TN.v+1,p:o[(o.indexOf(R.p)+1)%o.length]};send({t:'tn',x:TN});turn(1)}))}
$('kturn').onclick=()=>{if(TN){send({t:'tn',x:null});TN=null;turn();return}if(!P.size)return toast('קוראים בתורות כששניכם בחדר.');if(!cur)return;TN={v:Math.max(0,my.v),p:R.p};send({t:'tn',x:TN});turn(1);if(!mic.on)$('kmic').classList.add('hot')};
// ---- חלונות
function sh(k,t){sheet=k;$('sht').textContent=t;const b=$('shb');b.textContent='';$('sheet').hidden=false;$('veil').hidden=false;b.scrollTop=0;return b}
function close(){sheet=null;$('sheet').hidden=$('veil').hidden=true}$('shx').onclick=$('veil').onclick=close;addEventListener('keydown',e=>e.key==='Escape'&&close());
function chat(){un=0;$('un').hidden=true;const b=sh('chat','צ׳אט'),l=el('div',null,'lg');if(!log.length)l.append(el('p','מה שכותבים כאן נראה רק בחדר, ולא נשמר אחרי שיוצאים.','src'));for(const [n,x,o] of log){const p=el('p',null,o?'b':'a');if(o)p.append(el('small',n));p.append(x);l.append(p)}
 const f=el('form',null,'say'),i=el('input'),s=el('button');i.maxLength=500;i.placeholder='כותבים כאן';i.setAttribute('aria-label','הודעה');i.autocomplete='off';s.setAttribute('aria-label','שליחה');s.innerHTML='<svg><use href="#i-send"/></svg>';f.append(i,s);f.onsubmit=e=>{e.preventDefault();const x=i.value.trim();if(!x)return;if(!P.size)return toast('החבר עוד לא בחדר.');log.push([me,x,0]);send({t:'c',x});chat()};b.append(l,f);b.scrollTop=1e6;if(matchMedia('(pointer:fine)').matches||log.length)i.focus()}
$('kchat').onclick=()=>sheet==='chat'?close():chat();
function note(n,del,mine){if(!n||typeof n.i!=='string')return;S.nt=S.nt.filter(x=>x.i!==n.i);if(!del)S.nt.push({i:cut(n.i,12),x:cut(n.x,600),n:cut(n.n,20),w:cut(n.w,60)});S.nt=S.nt.slice(-60);if(mine){send({t:'nt',n,del});dirty()}if(sheet==='notes')notes()}
function notes(v){const b=sh('notes','המחברת שלכם'),f=el('form'),t=el('textarea'),w=Number.isInteger(v)&&cur?`${title(S.b,S.c,S.wk)}, ${where(v)}`:title(S.b,S.c,S.wk);t.rows=3;t.maxLength=600;t.setAttribute('aria-label','מה למדתם');t.placeholder='מה למדתם? שניכם רואים, ושניכם כותבים';const s=el('button','לכתוב');s.style.marginTop='8px';f.append(el('p',w,'src'),t,s);f.onsubmit=e=>{e.preventDefault();if(t.value.trim())note({i:rnd(6),x:t.value.trim(),n:me,w},0,1);notes()};
 const u=el('ul',null,'nts');u.style.marginTop='16px';for(const n of [...S.nt].reverse()){const li=el('li',n.x),m=el('small',`${n.n} · ${n.w} `);if(n.n===me)m.append(btn('מחיקה',()=>note(n,1,1)));li.append(m);u.append(li)}b.append(f,u)}
function books(){const b=sh('books','מה לומדים?'),g=el('div',null,'chs w'),c=el('div',null,'chs');let bk=S.b;const dr=()=>{g.textContent=c.textContent='';for(const [k,B] of Object.entries(BK))g.append(btn(B.he,()=>{bk=k;dr()},k===bk?'on':''));c.className='chs'+(bk==='W'?' w':'');for(let i=0;i<BK[bk].n;i++)c.append(btn(bk==='W'?ALY[i]:num(i+1,0),()=>{close();show(bk,i,null,1)},bk===S.b&&i===S.c?'on':''))};dr();b.append(g,el('h3','איזה פרק?'),c);if(P.size)b.append(el('p','הדף נפתח אצל שניכם.','src'))}
$('bk').onclick=books;$('pv').onclick=()=>show(S.b,S.c-1,S.wk,1);$('nx').onclick=()=>show(S.b,S.c+1,S.wk,1);$('abg').onclick=()=>zoom(3);$('asm').onclick=()=>zoom(-3);
let ak=Math.floor(Math.random()*ASK.length);function asked(k,by){const b=sh('ask',by?`שאלה לשניכם, ${pre('מ',by)}`:'שאלה לשניכם'),p=el('p',ASK[k],'v');p.style.cssText='font-size:26px;line-height:1.5;margin:8px 0 18px';b.append(p,btn('שאלה אחרת',()=>{ak=(k+1)%ASK.length;send({t:'ask',k:ak});asked(ak)},'q'))}
$('kmore').onclick=()=>{if(sheet==='more')return close();const b=sh('more','עוד בחדר'),B=(t,f)=>b.append(btn(t,f,'big'));B('המחברת שלכם'+(S.nt.length?` (${S.nt.length})`:''),()=>notes());B('שאלה לשניכם',()=>{send({t:'ask',k:ak});asked(ak)});B('להחליף ספר או פרק',books);B('לשלוח שוב את הקישור',()=>invite());B('לקבוע את הפעם הבאה',next);B('לסיים להיום',fin);
 b.append(el('p','השיחה עוברת ישירות בין הטלפונים ולא מוקלטת. כדי להתחבר, הטלפון של החבר רואה את כתובת הרשת של הטלפון שלכם. מה שכתבתם במחברת נשמר מוצפן, והמפתח נמצא רק בקישור שלכם: גם אנחנו לא יכולים לקרוא. חדר שלא נכנסו אליו 45 יום נמחק.','src'))};
// ---- הזמנה, פעם הבאה וסיום
const wa=t=>open_('https://wa.me/?text='+encodeURIComponent(t)),open_=u=>self.open(u,'_blank','noopener');
const itext=()=>`בואו נלמד ביחד 📖\n${title(S.b,S.c,S.wk)}. נכנסים מהקישור, בלי הרשמה, ומדברים מתוך הדף:\n${link()}`;
const copy=async(b,t)=>{const o=b.textContent;try{await navigator.clipboard.writeText(t);b.textContent='הועתק'}catch{b.textContent='לא הועתק'}setTimeout(()=>b.textContent=o,1600)};
function wait(){const w=$('wait');w.textContent='';w.hidden=!!P.size;const r=el('div',null,'row'),c=btn('להעתיק קישור',()=>copy(c,link()),'q');r.append(btn('לשלוח לחבר בוואטסאפ',()=>wa(itext())),c);w.append(el('h2',S.nm.length>1?`מחכים ${pre('ל',S.nm.filter(x=>x!==me)[0]||'חבר')}`:'שולחים קישור, והחבר נכנס לכאן'),el('p',S.nx?`קבעתם: ${when(S.nx)}. בינתיים הדף פתוח.`:'בינתיים הדף פתוח, ואפשר להתחיל לקרוא. הקישור נשאר שלכם גם לפעם הבאה.'),r)}
const invite=()=>{const b=sh('inv','הקישור לחדר');b.append(el('p','מי שיש לו את הקישור יכול להיכנס, עד ארבעה ביחד. שולחים רק למי שרוצים ללמוד איתו.'),btn('לשלוח בוואטסאפ',()=>wa(itext()),'big'));const c=btn('להעתיק את הקישור',()=>copy(c,link()),'big');b.append(c)};
const when=s=>{const m=/^(\d{4})-(\d\d)-(\d\d)T(\d\d:\d\d)$/.exec(s||'');if(!m)return '';return `יום ${['ראשון','שני','שלישי','רביעי','חמישי','שישי','שבת'][HC.g(HC.rd(+m[1],+m[2],+m[3]))[3]]}, ${+m[3]}.${+m[2]} בשעה ${m[4]}`};
function next(){const b=sh('next','מתי הפעם הבאה?'),g=el('div',null,'two2'),d=el('input'),t=el('input'),l1=el('label','יום'),l2=el('label','שעה'),o=new Date(Date.now()+7*864e5);d.type='date';t.type='time';d.value=(S.nx||'').slice(0,10)||o.toLocaleDateString('en-CA');t.value=(S.nx||'').slice(11)||'20:30';l1.append(d);l2.append(t);g.append(l1,l2);const s=btn('קבענו',()=>{if(!d.value||!t.value)return;const x=d.value+'T'+t.value;if(holy(HC.rd(...d.value.split('-').map(Number))))return toast('זה יוצא בשבת או בחג, והחדר נח. בוחרים יום אחר.');S.nx=x;send({t:'nx',x});dirty();cal()});s.className='go';s.style.cssText='width:100%;margin-top:14px';b.append(g,s);
 const cal=()=>{const c=sh('next','קבענו'),z=S.nx.replace(/[-:]/g,'')+'00',e=z.slice(0,9)+String(Math.min(23,+z.slice(9,11)+1)).padStart(2,'0')+z.slice(11);c.append(el('p',when(S.nx),'v'),btn('להוסיף ליומן',()=>open_(`https://calendar.google.com/calendar/render?action=TEMPLATE&text=${encodeURIComponent('לומדים ביחד')}&dates=${z}/${e}&ctz=Asia/Jerusalem`),'big'),btn('לשלוח לחבר תזכורת',()=>wa(`קבענו ללמוד ביחד: ${when(S.nx)}.\nנכנסים מכאן:\n${link()}`),'big'),el('p','הקישור לחדר לא נכנס ליומן, כדי שיישאר רק אצלכם. הוא מחכה לכם גם בעמוד הכניסה.','src'))}}
function fin(){const b=sh('fin','סיימתם להיום'),s=el('div',null,'sum'),m=Math.floor(tog/60),n=names()||S.nm.filter(x=>x!==me).join(' ו'),mine=Object.entries(S.mk).filter(([k])=>cur&&cur.vs.some((_,i)=>key(i)===k)),T=[];
 s.append(el('b',title(S.b,S.c,S.wk)),el('p',`${me}${n?' ו'+n:''}${m?` · ${m===1?'דקה':m+' דקות'} ביחד`:''}`));T.push(`למדנו ביחד: ${title(S.b,S.c,S.wk)} 📖`);
 for(const [k,x] of mine)if(x.s?.length){const v=cur.vs.find((_,i)=>key(i)===k);s.append(el('p',v.t,'v'),el('small','הפסוק של '+x.s.join(' ושל ')));T.push(`הפסוק של ${x.s.join(' ושל ')}: ${v.t}`)}
 const w=title(S.b,S.c,S.wk),N=S.nt.filter(x=>x.w.startsWith(w));for(const x of N){s.append(el('p',`${x.n}: ${x.x}`));T.push(`${x.n}: ${x.x}`)}const Q=mine.filter(([,x])=>x.q?.length).length;if(Q)s.append(el('p',Q===1?'פסוק אחד נשאר לא ברור. אפשר לשאול עליו רב.':`${Q} פסוקים נשארו לא ברורים. אפשר לשאול עליהם רב.`));if(S.nx)T.push('הפעם הבאה: '+when(S.nx));
 b.append(s,btn('לשמור ולשלוח בוואטסאפ',()=>wa(T.join('\n')),'big'),btn('לקבוע את הפעם הבאה',next,'big'),btn('לצאת מהחדר',()=>bye(1),'big'))}
$('fin').onclick=fin;$('leave').onclick=e=>{e.preventDefault();if(P.size)fin();else bye(1)};
function toast(t,c,a){const d=el('div',null,c||'');d.setAttribute('role','status');d.append(el('span',t));if(a)d.append(btn(a[0],()=>{d.remove();a[1]()}));$('toasts').append(d);while($('toasts').children.length>2)$('toasts').firstChild.remove();setTimeout(()=>d.remove(),a?9000:5200)}
function hint(){$('hint').textContent=coach<3?'נוגעים בפסוק: החבר רואה איפה אתם, והמפרשים נפתחים.':''}
// ---- שמירה
let sv=0;const dirty=()=>{R.dirty=R.dirty||Date.now();clearTimeout(sv);sv=setTimeout(()=>{kick(10)},1000);save()},keep=()=>save();
function adopt(s){const o=S;S={...fresh('K',0),...s};if(!BK[S.b])S.b='K';for(const k of ['nt','days','nm'])if(!Array.isArray(S[k]))S[k]=[];if(typeof S.mk!=='object'||!S.mk)S.mk={};if(cur&&(o.b!==S.b||o.c!==S.c))show(S.b,S.c,S.wk,0);else{marks();if(sheet==='notes')notes()}}
function save(){if(!R||R.gone)return;const l=mem.get('rooms',[]).filter(x=>x.id!==R.id);l.unshift({id:R.id,k:R.key,n:S.nm.filter(x=>x!==me).slice(-2),t:title(S.b,S.c,S.wk),x:S.nx,at:Date.now()});mem.set('rooms',l.slice(0,8))}
// ---- כניסה ויציאה
async function enter(isNew){try{AC=AC||new (self.AudioContext||self.webkitAudioContext)();AC.resume()}catch{}mem.set('me',me);
 if(isNew&&!S.nm.includes(me))S.nm=[me];const s0=isNew?Date.now():0,j=await call(isNew?{after:-1,sv:s0,new:true,snap:await seal(S)}:{after:-1,sv:R.sv});if(isNew)R.sv=s0;R.after=j.n;if(j.snap&&j.sv>R.sv){const s=await unseal(j.snap);R.sv=j.sv;if(s)S={...fresh('K',0),...s}}if(!S.nm.includes(me)){S.nm=[...S.nm,me].slice(-6);R.dirty=1}
 history.replaceState(null,'','#r='+R.id+'.'+R.key);$('door').hidden=true;$('room').hidden=false;document.title='לומדים ביחד | שם טוב';zoom(0);hint();faces();wait();who(j.peers);await show(S.b,S.c,S.wk,0);kick(200);
 try{wl=await navigator.wakeLock?.request('screen')}catch{}}
document.addEventListener('visibilitychange',async()=>{if(!R||R.gone||document.hidden||$('room').hidden)return;kick(50);try{wl=await navigator.wakeLock?.request('screen')}catch{}});
function drop(){if(!R||R.gone)return;for(const p of live())if(p.open)try{p.dc.send(JSON.stringify({t:'bye'}))}catch{}try{navigator.sendBeacon(API,JSON.stringify({id:R.id,a:R.a,p:R.p,after:0,bye:true}))}catch{}}
addEventListener('pagehide',()=>{if(!$('room').hidden)drop()});addEventListener('pageshow',e=>{if(e.persisted&&!$('room').hidden)location.reload()});
async function bye(k){if(R.gone)return;close();if(R.dirty)try{await sealing;const s=Math.max(Date.now(),R.sv+1);await call({after:R.after,sv:s,snap:await seal(S)})}catch{}save();drop();R.gone=1;for(const m of [mic,cam])m.tr&&m.tr.stop();for(const p of live())try{p.pc&&p.pc.close()}catch{}P.clear();$('room').hidden=true;$('door').hidden=false;history.replaceState(null,'','/heder/');scrollTo(0,0);door(k)}
function out(c){R.gone=1;$('room').hidden=true;$('door').hidden=false;const d=$('dc');d.textContent='';d.append(el('h1',c===409?'החדר מלא':'החדר הזה כבר לא קיים'),el('p',c===409?'בחדר יש כבר ארבעה. מחכים שמישהו יצא, או פותחים חדר חדש.':'אולי הקישור לא הועתק עד הסוף, ואולי עברו יותר מ-45 יום מהפעם האחרונה.'),Object.assign(btn('לפתוח חדר חדש',()=>{location.href='/heder/';location.reload()}),{className:'go'}))}
const nameIn=()=>{const l=el('label','איך קוראים לך?'),i=el('input');i.maxLength=20;i.autocomplete='given-name';i.value=me;i.placeholder='שם פרטי';l.append(i);return [l,i]};
function door(k,b0,c0){const d=$('dc');d.textContent='';
 if(rest()){d.append(el('h1','החדר נח'),el('p','בשבת ובחג לא נכנסים לחדר. אחרי צאת השבת או החג הוא נפתח שוב, והקישור שלכם מחכה.'));return}
 d.append(el('h1',k===2?'שבת שלום':k===1?'להתראות בפעם הבאה':'לומדים ביחד, גם מרחוק'));if(k!==1)d.append(el('p','חדר לשניים: מדברים, ורואים את אותו דף. שולחים קישור, והחבר בפנים. בלי הרשמה ובחינם.'));
 const [l,i]=nameIn();let bk=b0||'K',ch=c0||0;const g=el('div',null,'pick'),dr=()=>{g.textContent='';for(const [x,B] of Object.entries(BK))g.append(btn(x===b0&&c0!=null?title(x,ch):B.he,()=>{bk=x;ch=x===b0?c0||0:0;dr()},x===bk?'on':''))};dr();const t=el('label','מה לומדים?');
 const go=btn('לפתוח חדר',async()=>{me=cut(i.value.trim(),20);if(!me){i.focus();return}go.disabled=true;go.textContent='פותחים…';try{const wk=bk==='W'?await week():null;R=await mkroom(rnd(10),rnd(16));S=fresh(bk,ch,wk);tog=0;log=[];await enter(1)}catch(e){R=null;go.disabled=false;go.textContent='לפתוח חדר';er.textContent=e.code===429?'היום נפתחו הרבה חדרים. מנסים שוב מחר.':'החדר לא נפתח. בודקים את הקליטה, ומנסים שוב.'}},'go'),er=el('p',null,'src');er.setAttribute('role','alert');d.append(l,t,g,go,er);
 const old=mem.get('rooms',[]).filter(x=>Date.now()-x.at<45*864e5);if(old.length){const u=el('ul',null,'back');u.append(el('li','החדרים שלכם'));for(const x of old.slice(0,4)){const li=el('li'),a=el('a',x.n?.length?`עם ${x.n.join(' ו')}`:'חדר שפתחתם');a.href=`#r=${x.id}.${x.k}`;a.append(el('small',x.x&&x.x>new Date().toISOString().slice(0,16)?when(x.x):x.t));a.onclick=e=>{e.preventDefault();history.replaceState(null,'',a.href);start()};li.append(a);u.append(li)}d.append(u)}}
async function start(){const h=decodeURIComponent(location.hash.slice(1)),m=/^r=([\w-]{14})\.([\w-]{22})$/.exec(h),n=/^n=([KATMW])\.(\d+)$/.exec(h);
 if(rest())return door();if(!m){if(/^r=/.test(h)){R={};return out(404)}return n?door(0,n[1],Math.min(BK[n[1]].n,Math.max(1,+n[2]))-1):door()}
 const d=$('dc');d.textContent='';d.append(el('p','פותחים את הדלת…'));
 try{R=await mkroom(m[1],m[2]);const j=await call({peek:true,after:0});S=fresh('K',0);if(j.snap){const s=await unseal(j.snap);if(s)S={...S,...s}}R.sv=0;const host=S.nm.filter(x=>x!==me);d.textContent='';const [l,i]=nameIn();
  d.append(el('h1',host.length?(j.peers.length?`${host[0]} מחכה לך בפנים`:me&&S.nm.includes(me)?`החדר עם ${host[0]}`:`${host[0]} רוצה ללמוד איתך`):'החדר שלכם'),el('p',title(S.b,S.c,S.wk)+(S.days.length>1?`. נפגשתם כאן ${S.days.length} פעמים.`:'.')+(S.nx?` קבעתם: ${when(S.nx)}.`:'')),l);
  const er=el('p',null,'src'),go=btn('נכנסים',async()=>{me=cut(i.value.trim(),20);if(!me){i.focus();return}go.disabled=true;try{tog=0;log=[];await enter(0)}catch(e){if([401,404,409].includes(e.code))return out(e.code);go.disabled=false;er.textContent='לא הצלחנו להיכנס. בודקים את הקליטה, ומנסים שוב.'}},'go');er.setAttribute('role','alert');d.append(go,er,el('p','בלי הרשמה. המיקרופון נדלק רק אם נוגעים בו, ושום דבר לא מוקלט.','src'))}
 catch(e){if([401,404].includes(e.code)||!e.code&&e.name!=='AbortError'&&e.name!=='TypeError')return out(404);d.textContent='';d.append(el('h1','אין חיבור'),el('p','בודקים את הקליטה, ומנסים שוב.'),btn('לנסות שוב',start,'go'))}}
$('kmic').onclick=()=>mic.go();$('kcam').onclick=()=>cam.go();addEventListener('hashchange',()=>{if($('room').hidden)start()});
self._t={rest,sunset,holy,HC,tidy,state:()=>({S,P:live().map(p=>({nm:p.nm,open:p.open,v:p.v,mic:p.mic})),my,after:R&&R.after,sv:R&&R.sv})};
start()})();
