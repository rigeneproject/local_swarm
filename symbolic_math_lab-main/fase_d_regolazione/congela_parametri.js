// Congela la configurazione scelta dalla taratura. Uso: node congela_parametri.js   (dopo node run_d.js sviluppo)
require('./load_d.js');const fs=require('fs'),crypto=require('crypto'),sha=s=>crypto.createHash('sha256').update(s).digest('hex');
const t=JSON.parse(fs.readFileSync(__dirname+'/out_sviluppo/taratura.json','utf8')),g=genomaDaConfig(new Array(13).fill(PC.costo_iniziale),CONFIG_D[t.scelta]),err=genomaValida(g,PD.budget);
if(err.length){console.error(err);process.exit(1)}
if(fs.existsSync(__dirname+'/parametri_congelati.json')){console.error('Parametri già congelati: non si riscrivono.');process.exit(2)}
const out={configurazione:t.scelta,genoma:g,genoma_sha256:sha(genomaCanonico(g)),taratura_sha256:sha(fs.readFileSync(__dirname+'/out_sviluppo/taratura.json')),congelato_il:new Date().toISOString(),
 nota:'Scelta con la regola della specifica (più recuperi, poi meno formule, poi numero più basso) sui 60 problemi di sviluppo. Da qui in poi i parametri non cambiano.'};
fs.writeFileSync(__dirname+'/parametri_congelati.json',JSON.stringify(out,null,1));console.log(out.configurazione,out.genoma_sha256);
