// Esecuzione della Fase C. Uso:  node run_c.js learn <1..5> | test <A|B|C1..C5|D1..D5>... | report
// Con PILOT=1 usa semi pilota e impostazioni ridotte, scrive in out_pilot/ e non richiede la preregistrazione congelata.
require('./load.js');
const fs=require('fs'),crypto=require('crypto'),path=require('path'),d=__dirname,PILOT=process.env.PILOT==='1';
const OUT=path.join(d,PILOT?'out_pilot':'out');fs.mkdirSync(OUT,{recursive:true});
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const FILES=['src/core.js','src/engine.js','src/enginec.js','src/config.js','run_c.js','load.js','PREREG_ESML_C1.md'];
function checkFreeze(){
  if(PILOT)return 'PILOTA (non registrato)';
  const p=path.join(d,'prereg_esml_c1.json');if(!fs.existsSync(p)){console.error('Preregistrazione non congelata: eseguire prima  node freeze.js');process.exit(2)}
  const pr=JSON.parse(fs.readFileSync(p,'utf8'));for(const f of FILES){if(pr.file_sha256[f]!==sha(path.join(d,f))){console.error('File modificato dopo il congelamento: '+f);process.exit(3)}}
  return pr.prereg_sha256;
}
const HASH=checkFreeze();
const S=JSON.parse(JSON.stringify(CFG.semi)),E=Object.assign({},CFG.evoluzione);
if(PILOT){S.addestramento+=9000000;S.prova_iid+=9000000;S.prova_alterata+=9000000;S.evoluzione=S.evoluzione.map(x=>x+9000000);S.ricerca_casuale=S.ricerca_casuale.map(x=>x+9000000);E.generazioni=3}
const ex={},TRAIN=makeProblems(S.addestramento,CFG.problemi_per_insieme,CFG.distribuzione_iid,ex),IID=makeProblems(S.prova_iid,CFG.problemi_per_insieme,CFG.distribuzione_iid,ex),ALT=makeProblems(S.prova_alterata,CFG.problemi_per_insieme,CFG.distribuzione_alterata,ex);
const U=new Array(13).fill(PC.costo_iniziale),cmd=process.argv[2],J=(f,o)=>fs.writeFileSync(path.join(OUT,f),JSON.stringify(o)),R=f=>JSON.parse(fs.readFileSync(path.join(OUT,f),'utf8'));
if(cmd==='learn'){
  const i=+process.argv[3],t0=Date.now(),c=evolve(S.evoluzione[i-1],TRAIN,E),t1=Date.now(),r=randomSearch(S.ricerca_casuale[i-1],TRAIN,E,c.costo_apprendimento),t2=Date.now();
  J('learn_'+i+'.json',{corsa:i,C:Object.assign(c,{secondi:(t1-t0)/1000}),D:Object.assign(r,{secondi:(t2-t1)/1000,budget_assegnato:c.costo_apprendimento})});
  console.log('corsa',i,'C',c.genoma.join(''),c.recuperi_addestramento,c.costo_apprendimento,'| D',r.genoma.join(''),r.recuperi_addestramento,r.costo_apprendimento,((t2-t0)/1000).toFixed(0)+'s');
}else if(cmd==='test'){
  for(const arm of process.argv.slice(3)){
    const t0=Date.now();let g=null,iid,alt;
    if(arm==='B'){iid=evalExhaustive(IID,CFG.budget_prova);alt=evalExhaustive(ALT,CFG.budget_prova)}
    else{g=arm==='A'?U:R('learn_'+arm.slice(1)+'.json')[arm[0]].genoma;iid=evalGenome(g,IID,CFG.budget_prova);alt=evalGenome(g,ALT,CFG.budget_prova)}
    J('test_'+arm+'.json',{braccio:arm,genoma:g,iid:iid,alterata:alt,secondi:(Date.now()-t0)/1000});console.log('prova',arm,g?g.join(''):'esaustiva','IID',iid.recuperi_funzionali,'alterata',alt.recuperi_funzionali,((Date.now()-t0)/1000).toFixed(0)+'s');
  }
}else if(cmd==='report'){
  const runs=[1,2,3,4,5],L=runs.map(i=>R('learn_'+i+'.json')),T={};['A','B'].concat(runs.map(i=>'C'+i),runs.map(i=>'D'+i)).forEach(a=>T[a]=R('test_'+a+'.json'));
  const n=CFG.problemi_per_insieme,score=(arms,set)=>{const s=new Array(n).fill(0);arms.forEach(a=>T[a][set].per_problema.forEach((p,k)=>{if(p.funzionale_in_dominio)s[k]+=1/arms.length}));return s};
  const mean=a=>a.reduce((x,y)=>x+y,0)/a.length,Cs=runs.map(i=>'C'+i),Ds=runs.map(i=>'D'+i),stats={};
  for(const set of ['iid','alterata']){const sc={A:score(['A'],set),B:score(['B'],set),C:score(Cs,set),D:score(Ds,set)},tests={};
    [['C','A'],['C','B'],['C','D']].forEach((pr,k)=>{tests[pr.join('_contro_')]=signFlipTest(sc[pr[0]].map((v,j)=>v-sc[pr[1]][j]),CFG.semi.permutazioni+k,CFG.permutazioni)});
    const ord=Object.keys(tests).sort((a,b)=>tests[a].p-tests[b].p);let run=0;ord.forEach((k,j)=>{run=Math.max(run,Math.min(1,tests[k].p*(ord.length-j)));tests[k].p_holm=run;tests[k].significativo=run<CFG.alfa});
    const cost=arms=>mean(arms.map(a=>T[a][set].valutate/n));
    const cnt=(a,key)=>T[a][set].per_problema.filter(p=>p[key]).length,lvl=key=>({A:cnt('A',key),B:cnt('B',key),C_per_corsa:Cs.map(a=>cnt(a,key)),D_per_corsa:Ds.map(a=>cnt(a,key)),C_media:mean(Cs.map(a=>cnt(a,key))),D_media:mean(Ds.map(a=>cnt(a,key)))});
    const fun=lvl('funzionale_in_dominio'),sd=v=>{const m=mean(v);return Math.sqrt(mean(v.map(x=>(x-m)*(x-m))))};
    stats[set]={unita_statistica:'problema di prova (60); punteggio di C e D = frazione delle 5 corse che lo recuperano',
      recuperi_funzionali_in_dominio:fun,recuperi_su_dominio_esteso:lvl('equivalente_dominio_esteso'),recuperi_sintattici:lvl('sintattico'),
      descrittive_per_corsa:{C_meno_D:runs.map((i,k)=>fun.C_per_corsa[k]-fun.D_per_corsa[k]),corse_in_cui_C_supera_D:runs.filter((i,k)=>fun.C_per_corsa[k]>fun.D_per_corsa[k]).length,C_meno_A:fun.C_per_corsa.map(v=>v-fun.A),dev_std_C:sd(fun.C_per_corsa),dev_std_D:sd(fun.D_per_corsa)},
      costo_inferenza_medio_per_problema:{A:cost(['A']),B:cost(['B']),C:cost(Cs),D:cost(Ds)},test:tests,
      accordo_A_B:{problemi_con_esito_diverso:T.A[set].per_problema.filter((p,k)=>p.funzionale_in_dominio!==T.B[set].per_problema[k].funzionale_in_dominio).map(p=>p.id)},
      esiti_di_B:{recupero_funzionale:T.B[set].per_problema.filter(p=>p.esito==='recupero funzionale').length,budget_esaurito_senza_soluzione:T.B[set].per_problema.filter(p=>p.esito==='budget esaurito senza soluzione').length,formula_non_equivalente:T.B[set].per_problema.filter(p=>p.esito==='formula non equivalente').length}}}
  const LC=mean(L.map(l=>l.C.costo_apprendimento)),LD=mean(L.map(l=>l.D.costo_apprendimento)),IA=stats.iid.costo_inferenza_medio_per_problema.A,IC=stats.iid.costo_inferenza_medio_per_problema.C,ID=stats.iid.costo_inferenza_medio_per_problema.D;
  const h=stats.iid.test,cA=h.C_contro_A.significativo&&h.C_contro_A.differenza_media>0,cB=h.C_contro_B.significativo&&h.C_contro_B.differenza_media>0,cD=h.C_contro_D.significativo&&h.C_contro_D.differenza_media>0;
  const res={esperimento:'Evolutionary Symbolic Math Lab, Fase C',prereg_id:CFG.id,prereg_sha256:HASH,pilota:PILOT,ambiente:'Node '+process.version,configurazione:CFG,
    conclusione:{esito_primario:'recupero funzionale in-domain sulla prova IID',C_batte_A:cA,C_batte_B:cB,C_batte_D:cD,lettura:cA&&cB&&cD?'vantaggio specifico dell\'evoluzione su questo benchmark':(cA&&cB?'adattamento efficace alla distribuzione, senza vantaggio dimostrato dell\'evoluzione sulla ricerca casuale':'nessun vantaggio dimostrato della strategia evoluta')},
    costi:{unita:'formule valutate',apprendimento_C_per_corsa:L.map(l=>l.C.costo_apprendimento),apprendimento_D_per_corsa:L.map(l=>l.D.costo_apprendimento),apprendimento_C_medio:LC,apprendimento_D_medio:LD,
      inferenza_media_per_problema_iid:{A:IA,C:IC,D:ID},pareggio_C_contro_A_problemi:IA>IC?LC/(IA-IC):null,pareggio_D_contro_A_problemi:IA>ID?LD/(IA-ID):null,
      totale_su_60_problemi_iid:{A:60*IA,B:60*stats.iid.costo_inferenza_medio_per_problema.B,C:LC+60*IC,D:LD+60*ID}},
    statistiche:stats,apprendimento:L,prove:T,
    problemi:{addestramento:TRAIN.map(p=>({id:p.id,formula:p.formula,nodi:p.nodi})),prova_iid:IID.map(p=>({id:p.id,formula:p.formula,nodi:p.nodi})),prova_alterata:ALT.map(p=>({id:p.id,formula:p.formula,nodi:p.nodi}))},
    secondi_totali:L.reduce((s,l)=>s+l.C.secondi+l.D.secondi,0)+Object.values(T).reduce((s,t)=>s+t.secondi,0)};
  J('risultati_fase_c.json',res);
  console.log(JSON.stringify(res.conclusione));console.log('IID',JSON.stringify(stats.iid.recuperi_funzionali_in_dominio),JSON.stringify(stats.iid.recuperi_sintattici),JSON.stringify(stats.iid.test));console.log('ALT',JSON.stringify(stats.alterata.recuperi_funzionali_in_dominio),JSON.stringify(stats.alterata.test));console.log(JSON.stringify(res.costi));
}else{console.log('comando sconosciuto');process.exit(1)}
