// Numero di formule tenute dalla ricerca JavaScript dopo N candidate, e ultima candidata. Uso: node tenute_js.js CARTELLA INSIEME ID GENOMA N [N...]
const fs=require('fs'),vm=require('vm'),d=process.argv[2];
for(const f of ['core.js','engine.js','enginec.js','config.js'])vm.runInThisContext(fs.readFileSync(d+'/src/'+f,'utf8'),{filename:f});
const ex={},S={addestramento:makeProblems(CFG.semi.addestramento,60,CFG.distribuzione_iid,ex),iid:makeProblems(CFG.semi.prova_iid,60,CFG.distribuzione_iid,ex),alterata:makeProblems(CFG.semi.prova_alterata,60,CFG.distribuzione_alterata,ex)};
const p=S[process.argv[3]][+process.argv[4]],g=process.argv[5].split('').map(Number),NaNY=new Float64Array(200).fill(NaN),out={};
for(const a of process.argv.slice(6)){const n=+a,r=searchW(p.X,NaNY,g,n);out[n]=r.tenute}
console.log(JSON.stringify(out));
