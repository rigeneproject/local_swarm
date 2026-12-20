// Fase C: ricerca guidata da un genoma di 13 costi interi, generatore di problemi, evoluzione, ricerca casuale, statistica.
// Dipende da core.js (mulberry32) e da engine.js della Fase B (applyU, applyB, evalTree, show, treeSize).
var PC={punti:200,punti_sonda:24,eps:1e-9,valore_max:1e6,costo_min:1,costo_max:4,costo_iniziale:2,livello_max:64};
var _cap=0,_vals,_op,_L,_R,_hA,_hB,_tab,_tabMask,_tmp,_f64=new Float64Array(1),_i32=new Int32Array(_f64.buffer);
function _alloc(budget){if(budget<=_cap)return;_cap=budget;var K=PC.punti_sonda;_vals=new Float64Array(budget*K);_op=new Uint8Array(budget);_L=new Int32Array(budget);_R=new Int32Array(budget);
  _hA=new Int32Array(budget);_hB=new Int32Array(budget);var n=1;while(n<budget*3)n<<=1;_tab=new Int32Array(n);_tabMask=n-1;_tmp=new Float64Array(K)}
// Ricerca per costo totale crescente. costs[s] = costo intero del simbolo s. Con costi tutti uguali è la ricerca per numero di nodi.
// Restituisce {risolto, valutate, albero, nodi, livello}. "valutate" conta ogni formula candidata costruita e calcolata sui punti sonda, scarti compresi.
function searchW(X,Y,costs,budget,dbg){
  _alloc(budget);var K=PC.punti_sonda,n=Y.length,vals=_vals,op=_op,L=_L,R=_R,hA=_hA,hB=_hB,tab=_tab,mask=_tabMask,tmp=_tmp;tab.fill(0);
  var cnt=0,tried=0,eps2=PC.eps*PC.eps,VM=PC.valore_max,found=-1,start=new Int32Array(PC.livello_max+2),c,i,j,k,u,b;
  function tree(id){var o=op[id];return o<4?{op:o}:o<9?{op:o,a:tree(L[id])}:{op:o,a:tree(L[id]),b:tree(R[id])}}
  function add(o,l,r){               // true se la ricerca deve fermarsi
    tried++;if(dbg!==undefined&&dbg.trace)dbg.trace.push(o+','+l+','+r);var h1=0x811c9dc5|0,h2=0x1b873593|0,q=0,v,zl,zh,e,f64=_f64,i32=_i32;
    for(var t=0;t<K;t++){v=tmp[t];if(!(v<=VM&&v>=-VM))return tried>=budget;
      f64[0]=Math.round(v*1e7)+0;zl=i32[0];zh=i32[1];h1=Math.imul(h1^zl,0x01000193)^zh;h2=Math.imul(h2^zh,0x85ebca6b)+zl|0;h2^=h2>>>13;e=v-Y[t];q+=e*e}
    var s=h1&mask,id;while((id=tab[s])!==0){if(hA[id-1]===h1&&hB[id-1]===h2)return tried>=budget;s=(s+1)&mask}
    if(cnt>=_cap)return true;
    tab[s]=cnt+1;hA[cnt]=h1;hB[cnt]=h2;vals.set(tmp,cnt*K);op[cnt]=o;L[cnt]=l;R[cnt]=r;cnt++;
    if(dbg!==undefined&&dbg.classes)dbg.classes.set(h1+','+h2,{livello:curLevel,albero:dbg.trees?tree(cnt-1):null});
    if(q<=eps2*K){var tr=tree(cnt-1),m=0;for(var p=0;p<n;p++){e=evalTree(tr,X[2*p],X[2*p+1])-Y[p];m+=e*e}if(m<=eps2*n){found=cnt-1;return true}}
    return tried>=budget;
  }
  var stop=false,level=0,curLevel=0,maxL=dbg!==undefined&&dbg.maxLevel?dbg.maxLevel:PC.livello_max;
  for(c=1;c<=maxL&&!stop;c++){
    start[c]=cnt;level=c;curLevel=c;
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
    start[c+1]=cnt;if(!stop&&dbg!==undefined)dbg.lastComplete=c;
  }
  var t=found>=0?tree(found):null;
  return {risolto:found>=0,valutate:tried,albero:t,nodi:t?treeSize(t):null,livello:level,tenute:cnt,esito:found>=0?'formula trovata':(tried>=budget?'budget esaurito senza soluzione':'spazio esaurito senza soluzione')};
}
// ---------- generatore di problemi
function pick(r,w){var s=0,i;for(i=0;i<w.length;i++)s+=w[i];var x=r()*s;for(i=0;i<w.length;i++){x-=w[i];if(x<0)return i}return w.length-1}
function genTree(r,n,D){
  if(n===1)return {op:pick(r,D.terminali)};
  if(n===2||r()<D.prob_unario)return {op:4+pick(r,D.unari),a:genTree(r,n-1,D)};
  var k=1+Math.floor(r()*(n-2));return {op:9+pick(r,D.binari),a:genTree(r,k,D),b:genTree(r,n-1-k,D)};
}
function fingerprint(tree){          // valori su 24 punti fissi in [0,1]², per riconoscere funzioni uguali fra insiemi
  var r=mulberry32(987654321),s='';for(var i=0;i<24;i++){var v=evalTree(tree,r(),r());s+=(v===v&&Math.abs(v)<=1e6?Math.round(v*1e7):'x')+','}return s}
