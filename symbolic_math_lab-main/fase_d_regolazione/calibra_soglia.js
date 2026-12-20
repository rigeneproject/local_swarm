// Calcolo di progetto, su dati puramente simulati: probabilità che l'intero meccanismo produca almeno un impulso spurio
// in un problema, quando le forme migliori sono scelte a caso. Nessun problema di sviluppo o di prova è coinvolto.
// Uso: node calibra_soglia.js
const fs=require('fs'),vm=require('vm');vm.runInThisContext(fs.readFileSync(__dirname+'/src/regolazione.js','utf8'));
function rng(a){return function(){a|=0;a=a+0x6D2B79F5|0;var t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const rows=[];
for(const th of [3,3.5,4,4.5,5,5.5]){const P=Object.assign({},RD,{soglia_base:th,delta:th}),r=regNullSimulation(P,NULL_OPTS,rng(2026));rows.push({soglia:th,...r})}
console.log('soglia  problemi con almeno un impulso spurio   impulsi per problema');
for(const r of rows)console.log(String(r.soglia).padEnd(7),(100*r.problemi_con_impulso).toFixed(2).padStart(8)+'%',' '.repeat(28),r.impulsi_per_problema.toFixed(4));
const cfg={base:{},'soglia+1':{soglia_base:RD.soglia_base+1,delta:RD.soglia_base+1},'alpha 0':{alpha:0},'k 100':{top_k:100}};
console.log('\nconfigurazioni candidate, 3 aggiornamenti:');for(const k in cfg){const r=regNullSimulation(Object.assign({},RD,cfg[k]),NULL_OPTS,rng(2026));console.log(k.padEnd(10),(100*r.problemi_con_impulso).toFixed(2)+'%')}
const r2=regNullSimulation(RD,Object.assign({},NULL_OPTS,{aggiornamenti:2}),rng(2026));console.log('base, 2 aggiornamenti'.padEnd(10),(100*r2.problemi_con_impulso).toFixed(2)+'%');
fs.writeFileSync(__dirname+'/calibra_soglia_risultati.json',JSON.stringify({opzioni:NULL_OPTS,seme:2026,per_soglia:rows},null,1));
