{
const $=i=>document.getElementById(i),el=(t,x,c)=>{const e=document.createElement(t);if(x!=null)e.textContent=x;if(c)e.className=c;return e};
const F={ך:'כ',ם:'מ',ן:'נ',ף:'פ',ץ:'צ'},nf=s=>[...s].map(c=>F[c]||c).join('');
const only=s=>s.replace(/[^א-ת]/g,''),VAL=Object.fromEntries([...'אבגדהוזחטיכלמנסעפצקרשת'].map((c,i)=>[c,i<9?i+1:i<18?(i-8)*10:(i-17)*100]));
const gem=s=>[...nf(only(s))].reduce((a,c)=>a+(VAL[c]||0),0);
// אותיות של מספר: ט״ו וט״ז, גרש וגרשיים
const num=(n,g=1)=>{let s='';n%=1000;while(n>=400){s+='ת';n-=400}if(n>=100){s+='קרש'[Math.floor(n/100)-1];n%=100}if(n===15)s+='טו';else if(n===16)s+='טז';else{if(n>=10){s+='יכלמנסעפצ'[Math.floor(n/10)-1];n%=10}if(n)s+='אבגדהוזחט'[n-1]}return !g?s:s.length<2?s+'׳':s.slice(0,-1)+'״'+s.slice(-1)};
const mem={get(k,d){try{return JSON.parse(localStorage.getItem('st_'+k))??d}catch{return d}},set(k,v){try{localStorage.setItem('st_'+k,JSON.stringify(v))}catch{}}};
const SITE=(self.PATHS||/(^|\.)wayofisrael\.co\.il$/.test(location.hostname))?location.origin+'/':'',L=(t,s)=>SITE?`${t}${s}`:'';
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

const DAYS=['ראשון','שני','שלישי','רביעי','חמישי','שישי','שבת'];
const verse=n=>{const s=nf(only(n));if(!s)return null;const k=s[0]+s[s.length-1],p=D.pairs[k];return p?{t:p[0][0],r:`${p[0][1]} ${num(p[0][2],0)}, ${num(p[0][3],0)}`,ok:1}:{t:D.fb[s[0]][0],r:`${D.fb[s[0]][1]} ${num(D.fb[s[0]][2],0)}, ${num(D.fb[s[0]][3],0)}`,ok:0,k}};
// מסמן את האות הראשונה ואת האחרונה, עם הניקוד שלהן
const mark=(e,v)=>{e.textContent='';const m=[...v.t.matchAll(/[א-ת][\u05b0-\u05c7]*/g)],a=m[0],z=m[m.length-1];e.append(el('b',a[0]),v.t.slice(a[0].length,v.ok?z.index:undefined));if(v.ok)e.append(el('b',v.t.slice(z.index)))};
const S={name:mem.get('n',''),bd:mem.get('d',''),sex:mem.get('x','m'),sun:mem.get('s',false)};let demo=!S.name;
const nameNow=()=>S.name||'נועם',bdNow=()=>S.bd||(demo?'1990-05-12':'');
const fmt=r=>{const g=HC.g(r);return `${g[2]}.${g[1]}.${g[0]}`};
const birth=()=>{const d=bdNow();if(!/^\d{4}-/.test(d))return null;const [y,m,q]=d.split('-').map(Number);if(y<1900||y>2100)return null;let r=HC.rd(y,m,q);const w=HC.g(r)[3];if(S.sun)r++;return {r,w,h:HC.from(r)}};
const today=()=>{const t=new Date();return HC.rd(t.getFullYear(),t.getMonth()+1,t.getDate())};
const sedra=r=>{const s=r+((6-HC.g(r)[3])+7)%7,i=(s-PAR.start)/7;return PAR.names[PAR.idx.charCodeAt(i)-48]||null};
const eqs=(ul,n,skip)=>{ul.textContent='';const l=(D.gem[n]||[]).filter(x=>x[0].replace(/[^א-ת]/g,'')!==skip);for(const x of l){const li=el('li',x[0]);if(x[1])li.append(' ',el('small',x[1].replace(/(\d+):(\d+)/,(_,a,b)=>num(+a,0)+', '+num(+b,0))));ul.append(li)}return l.length};
function shem(){const n=nameNow(),v=verse(n),o=only(n);$('nm').textContent=n;$('nm').className='nm'+(o.length>5?' l':'');
 if(!v){$('hv').textContent='כותבים את השם באותיות עבריות';$('hs').textContent='';return}
 mark($('hv'),v);$('hs').textContent=(v.ok?v.r:`${v.r}. לא מצאנו פסוק מתאים שמתחיל ב-${v.k[0]} ומסתיים ב-${v.k[1]}, ולכן זה פסוק שמתחיל כמו השם.`)+(demo?' · שם לדוגמה, כתבו את שלכם':'');
 const b=birth();$('ics').hidden=!b;if(b){const f=S.sex==='f',h=b.h;$('hd1').textContent=`יום ההולדת העברי של ${n}`;$('hdate').textContent=`${num(h.d)} ב${h.m} ${'ה׳'+num(h.y)}`;
  const t=today();let y=HC.from(t).y,nx=HC.anniv(h,y);if(nx<t)nx=HC.anniv(h,++y);const dd=nx-t,ag=y-h.y;
  $('hnext').textContent=dd===0?`היום! מזל טוב, ${ag} שנים.`:`יום ההולדת הבא: יום ${DAYS[HC.g(nx)[3]]}, ${fmt(nx)}. ${dd===1?'מחר':`בעוד ${dd} ימים`}, ומתחיל בערב שלפני.`;
  const bm=h.y+(f?12:13),br=HC.anniv(h,bm),rows=[['היום שבו נולד'+(f?'ה':''),(S.sun?`ליל יום ${DAYS[(b.w+1)%7]} (אחרי השקיעה)`:'יום '+DAYS[b.w])],['פרשת השבוע אז',sedra(b.r)],[f?'פרשת בת המצווה':'פרשת בר המצווה',sedra(br)&&`${sedra(br)} (${fmt(br)})`]];
  const cur=Math.max(0,HC.from(t).y-h.y-(HC.anniv(h,HC.from(t).y)>t?1:0)),p=D.ps[cur];if(cur>=0&&p)rows.push(['פרק התהילים לשנה הזאת',`פרק ${num(cur+1)}: ״${p[0]}״`]);
  rows.push(...xfacts(S.sun?(b.w+1)%7:b.w));$('facts').textContent='';for(const [a,c] of rows)if(c){const d=el('div');d.append(el('dt',a),el('dd',c));$('facts').append(d)}
 }else{$('hd1').textContent='מתי יום ההולדת העברי?';$('hdate').textContent='';$('hnext').textContent='כותבים תאריך לידה למעלה, ורואים את התאריך העברי, את פרשת הלידה ואת יום ההולדת הבא.';$('facts').textContent=''}
 const g=gem(n);$('lt').textContent='';for(const c of o){const s=el('span',c);s.append(el('i',VAL[F[c]||c]));$('lt').append(s)}const s=el('span',g,'sum');s.append(el('i','ביחד'));$('lt').append(s);
 $('eqh').textContent=eqs($('eq'),g,o)?`גם אלה הם ${g}:`:`נסו לחבר ל-${g} עוד שם, ולראות מה יוצא.`;two();shem3(n,b);faces(n);mem.set('n',S.name);mem.set('d',S.bd);mem.set('x',S.sex);mem.set('s',S.sun)}
function two(){const b=$('n2').value.trim(),g=gem(b);$('eq2').textContent='';if(!g){$('g2').textContent='';return}const t=g+gem(nameNow()),k=eqs($('eq2'),t,'');$('g2').textContent=`${nameNow()} ו${b}: ${t}.`+(k?' וזה גם:':' לא מצאנו לזה ביטוי יפה, וגם זה בסדר.')}
for(const [i,k] of [['name','name'],['bd','bd'],['sex','sex']]){$(i).value=S[k];$(i).addEventListener('input',e=>{S[k]=e.target.value.trim();demo=false;shem();if(k!=='bd')blessSync(1)})}
$('sun').checked=S.sun;$('sun').onchange=e=>{S.sun=e.target.checked;shem()};$('n2').oninput=two;
const copy=async(b,t)=>{const o=b.textContent;try{await navigator.clipboard.writeText(t);b.textContent='הועתק'}catch{b.textContent='לא הצלחנו להעתיק'}setTimeout(()=>b.textContent=o,1600)};
$('cpv').onclick=e=>{const v=verse(nameNow());if(v)copy(e.target,`הפסוק של ${nameNow()}: "${v.t}" (${v.r})${L('\n'+SITE,'')}`)};
$('ics').onclick=()=>{const b=birth();if(!b)return;const p=n=>String(n).padStart(2,'0'),dt=r=>{const g=HC.g(r);return g[0]+p(g[1])+p(g[2])};let y=HC.from(today()).y,ev='',k=0;for(;k<10;y++){const r=HC.anniv(b.h,y);if(r<today())continue;k++;ev+=`BEGIN:VEVENT\r\nUID:shemtov-${dt(r)}-${gem(nameNow())}@wayofisrael.co.il\r\nDTSTAMP:${dt(today())}T000000Z\r\nDTSTART;VALUE=DATE:${dt(r)}\r\nDTEND;VALUE=DATE:${dt(r+1)}\r\nSUMMARY:יום הולדת עברי: ${nameNow()} (${num(b.h.d)} ב${b.h.m})\r\nEND:VEVENT\r\n`}
 const a=el('a');a.href=URL.createObjectURL(new Blob([`BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//ShemTov//HE\r\n${ev}END:VCALENDAR\r\n`],{type:'text/calendar'}));a.download='יום הולדת עברי.ics';a.click();$('icsn').textContent=self.claude?'בתצוגה הזאת אין הורדות. באתר עצמו נפתח קובץ ליומן.':'הקובץ ירד. פותחים אותו, והתאריכים נכנסים ליומן.'};
// ---- ברכה
const OC={bd:['יום הולדת',(n,f)=>`מזל טוב ליום ההולדת! שתהיה לך שנה של בריאות, שמחה ושם טוב.`],bm:['בר או בת מצווה',(n,f)=>f?'מזל טוב לבת המצווה! שתלכי בדרך שלך, עם לב טוב ושם טוב.':'מזל טוב לבר המצווה! שתלך בדרך שלך, עם לב טוב ושם טוב.'],wd:['חתונה',()=>'מזל טוב! שתבנו בית של אהבה, שמחה ושלום.'],br:['לידה',(n,f)=>`מזל טוב לשם החדש בעולם! ${f?'שתגדל':'שיגדל'} לתורה, לשמחה ולשם טוב.`],hz:['חיזוק',(n,f)=>f?'חושבים עלייך. את לא לבד.':'חושבים עליך. אתה לא לבד.'],td:['תודה',()=>'תודה. יש אנשים שהשם שלהם הולך לפניהם.']};
const BG={moon:'ירח',dawn:'זריחה',stars:'כוכבים',sea:'ים',oil:'שמן',klaf:'קלף',photo:'תמונה שלכם'};const B={o:'bd',bg:'moon',own:0,md:'v',sh:'p',ac:0,img:null};
const MD={v:'פסוק וברכה',a:'לפי אותיות השם'},SH={p:'פוסט',s:'סטטוס'};
const AC={א:['אהבה','אור','אושר'],ב:['ברכה','בריאות','בטחון'],ג:['גילה','גבורה','גאולה'],ד:['דעת','דבש','דרך צלחה'],ה:['הצלחה','הדר','השראה'],ו:['ושמחה','ושלום','ותקוה'],ז:['זכות','זוהר','זמרה'],ח:['חן','חכמה','חסד'],ט:['טוב לב','טהרה','טל של ברכה'],י:['ישועה','ידידות','יושר'],כ:['כח','כבוד','כתר שם טוב'],ל:['לב שמח','לימוד','לבלוב'],מ:['מזל טוב','מנוחה','מאור פנים'],נ:['נחת','נעימות','נצח'],ס:['סייעתא דשמיא','סבלנות','סיפוק'],ע:['עוז','עושר','עדינות'],פ:['פרנסה','פריחה','פלא'],צ:['צמיחה','צדקה','צחוק'],ק:['קדושה','קורת רוח','קומה זקופה'],ר:['רפואה','רוגע','רינה'],ש:['שמחה','שלום','שפע'],ת:['תקוה','תבונה','תודה']};
const acro=n=>{const seen={};return [...only(n)].map(c=>{const k=F[c]||c,i=seen[k]=(seen[k]??-1)+1;return [c,AC[k][(B.ac+i)%3]]})};
const chips=(id,m,k,cb)=>{for(const [v,t] of Object.entries(m)){const b=el('button',Array.isArray(t)?t[0]:t);b.type='button';b.dataset.v=v;b.onclick=()=>{B[k]=v;cb()};$(id).append(b)}};
const hot=()=>{for(const [i,k] of [['occ','o'],['bgs','bg'],['mds','md'],['shs','sh']])for(const b of $(i).children)b.classList.toggle('on',b.dataset.v===B[k])};
const blessSync=r=>{if(r)$('bn').value=S.name;if(!B.own)$('bt').value=OC[B.o][1]($('bn').value,S.sex==='f');hot();draw()};
chips('occ',OC,'o',()=>{B.own=0;blessSync()});chips('bgs',BG,'bg',()=>{hot();if(B.bg==='photo'&&!B.img)$('ph').click();draw()});
chips('mds',MD,'md',()=>{hot();draw()});chips('shs',SH,'sh',()=>{hot();draw()});$('acn').onclick=()=>{B.ac++;draw()};
$('ph').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{B.img=await createImageBitmap(f,{imageOrientation:'from-image'});B.bg='photo';hot();draw()}catch{$('shn').textContent='לא הצלחנו לפתוח את התמונה. נסו תמונה אחרת.'}};$('phb').onclick=()=>$('ph').click();
$('bn').oninput=()=>blessSync();$('bf').value=mem.get('f','');$('bf').oninput=()=>{mem.set('f',$('bf').value);draw()};$('bt').oninput=()=>{B.own=1;draw()};
const bname=()=>$('bn').value.trim()||nameNow();
const enc=()=>btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify([bname(),$('bf').value.trim(),$('bt').value.trim(),...(B.md==='a'?[acro(bname()).map(x=>x[1])]:[])])))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
const link=()=>L(' לפתיחה: '+SITE,'#b='+enc());
const moon=new Image();moon.onload=()=>draw();moon.src=getComputedStyle(document.querySelector('.hero')).backgroundImage.match(/url\("?([^")]+)/)[1];
const wrap=(c,t,w)=>{const n=wrap0(c,t,w).length;while(n>1&&w>200&&wrap0(c,t,w-20).length===n)w-=20;return wrap0(c,t,w)};const wrap0=(c,t,w)=>{const o=[];let l='';for(const x of t.split(/\s+/)){const q=l?l+' '+x:x;if(c.measureText(q).width>w&&l){o.push(l);l=x}else l=q}if(l)o.push(l);return o};
if(!SITE)$('shn').textContent='זו תצוגה מוקדמת. הקישור האישי לברכה יצורף להודעה כשהדף יעלה לאתר.';
const paint=(c,W,H,bg)=>{const G=(st,y0=0,y1=H)=>{const g=c.createLinearGradient(0,y0,0,y1);st.forEach(([o,v])=>g.addColorStop(o,v));return g},fill=s=>{c.fillStyle=s;c.fillRect(0,0,W,H)};let sd=7;const rnd=()=>(sd=(sd*16807)%2147483647)/2147483647;
 const stars=(n,h)=>{for(let i=0;i<n;i++){c.globalAlpha=.25+rnd()*.75;c.fillStyle='#fff6d5';c.beginPath();c.arc(rnd()*W,rnd()*h,rnd()<.04?5:1+rnd()*2,0,7);c.fill()}c.globalAlpha=1};
 const hill=(y,a,col,ph)=>{c.fillStyle=col;c.beginPath();c.moveTo(0,H);for(let x=0;x<=W;x+=20)c.lineTo(x,y+Math.sin(x/190+ph)*a+Math.sin(x/77+ph*2)*a*.3);c.lineTo(W,H);c.fill()};
 const cover=im=>{const s=Math.max(W/im.width,H/im.height),w=im.width*s,h=im.height*s;c.drawImage(im,(W-w)/2,(H-h)/2,w,h)};
 if(bg==='moon'&&moon.naturalWidth){cover(moon);fill(G([[0,'#0c1c3c00'],[.45,'#0c1c3caa'],[1,'#0c1c3cee']],H*.2))}
 else if(bg==='photo'&&B.img){cover(B.img);fill(G([[0,'#0007'],[.3,'#0004'],[.55,'#000a'],[1,'#000e']]))}
 else if(bg==='dawn'){fill(G([[0,'#1b1842'],[.5,'#5b2a55'],[.72,'#c4563f'],[.84,'#f2a94e']]));stars(60,H*.25);const sy=H*.8,g=c.createRadialGradient(W*.3,sy,0,W*.3,sy,380);g.addColorStop(0,'#fff1c2cc');g.addColorStop(.22,'#ffd47a88');g.addColorStop(1,'#ffd47a00');fill(g);hill(H*.83,34,'#6e2c33',1);hill(H*.89,28,'#3d1a2a',3.4);hill(H*.945,18,'#1d0d1c',5)}
 else if(bg==='stars'){fill(G([[0,'#050a1f'],[.6,'#14204d'],[1,'#2b2a63']]));stars(420,H);hill(H*.95,20,'#03050f',2)}
 else if(bg==='sea'){fill(G([[0,'#0a2a4a'],[.55,'#0f5d78'],[1,'#0a3049']]));for(let i=0;i<9;i++){c.globalAlpha=.16;hill(H*.66+i*i*5,12+i*2,i%2?'#7fd0d6':'#06263c',i*1.7)}c.globalAlpha=1}
 else{fill(bg==='oil'?G([[0,'#f3e58b'],[1,'#d9c45c']]):bg==='klaf'?'#fbfaf3':'#132a55')}
 if(bg==='klaf'){c.strokeStyle='#8a6a00';c.lineWidth=3;c.strokeRect(38,38,W-76,H-76);c.lineWidth=1;c.strokeRect(52,52,W-104,H-104)}};
