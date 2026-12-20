// Congela la preregistrazione della Fase D: hash di protocollo, specifica, codice e parametri.
// DA ESEGUIRE SOLO DOPO L'APPROVAZIONE. Uso: node congela_prereg.js APPROVATA
const fs=require('fs'),crypto=require('crypto'),path=require('path'),d=__dirname,sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
if(process.argv[2]!=='APPROVATA'){console.error('La preregistrazione si congela solo dopo l\'approvazione: node congela_prereg.js APPROVATA');process.exit(1)}
const out=path.join(d,'prereg_esml_d1.json');if(fs.existsSync(out)){console.error('Già congelata.');process.exit(2)}
if(/Stato: bozza/.test(fs.readFileSync(path.join(d,'PREREG_ESML_D1.md'),'utf8'))){console.error('Il protocollo è ancora marcato come bozza: aggiornare lo stato prima di congelare.');process.exit(3)}
const FD=['src/regolazione.js','src/engine_d.js','src/genoma.js','load_d.js','run_d.js','SPEC_REGOLAZIONE_D.md','PREREG_ESML_D1.md','parametri_congelati.json','insieme_conferma.json'],FC=['src/core.js','src/engine.js','src/enginec.js','src/config.js'],h={};
for(const f of FD)h['fase_d_regolazione/'+f]=sha(path.join(d,f));for(const f of FC)h['fase_c_esml/'+f]=sha(path.join(d,'..','fase_c_esml',f));
h['fase_c_esml/out/risultati_fase_c.json']=sha(path.join(d,'..','fase_c_esml','out','risultati_fase_c.json'));
const body={id:'PREREG-ESML-D1',congelata_il:new Date().toISOString(),file_sha256:h};body.prereg_sha256=crypto.createHash('sha256').update(JSON.stringify(h)).digest('hex');
fs.writeFileSync(out,JSON.stringify(body,null,1));console.log(body.prereg_sha256);
