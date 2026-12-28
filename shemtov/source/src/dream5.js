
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
