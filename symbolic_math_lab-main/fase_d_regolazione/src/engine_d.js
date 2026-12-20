// Fase D — motore di ricerca a round con regolazione dei costi.
// Dipende dai sorgenti congelati della Fase C (core.js, engine.js, enginec.js, config.js) e da regolazione.js.
// Differenze dal motore della Fase C: i doppioni si riconoscono con un confronto esatto dei valori arrotondati
// (il codice a 32 bit serve solo a trovare i candidati al confronto), e la ricerca può ripartire a round con costi aggiornati.
var PD={budget:200000,seme_sviluppo:2026120601,semi_F:[3301,3302,3303,3304,3305],
 seme_conferma:2026120701,problemi_conferma:240,   // insieme di conferma: stessa distribuzione alterata della Fase C, seme nuovo
 distribuzione_sviluppo:{nodi:[5,11],prob_unario:0.3,terminali:[0.25,0.25,0.25,0.25],unari:[0.2,0.2,0.2,0.2,0.2],binari:[0.25,0.25,0.25,0.25]}};
var CONFIG_D={
 T1:{round:[10000,20000,40000],alpha:0.5,soglia:4,top_k:50},
 T2:{round:[10000,20000,40000],alpha:0.5,soglia:5,top_k:50},
 T3:{round:[10000,20000,40000],alpha:0,soglia:4,top_k:50},
 T4:{round:[10000,20000,40000],alpha:0.5,soglia:4,top_k:100},
 T5:{round:[20000,40000],alpha:0.5,soglia:4,top_k:50},
 T6:{round:[5000,10000,20000],alpha:0.5,soglia:4,top_k:50}};
function paramsD(cfg){return Object.assign({},RD,{alpha:cfg.alpha,soglia_base:cfg.soglia,delta:cfg.soglia,top_k:cfg.top_k})}
var _dcap=0,_dv,_dop,_dL,_dR,_dh,_dm,_dtab,_dmask,_dtmp,_df64=new Float64Array(1),_di32=new Int32Array(_df64.buffer);
function _dalloc(n){if(n<=_dcap)return;_dcap=n;var K=PC.punti_sonda;_dv=new Float64Array(n*K);_dop=new Uint8Array(n);_dL=new Int32Array(n);_dR=new Int32Array(n);_dh=new Int32Array(n);_dm=new Int32Array(n);
  var t=1;while(t<n*3)t<<=1;_dtab=new Int32Array(t);_dmask=t-1;_dtmp=new Float64Array(K)}
