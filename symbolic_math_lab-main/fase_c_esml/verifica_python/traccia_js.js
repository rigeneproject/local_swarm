// Scrive le prime N candidate (operatore, sinistro, destro) della ricerca JavaScript, per il confronto con Python.
// Uso: node traccia_js.js CARTELLA_FASE_C INSIEME ID GENOMA N OUT.json
const fs=require('fs'),vm=require('vm'),d=process.argv[2];
for(const f of ['core.js','engine.js','enginec.js','config.js'])vm.runInThisContext(fs.readFileSync(d+'/src/'+f,'utf8'),{filename:f});
const ex={},S={addestramento:makeProblems(CFG.semi.addestramento,60,CFG.distribuzione_iid,ex),iid:makeProblems(CFG.semi.prova_iid,60,CFG.distribuzione_iid,ex),alterata:makeProblems(CFG.semi.prova_alterata,60,CFG.distribuzione_alterata,ex)};
const p=S[process.argv[3]][+process.argv[4]],g=process.argv[5].split('').map(Number),n=+process.argv[6],dbg={trace:[]};
searchW(p.X,p.Y,g,n,dbg);fs.writeFileSync(process.argv[7],JSON.stringify(dbg.trace.map(s=>s.split(',').map(Number))));