let dq=0;function draw(){if(dq)return;dq=requestAnimationFrame(()=>{dq=0;const cv=$('cv'),W=1080,H=B.sh==='s'?1920:1350;if(cv.height!==H)cv.height=H;const c=cv.getContext('2d'),n=bname(),v=verse(n),bg=B.bg,dark=!['oil','klaf'].includes(bg),ink=dark?'#f6f3e7':'#16233f',hi=dark?'#e7dc7a':bg==='oil'?'#6b1f1f':'#8a6a00',acm=B.md==='a',top=B.sh==='s'?220:0;
 c.direction='rtl';c.textAlign='center';c.textBaseline='alphabetic';c.shadowBlur=0;paint(c,W,H,bg);$('acn').hidden=!acm;$('phb').hidden=bg!=='photo';
 const R=(s,w)=>`${w} ${s}px "Frank Ruhl Libre",David,serif`;c.fillStyle=ink;if(dark){c.shadowColor='#000a';c.shadowBlur=22}
 let s=acm?220:330;do{c.font=R(s,900);s-=8}while(c.measureText(n).width>920&&s>60);let y=(acm?290:470)+top;c.fillText(n,W/2,y);
 if(acm){const l=acro(n).slice(0,12),lh=Math.min(118,(H-y-330)/Math.max(1,l.length));y+=Math.min(130,lh+24);for(const [ch,w] of l){c.textAlign='right';c.font=R(lh*.86,900);c.fillStyle=hi;c.fillText(ch,W*.78,y);c.font=R(lh*.56,500);c.fillStyle=ink;c.fillText(w,W*.78-lh,y-lh*.04);y+=lh}c.textAlign='center';y+=20;c.font='500 40px Rubik,Arial';for(const x of wrap(c,OC[B.o][0]==='תודה'?'תודה מכל הלב':OC[B.o][0]==='חיזוק'?'מחזקים אותך':'מאחלים לך מכל הלב',880).slice(0,2)){c.fillText(x,W/2,y);y+=56}}
 else{y=600+top;if(v){let fs=84,L;do{c.font=R(fs,500);L=wrap(c,v.t,900);fs-=3}while((L.length>4||L.length*(fs*1.5+8)>400)&&fs>34);const lh=fs*1.5+8;y=620+top;
  L.forEach((ln,i)=>{const f=i===0,z=v.ok&&i===L.length-1,m=[...ln.matchAll(/[א-ת][\u05b0-\u05c7]*/g)],A=f?m[0][0]:'',Zi=z?m[m.length-1].index:ln.length,Z=ln.slice(Zi),mid=ln.slice(A.length,Zi);const wA=c.measureText(A).width,wM=c.measureText(mid).width,wZ=c.measureText(Z).width;let x=W/2+(wA+wM+wZ)/2;c.textAlign='right';c.fillStyle=hi;if(A)c.fillText(A,x,y);x-=wA;c.fillStyle=ink;c.fillText(mid,x,y);x-=wM;c.fillStyle=hi;if(Z)c.fillText(Z,x,y);c.fillStyle=ink;c.textAlign='center';y+=lh});
  c.font='400 30px Rubik,Arial';c.fillText(v.r,W/2,y+4);y+=110}
 c.font='500 44px Rubik,Arial';for(const l of wrap(c,$('bt').value,880).slice(0,5)){c.fillText(l,W/2,y);y+=64}}
 const f=$('bf').value.trim();if(f){c.font=R(46,700);c.fillText(f,W/2,Math.min(y+52,H-120))}
 c.shadowBlur=0;c.globalAlpha=.9;c.font='400 26px Rubik,Arial';c.fillText('שם טוב · ידיעת דרך ישראל',W/2,H-(bg==='klaf'?70:46));c.globalAlpha=1;
 const v2=v?`"${v.t}" (${v.r})\n`:'';$('wa').href='https://wa.me/?text='+encodeURIComponent(`${n}, יש לך ברכה${f?' מ-'+f:''} 🌙\n${v2}${v&&v.ok?'הפסוק הזה מתחיל ומסתיים כמו השם שלך.':'הפסוק הזה מתחיל כמו השם שלך.'}${link()}`)})}
$('wa').addEventListener('click',()=>tr('blessing_share'));$('shr').onclick=async()=>{tr('blessing_share');const n=bname();$('cv').toBlob(async b=>{const file=new File([b],'שם טוב.jpg',{type:'image/jpeg'}),d={files:[file],text:`${n}, הפסוק של השם שלך.${link()}`};if(navigator.canShare&&navigator.canShare({files:[file]})&&!self.claude){try{await navigator.share(d)}catch(e){if(e.name!=='AbortError')$('shn').textContent='השיתוף לא נפתח. הכפתור ״בוואטסאפ״ שולח את הקישור.'}}else{const o=$('shn');o.textContent='כאן אי אפשר לשתף תמונה ישירות. לחיצה ארוכה על התמונה שומרת אותה, והכפתור ״בוואטסאפ״ שולח את הקישור.'}},'image/jpeg',.9)};
// ---- מסך הפתיחה של מי שקיבל
function reveal(n,f,t,ac){const v=verse(n);
 const u=$('rac');u.textContent='';if(Array.isArray(ac)){[...only(n)].slice(0,12).forEach((ch,i)=>{const li=el('li');li.append(el('b',ch),' '+String(ac[i]||'').slice(0,24));u.append(li)})}u.hidden=!u.children.length;
 const bk=$('rbk');bk.hidden=!f;bk.textContent=`להחזיר ברכה ל${/^[א-ת]/.test(f)?'':'-'}${f}`;bk.onclick=()=>{shut();$('bn').value=f.slice(0,24);$('bf').value=n;B.own=0;go('bracha');$('bn').value=f.slice(0,24);blessSync()};
 $('rme').value='';$('rf').textContent=f?`ברכה מ${/^[א-ת]/.test(f)?'':'-'}${f}`:'מישהו חשב עליך';const o=[...n];$('rn').textContent='';$('rn').className='nm'+(o.length>5?' l':'');o.forEach((c,i)=>{const s=el('span',c);s.style.display='inline-block';s.style.whiteSpace='pre';s.style.animationDelay=i*.28+'s';$('rn').append(s)});const d=o.length*.28+.5;if(v){mark($('rvv'),v);$('rvs').textContent=v.r+(v.ok?'. מתחיל ומסתיים כמו השם שלך.':'')}$('rt').textContent=t;$('rk').textContent=self.KQ_ON?`לומדים דקה לכבוד ${n}`:'והפסוק של השם שלי?';[...document.querySelectorAll('#rv .af')].forEach((e,i)=>e.style.setProperty('--d',d+i*.7+'s'));$('rv').classList.add('on');$('rk').focus({preventScroll:true})}
const shut=()=>$('rv').classList.remove('on');$('rx').onclick=shut;$('rk').onclick=()=>{shut();if(self.KQ_ON){go('kohelet');chap(6,0)}else{go('shem');$('name').value='';$('name').focus()}};$('rb').onclick=()=>{shut();go('bracha')};$('prv').onclick=()=>reveal(bname(),$('bf').value.trim(),$('bt').value.trim(),B.md==='a'?acro(bname()).map(x=>x[1]):null);
$('rmf').onsubmit=e=>{e.preventDefault();const m=$('rme').value.trim();if(!only(m))return $('rme').focus();shut();tr('blessing_reply_own');S.name=$('name').value=m.slice(0,24);demo=false;shem();go('shem')};addEventListener('keydown',e=>e.key==='Escape'&&shut());
// ---- בוחרים שם
const tr=(n,p)=>{try{self.gtag&&gtag('event',n,p||{})}catch{}};
const e64=o=>btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(o)))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,''),d64=s=>JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0))));
const wa=t=>'https://wa.me/?text='+encodeURIComponent(t),BY=Object.fromEntries(D.names.map(x=>[x[1],x])),SM=Object.fromEntries(SRC.M.map(x=>[x[0],x]));
const WORDS=new Set('ינון זאב אריה צבי אייל מתן עוז לביא רועי ארז אלון תומר עומר שלום שושנה איילת שירה רננה תהילה אמונה אורה גילה איילה ברכה תקווה תפארת'.split(' '));
const NAT=new Set('ירדן כרמל תבור חרמון גולן כנרת גלעד שרון שילה ציון מוריה אפרת נגב ערבה זאב אריה צבי אייל לביא ארז אלון תומר עומר שושנה איילה יונה טל אביב נוגה אשל עדן מעיין שחר שקד גפן אור אורה הדסה תמר דבורה יעל רחל'.split(' '));
const PATHS={tanakh:['אדם מהתנ״ך','אבות, אימהות, נביאים, מלכים וגיבורים','tzadik'],top:['הנפוצים של השנה','עשרת השמות לבנים ולבנות שנולדו ב-2025, ומה כתוב על כל אחד'],now:['שמות של היום','שמות חדשים, עם הפסוק והאותיות של כל אחד'],maora:['שם שמספר מה קרה','שמות שהתנ״ך עצמו מסביר למה ניתנו','maora'],avot:['לזכר מישהו, או על שמו','כותבים שם אהוב, ורואים את השם הזה ושמות קרובים אליו','avot'],par:['פרשת השבוע של הלידה','השמות שמופיעים בפרשה עצמה'],nat:['טבע ומקומות בארץ','שמות של עצים, חיות, מים והרים, מהתנ״ך'],all:['כל השמות','אחד אחד, לפי הסדר שיוצא']};
const BN=Object.assign({x:'a',picks:[],inp:'',date:''},mem.get('bn',{}));let dk=null;
const bsave=()=>mem.set('bn',BN);const bscr=k=>{for(const i of [0,1,2])$('b'+i).hidden=i!==k;scrollTo(0,0)};
const okx=x=>BN.x==='a'?1:x[0]===BN.x||x[0]==='u'||x[0]==='p';
const quote=(m,big)=>{const f=document.createDocumentFragment(),a=el('a',m[3]);a.href=m[4];a.target='_blank';a.rel='noopener';f.append(el('p',m[2],'t'));if(m[5])f.append(el('p','בתרגום: '+m[5]));const p=el('p');p.append(a);f.append(p);return f};
const shuf=a=>{for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a};
function bhome(){dk=null;for(const b of $('bsx').children)b.classList.toggle('on',b.dataset.v===BN.x);$('bres').hidden=!BN.picks.length;$('bres').textContent=`♥ השמות שבחרתי (${BN.picks.length})`;$('bq').hidden=true;bscr(0)}
for(const [v,t] of [['b','בן'],['g','בת'],['a','עוד לא יודעים']]){const b=el('button',t);b.type='button';b.dataset.v=v;b.onclick=()=>{BN.x=v;bsave();for(const q of $('bsx').children)q.classList.toggle('on',q===b)};$('bsx').append(b)}
for(const [k,p] of Object.entries(PATHS)){const b=el('button');b.type='button';b.append(el('span',p[0]),el('small',p[1]));b.onclick=()=>path(k);$('bw').append(b)}
for(const m of SRC.M){const d=el('details');d.append(el('summary',m[1]),quote(m));$('bm').append(d)}
{const d=el('details');d.append(el('summary','ומה לגבי גימטריה?'),quote(['','','תְּקוּפוֹת וְגִימַטְרִיאוֹת, פַּרְפְּרָאוֹת לַחָכְמָה','משנה, אבות ג, יח','https://www.sefaria.org.il/Pirkei_Avot.3.18?lang=he','']));$('bm').append(d)}
function path(k){tr('choose_start',{path:k});const q=$('bq');
 if(k==='avot'){q.textContent='';const l=el('label','על שם מי?'),i=el('input'),b=el('button','מראים לי שמות');i.id='bin';i.maxLength=24;i.value=BN.inp;l.htmlFor='bin';b.style.marginTop='10px';b.onclick=()=>{BN.inp=i.value.trim();if(!only(BN.inp)){i.focus();return}bsave();loved()};i.onkeydown=e=>e.key==='Enter'&&b.click();q.append(l,i,b);q.hidden=false;i.focus();q.scrollIntoView({block:'center'});return}
 if(k==='par'){q.textContent='';const l=el('label','מתי נולד או נולדה, או מתי צפויה הלידה?'),i=el('input'),b=el('button','מראים לי שמות'),n=el('p',null,'src');i.id='bin';i.type='date';i.value=BN.date;l.htmlFor='bin';b.style.marginTop='10px';b.onclick=()=>{const m=/^(\d{4})-(\d\d)-(\d\d)$/.exec(i.value);if(!m||m[1]<1921||m[1]>2099){n.textContent='כותבים תאריך מלא.';return}BN.date=i.value;bsave();let r=HC.rd(+m[1],+m[2],+m[3]),s=sedra(r),h='';for(let j=0;j<4&&s&&!s.split('־').every(y=>PN[y]);j++){h=h||s;r+=7;s=sedra(r)}if(!s){n.textContent='לא מצאנו את הפרשה לתאריך הזה.';return}const L=[...new Set(s.split('־').flatMap(y=>PN[y]))].map(y=>BY[y]).filter(okx);if(!L.length){n.textContent=`בפרשת ${s} לא מצאנו שמות כאלה ברשימה שלנו. אפשר לבחור דרך אחרת.`;return}deck(L,k,(h?`אותה שבת היא ${h}. הפרשה הבאה אחריה: `:'הפרשה: ')+s)};q.append(l,i,b,n);q.hidden=false;q.scrollIntoView({block:'center'});return}
 if(k==='top'){const T=D.top,m=BN.x==='b'?T.b:BN.x==='g'?T.g:T.b.flatMap((n,i)=>[n,T.g[i]]);deck(m.map(n=>BY[n]),k,'השמות הנפוצים ביותר לתינוקות יהודים שנולדו ב-2025, לפי רשות האוכלוסין וההגירה.');return}
 let L=D.names.filter(okx);if(k==='tanakh')L=L.filter(x=>x[0]!=='p'&&x[0]!=='u'&&!WORDS.has(x[1])&&(!x[9]||x[9]==='a'));if(k==='maora')L=L.filter(x=>x[6]);if(k==='nat')L=L.filter(x=>NAT.has(x[1])||x[9]==='n');if(k==='now')L=L.filter(x=>x[9]);
 if(k!=='nat')L=L.filter(x=>x[0]!=='p'||k==='all');deck(shuf(L.slice()),k,'')}
