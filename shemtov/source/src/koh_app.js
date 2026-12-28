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
