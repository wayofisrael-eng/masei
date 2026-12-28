{
const $=i=>document.getElementById(i),el=(t,x,c)=>{const e=document.createElement(t);if(x!=null)e.textContent=x;if(c)e.className=c;return e};
const F={ך:'כ',ם:'מ',ן:'נ',ף:'פ',ץ:'צ'},nf=s=>[...s].map(c=>F[c]||c).join('');
const only=s=>s.replace(/[^א-ת]/g,''),VAL=Object.fromEntries([...'אבגדהוזחטיכלמנסעפצקרשת'].map((c,i)=>[c,i<9?i+1:i<18?(i-8)*10:(i-17)*100]));
const gem=s=>[...nf(only(s))].reduce((a,c)=>a+(VAL[c]||0),0);
// אותיות של מספר: ט״ו וט״ז, גרש וגרשיים
const num=(n,g=1)=>{let s='';n%=1000;while(n>=400){s+='ת';n-=400}if(n>=100){s+='קרש'[Math.floor(n/100)-1];n%=100}if(n===15)s+='טו';else if(n===16)s+='טז';else{if(n>=10){s+='יכלמנסעפצ'[Math.floor(n/10)-1];n%=10}if(n)s+='אבגדהוזחט'[n-1]}return !g?s:s.length<2?s+'׳':s.slice(0,-1)+'״'+s.slice(-1)};
const mem={get(k,d){try{return JSON.parse(localStorage.getItem('st_'+k))??d}catch{return d}},set(k,v){try{localStorage.setItem('st_'+k,JSON.stringify(v))}catch{}}};
const SITE=/(^|\.)wayofisrael\.co\.il$/.test(location.hostname)?location.href.split('#')[0]:'',L=(t,s)=>SITE?`${t}${s}`:'';/*HC*/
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
  $('facts').textContent='';for(const [a,c] of rows)if(c){const d=el('div');d.append(el('dt',a),el('dd',c));$('facts').append(d)}
 }else{$('hd1').textContent='מתי יום ההולדת העברי?';$('hdate').textContent='';$('hnext').textContent='כותבים תאריך לידה למעלה, ורואים את התאריך העברי, את פרשת הלידה ואת יום ההולדת הבא.';$('facts').textContent=''}
 const g=gem(n);$('lt').textContent='';for(const c of o){const s=el('span',c);s.append(el('i',VAL[F[c]||c]));$('lt').append(s)}const s=el('span',g,'sum');s.append(el('i','ביחד'));$('lt').append(s);
 $('eqh').textContent=eqs($('eq'),g,o)?`גם אלה הם ${g}:`:`נסו לחבר ל-${g} עוד שם, ולראות מה יוצא.`;two();mem.set('n',S.name);mem.set('d',S.bd);mem.set('x',S.sex);mem.set('s',S.sun)}
function two(){const b=$('n2').value.trim(),g=gem(b);$('eq2').textContent='';if(!g){$('g2').textContent='';return}const t=g+gem(nameNow()),k=eqs($('eq2'),t,'');$('g2').textContent=`${nameNow()} ו${b}: ${t}.`+(k?' וזה גם:':' לא מצאנו לזה ביטוי יפה, וגם זה בסדר.')}
for(const [i,k] of [['name','name'],['bd','bd'],['sex','sex']]){$(i).value=S[k];$(i).addEventListener('input',e=>{S[k]=e.target.value.trim();demo=false;shem();if(k!=='bd')blessSync(1)})}
$('sun').checked=S.sun;$('sun').onchange=e=>{S.sun=e.target.checked;shem()};$('n2').oninput=two;
const copy=async(b,t)=>{const o=b.textContent;try{await navigator.clipboard.writeText(t);b.textContent='הועתק'}catch{b.textContent='לא הצלחנו להעתיק'}setTimeout(()=>b.textContent=o,1600)};
$('cpv').onclick=e=>{const v=verse(nameNow());if(v)copy(e.target,`הפסוק של ${nameNow()}: "${v.t}" (${v.r})${L('\n'+SITE,'')}`)};
$('ics').onclick=()=>{const b=birth();if(!b)return;const p=n=>String(n).padStart(2,'0'),dt=r=>{const g=HC.g(r);return g[0]+p(g[1])+p(g[2])};let y=HC.from(today()).y,ev='',k=0;for(;k<10;y++){const r=HC.anniv(b.h,y);if(r<today())continue;k++;ev+=`BEGIN:VEVENT\r\nUID:shemtov-${dt(r)}-${gem(nameNow())}@wayofisrael.co.il\r\nDTSTAMP:${dt(today())}T000000Z\r\nDTSTART;VALUE=DATE:${dt(r)}\r\nDTEND;VALUE=DATE:${dt(r+1)}\r\nSUMMARY:יום הולדת עברי: ${nameNow()} (${num(b.h.d)} ב${b.h.m})\r\nEND:VEVENT\r\n`}
 const a=el('a');a.href=URL.createObjectURL(new Blob([`BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//ShemTov//HE\r\n${ev}END:VCALENDAR\r\n`],{type:'text/calendar'}));a.download='יום הולדת עברי.ics';a.click();$('icsn').textContent=self.claude?'בתצוגה הזאת אין הורדות. באתר עצמו נפתח קובץ ליומן.':'הקובץ ירד. פותחים אותו, והתאריכים נכנסים ליומן.'};
