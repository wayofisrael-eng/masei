#!/usr/bin/env python3
"""The time of a drive against what Waze showed for the same trips on Thursday 31.12.2026, 20:30-20:55. usage: python3 tools/clock_test.py"""
import subprocess, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = r"""var fs=require('fs'),R=require("ROOT/web/app/router.js"),D='ROOT/build/site_map/';const man=JSON.parse(fs.readFileSync(D+'manifest.json'));R.init(man.graph);
man.graph.bands.forEach((b,i)=>{const x=fs.readFileSync(D+require('path').basename(b.url));R.add(i,x.buffer.slice(x.byteOffset,x.byteOffset+x.length));});
const T=[['BY-BeitDagan',[34.835,31.935],[34.83475,32.00063],18,12.5],['Rehovot-Rishon',[34.8093,31.8947],[34.8044,31.9642],24,9.7],['BeerSheva-Ramon',[34.7915,31.2520],[34.8010,30.61],70,83.4],['Haifa-Afula',[34.99,32.815],[35.289,32.609],43,46.1],['TA-RG',[34.775,32.075],[34.815,32.085],19,4.4],['Ashkelon-Sderot',[34.5715,31.669],[34.596,31.525],21,20.2],['Tiberias-KS',[35.531,32.794],[35.57,33.207],51,55.5],['BY-Jerusalem',[34.835,31.935],[35.164,31.768],48,48.9],['Dimona-Arad',[35.033,31.069],[35.213,31.259],37,44.8]];


T.push(['PT-Holon',[34.886,32.087],[34.787,32.017],32],['Netanya-Hadera',[34.857,32.329],[34.919,32.434],25],['Karmiel-Nahariya',[35.295,32.917],[35.095,33.006],34],['KGat-Ashdod',[34.77,31.61],[34.65,31.80],41],['Modiin-Ramla',[35.01,31.90],[34.866,31.928],20]);
let q=0;for(const [n,a,b,w] of T){const r=R.route(R.snap(a,5000),R.snap(b,600),{time:true,maxPops:6e6,mul:R.clockMul()}),t=(R.clock(r).t+60)/60;if(w)q+=Math.log(t/w)**2;console.log(n.padEnd(18),'waze',w,'masei',t.toFixed(1),(r.m/1000).toFixed(1)+'km');}const er=Math.sqrt(q/T.length);console.log((er<0.14?'PASS':'FAIL')+' typical error against Waze '+(er*100).toFixed(0)+'%');"""
print(subprocess.run(["node", "-e", JS.replace("ROOT/", ROOT + "/")], capture_output=True, text=True, check=True).stdout)
