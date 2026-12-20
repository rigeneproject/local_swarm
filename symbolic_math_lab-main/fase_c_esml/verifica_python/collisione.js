const fs=require('fs'),vm=require('vm'),d=process.argv[2]||'..';
for(const f of ['core.js','engine.js','enginec.js','config.js'])vm.runInThisContext(fs.readFileSync(d+'/src/'+f,'utf8'),{filename:f});
const ex={},S={a:makeProblems(CFG.semi.addestramento,60,CFG.distribuzione_iid,ex),iid:makeProblems(CFG.semi.prova_iid,60,CFG.distribuzione_iid,ex)};
const p=S.iid[3],NaNY=new Float64Array(200).fill(NaN),dbg={classes:new Map(),trees:true};
searchW(p.X,NaNY,new Array(13).fill(2),23398,dbg);
const f64=new Float64Array(1),i32=new Int32Array(f64.buffer);
function H(vals){let h1=0x811c9dc5|0,h2=0x1b873593|0;for(const v of vals){f64[0]=Math.round(v*1e7)+0;const zl=i32[0],zh=i32[1];h1=Math.imul(h1^zl,0x01000193)^zh;h2=Math.imul(h2^zh,0x85ebca6b)+zl|0;h2^=h2>>>13}return h1+','+h2}
const v=Math.cos(Math.PI/Math.sin(Math.sqrt(Math.PI))),key=H(new Array(24).fill(v)),hit=dbg.classes.get(key);
console.log('valore',v,'chiave',key,'già presente:',!!hit, hit?show(hit.albero):'');
if(hit){const w=evalTree(hit.albero,0.3,0.7);console.log('valore della formula già presente:',w,'| arrotondati:',Math.round(v*1e7),Math.round(w*1e7))}
// quante costanti distinte collidono nella funzione di hash, in generale?
let coll=0,seen=new Map(),r=mulberry32(5);for(let k=0;k<2000000;k++){const c=Math.round((r()*4-2)*1e7)/1e7,key=H(new Array(24).fill(c)),q=Math.round(c*1e7);if(seen.has(key)&&seen.get(key)!==q)coll++;seen.set(key,q)}
console.log('collisioni fra costanti casuali distinte su 2 milioni:',coll);