// ---- ברכה
const OC={bd:['יום הולדת',(n,f)=>`מזל טוב ליום ההולדת! שתהיה לך שנה של בריאות, שמחה ושם טוב.`],bm:['בר או בת מצווה',(n,f)=>f?'מזל טוב לבת המצווה! שתלכי בדרך שלך, עם לב טוב ושם טוב.':'מזל טוב לבר המצווה! שתלך בדרך שלך, עם לב טוב ושם טוב.'],wd:['חתונה',()=>'מזל טוב! שתבנו בית של אהבה, שמחה ושלום.'],br:['לידה',(n,f)=>`מזל טוב לשם החדש בעולם! ${f?'שתגדל':'שיגדל'} לתורה, לשמחה ולשם טוב.`],hz:['חיזוק',(n,f)=>f?'חושבים עלייך. את לא לבד.':'חושבים עליך. אתה לא לבד.'],td:['תודה',()=>'תודה. יש אנשים שהשם שלהם הולך לפניהם.']};
const BG={moon:'ירח',oil:'שמן',klaf:'קלף'};const B={o:'bd',bg:'moon',own:0};
const chips=(id,m,k,cb)=>{for(const [v,t] of Object.entries(m)){const b=el('button',Array.isArray(t)?t[0]:t);b.type='button';b.dataset.v=v;b.onclick=()=>{B[k]=v;cb()};$(id).append(b)}};
const hot=()=>{for(const [i,k] of [['occ','o'],['bgs','bg']])for(const b of $(i).children)b.classList.toggle('on',b.dataset.v===B[k])};
const blessSync=r=>{if(r)$('bn').value=S.name;if(!B.own)$('bt').value=OC[B.o][1]($('bn').value,S.sex==='f');hot();draw()};
chips('occ',OC,'o',()=>{B.own=0;blessSync()});chips('bgs',BG,'bg',()=>{hot();draw()});
$('bn').oninput=()=>blessSync();$('bf').value=mem.get('f','');$('bf').oninput=()=>{mem.set('f',$('bf').value);draw()};$('bt').oninput=()=>{B.own=1;draw()};
const bname=()=>$('bn').value.trim()||nameNow();
const enc=()=>btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify([bname(),$('bf').value.trim(),$('bt').value.trim()])))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
const link=()=>L(' לפתיחה: '+SITE,'#b='+enc());
const moon=new Image();moon.onload=()=>draw();moon.src=getComputedStyle(document.querySelector('.hero')).backgroundImage.slice(5,-2);
const wrap=(c,t,w)=>{const n=wrap0(c,t,w).length;while(n>1&&w>200&&wrap0(c,t,w-20).length===n)w-=20;return wrap0(c,t,w)};const wrap0=(c,t,w)=>{const o=[];let l='';for(const x of t.split(/\s+/)){const q=l?l+' '+x:x;if(c.measureText(q).width>w&&l){o.push(l);l=x}else l=q}if(l)o.push(l);return o};
if(!SITE)$('shn').textContent='זו תצוגה מוקדמת. הקישור האישי לברכה יצורף להודעה כשהדף יעלה לאתר.';
let dq=0;function draw(){if(dq)return;dq=requestAnimationFrame(()=>{dq=0;const c=$('cv').getContext('2d'),W=1080,H=1350,n=bname(),v=verse(n),bg=B.bg,ink=bg==='moon'?'#f6f3e7':'#16233f',hi=bg==='moon'?'#e7dc7a':bg==='oil'?'#6b1f1f':'#8a6a00';
 c.direction='rtl';c.textAlign='center';c.textBaseline='alphabetic';c.shadowBlur=0;
 if(bg==='moon'&&moon.naturalWidth){c.drawImage(moon,0,0,W,H);const g=c.createLinearGradient(0,300,0,H);g.addColorStop(0,'#0c1c3c00');g.addColorStop(.45,'#0c1c3caa');g.addColorStop(1,'#0c1c3cee');c.fillStyle=g;c.fillRect(0,0,W,H)}else{c.fillStyle=bg==='oil'?'#e7dc7a':bg==='moon'?'#132a55':'#fbfaf3';c.fillRect(0,0,W,H)}
 const R=(s,w)=>`${w} ${s}px "Frank Ruhl Libre",David,serif`;c.fillStyle=ink;if(bg==='moon'){c.shadowColor='#0c1c3c';c.shadowBlur=26}
 let s=330;do{c.font=R(s,900);s-=8}while(c.measureText(n).width>920&&s>60);c.fillText(n,W/2,470);
 let y=600;if(v){let fs=84,L;do{c.font=R(fs,500);L=wrap(c,v.t,900);fs-=3}while((L.length>4||L.length*(fs*1.5+8)>400)&&fs>34);const lh=fs*1.5+8;y=620;
  L.forEach((ln,i)=>{const f=i===0,z=v.ok&&i===L.length-1,m=[...ln.matchAll(/[א-ת][\u05b0-\u05c7]*/g)],A=f?m[0][0]:'',Zi=z?m[m.length-1].index:ln.length,Z=ln.slice(Zi),mid=ln.slice(A.length,Zi);const wA=c.measureText(A).width,wM=c.measureText(mid).width,wZ=c.measureText(Z).width;let x=W/2+(wA+wM+wZ)/2;c.textAlign='right';c.fillStyle=hi;if(A)c.fillText(A,x,y);x-=wA;c.fillStyle=ink;c.fillText(mid,x,y);x-=wM;c.fillStyle=hi;if(Z)c.fillText(Z,x,y);c.fillStyle=ink;c.textAlign='center';y+=lh});
  c.font='400 30px Rubik,Arial';c.fillText(v.r,W/2,y+4);y+=110}
 c.font='500 44px Rubik,Arial';for(const l of wrap(c,$('bt').value,880).slice(0,5)){c.fillText(l,W/2,y);y+=64}
 const f=$('bf').value.trim();if(f){c.font=R(46,700);c.fillText(f,W/2,Math.min(y+36,H-120))}
 c.shadowBlur=0;c.globalAlpha=.9;c.font='400 26px Rubik,Arial';c.fillText('שם טוב · ידיעת דרך ישראל',W/2,H-46);c.globalAlpha=1;
 const v2=v?`"${v.t}" (${v.r})\n`:'';$('wa').href='https://wa.me/?text='+encodeURIComponent(`${n}, יש לך ברכה${f?' מ-'+f:''} 🌙\n${v2}${v&&v.ok?'הפסוק הזה מתחיל ומסתיים כמו השם שלך.':'הפסוק הזה מתחיל כמו השם שלך.'}${link()}`)})}