// Un round: formule per costo totale crescente, nell'ordine fissato dal protocollo della Fase C, fino al budget del round.
// collector (facoltativo) riceve ogni formula tenuta: valori sui punti sonda e maschera dei simboli presenti.
function roundSearch(X,Y,costs,budget,collector){
  _dalloc(budget);var K=PC.punti_sonda,n=Y.length,vals=_dv,op=_dop,L=_dL,R=_dR,hs=_dh,ms=_dm,tab=_dtab,mask=_dmask,tmp=_dtmp,f64=_df64,i32=_di32;tab.fill(0);
  var cnt=0,tried=0,eps2=PC.eps*PC.eps,VM=PC.valore_max,found=-1,start=new Int32Array(PC.livello_max+2),c,i,j,k,u,b;
  function tree(id){var o=op[id];return o<4?{op:o}:o<9?{op:o,a:tree(L[id])}:{op:o,a:tree(L[id]),b:tree(R[id])}}
  function add(o,l,r){
    tried++;var h=0x811c9dc5|0,q=0,v,e,t;
    for(t=0;t<K;t++){v=tmp[t];if(!(v<=VM&&v>=-VM))return tried>=budget;
      f64[0]=Math.round(v*1e7)+0;h=Math.imul(h^i32[0],0x9E3779B1);h=(h<<13|h>>>19)^i32[1];h=Math.imul(h,0x85EBCA6B);e=v-Y[t];q+=e*e}
    var s=h&mask,id;
    while((id=tab[s])!==0){id--;
      if(hs[id]===h){var same=true,base=id*K;for(t=0;t<K;t++)if(Math.round(vals[base+t]*1e7)!==Math.round(tmp[t]*1e7)){same=false;break}if(same)return tried>=budget}
      s=(s+1)&mask}
    tab[s]=cnt+1;hs[cnt]=h;vals.set(tmp,cnt*K);op[cnt]=o;L[cnt]=l;R[cnt]=r;ms[cnt]=(1<<o)|(l>=0?ms[l]:0)|(r>=0?ms[r]:0);
    if(collector)collector.add(tmp,ms[cnt]);cnt++;
    if(q<=eps2*K){var tr=tree(cnt-1),m=0;for(var p=0;p<n;p++){e=evalTree(tr,X[2*p],X[2*p+1])-Y[p];m+=e*e}if(m<=eps2*n){found=cnt-1;return true}}
    return tried>=budget;
  }
  var stop=false;
  for(c=1;c<=PC.livello_max&&!stop;c++){
    start[c]=cnt;
    for(u=0;u<4&&!stop;u++)if(costs[u]===c){for(k=0;k<K;k++)tmp[k]=u===0?X[2*k]:u===1?X[2*k+1]:u===2?2:Math.PI;stop=add(u,-1,-1)}
    for(u=4;u<9&&!stop;u++){var lv=c-costs[u];if(lv<1)continue;for(i=start[lv];i<start[lv+1]&&!stop;i++){var bi=i*K;
      if(u===4)for(k=0;k<K;k++)tmp[k]=Math.sqrt(vals[bi+k]);else if(u===5)for(k=0;k<K;k++)tmp[k]=Math.abs(vals[bi+k]);else if(u===6)for(k=0;k<K;k++)tmp[k]=Math.sin(vals[bi+k]);
      else if(u===7)for(k=0;k<K;k++)tmp[k]=Math.cos(vals[bi+k]);else for(k=0;k<K;k++)tmp[k]=vals[bi+k]*vals[bi+k];
      stop=add(u,i,-1)}}
    for(b=9;b<13&&!stop;b++){var rem=c-costs[b],comm=b===9||b===11;
      for(var la=1;la<rem&&!stop;la++){var lb=rem-la;if(comm&&la>lb)continue;var a0=start[la],a1=start[la+1],b0=start[lb],b1=start[lb+1];
        for(i=a0;i<a1&&!stop;i++){var ai=i*K;for(j=(comm&&la===lb)?i:b0;j<b1&&!stop;j++){var bj=j*K;
          if(b===9)for(k=0;k<K;k++)tmp[k]=vals[ai+k]+vals[bj+k];else if(b===10)for(k=0;k<K;k++)tmp[k]=vals[ai+k]-vals[bj+k];
          else if(b===11)for(k=0;k<K;k++)tmp[k]=vals[ai+k]*vals[bj+k];else for(k=0;k<K;k++)tmp[k]=vals[ai+k]/vals[bj+k];
          stop=add(b,i,j)}}}}
    start[c+1]=cnt;
  }
  return {albero:found>=0?tree(found):null,valutate:tried,tenute:cnt};
}
// Ricerca completa di un problema. cfg = null per costi fissi (bracci A e C); altrimenti una configurazione di CONFIG_D.
// perm = permutazione dell'evidenza per il braccio F (la stessa per tutti gli aggiornamenti del problema), altrimenti null.
function searchD(X,Y,baseCosts,cfg,perm){
  var budget=PD.budget,total=0,rounds=cfg?cfg.round:[],P=cfg?paramsD(cfg):null,S=regNew(baseCosts),per=[],spikes=0,tree=null,Yp=Array.prototype.slice.call(Y,0,PC.punti_sonda);
  if(P)for(var q=0;q<S.th.length;q++)S.th[q]=P.soglia_base;
  for(var r=0;r<=rounds.length;r++){
    var last=r===rounds.length,b=last?budget-total:Math.min(rounds[r],budget-total),col=last?null:regCollector(Yp,13);
    var res=roundSearch(X,Y,S.c,b,col);total+=res.valutate;var rec={round:r+1,costi:S.c.join(''),valutate:res.valutate,tenute:res.tenute};per.push(rec);
    if(res.albero){tree=res.albero;break}
    if(!last){var ev=col.finish(P.top_k),e=perm?regPermute(ev.e,perm):ev.e,sp=regStep(S,e,P),ns=0;for(var i=0;i<sp.length;i++)if(sp[i])ns++;spikes+=ns;rec.forme=ev.forme;rec.migliori=ev.migliori;rec.impulsi=ns}
  }
  return {risolto:!!tree,albero:tree,valutate:total,costi_finali:S.c.join(''),impulsi:spikes,aggiornamenti:S.passi,round:per,
    esito:tree?'formula trovata':'budget esaurito senza soluzione'};
}
// Permutazione del braccio F: una per problema e per seme, riusata in tutti gli aggiornamenti di quel problema.
function permF(seedF,setCode,problemId){return regDerangement(13,mulberry32((seedF*100003+setCode*7919+problemId*104729)>>>0))}
function devProblems(){var ex={};makeProblems(CFG.semi.addestramento,CFG.problemi_per_insieme,CFG.distribuzione_iid,ex);makeProblems(CFG.semi.prova_iid,CFG.problemi_per_insieme,CFG.distribuzione_iid,ex);
  makeProblems(CFG.semi.prova_alterata,CFG.problemi_per_insieme,CFG.distribuzione_alterata,ex);return makeProblems(PD.seme_sviluppo,60,PD.distribuzione_sviluppo,ex)}