// קרובים לשם אהוב: אותו שם, אותה גימטריה, אותן אותיות, אותה אות ראשונה
function loved(){const n=BN.inp,o=nf(only(n)),g=gem(n),st=[...o].sort().join(''),A=[];const w={};for(const x of D.names){if(!okx(x)&&nf(x[1])!==o)continue;const y=nf(x[1]);let s=9,t='';if(y===o)[s,t]=[0,'השם עצמו'];else if([...y].sort().join('')===st)[s,t]=[1,`אותן אותיות כמו ${n}`];else if(gem(x[1])===g)[s,t]=[2,`אותה גימטריה כמו ${n}: ${g}`];else if(y.length>2&&[...y].every(c=>o.includes(c)))[s,t]=[3,`כל האותיות נמצאות ב${/^[א-ת]/.test(n)?'שם ':''}${n}`];else if(y[0]===o[0])[s,t]=[4,`מתחיל באות ${o[0]}, כמו ${n}`];if(s<9){w[x[1]]=t;A.push([s,x])}}
 A.sort((a,b)=>a[0]-b[0]);if(!A.length){$('bq').append(el('p','לא מצאנו שם קרוב ברשימה שלנו.','src'));return}deck(A.map(a=>a[1]),'avot','',w)}
function deck(L,k,note,why,from){dk={L,i:0,k,note,why:why||{},from,mine:from?[]:null};bscr(1);card()}
const liked=()=>dk.from?dk.mine:BN.picks;
function lay(h,...c){const d=el('div',null,'lay');d.append(el('h4',h),...c);return d}
const vline=x=>{const v=el('p',null,'v');if(!x[2]){const q=verse(x[1]);if(q)mark(v,q);return v}const H=[].concat(x[8]).map(i=>i*2);x[2].split(/([ ־])/).forEach((w,i)=>v.append(H.includes(i)?el('b',w):w));return v},vref=x=>{if(x[2])return `${x[3]} ${num(x[4],0)}, ${num(x[5],0)}`;const q=verse(x[1]);return q?q.r+(q.ok?'. הפסוק מתחיל ומסתיים כמו השם':'. הפסוק מתחיל כמו השם'):''};
function card(){const c=$('bc'),x=dk.L[dk.i];c.textContent='';$('bfrom').hidden=!(dk.note||dk.from);$('bfrom').textContent=dk.from?'הבחירות של מי ששלח לכם מוסתרות. בסוף רואים מה שניכם אהבתם.':dk.note;
 if(!x){if(dk.from){both(BY,dk.from[2],dk.mine);return}mine();return}
 $('bp').textContent=`${dk.i+1} מתוך ${dk.L.length}`+(liked().length?` · ♥ ${liked().length}`:'');c.append(el('div',x[1],'big'),el('p',x[7]));if(dk.why[x[1]])c.append(el('p',dk.why[x[1]]));c.append(vline(x),el('p',vref(x)+(x[6]?'. הפסוק עצמו מסביר את השם.':''),'src'));
 const q=SRC.ND[x[1]];if(q)c.append(lay('מדרש על השם',quote(['','',...q])));
 $('bye').textContent=liked().includes(x[1])?'♥ כבר בלב':'♥ בלב שלי';if(dk.i>0||liked().length){const r=el('div',null,'row');r.style.cssText='justify-content:center;margin-top:14px';if(dk.i>0){const a=el('button','השם הקודם','q');a.style.color='inherit';a.onclick=()=>{dk.i--;card()};r.append(a)}if(liked().length){const e=el('button',dk.from?'סיימתי, מה יצא?':'סיימתי לבחור','q');e.style.color='inherit';e.onclick=()=>{dk.i=dk.L.length;card()};r.append(e)}c.append(r)}
 const t=$('b1').getBoundingClientRect().top;if(t<0)scrollBy(0,t-60)}
$('bno').onclick=()=>{const x=dk.L[dk.i],l=liked(),j=l.indexOf(x[1]);if(j>=0)l.splice(j,1);if(!dk.from)bsave();dk.i++;card()};
$('bye').onclick=()=>{const x=dk.L[dk.i],l=liked();if(!l.includes(x[1]))l.push(x[1]);if(!dk.from)bsave();dk.i++;card()};
$('bx').onclick=()=>bhome();$('bres').onclick=()=>mine();$('ball').onclick=()=>go('shemot');$('nback').onclick=()=>go('bohrim');
const B2=()=>{const b=$('b2i');b.textContent='';const x=el('button','חזרה','q');x.onclick=bhome;x.style.marginBottom='18px';b.append(x);bscr(2);return b};
function mine(){const b=B2(),P=BN.picks.filter(n=>BY[n]);if(!P.length){b.append(el('h2','עוד לא בחרתם שם'),el('p','נוגעים ב״♥ בלב שלי״ בשם שאהבתם, והוא נשמר כאן.','lead'));return}
 b.append(el('h2',P.length===1?'שם אחד בלב':`${P.length} שמות בלב`));const u=el('ul',null,'pk');for(const n of P){const l=el('li'),o=el('button','פרטים'),d=el('button','הסרה','q');l.append(el('b',n),o,d);o.onclick=()=>zeh(n);d.onclick=()=>{BN.picks=BN.picks.filter(y=>y!==n);bsave();mine()};u.append(l)}b.append(u);
 const r=el('div');r.style.cssText='display:grid;gap:14px;max-width:560px';const pool=[...new Set([...P,...shuf((dk&&!dk.from?dk.L:D.names.filter(okx).filter(x=>x[0]!=='p')).map(x=>x[1]).filter(n=>!P.includes(n))).slice(0,Math.max(6,Math.min(14,24-P.length)))])];
 const add=(h,t,bt,f)=>{const d=el('div'),a=el('a',bt,'btn');a.target='_blank';a.rel='noopener';a.style.marginTop='8px';a.onclick=f.t;a.href=f.h;d.append(el('h3',h),el('p',t),a);r.append(d)};
 if(SITE){const z=e64([BN.x,shuf(pool.slice()),P.slice(0,12)]);add('ומה בן או בת הזוג אוהבים?','הבחירות שלכם נשארות מוסתרות. רק אחרי שגם הצד השני בוחר, רואים את השמות ששניכם אהבתם.','שולחים לבן או לבת הזוג',{h:wa(`בחרתי כמה שמות, ואני לא מגלה אילו. עכשיו תורך, ובסוף נראה מה שנינו אהבנו:\n${SITE}#z=${z}`),t:()=>tr('choose_invite')});
 if(P.length>1)add('שואלים את המשפחה',`שולחים ${Math.min(5,P.length)} שמות. כל אחד נוגע בשם אחד, והתשובה חוזרת אליכם בוואטסאפ.`,'שולחים לקבוצה של המשפחה',{h:wa(`איזה שם הכי יפה? נוגעים באחד, והתשובה חוזרת אליי:\n${SITE}#v=${e64(P.slice(0,5))}`),t:()=>tr('family_vote')})}else r.append(el('p','זו תצוגה מוקדמת. השליחה לבן הזוג ולמשפחה עובדת בכתובת של האתר.','src'));b.append(r)}
// אחרי ששני הצדדים בחרו
function both(_,a,m,back){const b=B2(),s=m.filter(n=>a.includes(n)&&BY[n]);tr('choose_match',{matches:s.length});if(s.length){b.append(el('p',s.length===1?'יש שם אחד ששניכם אהבתם':`יש ${s.length} שמות ששניכם אהבתם`,'lead c'));for(const n of s){const k=el('button',n,'both');k.onclick=()=>zeh(n);b.append(k)}b.append(el('p','נוגעים בשם, ורואים מה כתוב עליו.','c'))}else b.append(el('h2','עוד לא נפגשתם על אותו שם'),el('p','לפעמים צריך עוד סיבוב. אפשר לשלוח את הבחירות שלכם, ולהמשיך משם ביחד.','lead'));
 const r=el('div',null,'row');r.style.justifyContent='center';if(!back&&SITE){const k=el('a','שולחים את התוצאה בחזרה','btn');k.target='_blank';k.rel='noopener';k.href=wa((s.length?`יש ${s.length===1?'שם אחד':s.length+' שמות'} ששנינו אהבנו! רוצה לראות?`:'עוד לא נפגשנו על אותו שם. אלה הבחירות שלי:')+`\n${SITE}#y=${e64([s,m.slice(0,12)])}`);r.append(k)}
 const o=m.filter(n=>!s.includes(n)&&BY[n]);if(o.length&&back){b.append(el('h3','ועוד שמות שהצד השני אהב'));const u=el('ul',null,'pk');for(const n of o){const l=el('li'),k=el('button','פרטים');k.onclick=()=>zeh(n);l.append(el('b',n),k);u.append(l)}b.append(u)}b.append(r)}
function vote(L){const b=B2();b.append(el('h2','איזה שם הכי יפה?'),el('p','נוגעים בשם אחד. הבחירה נפתחת כהודעת וואטסאפ, ואתם שולחים אותה למי ששאל.','lead'));for(const n of L){const k=el('a',n,'both');k.style.cssText='display:block;text-decoration:none';k.target='_blank';k.rel='noopener';k.href=wa(`הבחירה שלי: ${n} ♥`);k.onclick=()=>tr('vote');b.append(k);if(BY[n])b.append(el('p',[BY[n][7],vref(BY[n])].filter(Boolean).join('. '),'c src'))}}
// דף של שם אחד
function zeh(n){const x=BY[n],b=B2(),c=el('div',null,'dk'),v=verse(n);tr('name_final');b.firstChild.onclick=()=>BN.picks.length?mine():bhome();c.append(el('div',n,'big'),el('p',x[7]),vline(x),el('p',vref(x),'src'));const q=SRC.ND[n];if(q)c.append(lay('מדרש על השם',quote(['','',...q])));
 const e=el('ul',null,'eq'),k=eqs(e,gem(n),only(n)),g=lay('גימטריה',el('p',`${n} = ${gem(n)}`+(k?'. גם אלה:':''))),sm=D.names.filter(y=>y[1]!==n&&gem(y[1])===gem(n)).map(y=>y[1]);if(k)g.append(e);if(sm.length)g.append(el('p','שמות עם אותה גימטריה: '+sm.slice(0,6).join(', ')+'.'));c.append(g);{const o=el('div',null,'otv');otdraw(o,n,0);for(const d of o.children)d.style.background='#16233f0d';c.append(lay('אות אחרי אות, מתהילים קי״ט',o))}if(v&&v.ok&&x[2]){const p=el('p',null,'t');mark(p,v);c.append(lay('פסוק שמתחיל ומסתיים כמו השם',p,el('p',v.r,'src')))}
 c.append(lay('השם והנשמה',quote(SM.ari)),lay('ומה שכל אחד קונה לעצמו',quote(SM.shlosha)));b.append(c);const r=el('div',null,'row');r.style.cssText='justify-content:center;margin-top:18px';const y=el('button','מכינים תמונה עם השם');y.onclick=()=>{$('bn').value=n;if(x[0]==='g'||x[0]==='b')S.sex=$('sex').value=x[0]==='g'?'f':'m';B.o='br';B.own=0;go('bracha');blessSync()};r.append(y);b.append(r,el('p','לפני שמחליטים כדאי להתייעץ עם רב.','c src'))}
// ---- המשפחה
const ROL={i:'אמא',a:'אבא',b:'בן',g:'בת',m:'סבתא',s:'סבא'};let FM=mem.get('fm',[['','i'],['','a'],['','b']]),FG=null,FC=[],fx=0;
const VS=FAM.v.map(v=>{const T=v[0].split(/([ ־])/),w=[];T.forEach((t,i)=>{const o=nf(only(t));if(i%2===0&&o&&!/יְיָ/.test(t))w.push([i,o[0]])});return {t:v[0],T,w,r:`${v[1]} ${num(v[2],0)}, ${num(v[3],0)}`}});
// מילה אחת לכל שם. עדיפות: ברצף ובסדר, בסדר, בכל סדר
function fit(v,I){const w=v.w,n=I.length;for(let i=0;i+n<=w.length;i++)if(I.every((c,j)=>w[i+j][1]===c))return [0,I.map((_,j)=>w[i+j][0])];const u=[];let p=0;for(const c of I){while(p<w.length&&w[p][1]!==c)p++;if(p===w.length)break;u.push(w[p++][0])}if(u.length===n)return [1,u];const s=new Set(),z=[];for(const c of I){const f=y=>y[1]===c&&!s.has(y[0]),k=w.find(y=>f(y)&&!DULL.has(nf(only(v.T[y[0]]))))||w.find(f);if(!k)return null;s.add(k[0]);z.push(k[0])}return [2,z]}
const DULL=new Set('מה כי את אל על לא אשר הנה כל עד אם גם או מן בין מי זה זאת הוא היא הם בו לו לי לך לכם כן אז אך עם אלה כמו למען יש אין אני אתה הזה'.split(' ').map(nf)),find=I=>VS.map(v=>{const f=fit(v,I);return f&&{v,m:f[1],s:f[0]*30+v.w.length+f[1].filter(i=>DULL.has(nf(only(v.T[i])))).length*12-(v.r==='תהילים קלג, א'||v.r==='תהילים קכח, ג'?20:0)}}).filter(Boolean).sort((a,b)=>a.s-b.s);
function plan(M){const ini=L=>L.map(x=>nf(only(x[0]))[0]),all=find(ini(M));if(all.length)return all.slice(0,12).map(o=>[[M,o]]);const P=M.filter(x=>'iams'.includes(x[1])),K=M.filter(x=>'bg'.includes(x[1]));if(P.length&&K.length){const a=find(ini(P)),b=find(ini(K));if(a.length&&b.length)return Array.from({length:Math.min(8,Math.max(a.length,b.length))},(_,i)=>[[P,a[i%a.length]],[K,b[i%b.length]]])}
 const o=[];for(let i=0;i<M.length;){let n=M.length-i,f=[];while(n&&!(f=find(ini(M.slice(i,i+n)))).length)n--;if(!n){i++;continue}o.push([M.slice(i,i+n),f[0]]);i+=n}return o.length?[o]:[]}
