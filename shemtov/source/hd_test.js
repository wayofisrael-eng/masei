// own Hebrew calendar vs hebcal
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
module.exports=HC;
if(require.main===module)(async()=>{const {HDate,HebrewCalendar}=await import('@hebcal/core');
const mk={Tishrei:'תשרי',Cheshvan:'חשוון',Kislev:'כסלו',Tevet:'טבת',"Sh'vat":'שבט',Adar:'אדר','Adar I':'אדר א׳','Adar II':'אדר ב׳',Nisan:'ניסן',Iyyar:'אייר',Sivan:'סיוון',Tamuz:'תמוז',Av:'אב',Elul:'אלול'};
let bad=0,n=0;for(let d=new Date(1900,0,1);d.getFullYear()<2110;d.setDate(d.getDate()+1)){const h=new HDate(d);const x=HC.from(HC.rd(d.getFullYear(),d.getMonth()+1,d.getDate()));n++;if(x.y!==h.getFullYear()||x.d!==h.getDate()||x.m!==mk[h.getMonthName()]){if(bad++<5)console.log(d.toDateString(),x,h.toString())}}
console.log('days',n,'bad',bad);
let b2=0,n2=0;for(let i=0;i<20000;i++){const d=new Date(1920+Math.random()*100|0,Math.random()*12|0,1+Math.random()*28|0);const h=new HDate(d);const b=HC.from(HC.rd(d.getFullYear(),d.getMonth()+1,d.getDate()));const y=h.getFullYear()+1+(Math.random()*80|0);const a=HebrewCalendar.getBirthdayOrAnniversary(y,h);const m=HC.anniv(b,y);n2++;if(a.abs()!==m){if(b2++<8)console.log('ann',h.toString(),y,a.toString(),HC.from(m))}}
console.log('anniv',n2,'bad',b2)})()