// Insieme di conferma: 240 problemi dalla distribuzione alterata della Fase C, senza funzioni in comune con
// addestramento, prova IID, prova alterata e sviluppo. La generazione non esegue alcuna ricerca.
function confProblems(){var ex={};makeProblems(CFG.semi.addestramento,CFG.problemi_per_insieme,CFG.distribuzione_iid,ex);makeProblems(CFG.semi.prova_iid,CFG.problemi_per_insieme,CFG.distribuzione_iid,ex);
  makeProblems(CFG.semi.prova_alterata,CFG.problemi_per_insieme,CFG.distribuzione_alterata,ex);makeProblems(PD.seme_sviluppo,60,PD.distribuzione_sviluppo,ex);
  return makeProblems(PD.seme_conferma,PD.problemi_conferma,CFG.distribuzione_alterata,ex)}
// Scrittura canonica di un insieme, per l'hash: numero, formula generatrice e tutti i punti (x1, x2, y) di ogni problema.
function setCanonical(ps){return ps.map(function(p){return p.id+'|'+p.formula+'|'+Array.prototype.join.call(p.X,',')+'|'+Array.prototype.join.call(p.Y,',')}).join('\n')}
function runArmD(problems,baseCosts,cfg,seedF,setCode){
  var rec=0,total=0,per=[];for(var i=0;i<problems.length;i++){var p=problems[i],perm=seedF?permF(seedF,setCode,p.id):null,r=searchD(p.X,p.Y,baseCosts,cfg,perm),jd=judge(r,p);
    jd.costi_finali=r.costi_finali;jd.impulsi=r.impulsi;jd.round=r.round;if(jd.funzionale_in_dominio)rec++;total+=jd.valutate;per.push(jd)}
  return {recuperi_funzionali:rec,valutate:total,per_problema:per};
}
function bootstrapLCB(d,seed,B){     // limite inferiore unilaterale al 95% della media, ricampionando i problemi
  var n=d.length,r=mulberry32(seed),means=new Float64Array(B);for(var b=0;b<B;b++){var s=0;for(var i=0;i<n;i++)s+=d[Math.floor(r()*n)];means[b]=s/n}
  var srt=Array.from(means).sort(function(a,b){return a-b});return srt[Math.floor(0.05*B)];
}