const joinN=L=>L.length<2?L.join(''):L.slice(0,-1).join(', ')+' ו'+L[L.length-1];
const good=()=>FM.filter(x=>only(x[0]));
function frows(){const f=$('ff');f.textContent='';FM.forEach((x,i)=>{const r=el('div',null,'fr'),n=el('input'),s=el('select'),d=el('button','×');n.value=x[0];n.maxLength=20;n.placeholder='שם';n.setAttribute('aria-label',`שם ${i+1}`);s.setAttribute('aria-label','מי זה במשפחה');for(const [k,t] of Object.entries(ROL))s.append(new Option(t,k));s.value=x[1];d.type='button';d.setAttribute('aria-label','הסרת השורה');n.oninput=()=>{x[0]=n.value.trim();fx=0;fsave()};s.onchange=()=>{x[1]=s.value;fx=0;fsave()};d.onclick=()=>{FM.splice(i,1);frows();fsave()};r.append(n,s,d);f.append(r)});$('fadd').hidden=FM.length>=10}
$('fadd').onclick=()=>{FM.push(['','b']);frows();$('ff').lastChild.querySelector('input').focus()};
const fsave=()=>{if(!FG)mem.set('fm',FM);fam()};
$('fown').onclick=()=>{FG=null;FM=mem.get('fm',[['','i'],['','a'],['','b']]);fhead();frows();fam();scrollTo(0,0)};
const fhead=()=>{const g=!!FG;$('fh').textContent=g?`הפסוק של ${joinN(FM.map(x=>x[0]))}`:'כל המשפחה בפסוק אחד';$('fl').textContent=g?'לכל אחד מהם יש מילה בפסוק, לפי האות הראשונה של השם. אפשר למצוא פסוק גם למשפחה שלכם.':'כותבים את השמות, ומקבלים פסוק שיש בו מילה לכל אחד מכם, לפי האות הראשונה של השם.';$('ff').hidden=g;$('fadd').hidden=g||FM.length>=10;$('fown').hidden=!g};
function fam(){const M=good(),o=$('fo');if(M.length<2){o.hidden=true;return}FC=plan(M);o.hidden=false;fprof();const box=$('fvs');box.textContent='';if(!FC.length)box.append(el('p','לא מצאנו פסוק לשמות האלה.'));else{fx%=FC.length;for(const [L,h] of FC[fx]){const v=el('p',null,'fv v'),w=el('div',null,'who');h.v.T.forEach((t,i)=>{if(h.m.includes(i)){const m=/^[א-ת][\u05b0-\u05c7]*/.exec(t);v.append(el('b',m?m[0]:t[0]),t.slice((m?m[0]:t[0]).length))}else v.append(t)});L.forEach((x,j)=>{const s=el('span');s.append(el('b',x[0]),h.v.T[h.m[j]]);w.append(s)});box.append(v,el('p',h.v.r,'src'),w)}}
 $('fmore').hidden=FC.length<2;
 const a=M.find(x=>x[1]==='a'),i=M.find(x=>x[1]==='i'),c=a&&i;$('fcp').hidden=!c;if(c){const g=gem(a[0])+gem(i[0]);$('fct').textContent=`${i[0]} ו${a[0]}`;const k=eqs($('fce'),g,'');$('fcg').textContent=`בגימטריה: ${gem(i[0])} ועוד ${gem(a[0])}, ביחד ${g}.`+(k?` גם אלה הם ${g}:`:'');$('fcq').textContent='אִישׁ וְאִשָּׁה זָכוּ, שְׁכִינָה בֵּינֵיהֶן';const s=$('fcs');s.textContent='';const l=el('a','רבי עקיבא, תלמוד בבלי, סוטה יז ע״א');l.href='https://www.sefaria.org.il/Sotah.17a?lang=he';l.target='_blank';l.rel='noopener';l.style.color='inherit';s.append(l,'. רש״י מפרש: ״שהרי חלק את שמו ושיכנו ביניהן, יו״ד באיש וה״י באשה״.')}
 const K=M.filter(x=>'bg'.includes(x[1])),P=M.filter(x=>'ai'.includes(x[1])),pl=new Set(nf(P.map(x=>only(x[0])).join('')));const kk=K.filter(x=>[...nf(only(x[0]))].some(y=>pl.has(y)));$('fkd').hidden=!(P.length&&kk.length);const kl=$('fkl');kl.textContent='';for(const x of kk){const p=el('p',null,'kl2');for(const ch of x[0])p.append(pl.has(F[ch]||ch)?el('b',ch):el('i',ch));for(const e of p.children)if(e.tagName==='B')e.style.color='var(--oil)';kl.append(p)}
 $('fbl').hidden=!K.length;const bs=$('fbs');bs.textContent='';const W=[];for(const x of K){const f=x[1]==='g',v=f?'יְשִׂימֵךְ אֱלֹהִים כְּשָׂרָה רִבְקָה רָחֵל וְלֵאָה':'יְשִׂמְךָ אֱלֹהִים כְּאֶפְרַיִם וְכִמְנַשֶּׁה',d=el('div',null,'bl');d.append(el('h3',x[0]),el('p',v,'v'));bs.append(d);W.push(`${x[0]}:\n${v}`)}const all=[FAM.b['Num6.24'],FAM.b['Num6.25'],FAM.b['Num6.26']];if(K.length){const d=el('div',null,'bl');d.append(el('h3',K.length>1?'ולכל ילד:':'וממשיכים:'));for(const t of all)d.append(el('p',t,'v'));bs.append(d);$('fbw').href=wa(`ברכת הילדים לערב שבת\n\n${W.join('\n\n')}\n\n${all.join('\n')}`+(SITE?`\n\n${SITE}#mishpacha`:''))}
 fdraw()}
$('fmore').onclick=()=>{fx++;fam()};$('fbw').onclick=()=>tr('kids_blessing');
const flink=()=>L('\nגם למשפחה שלכם יש פסוק: '+SITE,'#f='+e64(good().map(x=>x.slice(0,2))));
let fq=0;function fdraw(){if(fq)return;fq=requestAnimationFrame(()=>{fq=0;const c=$('fcv').getContext('2d'),W=1080,H=1350,M=good();if(!FC.length)return;c.direction='rtl';c.textAlign='center';c.textBaseline='alphabetic';c.shadowBlur=0;c.fillStyle='#132a55';c.fillRect(0,0,W,H);if(moon.naturalWidth){c.drawImage(moon,0,0,W,H);const g=c.createLinearGradient(0,200,0,H);g.addColorStop(0,'#0c1c3c22');g.addColorStop(.4,'#0c1c3cb0');g.addColorStop(1,'#0c1c3cf2');c.fillStyle=g;c.fillRect(0,0,W,H)}c.shadowColor='#0c1c3c';c.shadowBlur=24;
 const R=(s,w)=>`${w} ${s}px "Frank Ruhl Libre",David,serif`,V=FC[fx],nm=M.map(x=>x[0]).join(' · ');let s=92;c.fillStyle='#f6f3e7';let NL;do{c.font=R(s,900);NL=wrap(c,nm,920).map(l=>l.replace(/^· | ·$/g,''));s-=4}while(NL.length>2&&s>40);let y=250;for(const l of NL){c.fillText(l,W/2,y);y+=s*1.25}
 let fs=V.length>1?66:92,LN;const mk=()=>V.map(([,h])=>{const it=h.v.T.map((t,i)=>[t,h.m.includes(i)]),ls=[[]];let w=0;c.font=R(fs,500);for(let i=0;i<it.length;i+=2){const t=it[i][0]+(it[i+1]?it[i+1][0]:''),q=c.measureText(t).width;if(w+q>930&&ls[ls.length-1].length){ls.push([]);w=0}ls[ls.length-1].push([t,it[i][1]]);w+=q}return ls});const lh=()=>fs*1.5;for(;;fs-=3){LN=mk();const h=LN.reduce((a,l)=>a+l.length*lh()+90,0);if(h<=H-y-150||fs<34)break}
 const hh=LN.reduce((a,l)=>a+l.length*lh()+90,0);y=Math.max(y+60,y+(H-130-y-hh)/2+lh()*.6);LN.forEach((ls,k)=>{for(const l of ls){c.font=R(fs,500);let tot=0;for(const [t] of l)tot+=c.measureText(t).width;let x=W/2+tot/2;c.textAlign='right';for(const [t,m] of l){const wT=c.measureText(t).width;if(m){const a=/^[א-ת][\u05b0-\u05c7]*/.exec(t),A=a?a[0]:t[0],wA=c.measureText(A).width;c.fillStyle='#e7dc7a';c.fillText(A,x,y);c.fillStyle='#f6f3e7';c.fillText(t.slice(A.length),x-wA,y)}else{c.fillStyle='#f6f3e7';c.fillText(t,x,y)}x-=wT}y+=lh()}c.textAlign='center';c.font='400 30px Rubik,Arial';c.fillStyle='#f6f3e7';c.fillText(V[k][1].v.r,W/2,y);y+=90});
 c.shadowBlur=0;c.globalAlpha=.9;c.font='400 26px Rubik,Arial';c.fillText('שם טוב · ידיעת דרך ישראל',W/2,H-46);c.globalAlpha=1})}
$('fsh').onclick=()=>{tr('family_share');const V=FC[fx];if(!V)return;const t=`${joinN(good().map(x=>x[0]))}, כולנו בפסוק אחד:\n${V.map(([,h])=>`"${h.v.t}" (${h.v.r})`).join('\n')}${flink()}`;$('fcv').toBlob(async b=>{const file=new File([b],'המשפחה בפסוק אחד.jpg',{type:'image/jpeg'}),d={files:[file],text:t};if(navigator.canShare&&navigator.canShare({files:[file]})&&!self.claude){try{await navigator.share(d);return}catch(e){if(e.name==='AbortError')return}}open(wa(t),'_blank','noopener');const n=$('fsn');n.hidden=false;n.textContent='נפתחה הודעת וואטסאפ. התמונה נמצאת בתחתית הדף, ולחיצה ארוכה עליה שומרת אותה.'},'image/jpeg',.9)};
moon.addEventListener('load',()=>FC.length&&fdraw());
// קישורים שמגיעים מאחרים
function inbox(h){try{const k=h.slice(0,2),v=h.slice(2),st=(a,n=12)=>(Array.isArray(a)?a:[]).slice(0,n).map(x=>String(x).slice(0,20));
 if(k==='z='){const a=d64(v),L=st(a[1],30).filter(n=>BY[n]).map(n=>BY[n]);show('bohrim');if(L.length){tr('partner_open');deck(L,'z','',null,[a[0],0,st(a[2])])}return 1}
 if(k==='y='){const a=d64(v),s=st(a[0]);show('bohrim');both(0,s,[...new Set([...s,...st(a[1])])],1);return 1}
 if(k==='v='){show('bohrim');vote(st(d64(v),5));return 1}
 if(k==='h='){hfrom=v.replace(/[^a-z0-9]/g,'').slice(0,8);tr('dream_friend_open');show('halom');return 1}
 if(k==='g='){const [t,r]=v.split('.');if(t===HM.t&&r&&!HM.got.includes(r)&&HM.got.length<9){HM.got.push(r.slice(0,6));mem.set('hl',HM);tr('dream_tov',{n:HM.got.length})}show('halom');$('hpr').scrollIntoView({block:'center'});return 1}
 if(k==='n='){const n=String(d64(v)).slice(0,24);if(only(n)){S.name=$('name').value=n;demo=false;shem();blessSync(1)}show('shem');$('otb').scrollIntoView();return 1}
 if(k==='f='){const a=d64(v).slice(0,10).map(x=>[String(x[0]).slice(0,20),ROL[x[1]]?x[1]:'b']).filter(x=>only(x[0]));if(a.length>1){FM=a;FG=1;fx=0;tr('family_open')}show('mishpacha');return 1}}catch{show('shem');return 1}return 0}

self.KQ_ON=1;// ---- קהלת: כל הספר. על כל פסוק אפשר לפתוח מפרשים (נטענים מספריא, מילה במילה)
let done=new Set(mem.get('k',[])),cur=Math.min(11,Math.max(0,mem.get('kc',0))),kall=false,kfs=mem.get('kf',24),kopen=null;
const kq1=s=>s.replace(/[\u0591-\u05c7]/g,'').replace(/־/g,' ').replace(/[^א-ת ]/g,'');
const KC=[['רש״י','Rashi_on_Ecclesiastes'],['אבן עזרא','Ibn_Ezra_on_Ecclesiastes'],['מצודת דוד','Metzudat_David_on_Ecclesiastes'],['קהלת רבה','Kohelet_Rabbah']],kcache={};
const kclean=t=>(Array.isArray(t)?t.flat(9):[t]).filter(Boolean).map(s=>String(s).replace(/<sup[^>]*>.*?<\/sup>|<i class="footnote">.*?<\/i>/g,'').replace(/<br\s*\/?>/g,'\n').replace(/<[^>]*>/g,'').replace(/&nbsp;|&thinsp;/g,' ').trim()).filter(Boolean);
async function kload(box,c,v,ti){const [he,id]=KC[ti],ref=`${id}.${c+1}.${v+1}`,url=`https://www.sefaria.org.il/${ref}?lang=he`;box.textContent='טוען…';box.dataset.r=ref;
 try{let r=kcache[ref];if(!r){const x=await fetch(`https://www.sefaria.org.il/api/v3/texts/${ref}?version=hebrew`);if(x.status===404)r={t:[]};else{const j=await x.json(),w=j.versions&&j.versions[0];r={t:w?kclean(w.text):[],n:w&&w.versionTitle,l:w&&w.license}}kcache[ref]=r}
  if(box.dataset.r!==ref)return;box.textContent='';if(!r.t.length){box.append(el('p',`${he} לא כתב על הפסוק הזה.`,'src'));return}
  for(const t of r.t)box.append(el('p',t,'kt'));const a=el('a',`${he} על קהלת ${num(c+1,0)}, ${num(v+1,0)}, מתוך ספריא`);a.href=url;a.target='_blank';a.rel='noopener';const s=el('p',null,'src');s.append(a);if(r.n)s.append(` · מהדורה: ${r.n}${r.l?' · '+r.l:''}`);box.append(s)}
 catch{if(box.dataset.r!==ref)return;box.textContent='';const a=el('a','הטעינה לא הצליחה. לקריאה בספריא');a.href=url;a.target='_blank';a.rel='noopener';box.append(a)}}
