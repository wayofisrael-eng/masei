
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