$('wa').addEventListener('click',()=>tr('blessing_share'));$('shr').onclick=async()=>{tr('blessing_share');const n=bname();$('cv').toBlob(async b=>{const file=new File([b],'שם טוב.jpg',{type:'image/jpeg'}),d={files:[file],text:`${n}, הפסוק של השם שלך.${link()}`};if(navigator.canShare&&navigator.canShare({files:[file]})&&!self.claude){try{await navigator.share(d)}catch(e){if(e.name!=='AbortError')$('shn').textContent='השיתוף לא נפתח. הכפתור ״בוואטסאפ״ שולח את הקישור.'}}else{const o=$('shn');o.textContent='כאן אי אפשר לשתף תמונה ישירות. לחיצה ארוכה על התמונה שומרת אותה, והכפתור ״בוואטסאפ״ שולח את הקישור.'}},'image/jpeg',.9)};
// ---- מסך הפתיחה של מי שקיבל
function reveal(n,f,t){const v=verse(n);$('rf').textContent=f?`ברכה מ${/^[א-ת]/.test(f)?'':'-'}${f}`:'מישהו חשב עליך';const o=[...n];$('rn').textContent='';$('rn').className='nm'+(o.length>5?' l':'');o.forEach((c,i)=>{const s=el('span',c);s.style.display='inline-block';s.style.whiteSpace='pre';s.style.animationDelay=i*.28+'s';$('rn').append(s)});const d=o.length*.28+.5;if(v){mark($('rvv'),v);$('rvs').textContent=v.r+(v.ok?'. מתחיל ומסתיים כמו השם שלך.':'')}$('rt').textContent=t;$('rk').textContent=self.KQ_ON?`לומדים דקה לכבוד ${n}`:'והפסוק של השם שלי?';[...document.querySelectorAll('#rv .af')].forEach((e,i)=>e.style.setProperty('--d',d+i*.7+'s'));$('rv').classList.add('on');$('rk').focus({preventScroll:true})}
const shut=()=>$('rv').classList.remove('on');$('rx').onclick=shut;$('rk').onclick=()=>{shut();if(self.KQ_ON){go('kohelet');chap(6)}else{go('shem');$('name').value='';$('name').focus()}};$('rb').onclick=()=>{shut();go('bracha')};$('prv').onclick=()=>reveal(bname(),$('bf').value.trim(),$('bt').value.trim());addEventListener('keydown',e=>e.key==='Escape'&&shut());
/*PICK*/
/*KOH*/
// ---- שמות מהתנ״ך
const NC={a:'הכול',b:'בנים',g:'בנות',p:'מקומות בארץ'};let nc='a',nx=null;
for(const [v,t] of Object.entries(NC)){const b=el('button',t);b.type='button';b.dataset.v=v;b.onclick=()=>{nc=v;nx=null;names()};$('ncat').append(b)}
const NMS=[...D.names].sort((a,b)=>a[1].localeCompare(b[1],'he'));
function names(){const s=nf(only($('nq').value)),L0=NMS.filter(x=>(nc==='a'||x[0]===nc||(x[0]==='u'&&nc!=='p'))&&(!s||nf(x[1]).includes(s)));for(const b of $('ncat').children)b.classList.toggle('on',b.dataset.v===nc);
 $('nn').textContent=L0.length?`${L0.length} שמות`:'השם הזה לא ברשימה שלנו. בלשונית ״השם שלי״ יש פסוק לכל שם.';const g=$('ng');g.textContent='';if(s&&L0.length===1)nx=L0[0][1];
 for(const x of L0){const li=el('li'),b=el('button',x[1]);b.setAttribute('aria-expanded',x[1]===nx);b.onclick=()=>{nx=nx===x[1]?null:x[1];const y=b.getBoundingClientRect().top;names();const n=[...$('ng').querySelectorAll('button')].find(e=>e.textContent===x[1]);if(n){scrollBy(0,n.getBoundingClientRect().top-y);n.focus({preventScroll:true})}};li.append(b);g.append(li);if(x[1]===nx)g.append(ncard(x))}}