function kpanel(row,c,v){const old=document.getElementById('kpn');if(old)old.remove();const key=c+'.'+v;for(const b of document.querySelectorAll('#kbody .vn'))b.setAttribute('aria-expanded',false);if(kopen===key){kopen=null;return}kopen=key;row.querySelector('.vn').setAttribute('aria-expanded',true);tr('kohelet_verse',{chapter:c+1});
 const p=el('div',null,'kpn');p.id='kpn';const tabs=el('div',null,'ktabs'),box=el('div',null,'kbox');KC.forEach(([he],ti)=>{const b=el('button',he,'q');b.onclick=()=>{for(const x of tabs.children)x.classList.toggle('sel',x===b);kload(box,c,v,ti)};tabs.append(b)});
 const s=el('a','שולחים את הפסוק','btn');s.target='_blank';s.rel='noopener';s.href='https://wa.me/?text='+encodeURIComponent(`${D.koh[c][v]}\n(קהלת ${num(c+1,0)}, ${num(v+1,0)})${L('\nמה כתבו עליו: '+SITE,`#k${c+1}.${v+1}`)}`);tabs.append(s);p.append(tabs,box);
 const k=KQ[c];if(k.v.includes(v+1)){const d=el('details'),m=el('summary','מהמקורות על הפסוק הזה');d.append(m);for(const [t,l,u] of k.q){const b=el('blockquote',t),a=el('a',l);a.href=u;a.target='_blank';a.rel='noopener';b.append(a);d.append(b)}p.append(d)}
 row.after(p);tabs.firstChild.click()}
function kch(c,q){const art=el('article');art.id='kc'+(c+1);art.append(el('h2',`פרק ${num(c+1)}`));let n=0;D.koh[c].forEach((t,v)=>{if(q&&!kq1(t).includes(q))return;n++;const row=el('div',null,'pk'),b=el('button',num(v+1,0),'vn'),p=el('p',t);b.setAttribute('aria-label',`פרק ${num(c+1,0)} פסוק ${num(v+1,0)}, מפרשים`);b.setAttribute('aria-expanded',false);p.onclick=b.onclick=()=>kpanel(row,c,v);if(KQ[c].v.includes(v+1))row.classList.add('st');row.append(b,p);art.append(row)});return n?art:null}
function kmap(){const body=$('kbody'),q=kq1($('ks').value).trim();kopen=null;body.textContent='';body.style.setProperty('--kf',kfs+'px');let hits=0;
 if(q){for(let c=0;c<12;c++){const a=kch(c,q);if(a){body.append(a);hits+=a.querySelectorAll('.pk').length}}$('kn').textContent=hits?`נמצאו ${hits} פסוקים`:'לא נמצא בקהלת. אפשר לנסות מילה אחרת.'}
 else{$('kn').textContent='';if(kall)for(let c=0;c<12;c++)body.append(kch(c));else body.append(kch(cur))}
 [...$('kchips').children].forEach((b,i)=>{b.classList.toggle('sel',!q&&!kall&&i===cur);b.classList.toggle('dn',done.has(i))});$('kall').classList.toggle('sel',kall&&!q);$('kall').textContent=kall?'חזרה לפרק אחד':'כל הספר ברצף';
 $('kfoot').hidden=!!q||kall;$('kdone').textContent=done.has(cur)?'✓ למדתם את הפרק':'סיימתי את הפרק';$('kprev').disabled=cur===0;$('knext').disabled=cur===11;
 $('kpt').textContent=done.size===12?'סיימתם את כל קהלת.':done.size?`למדתם ${done.size} מתוך 12 פרקים.`:'';
 $('kinv').href=(self.PATHS?'':'https://shemtov.wayofisrael.co.il')+'/heder/#n=K.'+(cur+1)}
function chap(i,v){cur=i;kall=false;$('ks').value='';mem.set('kc',cur);kmap();tr('kohelet_open',{chapter:i+1});if(v!=null){const r=$('kbody').querySelectorAll('.pk')[v];if(r){kpanel(r,i,v);r.scrollIntoView({block:'start'})}}else $('kread').scrollIntoView()}
for(let i=0;i<12;i++){const b=el('button',num(i+1,0));b.setAttribute('aria-label','פרק '+num(i+1,0));b.onclick=()=>chap(i);$('kchips').append(b)}
$('ks').oninput=kmap;$('kall').onclick=()=>{kall=!kall;$('ks').value='';kmap()};
const kzoom=d=>{kfs=Math.min(36,Math.max(19,kfs+d));mem.set('kf',kfs);$('kbody').style.setProperty('--kf',kfs+'px')};$('kbig').onclick=()=>kzoom(3);$('ksm').onclick=()=>kzoom(-3);
$('kprev').onclick=()=>chap(cur-1);$('knext').onclick=()=>chap(cur+1);$('kdone').onclick=()=>{done.has(cur)?done.delete(cur):done.add(cur);mem.set('k',[...done]);kmap()};$('k7').onclick=()=>{go('kohelet');chap(6,0)};

// ---- גרסה 3: אות אחרי אות (תהילים קי״ט), עוד על התאריך, כל אחד במשפחה, חלום
const OT=D.ot,PSD=[24,48,82,94,81,93,92];let otk=0,fmi=0;
const otlist=(n,k=0)=>{const c={};return [...only(n)].map(ch=>{const b=F[ch]||ch,L1=OT[b];if(!L1)return null;c[b]=(c[b]??-1)+1;const q=L1[(c[b]+k)%8];return [ch,q[0],q[1]]}).filter(Boolean)};
function otdraw(box,n,k){box.textContent='';for(const [ch,t,v] of otlist(n,k)){const d=el('div'),p=el('p',t);p.append(el('small',`תהילים קיט, ${num(v,0)}`));d.append(el('b',ch),p);box.append(d)}}
const ottext=(n,k)=>`הפסוקים של השם ${n}, אות אחרי אות (תהילים קי״ט):\n`+otlist(n,k).map(x=>`${x[0]} · ${x[1]}`).join('\n')+L('\n\nגם לשם שלך יש פסוקים: '+SITE,'#n='+e64(n));
{const e=$('ots'),a=el('a','ברכות ד ע״ב'),b=el('a','כך נוהגים');a.href='https://www.sefaria.org.il/Berakhot.4b.18?lang=he';b.href='https://www.yeshiva.org.il/ask/43809';for(const x of [a,b]){x.target='_blank';x.rel='noopener';x.style.color='inherit'}e.append('בתהילים קי״ט יש שמונה פסוקים לכל אות. בגמרא: ״אַשְׁרֵי תְמִימֵי דָרֶךְ״ דְּאָתְיָא בִּתְמָנְיָא אַפִּין (',a,'). ',b,' לומר ממנו את הפסוקים של אותיות השם, כשמתפללים לרפואתו של אדם.')}
const TRB={'שבט':['דן','החידה של שמשון'],'אדר א׳':['יהודה','הקלע של דוד'],'אדר ב׳':['בנימין','הרעשן של פורים'],'אדר':['בנימין','הרעשן של פורים'],'ניסן':['לוי','התיבה הנודדת'],'אייר':['שמעון','הבארות של יצחק'],'סיוון':['יששכר','הירח של יששכר'],'תמוז':['יוסף','הכוכבים של יוסף'],'אב':['זבולון','הספינה של יונה'],'אלול':['נפתלי','השופר של אלול'],'תשרי':['גד','הסוכות של יעקב'],'חשוון':['ראובן','מצילים את יוסף'],'כסלו':['אשר','פך השמן']};
const xfacts=w=>[['השיר של היום הזה במקדש',`מזמור ${num(PSD[w])}: ״${D.tm[w]}״ (משנה, תמיד ז, ד)`],['מה נברא ביום הזה',`״${D.cr[w][0]}״ (${D.cr[w][1]})`]];
function xtra(box,h){box.textContent='';const y=h.y%1000,Y=D.yr[y];if(Y){const p=el('p');p.append(el('b',`שנת ${num(y)}. `),`גם ״${Y[0]}״ עולה ${y} בגימטריה (${Y[1].replace(/(\d+):(\d+)/,(_,a,b)=>num(+a,0)+', '+num(+b,0))}). כך נהגו לכתוב שנה בספרים עבריים: במילים מפסוק.`);box.append(p)}
 const t=TRB[h.m];if(t){const p=el('p',`ב״מטמון הדרך״, המשחק של העמותה, חודש ${h.m} שייך לשבט ${t[0]}: ${t[1]}.`),a=el('a','למשחק','btn q');a.href='https://matmon.wayofisrael.co.il/';a.target='_blank';a.rel='noopener';box.append(p,a)}}
function shem3(n,b){$('oth').textContent=`${n}, אות אחרי אות`;otdraw($('otv'),n,otk);$('otw').href=wa(ottext(n,otk));if(b)xtra($('xt'),b.h);else $('xt').textContent=''}
$('otm').onclick=()=>{otk=(otk+1)%8;shem3(nameNow(),birth());tr('letters_more')};$('otw').onclick=()=>tr('letters_share');
// ---- כל אחד במשפחה
const hb=d=>{if(!/^\d{4}-\d\d-\d\d$/.test(d||''))return null;const [y,m,q]=d.split('-').map(Number);if(y<1900||y>2100)return null;const r=HC.rd(y,m,q);return {r,w:HC.g(r)[3],h:HC.from(r)}};
function fprof(){const M=good(),c=$('fmc'),v=$('fmv');c.textContent='';v.textContent='';if(!M.length)return;fmi=Math.min(fmi,M.length-1);
 M.forEach((x,i)=>{const b=el('button',x[0]);b.type='button';if(i===fmi)b.className='on';b.onclick=()=>{fmi=i;fprof();tr('family_member')};c.append(b)});prof(M[fmi],v)}
function prof(x,v){const n=x[0],o=only(n),g=gem(n),box=el('div',null,'otv');otdraw(box,n,0);v.append(box);
 const k=el('div',null,'dk');k.style.textAlign='start';
 const e=el('ul',null,'eq'),has=eqs(e,g,o),same=[...new Set(D.names.filter(y=>gem(y[1])===g&&nf(y[1])!==nf(o)).map(y=>y[1]))],G=lay('גימטריה',el('p',`${n} = ${g}`+(has?'. גם אלה:':'')));if(has)G.append(e);if(same.length)G.append(el('p','שמות עם אותה גימטריה: '+same.slice(0,6).join(', ')+'.'));k.append(G);
 const vv=verse(n);if(vv){const p=el('p',null,'t');mark(p,vv);k.append(lay(vv.ok?'פסוק שמתחיל ומסתיים כמו השם':'פסוק שמתחיל כמו השם',p,el('p',vv.r,'src')))}
 const y=BY[n];if(y&&y[2])k.append(lay('השם בתנ״ך',el('p',y[7]),vline(y),el('p',vref(y),'src')));
 const dl=el('dl',null,'facts'),lb=el('label','תאריך לידה, לא חובה'),di=el('input'),dx=el('div');di.type='date';di.min='1900-01-01';di.max='2100-01-01';di.value=x[2]||'';lb.append(di);lb.style.color='#53607a';di.style.cssText='background:#fff;color:#16233f;color-scheme:light;border-color:#16233f55';dx.id='';
 const fill=()=>{dl.textContent='';dx.textContent='';const b=hb(di.value);if(!b)return;const h=b.h,t=today();let yy=HC.from(t).y,nx=HC.anniv(h,yy);if(nx<t)nx=HC.anniv(h,++yy);const dd=nx-t;
  for(const [a,c] of [['התאריך העברי',`${num(h.d)} ב${h.m} ה׳${num(h.y)}, יום ${DAYS[b.w]}`],['יום ההולדת הבא',dd===0?'היום! מזל טוב.':`יום ${DAYS[HC.g(nx)[3]]}, ${fmt(nx)}. ${dd===1?'מחר':`בעוד ${dd} ימים`}`],['פרשת השבוע אז',sedra(b.r)],...xfacts(b.w)])if(c){const r=el('div');r.append(el('dt',a),el('dd',c));dl.append(r)}xtra(dx,h)};
 di.oninput=()=>{x[2]=di.value;if(!FG)mem.set('fm',FM);fill()};fill();k.append(lay('יום ההולדת העברי',lb,dl,dx));
 const r=el('div',null,'row'),a=el('a',`שולחים ל${/^[א-ת]/.test(n)?'':'-'}${n} את הפסוקים`,'btn');a.target='_blank';a.rel='noopener';a.href=wa(ottext(n,0));a.onclick=()=>tr('letters_share');r.style.cssText='justify-content:center;margin-top:16px';r.append(a);k.append(r);v.append(k)}
// ---- חלום: מה כתוב בגמרא, מילה במילה
const HL=SRC.HL,HM=Object.assign({t:'',got:[]},mem.get('hl',{}));let hx=null,hfrom=null;
if(!HM.t){HM.t=Math.random().toString(36).slice(2,8);mem.set('hl',HM)}
const hq=(q,t)=>quote(['','',q[0],q[1],q[2],t||q[3]||'']);
function hsym(){const s=nf(only($('hq').value)),L0=HL.sym.filter(x=>!s||nf(only(x[0]+x[1])).includes(s)),g=$('hg');$('hn').textContent=L0.length?'':'על זה אין לנו כאן ציטוט. הבאנו רק חלק ממה שכתוב בגמרא על חלומות, ולא ממציאים.';g.textContent='';if(s&&L0.length===1)hx=L0[0][0];
 for(const x of L0){const li=el('li'),b=el('button',x[0]);b.setAttribute('aria-expanded',x[0]===hx);b.onclick=()=>{hx=hx===x[0]?null:x[0];const y=b.getBoundingClientRect().top;hsym();const n=[...g.querySelectorAll('button')].find(e=>e.textContent===x[0]);if(n){scrollBy(0,n.getBoundingClientRect().top-y);n.focus({preventScroll:true})}if(hx)tr('dream_symbol')};li.append(b);g.append(li);
  if(x[0]===hx){const c=el('li',null,'nc');c.append(el('h3',x[0]));for(const q of x[2]){const d=el('div',null,'nd');d.append(hq(q));c.append(d)}g.append(c)}}}
$('hq').oninput=()=>{hx=null;hsym()};
{const V=HL.voc,G=HL.gen,T3=V.tov[0].split('״')[3];
 $('ht1').append(hq(V.agum),hq(V.tov,'יביא שלושה ויאמר להם: ״חלום טוב ראיתי״. והם יאמרו לו: ״טוב הוא וטוב יהיה, הרחמן ישים אותו לטוב. שבע פעמים יגזרו עליך מן השמים שיהיה טוב, ויהיה טוב״. ויאמרו שלוש הפוכות, שלוש פדויות ושלוש שלומות'));
 for(const k of ['haf','ped','shl'])$('ht2').append(hq(V[k]));$('ht3').append(hq([V.rib[0],V.rib[1]+'. לפי הגמרא, אומרים בזמן שהכוהנים מברכים',V.rib[2]]));
 $('hfq').append(hq([T3,V.tov[1],V.tov[2]],'טוב הוא וטוב יהיה, הרחמן ישים אותו לטוב. שבע פעמים יגזרו עליך מן השמים שיהיה טוב, ויהיה טוב'));
 const c=$('h5'),h0=el('p',HL.n5[0][1]);h0.style.cssText='font:700 clamp(22px,5.6vw,28px)/1.5 "Frank Ruhl Libre",David,serif';c.append(h0);for(const [t,q,r] of HL.n5.slice(1))c.append(lay(t,el('p',q,'t'),...(r?[el('p','בתרגום: '+r)]:[])));
 const a=el('a','בראשית רבה יד, ט'),p=el('p');a.href=HL.br;a.target='_blank';a.rel='noopener';a.style.color='#53607a';p.style.marginTop='12px';p.append(a);c.append(p);
 for(const k of ['rahamim','nevua','peh','pasuk'])$('hga').append(hq(G[k]));for(const k of ['teven','hirhur','maalin'])$('hgb').append(hq(G[k]))}
const hprog=()=>{const n=HM.got.length;$('hpr').textContent=n>=3?'שלושה כבר אמרו לכם: חלום טוב ראית. טוב הוא, וטוב יהיה.':n?`${n} מתוך 3 כבר ענו: חלום טוב ראית.`:''};
function hshow(){hsym();hprog();$('hfr').hidden=!hfrom;const s=$('hsend');
 if(SITE){s.href=wa(`חלמתי חלום, ואשמח שתיטיבו לי אותו. כך כתוב בגמרא (ברכות נה ע״ב): מביאים שלושה, והם אומרים ״חלום טוב ראית״.\nנכנסים ונוגעים: ${SITE}#h=${HM.t}`);s.onclick=()=>tr('dream_ask')}else{s.hidden=true;if(!HM.got.length)$('hpr').textContent='זו תצוגה מוקדמת. השליחה לחברים עובדת בכתובת של האתר.'}
 if(hfrom){const a=$('hfb');a.href=wa(`חלום טוב ראית. טוב הוא, וטוב יהיה.\n${HL.voc.tov[0].split('״')[3]}\n${SITE}#g=${hfrom}.${Math.random().toString(36).slice(2,6)}`);a.onclick=()=>tr('dream_reply')}}

function nmiss(k){if(k)return;const n=$('nq').value.trim().slice(0,24);if(only(n).length<2)return;const e=$('nn'),b=el('button',`הפסוק והאותיות של ״${n}״`);e.textContent='השם הזה לא ברשימה שלנו, אבל גם לו יש פסוק.';b.type='button';b.className='btn';b.style.cssText='display:block;margin:12px 0 0';b.onclick=()=>{tr('names_miss_open');S.name=$('name').value=n;demo=false;shem();blessSync(1);go('shem')};e.append(b)}

// ---- חלום בכתיבה חופשית: מזהים דברים בטקסט. הכול בטלפון, הטקסט לא נשלח ולא נמדד.
const hnorm=s=>s.replace(/[\u0591-\u05c7'"׳״]/g,'').replace(/[^א-ת]+/g,' ').trim();
const HSTOP=new Set('לבן שלי שלו שלה שלנו שלהם משהו מישהו היה הייתי היתה הייתה שם כל בא באה מה לי לו לה ליד מיד לפני בגלל מאוד כמו אחר אחרי כך זה זאת אני הוא היא עם אבל גם רק פתאום'.split(' '));
function hfind(text){const t=hnorm(text),words=t.split(' ').filter(Boolean),all=' '+t+' ';
 const T=HL.sym.map(x=>({n:x[0],a:x[1],t:x[2],v:null})).concat(HL.pv.map(x=>({n:x[0],a:x[1],t:null,v:x[2]})));
 const map=new Map();T.forEach((x,i)=>{const al=x.a.split(' ').filter(Boolean);if(!x.n.includes(' ')&&!x.n.includes(','))al.push(x.n);for(const w of al){const k=hnorm(w);if(k){if(!map.has(k))map.set(k,new Set);map.get(k).add(i)}}});
 const hit=new Map();const add=(k,w)=>{const s=map.get(k);if(!s)return 0;for(const i of s)if(!hit.has(i))hit.set(i,w);return 1};
 for(const k of map.keys())if(k.includes(' ')&&all.includes(' '+k+' '))add(k,k);
 for(const w of words){if(add(w,w))continue;if(HSTOP.has(w))continue;let s=w;for(let n=0;n<3&&s.length>2&&'והבלמשכ'.includes(s[0]);n++){s=s.slice(1);if(HSTOP.has(s)||add(s,w))break}}
 return [...hit].map(([i,w])=>({...T[i],w}))}
const hsrc=(txt,l,u)=>{const p=el('p',null,'src'),a=el('a',l);a.href=u;a.target='_blank';a.rel='noopener';p.append(a);return [el('p',txt,'q1'),p]};
const hver=q=>{const ref=`${q[1]} ${num(q[2],0)}, ${num(q[3],0)}`;return {ref,nodes:hsrc(q[0],ref,'https://www.sefaria.org.il/'+(q[4]||'')+'?lang=he')}};
function hrun(){const text=$('htx').value,box=$('hres');box.textContent='';if(!hnorm(text)){box.append(el('p','כתבו קודם כמה מילים על החלום.'));return}
 const found=hfind(text),tal=found.filter(f=>f.t),ver=found.filter(f=>!f.t);tr('dream_text',{n:found.length});
 box.append(el('p',found.length?`מצאנו בחלום ${found.length===1?'דבר אחד':found.length+' דברים'}.`:'לא זיהינו דבר מוכר. אפשר לכתוב במילים פשוטות (בית, מים, ילד), או להיטיב את החלום כמו שהוא, למטה.'));
 let first=null;
 for(const f of tal){const a=el('article');a.append(el('h3',f.n),el('p',`כתבתם „${f.w}”. כך כתוב בגמרא:`,'src'));for(const [t,l,u] of f.t)a.append(...hsrc(t,l,u));if(HL.tr[f.n])a.append(el('p',HL.tr[f.n]));box.append(a)}
 const seen=new Set;for(const f of ver){const q=f.v.find(q=>!seen.has(q[1]+q[2]+':'+q[3]));if(!q)continue;seen.add(q[1]+q[2]+':'+q[3]);const a=el('article'),r=hver(q);a.append(el('h3',f.n),el('p',`כתבתם „${f.w}”. על זה לא הבאנו דבר מהגמרא. פסוק טוב להגיד:`,'src'),...r.nodes);box.append(a);first=first||{t:q[0],ref:r.ref}}
 const e=el('article');e.append(el('h3','בבוקר'),el('p','הגמרא מציעה להקדים ולומר פסוק טוב. כך אמרו:','src'),...hsrc(...HL.gen.pasuk));
 const own=!!first;if(!first){const q=HL.pv.find(x=>x[0]==='דרך ואיבוד הדרך')[2];const v=q[1]||q[0];first={t:v[0],ref:hver(v).ref}}
 e.append(el('p',own?'והפסוק שלכם מהחלום:':'פסוק לדרך, לבוקר טוב:','src'),el('p',first.t,'q1'),el('p',first.ref,'src'));
 const row=el('div',null,'row'),s=el('a','שומרים לי את הפסוק בוואטסאפ','btn');s.target='_blank';s.rel='noopener';s.href=wa(`הפסוק שלי לבוקר:\n${first.t}\n(${first.ref})${L('\nמה כתוב על חלומות: '+SITE,'#halom')}`);const b=el('button','חלום שהטריד? לשלושה חברים','hb2');b.onclick=()=>$('hsend').scrollIntoView({block:'center'});row.append(s,b);e.append(row);box.append(e);
 dmore(text,found);box.firstChild.scrollIntoView({block:'start'})}
$('hgo').onclick=hrun;

document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('#hchips button');if(!b)return;const t=document.getElementById('htx');t.value=b.dataset.t;document.getElementById('hgo').click();try{history.replaceState(null,'','#d='+encodeURIComponent(b.dataset.t))}catch{}});

// ---- שבעים פנים לשם: כמה דרכי חשבון, צירופי מילים, דרשות האותיות, והשם בתורה.
function faces(name){const o=only(name),box=$('fc');if(!box)return;if(faces.last===o)return;faces.last=o;box.hidden=!o;if(!o)return;
 const L22='אבגדהוזחטיכלמנסעפצקרשת',FN={ך:'כ',ם:'מ',ן:'נ',ף:'פ',ץ:'צ'},pl=[...o].map(c=>FN[c]||c),std=gem(o);
 const MIL={א:'אלף',ב:'בית',ג:'גימל',ד:'דלת',ה:'הא',ו:'ואו',ז:'זין',ח:'חית',ט:'טית',י:'יוד',כ:'כף',ל:'למד',מ:'מם',נ:'נון',ס:'סמך',ע:'עין',פ:'פא',צ:'צדי',ק:'קוף',ר:'ריש',ש:'שין',ת:'תו'};
 const atb=pl.map(c=>L22[21-L22.indexOf(c)]).join(''),ord=pl.reduce((a,c)=>a+L22.indexOf(c)+1,0),small=pl.reduce((a,c)=>{let v=VAL[c];while(v>9)v=Math.floor(v/10);return a+v},0),mil=pl.map(c=>MIL[c]);
 const rows=[['חשבון רגיל',std,pl.map(c=>VAL[c]).join(' + ')],['מספר סידורי',ord,'כל אות לפי מקומה באלף־בית'],['מספר קטן',small,'בלי אפסים'],['את״ב״ש',gem(atb),`${name} מתחלף ל־${atb}`],['במילוי',gem(mil.join('')),mil.join(' · ')+' (יש כמה דרכי מילוי)']];
 const t=$('fct');t.textContent='';for(const [a,n,d] of rows){const x=el('div');const y=el('dd');y.append(el('b',n),el('small',d));x.append(el('dt',a),y);t.append(x)}
 // צירופי מילים טובות באותו חשבון
 const W='אור אמת אהבה אמונה שלום שמחה חיים ברכה חסד טוב חכמה בינה דעת תורה תפלה תקוה ישועה רפואה פרנסה הצלחה ענוה נדיבות צדקה יושר גבורה אומץ סבלנות תודה שירה זמרה לב נשמה רוח נפש בית משפחה ילד חבר רע דרך ארץ שמים מים אש הר שדה גן עץ פרי זית תמר רמון דבש חלב לחם יין שמן טל גשם נהר מעין באר ים כוכב שמש ירח בקר ערב שבת חג מועד כתר עטרה אוצר זהב כסף פנינה אבן צור מגן עז כח חן יופי הדר כבוד ששון גילה רנה נחת מנוחה שלוה בטחון פדות גאולה נס פלא זכות מזל שפע עושר בריאות אריכות זרע קדושה טהרה יראה אהוב ידיד נאמן תמים ישר חכם נבון גבור צדיק חסיד עניו שמח מאיר פורח צומח בונה נותן אוהב שומר זוכר לומד מודה'.split(' ');
 const all=[];for(const w of W)if(gem(w)===std&&w!==o)all.push(w);for(let i=0;i<W.length;i++){const need=std-6-gem(W[i]);if(need<1)continue;for(let j=i+1;j<W.length;j++)if(gem(W[j])===need&&W[i]!==o&&W[j]!==o)all.push(W[i]+' ו'+W[j])}
 // מעט זוגות: משלימים בשלוש מילים, ושתי הראשונות מתוך המידות הטובות
 const B=W.indexOf('לב');for(let i=0;i<B&&all.length<18;i++)for(let j=i+1;j<B&&all.length<18;j++){const need=std-6-gem(W[i])-gem(W[j]);const k=need>0?W.findIndex((w,k)=>k>j&&gem(w)===need&&w!==o):-1;if(k>=0&&W[i]!==o&&W[j]!==o){all.push(`${W[i]}, ${W[j]} ו${W[k]}`);break}}
 let h=0;for(const c of o)h=(h*31+c.charCodeAt(0))>>>0;const seen=new Set,list=[];for(let k=0;k<all.length;k++){const i=(h+k*(all.length>97?97:1))%all.length;if(!seen.has(i)){seen.add(i);list.push(all[i])}}for(let i=0;i<all.length;i++)if(!seen.has(i))list.push(all[i]);
 let at=0;const show=()=>{const u=$('fcw');u.textContent='';for(const x of list.slice(at,at+6))u.append(el('li',x));$('fcn').textContent=list.length?`${list.length===1?'צירוף אחד':list.length+' צירופים'} בחשבון ${std}:`:`לא מצאנו ברשימה שלנו צירוף בחשבון ${std}.`;$('fcm').hidden=list.length<=6;$('fcs').hidden=!list.length;$('fcs').href=wa(`${name} בגימטריה ${std}, כמו: ${list.slice(at,at+3).join(' · ')}${L('\nמה יוצא בשם שלך: '+SITE,'#shem')}`)};$('fcm').onclick=()=>{at=(at+6)%list.length;show()};show();
 // דרשות האותיות, שבת קד ע״א
 const DR={אב:'אלף בינה.',גד:'גמול דלים.',הו:'זה שמו של הקדוש ברוך הוא.',זחטיכל:'ואם אתה עושה כן, הקדוש ברוך הוא זן אותך, וחן אותך, ומטיב לך, ונותן לך ירושה, וקושר לך כתר לעולם הבא.',מ:'מאמר פתוח, מאמר סתום.',נ:'נאמן כפוף, נאמן פשוט.',סע:'סמוך עניים.',פ:'פה פתוח, פה סתום.',צ:'צדיק כפוף, צדיק פשוט.',ק:'קדוש.',ר:'אם חוזר בו אני קושר לו כתר כמותי.',ש:'קושטא קאי, שיקרא לא קאי. (בתרגום: האמת עומדת, השקר לא עומד.)',ת:'אמת.'};
 const d=$('fcd');d.textContent='';const got=new Set;for(const c of pl){const k=Object.keys(DR).find(k=>k.includes(c));if(got.has(k))continue;got.add(k);const li=el('li');li.append(el('b',[...k].filter(x=>pl.includes(x)).join(' ')),el('span',DR[k]));d.append(li)}
 $('fcr').textContent='';$('fcb').disabled=false;$('fcb').textContent=`מחפשים את „${name}” בתורה`;$('fcb').onclick=()=>torah(o,name)}
const TB=[['Genesis','בראשית'],['Exodus','שמות'],['Leviticus','ויקרא'],['Numbers','במדבר'],['Deuteronomy','דברים']];let TOR=null;
async function loadTorah(){if(TOR)return TOR;const books=await Promise.all(TB.map(async b=>{const r=await fetch('https://www.sefaria.org.il/api/v3/texts/'+b[0]+'?version=hebrew%7CTanach%20with%20Text%20Only');if(!r.ok)throw 0;const j=await r.json();return j.versions[0].text}));
 const FN={ך:'כ',ם:'מ',ן:'נ',ף:'פ',ץ:'צ'},words=[],ref=[],letters=[],lw=[];
 books.forEach((bk,b)=>bk.forEach((ch,c)=>ch.forEach((v,i)=>{let s=String(v).replace(/<[^>]*>/g,' ').replace(/&[a-z]+;/g,' ').replace(/\{[^}]*\}/g,' ').replace(/\([^)]*\)/g,' ').replace(/[\u0591-\u05bd\u05bf\u05c0-\u05c7]/g,'').replace(/[^א-ת]+/g,' ').trim();for(const w of s.split(' ')){if(!w)continue;const n=[...w].map(x=>FN[x]||x).join('');for(const x of n){letters.push(x);lw.push(words.length)}words.push({w,n});ref.push([b,c+1,i+1])}})));
 return TOR={words,ref,s:letters.join(''),lw,first:words.map(x=>x.n[0]).join(''),last:words.map(x=>x.n[x.n.length-1]).join('')}}
