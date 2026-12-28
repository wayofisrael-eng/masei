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
