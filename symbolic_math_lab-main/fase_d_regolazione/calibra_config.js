// Simulazione nulla per ciascuna configurazione di taratura, con il suo numero di aggiornamenti. Solo dati simulati.
// Uso: node calibra_config.js
require('./load_d.js');const fs=require('fs'),out={opzioni:NULL_OPTS,seme:2026,limite:0.05,configurazioni:{}};
for(const k of Object.keys(CONFIG_D)){const c=CONFIG_D[k],r=regNullSimulation(paramsD(c),Object.assign({},NULL_OPTS,{aggiornamenti:c.round.length}),mulberry32(2026));
  out.configurazioni[k]={aggiornamenti:c.round.length,problemi_con_almeno_un_impulso_spurio:r.problemi_con_impulso,impulsi_per_problema:r.impulsi_per_problema};
  console.log(k,c.round.length+' aggiornamenti',(100*r.problemi_con_impulso).toFixed(2)+'%')}
fs.writeFileSync(__dirname+'/calibra_config_risultati.json',JSON.stringify(out,null,1));