async function torah(o,name){const out=$('fcr'),btn=$('fcb');btn.disabled=true;out.textContent='';out.append(el('p','טוענים את חמשת החומשים…'));let T;try{T=await loadTorah()}catch{out.textContent='';out.append(el('p','לא הצלחנו לטעון את התורה מספריא. נסו שוב בעוד רגע.'));btn.disabled=false;return}
 if(faces.last!==o)return;const FN={ך:'כ',ם:'מ',ן:'נ',ף:'פ',ץ:'צ'},p=[...o].map(c=>FN[c]||c).join(''),m=p.length;out.textContent='';
 const link=i=>{const [b,c,v]=T.ref[i],a=el('a',`${TB[b][1]} ${num(c,0)}, ${num(v,0)}`);a.href=`https://www.sefaria.org.il/${TB[b][0]}.${c}.${v}?lang=he`;a.target='_blank';a.rel='noopener';const s=el('p',null,'src');s.append(a);return s};
 const card=(h,...n)=>{const a=el('article');a.append(el('h3',h),...n);out.append(a)};
 const hits=[];T.words.forEach((x,i)=>{if(x.n===p)hits.push(i)});
 const verseOf=i=>{const k=String(T.ref[i]);let a=i,z=i;while(a&&String(T.ref[a-1])===k)a--;while(z+1<T.words.length&&String(T.ref[z+1])===k)z++;const e=el('p',null,'q1');for(let j=a;j<=z;j++)e.append(j===i?el('b',T.words[j].w):T.words[j].w,' ');return e};
 if(hits.length)card(hits.length===1?'המילה כתובה בתורה פעם אחת':`המילה כתובה בתורה ${hits.length} פעמים`,el('p',hits.length>1?'בפעם הראשונה:':'כאן:','src'),verseOf(hits[0]),link(hits[0]));
 for(const [h,str] of [['בראשי תיבות','first'],['בסופי תיבות','last']]){if(m<2)continue;let i=T[str].indexOf(p),n=0,f=-1;while(i>=0){if(String(T.ref[i])===String(T.ref[i+m-1])){n++;if(f<0)f=i}i=T[str].indexOf(p,i+1)}if(f<0)continue;const q=el('p',null,'q1');for(let j=f;j<f+m;j++){const w=T.words[j].w;if(str==='first')q.append(el('b',w[0]),w.slice(1),' ');else q.append(w.slice(0,-1),el('b',w.slice(-1)),' ')}card(`${h}: ${n===1?'מקום אחד':n+' מקומות'}`,q,link(f))}
 if(m>=3){const s=T.s,N=s.length,t0=Date.now();let found=null,d=2;for(;d<=3000&&!found&&Date.now()-t0<3000;d++){for(const dir of [d,-d]){let i=s.indexOf(p[0]);while(i>=0){const end=i+dir*(m-1);if(end>=0&&end<N){let k=1;while(k<m&&s[i+dir*k]===p[k])k++;if(k===m){found={i,dir};break}}i=s.indexOf(p[0],i+1)}if(found)break}}
  if(found){const {i,dir}=found,skip=Math.abs(dir),q=el('p',null,'q1');q.append([...p].join(' · '));card(`בדילוג אותיות: כל ${num(skip,0)===''?skip:skip} אותיות${dir<0?', מהסוף להתחלה':''}`,q,el('p','האות הראשונה נמצאת כאן:','src'),verseOf(T.lw[i]),link(T.lw[i]),el('p','בטקסט ארוך כמו התורה, שם קצר עולה בדילוג גם במקרה. זו פרפראה חביבה, לא ראיה ולא ניבוי.','src'))}else card('בדילוג אותיות',el('p','לא מצאנו בדילוג עד כדי כך. בשמות ארוכים זה רגיל.'))}
 if(!out.children.length)card('לא מצאנו',el('p','השם לא נמצא בדרכים האלה. זה רגיל, ולא אומר עליו כלום.'));
 tr('torah_search',{})}

