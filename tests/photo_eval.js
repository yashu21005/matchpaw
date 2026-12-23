// Search every edited photo against the whole gallery. Usage: node tests/photo_eval.js OUT.bin
// "found" = right photo matched; "false" = a photo that is not in the gallery was flagged.
const {Worker,isMainThread,workerData,parentPort}=require('worker_threads'),fs=require('fs');const P=require('../app/photo.js');
const b=fs.readFileSync(process.argv[2]||workerData.f);let o=8;const ng=b.readUInt32LE(0),nn=b.readUInt32LE(4),im=[];while(o<b.length){const w=b.readUInt32LE(o),h=b.readUInt32LE(o+4);im.push([b.subarray(o+8,o+8+w*h),w,h]);o+=8+w*h}
if(isMainThread){const t0=Date.now();const all=[];let left=4;for(let k=0;k<4;k++){const w=new Worker(__filename,{workerData:{k,f:process.argv[2]},argv:[process.argv[2]]});w.on('message',m=>{all.push(...m);if(!--left)rep()});w.on('error',e=>{console.log(e);process.exit(1)})}
function rep(){fs.writeFileSync(process.argv[2]+'.json',JSON.stringify(all));const E=['mild','medium','hard','rotate+caption+sticker'];console.log('gallery',ng,'negatives',nn,'secs',(Date.now()-t0)/1000|0);
E.forEach((n,e)=>{const p=all.filter(x=>x.e==e&&x.i<ng),q=all.filter(x=>x.e==e&&x.i>=ng);let c=0;for(const a of p)for(const z of q)c+=a.s>z.s?1:a.s==z.s?.5:0;
console.log(n.padEnd(24),'AUC',(c/p.length/q.length).toFixed(3),[10,12,14,16,20].map(T=>`cut${T}: found ${(100*p.filter(x=>x.s>=T&&x.at==x.i).length/p.length).toFixed(1)}% false ${(100*q.filter(x=>x.s>=T).length/q.length).toFixed(1)}%`).join(' | '))})}}
else{const G=[];for(let i=0;i<ng;i++)G.push(P.describe(...im[i*5]));const out=[];for(let i=workerData.k;i<ng+nn;i+=4)for(let e=0;e<4;e++){const r=P.search(...im[i*5+1+e],G);out.push({i,e,s:r.score,at:r.at})}parentPort.postMessage(out)}
