// Fase D — meccanismo di regolazione dei costi per simbolo (specifica 0.3). Modulo autonomo: non conosce il motore di ricerca.
// Stato per simbolo: costo c, potenziale u, soglia th, contatore refrattario r. Un passo = un aggiornamento fra due round di ricerca.
var RD={alpha:0.5,beta:1,soglia_base:4,gamma:0.5,delta:4,refrattario:1,costo_min:1,costo_max:4,
        soglia_adattativa:true,refrattarieta:true,top_k:50,tolleranza_firma:1e-6};
function regNew(base){var n=base.length;return {c:base.slice(),u:new Array(n).fill(0),th:new Array(n).fill(RD.soglia_base),r:new Array(n).fill(0),passi:0,impulsi_totali:0}}
// Un passo di regolazione. e[i] = evidenza per il simbolo i. Restituisce gli impulsi: +1 eccitatorio (costo −1), −1 inibitorio (costo +1), 0 nessuno.
function regStep(S,e,P){
  P=P||RD;var n=S.c.length,sp=new Array(n).fill(0),i;
  for(i=0;i<n;i++)S.u[i]=P.alpha*S.u[i]+P.beta*e[i];                       // 1. accumulo con decadimento
  for(i=0;i<n;i++){
    if(P.refrattarieta&&S.r[i]>0){S.r[i]--;continue}                        // 2. in periodo refrattario: nessun impulso
    if(S.u[i]>=S.th[i])sp[i]=1;else if(S.u[i]<=-S.th[i])sp[i]=-1;
    if(sp[i]!==0){S.c[i]=Math.min(P.costo_max,Math.max(P.costo_min,S.c[i]-sp[i]));S.u[i]=0;if(P.refrattarieta)S.r[i]=P.refrattario}
  }
  for(i=0;i<n;i++)S.th[i]=P.soglia_adattativa?P.soglia_base+P.gamma*(S.th[i]-P.soglia_base)+P.delta*Math.abs(sp[i]):P.soglia_base;   // 3. soglia adattativa
  S.passi++;for(i=0;i<n;i++)if(sp[i])S.impulsi_totali++;
  return sp;
}
// ---------- forme distinte
// Firma di una candidata: i suoi valori sui punti sonda, portati a media 0 e deviazione standard 1, con segno reso canonico
// (primo valore non nullo positivo) e arrotondati alla tolleranza. Due candidate con la stessa firma hanno la stessa forma sui punti
// osservati: una è trasformazione affine dell'altra, anche con segno opposto. Una candidata costante non ha firma.
function regSignature(v,tol){
  tol=tol||RD.tolleranza_firma;var n=v.length,m=0,q=0,i;for(i=0;i<n;i++)m+=v[i];m/=n;for(i=0;i<n;i++)q+=(v[i]-m)*(v[i]-m);
  var sd=Math.sqrt(q/n);if(!(sd>1e-12))return null;
  var z=new Array(n),s=0;for(i=0;i<n;i++){z[i]=(v[i]-m)/sd;if(s===0&&Math.abs(z[i])>1e-3)s=z[i]>0?1:-1}
  var out='';for(i=0;i<n;i++)out+=Math.round(s*z[i]/tol)+',';return out;
}
function regCorr(v,Y){               // valore assoluto della correlazione di Pearson con l'obiettivo
  var n=v.length,mv=0,my=0,i;for(i=0;i<n;i++){mv+=v[i];my+=Y[i]}mv/=n;my/=n;var a=0,b=0,c=0;
  for(i=0;i<n;i++){var dv=v[i]-mv,dy=Y[i]-my;a+=dv*dy;b+=dv*dv;c+=dy*dy}
  return b>0&&c>0?Math.abs(a/Math.sqrt(b*c)):0;
}
// Raccoglitore di un round: riceve ogni candidata tenuta (valori sui punti sonda, maschera dei simboli presenti) e le raggruppa in forme.
// Per ogni forma tiene: numero di formule, numero di formule che contengono ciascun simbolo, punteggio, ordine di prima comparsa.
function regCollector(Y,nSym){
  var classes=new Map(),order=0;
  return {
    add:function(v,mask){var sig=regSignature(v);if(sig===null)return;var c=classes.get(sig);
      if(!c){c={n:0,cnt:new Array(nSym).fill(0),score:regCorr(v,Y),first:order++};classes.set(sig,c)}
      c.n++;for(var i=0;i<nSym;i++)if(mask>>i&1)c.cnt[i]++},
    // Evidenza del round. La presenza di un simbolo in una forma è la frazione delle sue formule che lo contengono.
    // p_migliori e p_tutte sono medie di questa frazione sulla stessa popolazione: le forme distinte.
    finish:function(k){
      k=k||RD.top_k;var all=Array.from(classes.values()),N=all.length,mean=new Array(nSym).fill(0),vr=new Array(nSym).fill(0),i,j,f;
      for(j=0;j<N;j++)for(i=0;i<nSym;i++){f=all[j].cnt[i]/all[j].n;mean[i]+=f;vr[i]+=f*f}
      for(i=0;i<nSym;i++){mean[i]=N?mean[i]/N:0;vr[i]=N?Math.max(0,vr[i]/N-mean[i]*mean[i]):0}
      var top=all.slice().sort(function(a,b){return b.score-a.score||a.first-b.first}).slice(0,k);
      return {e:regEvidence(top.map(function(c){return c.cnt.map(function(x){return x/c.n})}),mean,vr),forme:N,migliori:top.length,p_tutte:mean};
    }
  };
}
// e[i] = (p_migliori − p_tutte) / sqrt(varianza della presenza fra le forme / numero di migliori).
// Se la varianza è nulla (simbolo presente in nessuna forma o in tutte) l'evidenza è zero: nessun impulso possibile.
function regEvidence(topFrac,allMean,allVar){
  var n=allMean.length,e=new Array(n).fill(0),k=topFrac.length,i,j;if(k===0)return e;
  for(i=0;i<n;i++){if(!(allVar[i]>1e-12))continue;var t=0;for(j=0;j<k;j++)t+=topFrac[j][i];e[i]=(t/k-allMean[i])/Math.sqrt(allVar[i]/k)}
  return e;
}
// Controllo F: stessa evidenza, riassegnata ai simboli con una permutazione senza punti fissi. Conserva i valori, rompe l'associazione.
function regDerangement(n,rng){for(;;){var p=[],i;for(i=0;i<n;i++)p.push(i);for(i=n-1;i>0;i--){var j=Math.floor(rng()*(i+1)),x=p[i];p[i]=p[j];p[j]=x}
  var ok=true;for(i=0;i<n;i++)if(p[i]===i){ok=false;break}if(ok)return p}}