// ---- אזכרה, יום הולדת ויום נישואין לפי הלוח העברי. הכול נשאר בטלפון; שמות ותאריכים לא נמדדים ולא נשלחים.
function azk(){
 const MN=['תשרי','חשוון','כסלו','טבת','שבט','אדר','אדר א׳','אדר ב׳','ניסן','אייר','סיוון','תמוז','אב','אלול'],TY={a:'אזכרה',b:'יום הולדת עברי',w:'יום נישואין עברי'};
 const pad=n=>String(n).padStart(2,'0'),gd=r=>{const g=HC.g(r);return `${g[2]}.${g[1]}.${g[0]}`},ymd=r=>{const g=HC.g(r);return g[0]+pad(g[1])+pad(g[2])};
 const hs=h=>`${num(h.d)} ב${h.m} ה׳${num(h.y)}`,has=(y,n)=>HC.months(y).find(x=>x[0]===n);
 if(!azk.ready){azk.ready=1;for(const m of MN)$('azm').append(el('option',m));for(let d=1;d<=30;d++){const o=el('option',num(d));o.value=d;$('azd').append(o)}
  for(const id of ['azn','azt','azg','azs','azd','azm','azy','azk','azr'])$(id).addEventListener('input',()=>azk());
  $('azsave').onclick=()=>{const c=azk.cur;if(!c)return;const l=mem.get('az',[]).filter(x=>!(x.n===c.f.n&&x.t===c.f.t));l.unshift(c.f);mem.set('az',l.slice(0,40));list()};
  $('azics').onclick=()=>ics(azk.cur?[azk.cur]:[]);$('azall').onclick=()=>ics(mem.get('az',[]).map(calc).filter(Boolean))}
 const hebin=$('azk').value==='h';$('azgw').hidden=hebin;for(const x of ['azdw','azmw','azyw'])$(x).hidden=!hebin;$('azrw').hidden=true;
 function calc(f){let h,r0;if(f.k==='h'){const y=+f.y;if(!(y>=5600&&y<=5900))return null;let m=f.m;if(HC.leap(y)&&m==='אדר')m='אדר א׳';if(!HC.leap(y)&&/^אדר /.test(m))m='אדר';const M=has(y,m);if(!M||+f.d>M[1])return null;r0=HC.toRD(y,m,+f.d);h={y,m,d:+f.d}}else{if(!/^\d{4}-/.test(f.g||''))return null;const [y,m,d]=f.g.split('-').map(Number);if(y<1850||y>2100)return null;r0=HC.rd(y,m,d);if(f.s)r0++;h=HC.from(r0)}
  // תאריך האזכרה בשנה Y
  const at=Y=>{if(f.t!=='a')return HC.anniv(h,Y);let m=h.m,d=h.d;
   // ל׳ בחשוון או בכסלו: הקובעת היא השנה הראשונה שאחרי הפטירה
   if(m==='חשוון'&&d===30&&has(h.y+1,'חשוון')[1]!==30)return HC.toRD(Y,'כסלו',1)-1;
   if(m==='כסלו'&&d===30&&has(h.y+1,'כסלו')[1]!==30)return HC.toRD(Y,'טבת',1)-1;
   if(m==='אדר ב׳')m=HC.leap(Y)?'אדר ב׳':'אדר';
   else if(m==='אדר א׳'){if(!HC.leap(Y)){m=d===30?'שבט':'אדר'}}
   else if(m==='אדר'&&HC.leap(Y))m=f.r==='b'?'אדר ב׳':'אדר א׳';
   const L=has(Y,m)[1];return d>L?HC.toRD(Y,m,L)+1:HC.toRD(Y,m,d)};
  const t=today(),list=[];for(let Y=h.y+1;list.length<10&&Y<h.y+260;Y++){const r=at(Y);if(r>=t)list.push({r,n:Y-h.y,h:HC.from(r)})}
  return {f,h,r0,list,at}}
 const f={t:$('azt').value,k:$('azk').value,n:$('azn').value.trim(),g:$('azg').value,s:$('azs').checked,d:$('azd').value,m:$('azm').value,y:$('azy').value?5000+0+(+$('azy').value%1000):'',r:$('azr').value};
 const c=calc(f);azk.cur=c;$('azout').hidden=!c;$('azmsg').textContent=c?'':hebin?'בוחרים יום, חודש ושנה עברית (למשל 5780). ל׳ יום יש רק בחלק מהחודשים.':'כותבים תאריך, ורואים מיד את התאריך העברי ואת עשר הפעמים הבאות.';
 $('azrw').hidden=!(c&&f.t==='a'&&c.h.m==='אדר');
 if(c){const who=f.n||(f.t==='a'?'יקירנו':f.t==='b'?'':''),t=today();
  $('azh').textContent=hs(c.h);$('azsub').textContent=`${f.k==='h'?'בלוח הלועזי: ':'התאריך העברי של '}${f.k==='h'?gd(c.r0):gd(c.r0-(f.s?1:0))}${f.s&&f.k!=='h'?', אחרי השקיעה':''}. יום ${DAYS[HC.g(c.r0)[3]]}.`;
  const n0=c.list[0];if(n0){const dd=n0.r-t;$('aznext').textContent=`${TY[f.t]}${f.n?' של '+f.n:''}: ${dd===0?'היום':dd===1?'מחר':'בעוד '+dd+' ימים'}, יום ${DAYS[HC.g(n0.r)[3]]} ${gd(n0.r)}. ${f.t==='a'?'מתחיל':'ומתחיל'} בשקיעה של ${gd(n0.r-1)}.`}
  const sl=$('azsd');sl.hidden=f.t!=='a';if(n0)sl.firstElementChild.href=sdr(f,n0).replace(/^https:\/\/[^/]+/,'');
  const tb=$('azl');tb.textContent='';for(const x of c.list){const li=el('li'),a=el('a','ליומן Google');a.target='_blank';a.rel='noopener';a.href=`https://calendar.google.com/calendar/render?action=TEMPLATE&text=${encodeURIComponent(title(c,x))}&dates=${ymd(x.r)}/${ymd(x.r+1)}&details=${encodeURIComponent('מתחיל בשקיעה של '+gd(x.r-1)+(f.t==='a'?'\nמה עושים ומה קוראים: '+sdr(f,x):'')+L('\n'+SITE,'#azkara'))}`;li.append(el('b',gd(x.r)),el('span',`יום ${DAYS[HC.g(x.r)[3]]} · ${hs(x.h)} · ${f.t==='a'?'שנה':'שנים:'} ${x.n}`),a);tb.append(li)}
  // אבלות בשנה הראשונה
  const ex=$('azfirst');ex.textContent='';if(f.t==='a'&&t-c.r0<400&&c.r0<=t+1){const h=c.h,i=HC.months(h.y).findIndex(x=>x[0]===h.m);let y=h.y,j=i,k=11;while(k--){if(++j>=HC.months(y).length){y++;j=0}}const M=HC.months(y)[j],end=HC.toRD(y,M[0],Math.min(h.d,M[1]));
   ex.append(el('h3','בשנה הראשונה'));const u=el('ul');for(const [a,r] of [['שבעה, עד בוקר יום',c.r0+6],['שלושים, יום',c.r0+29],['אחד עשר חודשי קדיש, בערך עד',end-1]])u.append(el('li',`${a} ${gd(r)} (${hs(HC.from(r))})`));ex.append(u,el('p','שבעה ושלושים נספרים מיום הקבורה. כאן חושב כאילו הקבורה ביום הפטירה. אם לא כך, וגם לגבי חג שנופל באמצע, שואלים רב.','src'))}
  // פסוקים לפי השם
  const v=$('azv');v.textContent='';const o=only(f.t==='a'?f.n:'');$('azvw').hidden=!o;if(o){const FN={ך:'כ',ם:'מ',ן:'נ',ף:'פ',ץ:'צ'};for(const [lab,w] of [['אותיות השם',o],['אותיות „נשמה”','נשמה']]){v.append(el('p',lab,'src'));for(const ch of w){const q=D.ot&&D.ot[FN[ch]||ch];if(!q)continue;const p=el('p',null,'q1');p.append(el('b',ch+' · '),Array.isArray(q[0])?q[0][0]:q[0]);v.append(p)}}}
  $('azwa').href=wa(`${TY[f.t]}${f.n?' של '+f.n:''}: ${num(c.h.d)} ב${c.h.m}.${n0?' השנה ביום '+DAYS[HC.g(n0.r)[3]]+' '+gd(n0.r)+', מהשקיעה של היום שלפני.':''}${SITE?'\nלהוסיף גם אתם ליומן: '+SITE+'#a='+azenc(f):''}`)}
 list();
 // סדר האזכרה עם השם והתאריך. הכול אחרי #, ולכן לא מגיע לשרת
 function sdr(f,x){const g=HC.g(x.r);return 'https://shemtov.wayofisrael.co.il/seder-azkara/#'+new URLSearchParams({n:f.n,d:g[0]+'-'+pad(g[1])+'-'+pad(g[2]),t:num(x.h.d)+' ב'+x.h.m})}
 function title(c,x){return `${TY[c.f.t]}${c.f.n?' · '+c.f.n:''} (${num(x.h.d)} ב${x.h.m})`}
 function ics(cs){if(!cs.length)return;let ev='';for(const c of cs)for(const x of c.list){const ti=title(c,x).replace(/([,;\\])/g,'\\$1'),al=(tr,d)=>`BEGIN:VALARM\r\nACTION:DISPLAY\r\nDESCRIPTION:${d} ${ti}\r\nTRIGGER:${tr}\r\nEND:VALARM\r\n`;ev+=`BEGIN:VEVENT\r\nUID:az-${ymd(x.r)}-${c.f.t}${gem(c.f.n)}-${c.r0}@wayofisrael.co.il\r\nDTSTAMP:${ymd(today())}T000000Z\r\nDTSTART;VALUE=DATE:${ymd(x.r)}\r\nDTEND;VALUE=DATE:${ymd(x.r+1)}\r\nSUMMARY:${ti}\r\nDESCRIPTION:מתחיל בשקיעה של ${gd(x.r-1)}${c.f.t==='a'?'\\nמה עושים ומה קוראים: '+sdr(c.f,x):''}\r\n${al('-P6DT14H','בעוד שבוע:')}${al('-PT14H','הערב מתחיל:')}END:VEVENT\r\n`}
  const a=el('a');a.href=URL.createObjectURL(new Blob([`BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//ShemTov//HE\r\n${ev}END:VCALENDAR\r\n`],{type:'text/calendar'}));a.download='תאריכים עבריים.ics';a.click();$('azn2').textContent='הקובץ ירד. פותחים אותו, והתאריכים נכנסים ליומן עם תזכורת שבוע לפני ובבוקר שלפני הערב.';tr('calendar_add',{n:cs.length})}
 function list(){const l=mem.get('az',[]),u=$('azmine');u.textContent='';$('azmw2').hidden=!l.length;const rows=l.map(calc).filter(c=>c&&c.list[0]).sort((a,b)=>a.list[0].r-b.list[0].r);for(const c of rows){const li=el('li'),x=c.list[0],del=el('button','הסרה','hb2');del.onclick=()=>{mem.set('az',mem.get('az',[]).filter(y=>!(y.n===c.f.n&&y.t===c.f.t)));list()};li.append(el('b',gd(x.r)),el('span',title(c,x)),del);u.append(li)}}
}
const azenc=f=>btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify([f.t,f.k,f.n,f.g,f.s?1:0,f.d,f.m,f.y,f.r])))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
function azin(s){try{const a=JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0))));azk();const ids=['azt','azk','azn','azg','azs','azd','azm','azy','azr'];ids.forEach((id,i)=>{const v=String(a[i]??'').slice(0,30);if(id==='azs')$(id).checked=!!a[i];else if(v)$(id).value=v})}catch{}}

// ---- חלום: החלומות שבתנ״ך, ופסוק טוב שיש בו המילה עצמה (כדרך הגמרא). הפסוקים נטענים מספריא; טקסט החלום לא נשלח.
const DSTOP=new Set('ראיתי ראה ראיתה חלמתי חלום בחלום הייתי היינו היו יש אין לקח לקחתי נתן נתנה אמר אמרה אמרתי רציתי רצה יכולתי ניסיתי הרגשתי נראה אז שם פה כאן מקום זמן דבר דברים אחד אחת שני שתי גדול גדולה קטן קטנה הרבה קצת איזה איזו שהוא שהיא אותו אותה אותם שאני ואני כאשר כשאני בתוך מתוך אצל בין אבל כאילו עוד כבר ככה ממש אלי איתי איתו איתה ממני ממנו פעם לפעם ואז ואחר אחר אחרי אחריי אחריו אחריה מאחוריי מאחורי עכשיו היום אתמול בלילה לילה כולם כולנו עלי עליו עליה הזה הזאת האלה כזה נשאר התחיל התחילה הלך הלכה בא באה ראינו'.split(' '));
const DPOS=/(שלום|טוב|ברוך|ברכ|יברכ|שמח|שמחה|ששון|אור|חיים|יחי|ישוע|ישע|יושיע|הושיע|חסד|רפא|ירפא|אהב|רחמ|ינחמ|נחמ|ישמר|שמר|עזר|יעזר|עוז|פדה|גאל|צדיק|כבוד|נועם|ישגה|יפרח|פרח)/;
const DNEG=/(מות|ומת|ימות|תמות|מתים|המת|רשע|אויב|אויבי|איבי|שנא|שונא|חרב|בדם|דמים|אבד|יאבד|תאבד|שבר|אפו|אפך|באף|חמה|חמת|עון|עונ|חטא|קבר|שאול|בכי|יבכ|צרה|צרות|צרי|רעה|הרעה|רעים|פשע|נגע|חלל|שמד|ישמד|כלה|יכלו|ארור|קלל|משפט|נקם|זעם|חרון|פחד|בוש|יבוש|שקר|כזב|מרמה|עמל|אבל|שממה|חרבה|דוה|מכה|הכה|יכה|הרג|רצח|גנב|זנה|זונה|נאף|תועב|טמא|כסיל|אויל|עצל|לץ|בוגד|נבל|אנחה|יגון|עצב|מצוק|שוד|חמס|עשק|ריב|מדון|ביזה|בזה|קוץ|תולע|רקב|עפר|שחת|לא תהיה|שחט|כחש|כשל|צום|ימחו|ימח|חוטא|עשוק|דדי|שדי|ערו)/;
let DPOOL=null;
async function dpool(){if(DPOOL)return DPOOL;const bk=[['Psalms','תהילים',1,150],['Proverbs','משלי',1,31],['Isaiah','ישעיהו',40,66],['Genesis','בראשית',1,50],['Numbers','במדבר',6,6],['Deuteronomy','דברים',28,33]];
 const data=await Promise.all(bk.map(async b=>{const r=await fetch('https://www.sefaria.org.il/api/v3/texts/'+b[0]+'?version=hebrew');if(!r.ok)throw 0;return (await r.json()).versions[0].text}));
 const out=[];data.forEach((d,i)=>{const [en,he,a,z]=bk[i];const chs=Array.isArray(d[0])?d:[d];chs.forEach((ch,j)=>{const c=chs.length===1?a:j+1;if(c<a||c>z)return;(Array.isArray(ch)?ch:[ch]).forEach((v,k)=>{const show=String(v).replace(/<[^>]*>/g,'').replace(/&[a-z]+;|\{[^}]*\}|\([^)]*\)/g,' ').replace(/\[|\]/g,'').replace(/[\u0591-\u05af\u05bd\u05c0\u05c3\u05c4\u05c5]/g,'').replace(/\s+/g,' ').trim();const plain=show.replace(/[\u05b0-\u05c7]/g,'').replace(/־/g,' ').replace(/[^א-ת ]/g,'');const w=plain.split(' ').filter(Boolean);
  if(w.length<4||w.length>16||DNEG.test(plain)||!DPOS.test(plain))return;out.push({show,w,he,en,c,v:k+1,p:[0,1,3,2,4,5][i]})})})});
 out.sort((x,y)=>x.p-y.p||x.w.length-y.w.length);return DPOOL=out}
