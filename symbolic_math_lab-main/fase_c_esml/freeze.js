// Congela la preregistrazione: calcola gli hash dei file e scrive prereg_esml_c1.json. Da eseguire una sola volta, prima delle corse.
require('./load.js');
const fs=require('fs'),crypto=require('crypto'),path=require('path'),d=__dirname,out=path.join(d,'prereg_esml_c1.json');
if(fs.existsSync(out)){console.error('Già congelata: '+out);process.exit(1)}
const FILES=['src/core.js','src/engine.js','src/enginec.js','src/config.js','run_c.js','load.js','PREREG_ESML_C1.md'],h={};
for(const f of FILES)h[f]=crypto.createHash('sha256').update(fs.readFileSync(path.join(d,f))).digest('hex');
const body={study_id:CFG.id,study:'Evolutionary Symbolic Math Lab (Fase C): strategia di ricerca evoluta contro genoma iniziale, ricerca esaustiva e ricerca casuale a pari costo',
  stato:'congelata',congelata_il:process.argv[2]||new Date().toISOString(),protocollo:'PREREG_ESML_C1.md',parametri:CFG,costanti_motore:PC,
  bracci:['A: genoma iniziale uniforme','B: ricerca esaustiva della Fase B entro il budget','C: genoma evoluto (1+λ), 5 corse','D: migliore fra genomi casuali a pari costo di apprendimento, 5 corse'],
  esito_primario:'recuperi funzionali in-domain sulla prova IID entro il budget',esiti_secondari:['equivalenza su [-3,3]^2','recupero sintattico','prova con distribuzione alterata','costi e pareggio'],unita_statistica:'problema di prova (60 per insieme); punteggio di C e D = frazione delle 5 corse',test:'scambio di segno appaiato sui 60 problemi, due code, correzione di Holm sui tre confronti, alfa 0,05',file_sha256:h};
body.prereg_sha256=crypto.createHash('sha256').update(JSON.stringify(body)).digest('hex');
fs.writeFileSync(out,JSON.stringify(body,null,2));console.log('prereg_sha256',body.prereg_sha256);