function ncard(x){const c=el('li',null,'nc'),v=el('p',null,'v'),parts=x[2].split(/([ ־])/);c.append(el('h3',x[1]),el('p',x[7]));parts.forEach((w,i)=>v.append(i===x[8]*2?el('b',w):w));const nq=SRC.ND[x[1]];c.append(v,el('p',`${x[3]} ${num(x[4],0)}, ${num(x[5],0)}`+(x[6]?'. הפסוק עצמו מסביר את השם.':''),'src'),el('p',`בגימטריה: ${gem(x[1])}`));if(nq){const d=el('div',null,'nd');d.append(el('h4','מדרש על השם'),quote(['','',...nq]));c.append(d)}
 const r=el('div',null,'row'),a=el('button',`הפסוק שמתאים לשם ${x[1]}`),b=el('button','שולחים ברכה','q');a.onclick=()=>{S.name=$('name').value=x[1];demo=false;if(x[0]==='g'||x[0]==='b')S.sex=$('sex').value=x[0]==='g'?'f':'m';shem();go('shem')};b.onclick=()=>{$('bn').value=x[1];go('bracha')};r.append(a,b);c.append(r);return c}
$('nq').oninput=()=>{nx=null;names()};
// ---- ניווט
const VW=['shem','shemot','bohrim','mishpacha','bracha','kohelet'];function go(v){show(v);try{history.replaceState(null,'','#'+v)}catch{}}
function show(v){if(!VW.includes(v))v='shem';for(const x of VW)$('s-'+x).classList.toggle('on',x===v);for(const a of $('nav').children)a.classList.toggle('on',a.hash==='#'+v||(v==='shemot'&&a.hash==='#bohrim'));tr('tool_view',{tool:v});if(v==='bohrim')bhome();if(v==='mishpacha'){fhead();frows();fam()}if(v==='kohelet'){$('ch').style.display='none';$('kmap').style.display='block';kmap()}if(v==='shemot')names();if(v==='bracha')blessSync(!$('bn').value);scrollTo(0,0)}
const clean=v=>{try{history.replaceState(null,'','#'+v)}catch{}};
function route(){let h=location.hash.slice(1);try{h=decodeURIComponent(h)}catch{}let m;if(/^[zyvf]=/.test(h)){const w=h[0]==='f'?'mishpacha':'bohrim';clean(w);if(inbox(h))return}if(self.KQ_ON&&(m=/^k(\d+)$/.exec(h))&&m[1]>0&&m[1]<13){show('kohelet');chap(m[1]-1)}else if(h.startsWith('b=')){clean('shem');tr('blessing_open');show('shem');try{const a=JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(h.slice(2).replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0))));reveal(String(a[0]).slice(0,24),String(a[1]).slice(0,40),String(a[2]).slice(0,170))}catch{}}else show(h||'shem')}
addEventListener('hashchange',route);$('nav').onclick=e=>{if(e.target.hash){e.preventDefault();go(e.target.hash.slice(1))}};for(const a of document.querySelectorAll('main a[href^="#"]'))a.onclick=e=>{e.preventDefault();go(a.hash.slice(1))};
window.claude?.hot?.snapshot?.(()=>({S,bf:$('bf').value,bt:$('bt').value,B}));
const boot=d=>{if(d?.S){Object.assign(S,d.S);Object.assign(B,d.B);demo=!S.name;for(const i of ['name','bd','sex'])$(i).value=S[i];$('bf').value=d.bf;$('bt').value=d.bt}shem();route();document.fonts?.ready.then(draw);Promise.all(['900 40px "Frank Ruhl Libre"','500 40px "Frank Ruhl Libre"','700 40px "Frank Ruhl Libre"','400 20px Rubik'].map(f=>document.fonts.load(f,'שם'))).then(draw)};
// מדידה: כניסות ולחיצות בלבד. הכתובת נשלחת בלי מה שאחרי #, וקישורי וואטסאפ (שיש בהם שמות) נפתחים בלי שהמדידה רואה אותם
if(SITE&&!self.NOGA&&!/preview|b\/layout/.test(location.pathname+location.search)){addEventListener('click',e=>{const x=e.target.closest&&e.target.closest('a[href^="https://wa.me/"]');if(!x)return;e.preventDefault();e.stopImmediatePropagation();if(x.onclick)x.onclick.call(x,e);if(x.id==='wa')tr('blessing_share');if(x.id==='cinv')tr('kohelet_share');open(x.href,'_blank','noopener')},true);
 self.dataLayer=self.dataLayer||[];self.gtag=function(){dataLayer.push(arguments)};gtag('js',new Date());const u=location.origin+'/';gtag('set',{page_location:u,page_title:'שם טוב',page_referrer:document.referrer.split('#')[0]});gtag('config','G-V0PYW07096',{send_page_view:false,page_location:u});const s=el('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id=G-V0PYW07096';addEventListener('load',()=>setTimeout(()=>document.head.append(s),600))}
window.claude?.hot?.ready?window.claude.hot.ready(boot):boot(window.claude?.hot?.data);
}
