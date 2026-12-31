// Turns that the angle of the line does not show (slip lanes, forks): how many the router now tells, on random ways over the country.  node tools/forks_node.js build/site_map [N]
const fs=require('fs'),path=require('path'),R=require(path.resolve(__dirname,'../web/app/router.js')),dir=process.argv[2],N=+process.argv[3]||150;
const man=JSON.parse(fs.readFileSync(path.join(dir,'manifest.json'),'utf8'));R.init(man.graph);man.graph.bands.forEach((b,i)=>{const u=fs.readFileSync(path.join(dir,path.basename(b.url)));R.add(i,u.buffer.slice(u.byteOffset,u.byteOffset+u.byteLength))});
const EX=JSON.parse(fs.readFileSync(path.resolve(__dirname,'../web/app/exits.json'),'utf8')).c;
const hav=(a,b)=>{const k=Math.PI/180,x=(b[0]-a[0])*k*Math.cos((a[1]+b[1])/2*k),y=(b[1]-a[1])*k;return 6371008*Math.hypot(x,y)},brg=(a,b)=>Math.atan2((b[0]-a[0])*Math.cos(a[1]*Math.PI/180),b[1]-a[1])*180/Math.PI,dif=(a,b)=>((b-a+540)%360)-180;
let seed=7;const rnd=()=>(seed=seed*48271%2147483647)/2147483647;const C=[[34.80,32.07],[34.84,31.95],[35.0,32.8],[35.21,31.78],[34.79,31.25],[34.57,31.67],[34.9,32.18],[35.3,32.7]];
let km=0,old=0,nw=0,slip=0,ex=[];
for(let t=0;t<N;t++){const c=C[t%C.length],a=R.snap([c[0]+(rnd()-.5)*.12,c[1]+(rnd()-.5)*.12],400),b=R.snap([c[0]+(rnd()-.5)*.12,c[1]+(rnd()-.5)*.12],400);if(!a||!b)continue;const w=R.route(a,b,{time:true});if(!w||w.pts.length<5)continue;
 const P=w.pts,cu=[0];for(let i=1;i<P.length;i++)cu.push(cu[i-1]+hav(P[i-1],P[i]));km+=w.m/1000;const at=s=>{s=Math.max(0,Math.min(cu[cu.length-1],s));let i=0;while(i<cu.length-2&&cu[i+1]<s)i++;const f=(s-cu[i])/((cu[i+1]-cu[i])||1);return[P[i][0]+(P[i+1][0]-P[i][0])*f,P[i][1]+(P[i+1][1]-P[i][1])*f]};
 const T=[];for(let i=1;i<P.length-1;i++){const s=cu[i],d=dif(brg(at(s-25),P[i]),brg(P[i],at(s+25)));if(Math.abs(d)<55)continue;const pv=T[T.length-1];if(pv&&s-pv.s<60){if(Math.abs(d)>Math.abs(pv.d))T[T.length-1]={s,d}}else T.push({s,d})}
 old+=T.length;for(const f of w.forks){if(EX.some(r=>hav(r,f[0])<r[2]+18))continue;nw++;if(!T.some(q=>q.s>f[1]-45&&q.s<f[1]+175&&q.d*f[2]>0)){slip++;ex.push([f[0][1],f[0][0],f[2],EX.some(r=>{const d=hav(r,at(f[1]+190));return d<60})?'rb-next':''])}}}
console.log(`ways ${N}, km ${Math.round(km)}: turns by angle ${old}; at a junction with a straighter road ${nw}; of them not told until now ${slip}`);console.log(ex.slice(0,+process.argv[4]||25).map(x=>x.join(' ')).join('\n'));