function regPermute(e,perm){var o=new Array(e.length);for(var i=0;i<e.length;i++)o[perm[i]]=e[i];return o}
// ---------- simulazione nulla dell'intero meccanismo: le forme migliori sono estratte a caso, senza alcuna informazione.
// Restituisce la frazione di problemi con almeno un impulso spurio e il numero medio di impulsi per problema.
function regNullSimulation(P,opts,rng){
  var freq=opts.freq,nSym=freq.length,bad=0,total=0;
  for(var prob=0;prob<opts.problemi;prob++){
    var S=regNew(new Array(nSym).fill(2)),any=0;for(var i=0;i<nSym;i++)S.th[i]=P.soglia_base;
    for(var t=0;t<opts.aggiornamenti;t++){
      var N=opts.forme,fr=new Array(N),mean=new Array(nSym).fill(0),vr=new Array(nSym).fill(0),c,m,f;
      for(c=0;c<N;c++){var size=rng()<opts.frazione_multiple?2+Math.floor(rng()*4):1,row=new Array(nSym);
        for(i=0;i<nSym;i++){var cnt=0;for(m=0;m<size;m++)if(rng()<freq[i])cnt++;f=cnt/size;row[i]=f;mean[i]+=f;vr[i]+=f*f}fr[c]=row}
      for(i=0;i<nSym;i++){mean[i]/=N;vr[i]=Math.max(0,vr[i]/N-mean[i]*mean[i])}
      var top=[];for(c=0;c<P.top_k;c++)top.push(fr[Math.floor(rng()*N)]);
      var sp=regStep(S,regEvidence(top,mean,vr),P);for(i=0;i<nSym;i++)if(sp[i]){any=1;total++}
    }
    bad+=any;
  }
  return {problemi_con_impulso:bad/opts.problemi,impulsi_per_problema:total/opts.problemi};
}
var NULL_OPTS={problemi:4000,aggiornamenti:3,forme:3000,frazione_multiple:0.2,freq:[0.03,0.05,0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,0.3,0.15]};
