// Esecuzione della Fase D. Uso:
//   node run_d.js sviluppo                 taratura delle sei configurazioni sull'insieme di sviluppo
//   node run_d.js dump CONFIG SEME_F       esiti per problema sull'insieme di sviluppo, per il confronto con Python
//   node run_d.js insieme                  genera l'insieme di conferma e ne scrive definizione e hash (nessuna ricerca)
//   node run_d.js prova E|F1..F5|A|C1..C5  bracci su conferma, prova IID e prova alterata (richiede la preregistrazione congelata)
//   node run_d.js report                   statistiche preregistrate
// Con PILOTA=1 i comandi prova e report usano i problemi di addestramento della Fase C al posto di tutti gli insiemi di prova
// e scrivono in out_pilota/: serve solo a collaudare il codice e non richiede la preregistrazione.
require('./load_d.js');
const fs=require('fs'),crypto=require('crypto'),path=require('path'),d=__dirname,PILOTA=process.env.PILOTA==='1',cmd=process.argv[2];
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex'),U=new Array(13).fill(PC.costo_iniziale);
const FILES_D=['src/regolazione.js','src/engine_d.js','src/genoma.js','load_d.js','run_d.js','SPEC_REGOLAZIONE_D.md','PREREG_ESML_D1.md','parametri_congelati.json','insieme_conferma.json'];
const FILES_C=['src/core.js','src/engine.js','src/enginec.js','src/config.js'];
function checkFreeze(){
  const p=path.join(d,'prereg_esml_d1.json');if(!fs.existsSync(p)){console.error('Preregistrazione della Fase D non congelata: i problemi di prova non si possono usare.');process.exit(2)}
  const pr=JSON.parse(fs.readFileSync(p,'utf8'));
  for(const f of FILES_D)if(pr.file_sha256['fase_d_regolazione/'+f]!==sha(path.join(d,f))){console.error('File modificato dopo il congelamento: '+f);process.exit(3)}
  for(const f of FILES_C)if(pr.file_sha256['fase_c_esml/'+f]!==sha(path.join(d,'..','fase_c_esml',f))){console.error('File della Fase C modificato: '+f);process.exit(3)}
  return pr;
}
const J=(dir,f,o)=>{fs.mkdirSync(path.join(d,dir),{recursive:true});fs.writeFileSync(path.join(d,dir,f),JSON.stringify(o))},R=(dir,f)=>JSON.parse(fs.readFileSync(path.join(d,dir,f),'utf8'));
const mean=a=>a.reduce((x,y)=>x+y,0)/a.length;
function slim(arm){return {recuperi_funzionali:arm.recuperi_funzionali,valutate:arm.valutate,per_problema:arm.per_problema}}