function makeProblems(seed,count,D,exclude){
  var r=mulberry32(seed),out=[],guard=0;
  while(out.length<count&&guard++<200000){
    var n=D.nodi[0]+Math.floor(r()*(D.nodi[1]-D.nodi[0]+1)),t=genTree(r,n,D),X=new Float64Array(2*PC.punti),Y=new Float64Array(PC.punti),ok=true,lo=Infinity,hi=-Infinity,i;
    var dr=mulberry32((seed*7919+out.length*104729+guard)>>>0);for(i=0;i<2*PC.punti;i++)X[i]=dr();
    for(i=0;i<PC.punti;i++){var v=evalTree(t,X[2*i],X[2*i+1]);if(!(v<=PC.valore_max&&v>=-PC.valore_max)){ok=false;break}Y[i]=v;if(v<lo)lo=v;if(v>hi)hi=v}
    if(!ok||hi-lo<1e-6)continue;                          // non definita sui dati, oppure costante
    var fp=fingerprint(t);if(fp.indexOf('x')>=0||exclude[fp])continue;exclude[fp]=1;   // doppione di un problema già estratto, in qualunque insieme
    out.push({id:out.length,albero:t,formula:show(t),nodi:n,X:X,Y:Y});
  }
  return out;
}
function equivalentOn(a,b,seed,lo,hi,m){   // a = candidata, b = generatrice. Conta solo i punti dove b è definita.
  var r=mulberry32(seed),bad=0,used=0;for(var i=0;i<m;i++){var x=lo+(hi-lo)*r(),y=lo+(hi-lo)*r(),t=evalTree(b,x,y);if(!(t<=1e6&&t>=-1e6))continue;used++;
    var p=evalTree(a,x,y);if(!(Math.abs(p-t)<=1e-9*Math.max(1,Math.abs(t))))bad++}
  return {uguale:used>0&&bad===0,punti_usati:used,punti_diversi:bad};
}
// ---------- giudizio di una ricerca: tre livelli di recupero, uguali per tutti i bracci
function canon(t){                   // forma canonica: operandi di + e · ordinati; serve solo al recupero sintattico
  if(t.op<4)return SYM[t.op];if(t.op<9)return SYM[t.op]+'('+canon(t.a)+')';var a=canon(t.a),b=canon(t.b);
  if((t.op===9||t.op===11)&&a>b){var x=a;a=b;b=x}return SYM[t.op]+'('+a+','+b+')'}