const dthin=s=>s.length>2?s[0]+s.slice(1,-1).replace(/[וי]/g,'')+s.slice(-1):s;
// צורות של מילה בפסוק: מילים קצרות מקבלות רק ה/ו, כדי ש„שלח” לא ייחשב „מלח”.
const dverse=(t,n)=>{const f=[t];let s=t;for(let i=0;i<2&&s.length>2;i++){const p=s[0];if(!(n<3?'וה':n<4?'והבל':'והבלמשכ').includes(p))break;s=s.slice(1);if(s.length<3&&!'והבל'.includes(p))break;f.push(s)}return f};
const dforms=w=>{const f=[w];let s=w;for(let n=0;n<2&&s.length>3&&'והבל'.includes(s[0]);n++){s=s.slice(1);f.push(s)}if(w.length===3&&w[0]==='ה')f.push(w.slice(1));return f};
function dfind(pool,word,used){const want=dforms(word).filter(x=>x.length>1&&!DSTOP.has(x));for(const exact of [true,false])for(const q of want){if(!exact&&q.length<4)continue;const key=exact?q:dthin(q);
  const v=pool.find(v=>!used.has(v.en+'.'+v.c+'.'+v.v)&&v.w.some(t=>dverse(t,q.length).some(x=>exact?x===q:x.length>=4&&dthin(x)===key)));if(v)return v}return null}
function dbib(text,box,before){const words=new Set(hnorm(text).split(' ').flatMap(dforms));let n=0;
 for(const [name,al,who,vs] of HL.bib){if(n>=3||!al.split(' ').some(a=>words.has(a)))continue;n++;const a=el('article');a.append(el('h3',name+' בתנ״ך'),el('p',who+':','src'));for(const q of vs)a.append(...hver(q).nodes);box.insertBefore(a,before)}return n}
const dclean=t=>String(t).replace(/<[^>]*>/g,'').replace(/&[a-z]+;|\{[^}]*\}|\([^)]*\)/g,' ').replace(/[\[\]]/g,'').replace(/[\u0591-\u05af\u05bd\u05c0\u05c3\u05c4\u05c5]/g,'').replace(/\s+/g,' ').trim();
const DV={};
const dverseOf=ref=>DV[ref]||(DV[ref]=fetch('https://www.sefaria.org.il/api/v3/texts/'+ref+'?version=hebrew').then(r=>{if(!r.ok)throw 0;return r.json()}).then(j=>dclean(j.versions[0].text)).catch(e=>{delete DV[ref];throw e}));
// פסוק שנבחר מראש למילה שבחלום
function dpick(w){const f=dforms(w);return HL.dv.find(e=>e[0].split(' ').some(a=>!a.includes('-')&&f.includes(a.replace('~',''))))}
// „~” = אין פסוק על המילה עצמה, זה פסוק על עניין קרוב.
const dnear=(e,w)=>e[0].split(' ').some(a=>a[0]==='~'&&dforms(w).includes(a.slice(1)));
const dart=(w,show,he,c,v,en,note,h)=>{const a=el('article');a.append(el('h3',h||`„${w}” בתנ״ך`),el('p',note,'src'),...hsrc(show,`${he} ${num(c,0)}, ${num(v,0)}`,`https://www.sefaria.org.il/${en}.${c}.${v}?lang=he`));return a};
async function dmore(text,found){const box=$('hres'),last=box.lastElementChild,run=dmore.run=(dmore.run||0)+1;dbib(text,box,last);
 const done=new Set(found.flatMap(f=>hnorm(f.w).split(' ')));const rest=[...new Set(hnorm(text).split(' '))].filter(w=>w.length>1&&!done.has(w)&&!HSTOP.has(w)&&!DSTOP.has(w)&&!dforms(w).slice(1).some(x=>DSTOP.has(x)||HSTOP.has(x))&&!(w.length>3&&w.endsWith('תי')&&!dpick(w))).slice(0,14);
 const head=box.firstElementChild;const sum=()=>{const k=box.querySelectorAll('article').length-1;if(k>0)head.textContent=`מצאנו לחלום שלכם ${k===1?'דבר אחד':k+' דברים'}.`};sum();if(!rest.length)return;
 const wait=el('p','מחפשים בתנ״ך פסוקים עם המילים שלכם…','src');box.insertBefore(wait,last);const used=new Set,other=[],picks=[],hit=new Set;let k=0,fail=false;
 for(const w of rest){const e=dpick(w);if(!e){other.push(w);continue}const ref=`${e[4]}.${e[2]}.${e[3]}`;if(used.has(ref)||picks.length>=6)continue;used.add(ref);picks.push([w,e,ref])}
 const got=await Promise.all(picks.map(p=>dverseOf(p[2]).catch(()=>null)));if(run!==dmore.run)return;
 picks.forEach(([w,e],i)=>{if(!got[i]){fail=true;return}k++;box.insertBefore(dart(w,got[i],e[1],e[2],e[3],e[4],dnear(e,w)?'על זה עצמו לא מצאנו פסוק. זה פסוק טוב על עניין קרוב.':'פסוק טוב על מה שראיתם. כך עושה הגמרא: רואים דבר בחלום, ומקדימים לומר עליו פסוק.',`פסוק על „${w.length>3&&w[0]==='ו'?w.slice(1):w}”`),wait)});
 if(k<5&&other.length){let pool;try{pool=await dpool()}catch{fail=true}if(run!==dmore.run)return;
  if(pool)for(const w of other){if(k>=5)break;const v=dfind(pool,w,used);if(!v)continue;k++;used.add(v.en+'.'+v.c+'.'+v.v);box.insertBefore(dart(w,v.show,v.he,v.c,v.v,v.en,'פסוק טוב שיש בו המילה מהחלום.'),wait)}}
 const none=rest.filter(w=>!hit.has(w));if(!fail&&!k&&!box.querySelectorAll('article')[1]&&none.length){wait.textContent=`על „${none.slice(0,3).join('”, „')}” לא מצאנו פסוק. נסו לכתוב את זה במילה כללית יותר, למשל בית, מים, דרך או איש.`;if(head.textContent.startsWith('לא זיהינו')){head.textContent=wait.textContent;wait.remove()}sum();return}
 if(fail)wait.textContent='חלק מהפסוקים לא נטענו מספריא. אפשר לנסות שוב בעוד רגע.';else wait.remove();sum();tr('dream_verse',{n:k})}
window._dream={dpool,dfind,dpick};

// ---- שמות מהתנ״ך
const NC={a:'הכול',b:'בנים',g:'בנות',t:'של היום',p:'מקומות בארץ'};let nc='a',nx=null;
for(const [v,t] of Object.entries(NC)){const b=el('button',t);b.type='button';b.dataset.v=v;b.onclick=()=>{nc=v;nx=null;names()};$('ncat').append(b)}
const NMS=[...D.names].sort((a,b)=>a[1].localeCompare(b[1],'he'));
const ncf=x=>(nc==='a'||(nc==='t'?!!x[9]:x[0]===nc||(x[0]==='u'&&nc!=='p')));
function names(){const s=nf(only($('nq').value));if(s&&nc!=='a'&&!NMS.some(x=>ncf(x)&&nf(x[1]).includes(s))&&NMS.some(x=>nf(x[1]).includes(s)))nc='a';const L0=NMS.filter(x=>(nc==='a'||(nc==='t'?!!x[9]:x[0]===nc||(x[0]==='u'&&nc!=='p')))&&(!s||nf(x[1]).includes(s)));for(const b of $('ncat').children)b.classList.toggle('on',b.dataset.v===nc);
 $('nn').textContent=L0.length?`${L0.length} שמות`:'השם הזה לא ברשימה שלנו. בלשונית ״השם שלי״ יש פסוק לכל שם.';nmiss(L0.length);const g=$('ng');g.textContent='';if(s&&L0.length===1)nx=L0[0][1];
 for(const x of L0){const li=el('li'),b=el('button',x[1]);b.setAttribute('aria-expanded',x[1]===nx);b.onclick=()=>{nx=nx===x[1]?null:x[1];const y=b.getBoundingClientRect().top;names();const n=[...$('ng').querySelectorAll('button')].find(e=>e.textContent===x[1]);if(n){scrollBy(0,n.getBoundingClientRect().top-y);n.focus({preventScroll:true})}};li.append(b);g.append(li);if(x[1]===nx)g.append(ncard(x))}}
function ncard(x){const c=el('li',null,'nc');c.append(el('h3',x[1]),el('p',x[7]));const nq=SRC.ND[x[1]];c.append(vline(x),el('p',vref(x)+(x[6]?'. הפסוק עצמו מסביר את השם.':''),'src'),el('p',`בגימטריה: ${gem(x[1])}`));if(nq){const d=el('div',null,'nd');d.append(el('h4','מדרש על השם'),quote(['','',...nq]));c.append(d)}
 const r=el('div',null,'row'),a=el('button',`הפסוק שמתאים לשם ${x[1]}`),b=el('button','שולחים ברכה','q');a.onclick=()=>{S.name=$('name').value=x[1];demo=false;if(x[0]==='g'||x[0]==='b')S.sex=$('sex').value=x[0]==='g'?'f':'m';shem();go('shem')};b.onclick=()=>{$('bn').value=x[1];go('bracha')};r.append(a,b);c.append(r);return c}
$('nq').oninput=()=>{nx=null;names()};
// ---- ניווט
const VW=['bayit','shem','shemot','bohrim','mishpacha','bracha','halom','azkara','kohelet'];const av=a=>a.dataset.v||(a.getAttribute('href')[0]==='#'?a.hash.slice(1):''),purl=v=>self.PATHS?(v==='bayit'?'/':'/'+v+'/'):'#'+v,GR={shem:'m',shemot:'m',bohrim:'m',mishpacha:'m',bracha:'m',azkara:'m',kohelet:'l',halom:'h'};function go(v){show(v);try{self.PATHS?history.pushState(null,'',purl(v)):history.replaceState(null,'','#'+v)}catch{}}
function bayit(){const t=today(),h=HC.from(t),s=sedra(t);$('htd').textContent=`היום ${num(h.d)} ב${h.m} ה׳${num(h.y)}${s&&!/שבת|שחל|שביעי/.test(s)?', פרשת '+s:''}`;const n=nameNow(),v=verse(n),b=$('hnm');b.textContent='';for(const c of [...n].slice(0,7))b.append(el('i',c));
 $('hsf').onsubmit=e=>{e.preventDefault();const v=$('hsq').value.trim();v?location.href='/hipus/#q='+encodeURIComponent(v):$('hsq').focus()};
 const q=FAM.v[t%FAM.v.length],qr=`${q[1]} ${num(q[2],0)}, ${num(q[3],0)}`;$('dvt').textContent=q[0];$('dvr').textContent=qr;$('dvs').onclick=()=>{tr('daily_share');open(wa(`פסוק להיום:\n${q[0]}\n(${qr})${L('\nמכאן: '+SITE,'')}`),'_blank','noopener')};const k=$('bk2');k.textContent='';const r=(mem.get('rooms',[])||[]).filter(x=>Date.now()-x.at<45*864e5)[0];if(r&&self.PATHS){const a=el('a',r.n&&r.n.length?`ממשיכים ללמוד עם ${r.n.join(' ו')}`:'חוזרים לחדר שלכם');a.href=`/heder/#r=${r.id}.${r.k}`;a.append(el('small',r.x&&r.x>new Date().toISOString().slice(0,16)&&r.w?r.w:r.t+(r.d?` · ${r.d}`:'')));k.append(a)}}
function show(v){if(!VW.includes(v))v='bayit';self.VNOW=v;for(const x of VW)$('s-'+x).classList.toggle('on',x===v);for(const a of $('nav').children)a.classList.toggle('on',!!a.dataset.g&&a.dataset.g===GR[v]);for(const d of $('sub').children){d.classList.toggle('on',d.dataset.g===GR[v]);for(const a of d.children){const y=av(a)===v||(v==='shemot'&&av(a)==='bohrim');a.classList.toggle('on',y);if(y&&d.scrollWidth>d.clientWidth)d.scrollLeft=a.offsetLeft-(d.clientWidth-a.offsetWidth)/2}}if(self.PATHS&&self.TT&&TT[v])document.title=TT[v];if(v==='bayit')bayit();tr('tool_view',{tool:v});if(v==='bohrim')bhome();if(v==='halom')hshow();if(v==='azkara')azk();if(v==='mishpacha'){fhead();frows();fam()}if(v==='kohelet')kmap();if(v==='shemot')names();if(v==='bracha')blessSync(!$('bn').value);scrollTo(0,0)}
const clean=v=>{try{history.replaceState(null,'',purl(v))}catch{}};
function route(){let h=location.hash.slice(1);try{h=decodeURIComponent(h)}catch{}let m;if(h.startsWith('a=')){clean('azkara');show('azkara');azin(h.slice(2));azk()}else if(/^[zyvfhgn]=/.test(h)){const w={f:'mishpacha',h:'halom',g:'halom',n:'shem'}[h[0]]||'bohrim';clean(w);if(inbox(h))return}if(self.KQ_ON&&(m=/^k(\d+)(?:\.(\d+))?$/.exec(h))&&m[1]>0&&m[1]<13){show('kohelet');chap(m[1]-1,m[2]?m[2]-1:null)}else if(h.startsWith('b=')){clean('shem');tr('blessing_open');show('shem');try{const a=JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(h.slice(2).replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0))));reveal(String(a[0]).slice(0,24),String(a[1]).slice(0,40),String(a[2]).slice(0,170),a[3])}catch{}}else if(h.startsWith('d=')){show('halom');setTimeout(()=>{const t=$('htx');if(t){t.value=h.slice(2).slice(0,40);$('hgo').click()}},0)}else show(h||(self.PATHS&&(location.pathname.match(/^\/([a-z]+)\/$/)||[])[1])||'bayit');if(self.PATHS&&VW.includes(h))clean(h)}
addEventListener('popstate',()=>{if(self.PATHS&&!location.hash)route()});
addEventListener('hashchange',route);for(const n of ['nav','sub'])$(n).onclick=e=>{const x=e.target.closest('a');if(x&&av(x)&&!e.ctrlKey&&!e.metaKey){e.preventDefault();go(av(x))}};for(const a of document.querySelectorAll('main a[href^="#"],main a[data-v]'))a.addEventListener('click',e=>{if(e.ctrlKey||e.metaKey)return;e.preventDefault();go(av(a))});
window.claude?.hot?.snapshot?.(()=>({S,bf:$('bf').value,bt:$('bt').value,B}));
const boot=d=>{if(d?.S){Object.assign(S,d.S);Object.assign(B,d.B);demo=!S.name;for(const i of ['name','bd','sex'])$(i).value=S[i];$('bf').value=d.bf;$('bt').value=d.bt}shem();route();document.fonts?.ready.then(draw);Promise.all(['900 40px "Frank Ruhl Libre"','500 40px "Frank Ruhl Libre"','700 40px "Frank Ruhl Libre"','400 20px Rubik'].map(f=>document.fonts.load(f,'שם'))).then(draw)};
// מדידה: כניסות ולחיצות בלבד. הכתובת נשלחת בלי מה שאחרי #, וקישורי וואטסאפ (שיש בהם שמות) נפתחים בלי שהמדידה רואה אותם
if(/(^|\.)wayofisrael\.co\.il$/.test(location.hostname)&&!self.NOGA&&!/preview|b\/layout/.test(location.pathname+location.search)){addEventListener('click',e=>{const x=e.target.closest&&e.target.closest('a[href^="https://wa.me/"]');if(!x)return;e.preventDefault();e.stopImmediatePropagation();if(x.onclick)x.onclick.call(x,e);if(x.id==='wa')tr('blessing_share');if(x.id==='cinv')tr('kohelet_share');open(x.href,'_blank','noopener')},true);
 self.dataLayer=self.dataLayer||[];self.gtag=function(){dataLayer.push(arguments)};gtag('js',new Date());const u=location.origin+'/';gtag('set',{page_location:u,page_title:'שם טוב',page_referrer:document.referrer.split('#')[0]});gtag('config','G-V0PYW07096',{send_page_view:false,page_location:u});const s=el('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id=G-V0PYW07096';addEventListener('load',()=>setTimeout(()=>document.head.append(s),600))}
window.claude?.hot?.ready?window.claude.hot.ready(boot):boot(window.claude?.hot?.data);
}