if(cmd==='sviluppo'){
  const DEV=devProblems(),out={insieme:{seme:PD.seme_sviluppo,distribuzione:PD.distribuzione_sviluppo,problemi:DEV.map(p=>({id:p.id,formula:p.formula,nodi:p.nodi}))},configurazioni:{}};
  let t0=Date.now();const A=runArmD(DEV,U,null,0,3);out.riferimento_A={recuperi:A.recuperi_funzionali,formule_medie:A.valutate/DEV.length,secondi:(Date.now()-t0)/1000};
  console.log('A',A.recuperi_funzionali,(A.valutate/DEV.length).toFixed(0));
  for(const k of Object.keys(CONFIG_D)){t0=Date.now();const e=runArmD(DEV,U,CONFIG_D[k],0,3);
    out.configurazioni[k]={parametri:CONFIG_D[k],recuperi:e.recuperi_funzionali,formule_medie:e.valutate/DEV.length,impulsi_medi:mean(e.per_problema.map(p=>p.impulsi)),secondi:(Date.now()-t0)/1000,
      recuperati:e.per_problema.filter(p=>p.funzionale_in_dominio).map(p=>p.id)};
    console.log(k,e.recuperi_funzionali,(e.valutate/DEV.length).toFixed(0),out.configurazioni[k].impulsi_medi.toFixed(2),out.configurazioni[k].secondi.toFixed(1)+'s')}
  // regola di scelta fissata nella specifica: più recuperi, poi meno formule in media, poi numero più basso
  const ord=Object.keys(CONFIG_D).sort((a,b)=>out.configurazioni[b].recuperi-out.configurazioni[a].recuperi||out.configurazioni[a].formule_medie-out.configurazioni[b].formule_medie||a.localeCompare(b));
  out.scelta=ord[0];out.ordine=ord;J('out_sviluppo','taratura.json',out);console.log('scelta:',ord[0],'ordine:',ord.join(' '));
}else if(cmd==='dump'){
  const DEV=devProblems(),name=process.argv[3],seedF=+process.argv[4],arm=runArmD(DEV,U,name==='A'?null:CONFIG_D[name],seedF,3);
  J('out_sviluppo','dump_'+name+'_'+seedF+'.json',arm.per_problema.map(p=>({id:p.id,funzionale_in_dominio:p.funzionale_in_dominio,valutate:p.valutate,formula:p.formula,costi_finali:p.costi_finali,impulsi:p.impulsi,
    round:p.round.map(x=>({round:x.round,costi:x.costi,valutate:x.valutate,tenute:x.tenute,forme:x.forme===undefined?null:x.forme,impulsi:x.impulsi===undefined?null:x.impulsi}))})));
  console.log(name,seedF,arm.recuperi_funzionali,arm.valutate);
}else if(cmd==='insieme'){
  const P=confProblems(),h=crypto.createHash('sha256').update(setCanonical(P)).digest('hex'),nodi={};P.forEach(p=>nodi[p.nodi]=(nodi[p.nodi]||0)+1);
  const out={nome:'conferma',seme:PD.seme_conferma,problemi:P.length,distribuzione:CFG.distribuzione_alterata,punti_per_problema:P[0].Y.length,
    esclusi:'funzioni degli insiemi di addestramento, prova IID, prova alterata (Fase C) e sviluppo (Fase D)',sha256:h,per_numero_di_nodi:nodi,generatrici:P.map(p=>p.formula)};
  fs.writeFileSync(path.join(d,'insieme_conferma.json'),JSON.stringify(out,null,1));console.log(P.length,h,JSON.stringify(nodi));
}else if(cmd==='prova'||cmd==='report'){
  let HASH='PILOTA (non registrato)',SETS,OUT;
  const PAR=R('.','parametri_congelati.json'),CFGD=CONFIG_D[PAR.configurazione],NAMES=['conferma','iid','alterata'],CODE={iid:1,alterata:2,conferma:4};
  if(PILOTA){const TR=makeProblems(CFG.semi.addestramento,60,CFG.distribuzione_iid,{});SETS={conferma:TR,iid:TR,alterata:TR};OUT='out_pilota'}
  else{const pr=checkFreeze();HASH=pr.prereg_sha256;const ex={};makeProblems(CFG.semi.addestramento,60,CFG.distribuzione_iid,ex);
    SETS={iid:makeProblems(CFG.semi.prova_iid,60,CFG.distribuzione_iid,ex),alterata:makeProblems(CFG.semi.prova_alterata,60,CFG.distribuzione_alterata,ex),conferma:confProblems()};OUT='out';
    if(crypto.createHash('sha256').update(setCanonical(SETS.conferma)).digest('hex')!==R('.','insieme_conferma.json').sha256){console.error('L\'insieme di conferma non corrisponde all\'hash registrato.');process.exit(4)}}
  const C3=R(path.join('..','fase_c_esml','out'),'risultati_fase_c.json'),genC=i=>C3.apprendimento[i-1].C.genoma;
  if(cmd==='prova'){
    for(const arm of process.argv.slice(3)){const t0=Date.now(),res={braccio:arm};
      for(const set of NAMES){const ts=Date.now();let r;
        if(arm==='E')r=runArmD(SETS[set],U,CFGD,0,CODE[set]);else if(arm[0]==='F')r=runArmD(SETS[set],U,CFGD,PD.semi_F[+arm.slice(1)-1],CODE[set]);
        else if(arm==='A')r=runArmD(SETS[set],U,null,0,CODE[set]);else r=runArmD(SETS[set],genC(+arm.slice(1)),null,0,CODE[set]);
        res[set]=slim(r);res[set].secondi=(Date.now()-ts)/1000}
      J(OUT,'prova_'+arm+'.json',res);console.log('prova',arm,NAMES.map(s=>s+' '+res[s].recuperi_funzionali).join(', '),((Date.now()-t0)/1000).toFixed(0)+'s')}
  }else{
    const Fs=['F1','F2','F3','F4','F5'],Cs=['C1','C2','C3','C4','C5'],arms=['E'].concat(Fs,['A'],Cs),T={};for(const a of arms)T[a]=R(OUT,'prova_'+a+'.json');
    const run=(list,set)=>{const n=T[list[0]][set].per_problema.length,s=new Array(n).fill(0);list.forEach(a=>T[a][set].per_problema.forEach((p,k)=>{if(p.funzionale_in_dominio)s[k]+=1/list.length}));return s};
    // Sui 60 + 60 problemi della Fase C i recuperi di A e di C sono quelli registrati, non quelli rieseguiti (in modalità pilota: rieseguiti).
    const reg=(list,set)=>{if(PILOTA)return run(list,set);const s=new Array(60).fill(0);list.forEach(a=>C3.prove[a][set].per_problema.forEach((p,k)=>{if(p.funzionale_in_dominio)s[k]+=1/list.length}));return s};
    const sum=a=>a.reduce((x,y)=>x+y,0),diff=(a,b)=>a.map((v,k)=>v-b[k]),S={},V={};
    for(const set of NAMES){const E=run(['E'],set),F=run(Fs,set),A=set==='conferma'?run(['A'],set):reg(['A'],set),Cm=set==='conferma'?run(Cs,set):reg(Cs,set),n=E.length;V[set]={E,F,A,C:Cm};
      const cost=a=>T[a][set].valutate/n,sec=a=>T[a][set].secondi;
      S[set]={problemi:n,provenienza_A_e_C:set==='conferma'?'questa esecuzione':'registrati nella Fase C',
        recuperi:{E:sum(E),F_per_seme:Fs.map(a=>T[a][set].recuperi_funzionali),F_media:sum(F),A:sum(A),C_medio:sum(Cm)},
        solo_E_contro_solo_A:[E.filter((v,k)=>v===1&&A[k]===0).length,E.filter((v,k)=>v===0&&A[k]===1).length],
        differenze_medie:{E_meno_A:mean(diff(E,A)),E_meno_F:mean(diff(E,F)),E_meno_C:mean(diff(E,Cm))},
        formule_medie_per_problema:{E:cost('E'),F:mean(Fs.map(cost)),A:cost('A'),C:mean(Cs.map(cost))},secondi:{E:sec('E'),F_medio:mean(Fs.map(sec)),A:sec('A'),C_medio:mean(Cs.map(sec))},
        recuperi_per_secondo:{E:sum(E)/sec('E'),A:T.A[set].recuperi_funzionali/sec('A')},
        impulsi_medi_per_problema:{E:mean(T.E[set].per_problema.map(p=>p.impulsi)),F:mean(Fs.map(a=>mean(T[a][set].per_problema.map(p=>p.impulsi))))}};
      if(set!=='conferma'&&!PILOTA)S[set].celle_rieseguite_diverse_dal_registro=['A'].concat(Cs).reduce((s,a)=>s+T[a][set].per_problema.filter((p,k)=>p.funzionale_in_dominio!==C3.prove[a][set].per_problema[k].funzionale_in_dominio).length,0)}
    // primario: insieme di conferma, due test, Holm
    const t1=signFlipTest(diff(V.conferma.E,V.conferma.A),41001,100000),t2=signFlipTest(diff(V.conferma.E,V.conferma.F),41002,100000);
    const two=[t1,t2].sort((a,b)=>a.p-b.p);let m=0;two.forEach((x,j)=>{m=Math.max(m,Math.min(1,x.p*(2-j)));x.p_holm=m;x.vinto_da_E=m<0.05&&x.differenza_media>0});
    // secondario: prova alterata della Fase C, stessi test, senza correzione e senza valore di decisione
    const s1=signFlipTest(diff(V.alterata.E,V.alterata.A),41004,100000),s2=signFlipTest(diff(V.alterata.E,V.alterata.F),41005,100000);
    const lcb=bootstrapLCB(diff(V.iid.E,V.iid.C),41003,10000),wA=t1.vinto_da_E,wF=t2.vinto_da_E;
    const res={esperimento:'ESML, Fase D: regolazione dei costi per problema',prereg_sha256:HASH,pilota:PILOTA,configurazione:PAR.configurazione,ambiente:'Node '+process.version,
      primario:{insieme:'conferma',E_contro_A:t1,E_contro_F:t2},secondario:{insieme:'alterata',nota:'descrittivo, senza correzione',E_contro_A:s1,E_contro_F:s2},
      conservazione:{insieme:'iid',limite_inferiore_95:lcb,margine:-0.05,non_inferiore_a_C:lcb>-0.05},
      lettura:wA&&wF?'evidenza a favore della regolazione adattiva guidata dai dati':(wA?'il meccanismo aiuta, ma il valore del segnale non è dimostrato':'ipotesi primaria non sostenuta'),
      statistiche:S,prove:T};
    J(OUT,'risultati_fase_d.json',res);console.log(res.lettura);console.log(JSON.stringify(res.primario));console.log(JSON.stringify(res.secondario));console.log(JSON.stringify(res.conservazione));
    for(const set of NAMES)console.log(set,JSON.stringify(S[set].recuperi),JSON.stringify(S[set].solo_E_contro_solo_A),JSON.stringify(S[set].secondi));
  }
}else{console.log('comando sconosciuto');process.exit(1)}
