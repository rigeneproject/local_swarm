// Motore di regressione simbolica della Fase B. Enumerazione dal basso per numero di nodi, con scarto dei doppioni semantici.
var SYM=['x1','x2','2','pi','sqrt','abs','sin','cos','sq','add','sub','mul','div']; // 0-3 terminali, 4-8 unari, 9-12 binari
var PB={terminali:['x₁','x₂','2','π'],unari:['√','| |','sin','cos','quadrato'],binari:['+','−','·','/'],
 punti_sonda:24,nodi_max:8,espressioni_max:1500000,valore_assoluto_max:1e6,costanti_fino_a_nodi:3,
 bit_per_nodo:Math.log2(13),errore_numerico:1e-9,equivalenza:{punti:2000,dominio:[-3,3],seme:424242,tolleranza:1e-9},
 criterio:'J = (N/2)·log2(MSE + ε²) + nodi·log2(13), in bit; N = 200, ε = 1e-9',
 arresto:'La ricerca procede per numero di nodi crescente e si ferma alla prima formula con MSE ≤ ε² sui 200 punti: nessuna formula più lunga può avere J minore.'};
function applyU(op,v){switch(op){case 4:return Math.sqrt(v);case 5:return Math.abs(v);case 6:return Math.sin(v);case 7:return Math.cos(v);default:return v*v}}
function applyB(op,a,b){switch(op){case 9:return a+b;case 10:return a-b;case 11:return a*b;default:return a/b}}
function evalTree(t,x1,x2){var o=t.op;if(o===0)return x1;if(o===1)return x2;if(o===2)return 2;if(o===3)return Math.PI;
  return o<9?applyU(o,evalTree(t.a,x1,x2)):applyB(o,evalTree(t.a,x1,x2),evalTree(t.b,x1,x2))}