function judge(r,p){
  var fun=false,ext=null,syn=false;
  if(r.risolto){fun=equivalentOn(r.albero,p.albero,424242,0,1,2000).uguale;ext=equivalentOn(r.albero,p.albero,424243,-3,3,2000).uguale;syn=canon(r.albero)===canon(p.albero)}
  return {id:p.id,funzionale_in_dominio:fun,equivalente_dominio_esteso:ext,sintattico:syn,valutate:r.valutate,esito:fun?'recupero funzionale':(r.risolto?'formula non equivalente':r.esito),formula:r.albero?show(r.albero):null};
}
function evalGenome(costs,problems,budget){
  var rec=0,total=0,per=[];for(var i=0;i<problems.length;i++){var p=problems[i],jd=judge(searchW(p.X,p.Y,costs,budget),p);if(jd.funzionale_in_dominio)rec++;total+=jd.valutate;per.push(jd)}
  return {recuperi_funzionali:rec,valutate:total,per_problema:per};
}
function fitness(e,n,budget){return e.recuperi_funzionali-e.valutate/(n*budget+1)}   // prima i problemi risolti, a parità il costo minore
// ---------- braccio C: evoluzione (1+λ); braccio D: ricerca casuale a pari costo di apprendimento
function mutate(g,r,pm){var c=g.slice(),ch=false;while(!ch)for(var i=0;i<c.length;i++)if(r()<pm){var d=r()<0.5?-1:1,v=Math.min(PC.costo_max,Math.max(PC.costo_min,c[i]+d));if(v!==c[i]){c[i]=v;ch=true}}return c}
function evolve(seed,problems,E,log){
  var r=mulberry32(seed),cache={},cost=0,evals=0,hist=[];
  function ev(g){var k=g.join('');if(cache[k])return cache[k];var e=evalGenome(g,problems,E.budget_addestramento);cost+=e.valutate;evals++;return cache[k]={g:g,recuperi:e.recuperi_funzionali,valutate:e.valutate,fit:fitness(e,problems.length,E.budget_addestramento)}}
  var parent=ev(new Array(13).fill(PC.costo_iniziale));hist.push({generazione:0,genoma:parent.g.join(''),recuperi:parent.recuperi,costo_cumulato:cost});
  for(var gen=1;gen<=E.generazioni;gen++){var best=parent;for(var o=0;o<E.figli;o++){var c=ev(mutate(parent.g,r,E.prob_mutazione));if(c.fit>=best.fit)best=c}
    parent=best;hist.push({generazione:gen,genoma:parent.g.join(''),recuperi:parent.recuperi,costo_cumulato:cost});if(log)log(hist[hist.length-1])}
  return {genoma:parent.g,recuperi_addestramento:parent.recuperi,costo_apprendimento:cost,genomi_valutati:evals,storia:hist};
}
function randomSearch(seed,problems,E,learningBudget,log){
  var r=mulberry32(seed),cache={},cost=0,evals=0,best=null;
  function ev(g){var k=g.join('');if(cache[k])return cache[k];var e=evalGenome(g,problems,E.budget_addestramento);cost+=e.valutate;evals++;return cache[k]={g:g,recuperi:e.recuperi_funzionali,valutate:e.valutate,fit:fitness(e,problems.length,E.budget_addestramento)}}
  best=ev(new Array(13).fill(PC.costo_iniziale));
  while(cost<learningBudget){var g=[];for(var i=0;i<13;i++)g.push(PC.costo_min+Math.floor(r()*(PC.costo_max-PC.costo_min+1)));var c=ev(g);if(c.fit>best.fit)best=c;if(log)log({genomi:evals,costo:cost,recuperi:best.recuperi})}
  return {genoma:best.g,recuperi_addestramento:best.recuperi,costo_apprendimento:cost,genomi_valutati:evals};
}
// ---------- test appaiato a scambio di segno sulle differenze per problema
function signFlipTest(d,seed,perms){
  var n=d.length,obs=0,i;for(i=0;i<n;i++)obs+=d[i];obs/=n;var r=mulberry32(seed),ge=0;
  for(var p=0;p<perms;p++){var s=0;for(i=0;i<n;i++)s+=r()<0.5?d[i]:-d[i];if(Math.abs(s/n)>=Math.abs(obs)-1e-12)ge++}
  return {differenza_media:obs,p:(ge+1)/(perms+1),permutazioni:perms};
}
// ---------- braccio B: la ricerca esaustiva della Fase B (per numero di nodi, doppioni scartati con un Set), fermata al budget.
// È un'implementazione separata da searchW: serve anche da controllo incrociato del braccio A.
function searchB(X,Y,budget){
  var K=PC.punti_sonda,n=Y.length,cap=1<<14,vals=new Float64Array(cap*K),op=new Uint8Array(cap),L=new Int32Array(cap),R=new Int32Array(cap),cnt=0;
  var seen=new Set(),start=[0,0],tmp=new Float64Array(K),tried=0,found=-1,eps2=PC.eps*PC.eps,stop=false,size;
  function grow(){cap*=2;var v=new Float64Array(cap*K);v.set(vals);vals=v;var o=new Uint8Array(cap);o.set(op);op=o;var l=new Int32Array(cap);l.set(L);L=l;var r=new Int32Array(cap);r.set(R);R=r}
  function tree(id){var o=op[id];return o<4?{op:o}:o<9?{op:o,a:tree(L[id])}:{op:o,a:tree(L[id]),b:tree(R[id])}}
  function tryAdd(o,l,r){
    tried++;var h1=0x811c9dc5|0,h2=0x1b873593|0,q=0,i,v;
    for(i=0;i<K;i++){v=tmp[i];if(!(v<=PC.valore_max&&v>=-PC.valore_max))return tried>=budget;
      var z=Math.round(v*1e7),zl=z%4294967296,zh=(z-zl)/4294967296;h1=Math.imul(h1^zl,0x01000193)^zh;h2=Math.imul(h2^zh,0x85ebca6b)+zl|0;h2^=h2>>>13;var e=v-Y[i];q+=e*e}
    var key=(h1>>>0)*2097152+(h2>>>11);if(seen.has(key))return tried>=budget;seen.add(key);
    if(cnt===cap)grow();vals.set(tmp,cnt*K);op[cnt]=o;L[cnt]=l;R[cnt]=r;cnt++;
    if(q<=eps2*K){var tr=tree(cnt-1),m=0;for(var p=0;p<n;p++){var d=evalTree(tr,X[2*p],X[2*p+1])-Y[p];m+=d*d}if(m<=eps2*n){found=cnt-1;return true}}
    return tried>=budget;
  }
  for(size=1;size<=PC.livello_max&&!stop;size++){
    start[size]=cnt;var i,j,k,u,b;
    if(size===1){for(u=0;u<4&&!stop;u++){for(k=0;k<K;k++)tmp[k]=u===0?X[2*k]:u===1?X[2*k+1]:u===2?2:Math.PI;stop=tryAdd(u,-1,-1)}}
    else{
      for(i=start[size-1];i<start[size]&&!stop;i++)for(u=4;u<9&&!stop;u++){for(k=0;k<K;k++)tmp[k]=applyU(u,vals[i*K+k]);stop=tryAdd(u,i,-1)}
      for(var sl=1;sl<=size-2&&!stop;sl++){var sr=size-1-sl;for(i=start[sl];i<start[sl+1]&&!stop;i++)for(j=start[sr];j<start[sr+1]&&!stop;j++)for(b=9;b<13&&!stop;b++){
        if((b===9||b===11)&&(sl>sr||(sl===sr&&i>j)))continue;var bi=i*K,bj=j*K;for(k=0;k<K;k++)tmp[k]=applyB(b,vals[bi+k],vals[bj+k]);stop=tryAdd(b,i,j)}}
    }
    start[size+1]=cnt;
  }
  var t=found>=0?tree(found):null;
  return {risolto:found>=0,valutate:tried,albero:t,nodi:t?treeSize(t):null,livello:size-1,tenute:cnt,esito:found>=0?'formula trovata':'budget esaurito senza soluzione'};
}
function evalExhaustive(problems,budget){
  var rec=0,total=0,per=[];for(var i=0;i<problems.length;i++){var p=problems[i],jd=judge(searchB(p.X,p.Y,budget),p);if(jd.funzionale_in_dominio)rec++;total+=jd.valutate;per.push(jd)}
  return {recuperi_funzionali:rec,valutate:total,per_problema:per};
}
function selfChecksC(){
  var out=[],U=new Array(13).fill(2),X=randomPoints(1,200),ok=true,det=[];
  for(var fi=0;fi<5;fi++){var Y=targets(FUNCS[fi].f,X),r=searchW(X,Y,U,1000000),e=r.risolto&&equivalent(r.albero,FUNCS[fi].f).equivalente;ok=ok&&e;det.push(r.nodi)}
  out.push({nome:'Con costi uniformi la ricerca guidata ritrova le cinque formule della Fase B',ok:ok,dettaglio:'nodi trovati: '+det.join(', ')});
  var Y2=targets(FUNCS[2].f,X),ru=searchW(X,Y2,U,50000);
  out.push({nome:'Il budget è rispettato e l\'esito è dichiarato',ok:!ru.risolto&&ru.valutate===50000&&ru.esito==='budget esaurito senza soluzione',dettaglio:ru.valutate+' formule valutate, '+ru.esito});
  var g=[1,1,1,4,1,4,4,4,1,1,4,4,1],rg=searchW(X,Y2,g,1000000),r0=searchW(X,Y2,U,1000000);
  out.push({nome:'Un genoma che rende economici i simboli giusti trova la media quadratica con meno valutazioni',ok:rg.risolto&&r0.risolto&&rg.valutate<r0.valutate/10,dettaglio:rg.valutate+' contro '+r0.valutate+' con costi uniformi'});
  var a=searchW(X,Y2,U,300000),b=searchB(X,Y2,300000),c=searchB(X,targets(FUNCS[4].f,X),300000),d=searchW(X,targets(FUNCS[4].f,X),U,300000);
  out.push({nome:'Bracci A e B, scritti separatamente, concordano sugli esiti',ok:a.risolto===b.risolto&&c.risolto&&d.risolto&&show(c.albero)===show(d.albero),dettaglio:'media quadratica entro 300.000: A '+a.esito+', B '+b.esito})
  var ex={},P=makeProblems(4242,12,CFG.distribuzione_iid,ex),ex2={},P2=makeProblems(4242,12,CFG.distribuzione_iid,ex2),Q=makeProblems(4243,12,CFG.distribuzione_alterata,ex),fp={},dup=false;
  P.concat(Q).forEach(function(p){var k=fingerprint(p.albero);if(fp[k])dup=true;fp[k]=1});
  out.push({nome:'Il generatore di problemi è riproducibile e non ripete funzioni fra insiemi',ok:!dup&&P.map(function(p){return p.formula}).join()===P2.map(function(p){return p.formula}).join()&&P[3].Y[7]===P2[3].Y[7],dettaglio:'primo problema con seme 4242: '+P[0].formula});
  var t1={op:11,a:{op:5,a:{op:0}},b:{op:1}},t2={op:11,a:{op:0},b:{op:1}};
  out.push({nome:'Equivalenza: |x₁|·x₂ e x₁·x₂ uguali su [0,1]², diverse su [−3,3]²',ok:equivalentOn(t1,t2,1,0,1,500).uguale&&!equivalentOn(t1,t2,1,-3,3,500).uguale,dettaglio:'è il motivo per cui «risolto» si giudica sul dominio dei dati'});
  var E={budget_addestramento:2000,generazioni:2,figli:3,prob_mutazione:2/13},e1=evolve(5,P,E),e2=evolve(5,P,E),rs=randomSearch(6,P,E,e1.costo_apprendimento);
  out.push({nome:'Evoluzione riproducibile; la ricerca casuale riceve almeno lo stesso costo di apprendimento',ok:e1.genoma.join('')===e2.genoma.join('')&&e1.costo_apprendimento===e2.costo_apprendimento&&rs.costo_apprendimento>=e1.costo_apprendimento&&rs.costo_apprendimento<e1.costo_apprendimento+12*2000,dettaglio:'evoluzione '+e1.costo_apprendimento+' formule, casuale '+rs.costo_apprendimento});
  // garanzie di copertura
  var NaNY=new Float64Array(200).fill(NaN),tr={trace:[]},rt=searchW(X,NaNY,[1,3,2,4,2,1,3,2,4,1,2,3,2],60000,tr),uniq=new Set(tr.trace).size;
  out.push({nome:'Ogni formula candidata è costruita al più una volta per genoma',ok:uniq===tr.trace.length&&tr.trace.length===rt.valutate,dettaglio:tr.trace.length+' candidate, '+uniq+' distinte'});
  var ra=searchW(X,Y2,g,1000000),rb=searchW(X,Y2,g,1000000);
  out.push({nome:'A parità di costo l\'ordine è deterministico: due esecuzioni identiche',ok:ra.valutate===rb.valutate&&show(ra.albero)===show(rb.albero)&&ra.tenute===rb.tenute,dettaglio:ra.valutate+' valutate in entrambe'});
  var base={classes:new Map(),trees:true,maxLevel:10};searchW(X,NaNY,U,5000000,base);
  var gr=mulberry32(606),checked=0,missing=0,late=0,minLevels=[];
  function gcost(t,c){return c[t.op]+(t.a?gcost(t.a,c):0)+(t.b?gcost(t.b,c):0)}
  for(var q=0;q<6;q++){var gq=[];for(var z=0;z<13;z++)gq.push(1+Math.floor(gr()*4));var dq={classes:new Map()};searchW(X,NaNY,gq,150000,dq);var Lc=dq.lastComplete||0;minLevels.push(Lc);
    base.classes.forEach(function(v,key){var cg=gcost(v.albero,gq);if(cg>Lc)return;checked++;var hit=dq.classes.get(key);if(!hit)missing++;else if(hit.livello>cg)late++})}
  out.push({nome:'I costi cambiano l\'ordine, non l\'insieme: ogni funzione fino a 5 nodi compare, con 6 genomi casuali, entro il costo della sua formula',ok:checked>500&&missing===0&&late===0,dettaglio:checked+' controlli, '+missing+' mancanti, '+late+' in ritardo; livelli completati: '+minLevels.join(', ')});
  var pa={albero:{op:11,a:{op:5,a:{op:0}},b:{op:1}}},j1=judge({risolto:true,albero:{op:11,a:{op:1},b:{op:0}},valutate:1,esito:''},{id:0,albero:{op:11,a:{op:0},b:{op:1}}}),j2=judge({risolto:true,albero:{op:11,a:{op:0},b:{op:1}},valutate:1,esito:''},{id:0,albero:pa.albero});
  out.push({nome:'Tre livelli di recupero distinti: x₂·x₁ è recupero sintattico di x₁·x₂; x₁·x₂ è solo recupero funzionale in dominio di |x₁|·x₂',ok:j1.sintattico&&j1.funzionale_in_dominio&&j1.equivalente_dominio_esteso&&j2.funzionale_in_dominio&&!j2.equivalente_dominio_esteso&&!j2.sintattico,dettaglio:'funzionale/esteso/sintattico: '+[j2.funzionale_in_dominio,j2.equivalente_dominio_esteso,j2.sintattico].join('/')});
  var s1=signFlipTest([1,1,1,0,0,1,0,1,1,1,0,1],5,20000),s2=signFlipTest([1,-1,0,0,1,-1],5,20000);
  out.push({nome:'Test a scambio di segno: 8 differenze concordi danno p vicino a 2/256, differenze bilanciate danno p = 1',ok:Math.abs(s1.p-2/256)<0.003&&s2.p===1,dettaglio:'p = '+s1.p.toFixed(4)+' e p = '+s2.p});
  return out;
}