function treeSize(t){return t.op<4?1:t.op<9?1+treeSize(t.a):1+treeSize(t.a)+treeSize(t.b)}
function show(t){                    // stampa infissa con le sole parentesi necessarie
  var o=t.op;if(o<4)return ['x₁','x₂','2','π'][o];
  if(o===4)return '√('+show(t.a)+')';if(o===5)return '|'+show(t.a)+'|';if(o===6)return 'sin('+show(t.a)+')';if(o===7)return 'cos('+show(t.a)+')';
  if(o===8)return (t.a.op<4?show(t.a):'('+show(t.a)+')')+'²';
  var prec=function(q){return q<9?3:q<11?1:2},p=prec(o),a=show(t.a),b=show(t.b);
  if(prec(t.a.op)<p)a='('+a+')';
  if(prec(t.b.op)<p||(prec(t.b.op)===p&&(o===10||o===12)))b='('+b+')';
  return a+[' + ',' − ','·',' / '][o-9]+b;
}
function mseTree(t,X,Y){var n=Y.length,q=0;for(var i=0;i<n;i++){var e=evalTree(t,X[2*i],X[2*i+1])-Y[i];q+=e*e}return q/n}
function scoreJ(mse,nodes,n){return n/2*Math.log2(mse+PB.errore_numerico*PB.errore_numerico)+nodes*PB.bit_per_nodo}
function search(X,Y,onLevel){
  var K=PB.punti_sonda,n=Y.length,cap=1<<16,vals=new Float64Array(cap*K),op=new Uint8Array(cap),L=new Int32Array(cap),R=new Int32Array(cap),cnt=0;
  var seen=new Set(),start=[0,0],tmp=new Float64Array(K),tried=0,levels=[],exact=null,stop=null,eps2=PB.errore_numerico*PB.errore_numerico;
  function grow(){cap*=2;var v=new Float64Array(cap*K);v.set(vals);vals=v;var o=new Uint8Array(cap);o.set(op);op=o;var l=new Int32Array(cap);l.set(L);L=l;var r=new Int32Array(cap);r.set(R);R=r}
  function tree(id){var o=op[id];return o<4?{op:o}:o<9?{op:o,a:tree(L[id])}:{op:o,a:tree(L[id]),b:tree(R[id])}}
  var best;                                   // i 5 migliori del livello sui punti sonda
  function tryAdd(o,l,r,size){
    tried++;var lo=Infinity,hi=-Infinity,h1=0x811c9dc5|0,h2=0x1b873593|0,q=0,i,v;
    for(i=0;i<K;i++){v=tmp[i];if(!(v<=PB.valore_assoluto_max&&v>=-PB.valore_assoluto_max))return;if(v<lo)lo=v;if(v>hi)hi=v;
      var z=Math.round(v*1e7),zl=z%4294967296,zh=(z-zl)/4294967296;h1=Math.imul(h1^zl,0x01000193)^zh;h2=Math.imul(h2^zh,0x85ebca6b)+zl|0;h2^=h2>>>13;
      var e=v-Y[i];q+=e*e}
    if(hi-lo<1e-9&&size>PB.costanti_fino_a_nodi)return;
    var key=(h1>>>0)*2097152+(h2>>>11);if(seen.has(key))return;seen.add(key);
    if(cnt===cap)grow();vals.set(tmp,cnt*K);op[cnt]=o;L[cnt]=l;R[cnt]=r;q/=K;
    if(best.length<5||q<best[best.length-1].q){best.push({q:q,id:cnt});best.sort(function(a,b){return a.q-b.q});if(best.length>5)best.pop()}
    cnt++;
    if(q<=eps2&&!exact){var t=tree(cnt-1),m=mseTree(t,X,Y);if(m<=eps2)exact={tree:t,mse:m,nodi:size}}
  }
  for(var size=1;size<=PB.nodi_max&&!exact&&!stop;size++){
    start[size]=cnt;best=[];var i,j,k,u,b;
    if(size===1){for(u=0;u<4;u++){for(k=0;k<K;k++)tmp[k]=u===0?X[2*k]:u===1?X[2*k+1]:u===2?2:Math.PI;tryAdd(u,-1,-1,1)}}
    else{
      for(i=start[size-1];i<start[size]&&!exact;i++)for(u=4;u<9;u++){for(k=0;k<K;k++)tmp[k]=applyU(u,vals[i*K+k]);tryAdd(u,i,-1,size)}
      for(var sl=1;sl<=size-2&&!exact;sl++){var sr=size-1-sl,a0=start[sl],a1=start[sl+1],b0=start[sr],b1=start[sr+1];
        for(i=a0;i<a1&&!exact;i++){for(j=b0;j<b1;j++){
          for(b=9;b<13;b++){if((b===9||b===11)&&(sl>sr||(sl===sr&&i>j)))continue;
            var bi=i*K,bj=j*K;for(k=0;k<K;k++)tmp[k]=applyB(b,vals[bi+k],vals[bj+k]);tryAdd(b,i,j,size)}}
          if(cnt>PB.espressioni_max){stop='limite di espressioni raggiunto';break}}
        if(stop)break}
    }
    start[size+1]=cnt;
    var cand=best.map(function(c){var t=tree(c.id);return {tree:t,mse:mseTree(t,X,Y)}}).sort(function(a,b){return a.mse-b.mse})[0];
    if(exact)cand={tree:exact.tree,mse:exact.mse};
    var lv={nodi:size,nuove:cnt-start[size],totale:cnt,provate:tried,migliore:cand?{formula:show(cand.tree),albero:cand.tree,mse:cand.mse,J:scoreJ(cand.mse,size,n)}:null};
    levels.push(lv);if(onLevel)onLevel(lv);
  }
  var sel=null;levels.forEach(function(l){if(l.migliore&&(!sel||l.migliore.J<sel.J))sel={formula:l.migliore.formula,albero:l.migliore.albero,mse:l.migliore.mse,J:l.migliore.J,nodi:l.nodi}});
  return {livelli:levels,selezionata:sel,esatta_trovata:!!exact,arresto:exact?'formula con errore entro ε trovata a '+exact.nodi+' nodi':(stop||'esplorate tutte le formule fino a '+PB.nodi_max+' nodi'),espressioni_tenute:cnt,espressioni_provate:tried};
}
function equivalent(tree,fn){        // identità numerica su punti indipendenti e dominio largo: non è una dimostrazione simbolica
  var E=PB.equivalenza,r=mulberry32(E.seme),worst=0,bad=0;
  for(var i=0;i<E.punti;i++){var a=E.dominio[0]+(E.dominio[1]-E.dominio[0])*r(),b=E.dominio[0]+(E.dominio[1]-E.dominio[0])*r(),y=fn(a,b),p=evalTree(tree,a,b),d=Math.abs(p-y)/Math.max(1,Math.abs(y));
    if(!(d<=E.tolleranza))bad++;if(d>worst||d!==d)worst=d!==d?Infinity:d}
  return {equivalente:bad===0,punti_fuori_tolleranza:bad,scarto_massimo:worst};
}
