// Nucleo numerico del Math Lab, Fase A. Nessun accesso alla pagina: si può eseguire e verificare da solo.
function mulberry32(a){return function(){a|=0;a=a+0x6D2B79F5|0;var t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
var FUNCS=[
 {id:'somma',nome:'Somma normalizzata',formula:'(x₁ + x₂) / 2',f:function(a,b){return (a+b)/2}},
 {id:'prodotto',nome:'Prodotto',formula:'x₁ · x₂',f:function(a,b){return a*b}},
 {id:'media_quadratica',nome:'Media quadratica',formula:'√((x₁² + x₂²) / 2)',f:function(a,b){return Math.sqrt((a*a+b*b)/2)}},
 {id:'differenza_assoluta',nome:'Differenza assoluta',formula:'|x₁ − x₂|',f:function(a,b){return Math.abs(a-b)}},
 {id:'seno',nome:'Seno del prodotto',formula:'sin(π · x₁ · x₂)',f:function(a,b){return Math.sin(Math.PI*a*b)}}
];
// Protocollo: fissato prima di qualunque addestramento ed esportato nel JSON.
var PROTO={n_train:200,test_griglia:41,test_dominio:[0,1],extra_griglia:41,extra_dominio:[-0.5,1.5],
 ottimizzatore:'Adam a lotto intero',lr:0.01,decadimento_lr:'lineare fino a zero sui passi totali',beta1:0.9,beta2:0.999,eps:1e-8,passi:3000,
 attivazione_nascosta:'tanh',uscita:'lineare',perdita:'errore quadratico medio',inizializzazione:'Xavier uniforme, bias 0',
 soglia_rmse_frazione_sd:0.05,soglia_max_frazione_intervallo:0.05,semi_batteria:[1,2,3],scarto_seme_pesi:1000,
 revisione:'Tasso e passi scelti su un insieme di convalida separato (semi 9001 e seguenti), non sulla griglia di prova. Il decadimento lineare del tasso è stato aggiunto dopo una prima corsa di prova: con tasso costante Adam produceva un picco di perdita all ultimo passo e il risultato cambiava fra implementazioni. La scelta è stata confermata sulla convalida. Soglie mai modificate.'};
function randomPoints(seed,n){var r=mulberry32(seed),X=new Float64Array(2*n);for(var i=0;i<2*n;i++)X[i]=r();return X}
function gridPoints(lo,hi,m){var X=new Float64Array(2*m*m),k=0;for(var i=0;i<m;i++)for(var j=0;j<m;j++){X[k++]=lo+(hi-lo)*j/(m-1);X[k++]=lo+(hi-lo)*i/(m-1)}return X}
function targets(fn,X){var n=X.length/2,Y=new Float64Array(n);for(var i=0;i<n;i++)Y[i]=fn(X[2*i],X[2*i+1]);return Y}
function initNet(sizes,seed){
  var r=mulberry32(seed),net={sizes:sizes,W:[],b:[],a:[]};
  for(var l=1;l<sizes.length;l++){var fi=sizes[l-1],fo=sizes[l],lim=Math.sqrt(6/(fi+fo)),W=new Float64Array(fi*fo);
    for(var k=0;k<W.length;k++)W[k]=(2*r()-1)*lim;
    net.W.push(W);net.b.push(new Float64Array(fo));net.a.push(new Float64Array(fo))}
  return net;
}
function nParams(net){var n=0;for(var l=0;l<net.W.length;l++)n+=net.W[l].length+net.b[l].length;return n}
function fwd(net,x1,x2){            // lascia le attivazioni in net.a[l]; restituisce l'uscita
  var L=net.W.length,prev=null;
  for(var l=0;l<L;l++){var W=net.W[l],b=net.b[l],a=net.a[l],fo=a.length,fi=net.sizes[l];
    for(var o=0;o<fo;o++){var z=b[o];
      if(l===0)z+=W[o*2]*x1+W[o*2+1]*x2; else for(var i=0;i<fi;i++)z+=W[o*fi+i]*prev[i];
      a[o]=l===L-1?z:Math.tanh(z)}
    prev=a}
  return prev[0];
}
function lossGrad(net,X,Y,g){        // MSE e gradiente (accumulato in g.W, g.b)
  var L=net.W.length,n=Y.length,loss=0,l,o,i;
  for(l=0;l<L;l++){g.W[l].fill(0);g.b[l].fill(0)}
  for(var s=0;s<n;s++){var x1=X[2*s],x2=X[2*s+1],e=fwd(net,x1,x2)-Y[s];loss+=e*e;
    g.d[L-1][0]=2*e/n;
    for(l=L-1;l>=0;l--){var fo=net.a[l].length,fi=net.sizes[l],d=g.d[l],W=net.W[l],gW=g.W[l],gb=g.b[l],pa=l>0?net.a[l-1]:null,pd=l>0?g.d[l-1]:null;
      if(pd)pd.fill(0);
      for(o=0;o<fo;o++){var dz=d[o];gb[o]+=dz;
        if(l===0){gW[o*2]+=dz*x1;gW[o*2+1]+=dz*x2}
        else for(i=0;i<fi;i++){gW[o*fi+i]+=dz*pa[i];pd[i]+=dz*W[o*fi+i]}}
      if(pd)for(i=0;i<fi;i++)pd[i]*=1-pa[i]*pa[i]}
  }
  return loss/n;
}
function makeTrainer(net,X,Y){
  var z=function(){return {W:net.W.map(function(w){return new Float64Array(w.length)}),b:net.b.map(function(w){return new Float64Array(w.length)})}};
  var g=z(),m=z(),v=z(),t=0;g.d=net.a.map(function(a){return new Float64Array(a.length)});
  function upd(p,gp,mp,vp,c1,c2,lr){for(var k=0;k<p.length;k++){mp[k]=PROTO.beta1*mp[k]+(1-PROTO.beta1)*gp[k];vp[k]=PROTO.beta2*vp[k]+(1-PROTO.beta2)*gp[k]*gp[k];
    p[k]-=lr*(mp[k]/c1)/(Math.sqrt(vp[k]/c2)+PROTO.eps)}}
  return {grad:g,step:function(){var loss=lossGrad(net,X,Y,g);t++;var c1=1-Math.pow(PROTO.beta1,t),c2=1-Math.pow(PROTO.beta2,t),lr=PROTO.decadimento_lr?PROTO.lr*(1-(t-1)/PROTO.passi):PROTO.lr;
    for(var l=0;l<net.W.length;l++){upd(net.W[l],g.W[l],m.W[l],v.W[l],c1,c2,lr);upd(net.b[l],g.b[l],m.b[l],v.b[l],c1,c2,lr)}return loss}};
}
function predictNet(net,X){var n=X.length/2,P=new Float64Array(n);for(var i=0;i<n;i++)P[i]=fwd(net,X[2*i],X[2*i+1]);return P}
function linFit(X,Y){               // minimi quadrati y = c0 + c1 x1 + c2 x2, equazioni normali
  var n=Y.length,A=[[0,0,0],[0,0,0],[0,0,0]],B=[0,0,0],i,j,k;
  for(i=0;i<n;i++){var r=[1,X[2*i],X[2*i+1]];for(j=0;j<3;j++){B[j]+=r[j]*Y[i];for(k=0;k<3;k++)A[j][k]+=r[j]*r[k]}}
  for(i=0;i<3;i++){var p=i;for(j=i+1;j<3;j++)if(Math.abs(A[j][i])>Math.abs(A[p][i]))p=j;
    var t=A[i];A[i]=A[p];A[p]=t;var tb=B[i];B[i]=B[p];B[p]=tb;
    for(j=i+1;j<3;j++){var f=A[j][i]/A[i][i];for(k=i;k<3;k++)A[j][k]-=f*A[i][k];B[j]-=f*B[i]}}
  var c=[0,0,0];for(i=2;i>=0;i--){var s=B[i];for(k=i+1;k<3;k++)s-=A[i][k]*c[k];c[i]=s/A[i][i]}
  return c;
}
function predictLin(c,X){var n=X.length/2,P=new Float64Array(n);for(var i=0;i<n;i++)P[i]=c[0]+c[1]*X[2*i]+c[2]*X[2*i+1];return P}
function metrics(P,Y,mask){var n=0,a=0,q=0,mx=0;for(var i=0;i<Y.length;i++){if(mask&&!mask[i])continue;var e=Math.abs(P[i]-Y[i]);n++;a+=e;q+=e*e;if(e>mx)mx=e}
  return {mae:a/n,rmse:Math.sqrt(q/n),max:mx,n:n}}
function spread(Y){var n=Y.length,m=0,lo=Infinity,hi=-Infinity,i;for(i=0;i<n;i++){m+=Y[i];if(Y[i]<lo)lo=Y[i];if(Y[i]>hi)hi=Y[i]}m/=n;var q=0;for(i=0;i<n;i++)q+=(Y[i]-m)*(Y[i]-m);
  return {media:m,sd:Math.sqrt(q/n),min:lo,max:hi,intervallo:hi-lo}}
function thresholds(fn){            // dipendono solo dalla funzione e dalla griglia di prova: nessun modello coinvolto
  var Yt=targets(fn,gridPoints(PROTO.test_dominio[0],PROTO.test_dominio[1],PROTO.test_griglia)),s=spread(Yt);
  return {sd_test:s.sd,intervallo_test:s.intervallo,rmse_max:PROTO.soglia_rmse_frazione_sd*s.sd,errore_max:PROTO.soglia_max_frazione_intervallo*s.intervallo}}
function outsideMask(X){var n=X.length/2,M=new Uint8Array(n),e=1e-9;for(var i=0;i<n;i++){var a=X[2*i],b=X[2*i+1];M[i]=(a<-e||a>1+e||b<-e||b>1+e)?1:0}return M}
function setupRun(fi,seed){          // prepara dati e modelli di una corsa; l'addestramento avviene a passi
  var fn=FUNCS[fi].f,Xtr=randomPoints(seed,PROTO.n_train),Ytr=targets(fn,Xtr);
  var Xte=gridPoints(PROTO.test_dominio[0],PROTO.test_dominio[1],PROTO.test_griglia),Xex=gridPoints(PROTO.extra_dominio[0],PROTO.extra_dominio[1],PROTO.extra_griglia);
  var big=initNet([2,16,16,1],seed+PROTO.scarto_seme_pesi),small=initNet([2,4,1],seed+PROTO.scarto_seme_pesi);
  return {fi:fi,seed:seed,fn:fn,Xtr:Xtr,Ytr:Ytr,Xte:Xte,Yte:targets(fn,Xte),Xex:Xex,Yex:targets(fn,Xex),exMask:outsideMask(Xex),
    big:big,small:small,tBig:makeTrainer(big,Xtr,Ytr),tSmall:makeTrainer(small,Xtr,Ytr),lin:linFit(Xtr,Ytr),lossBig:[],lossSmall:[],done:0};
}
function advance(run,k){for(var i=0;i<k&&run.done<PROTO.passi;i++){run.lossBig.push(run.tBig.step());run.lossSmall.push(run.tSmall.step());run.done++}return run.done>=PROTO.passi}
function evaluate(run){
  var th=thresholds(run.fn),out={};
  [['rete_2_16_16_1',function(X){return predictNet(run.big,X)},nParams(run.big)],['rete_2_4_1',function(X){return predictNet(run.small,X)},nParams(run.small)],['regressione_lineare',function(X){return predictLin(run.lin,X)},3]].forEach(function(m){
    var te=metrics(m[1](run.Xte),run.Yte),ex=metrics(m[1](run.Xex),run.Yex,run.exMask);
    out[m[0]]={parametri:m[2],test:te,fuori_dominio:ex,supera_rmse:te.rmse<=th.rmse_max,supera_errore_max:te.max<=th.errore_max,superato:te.rmse<=th.rmse_max&&te.max<=th.errore_max}});
  var ord=['regressione_lineare','rete_2_4_1','rete_2_16_16_1'],best=null;for(var i=0;i<3;i++)if(out[ord[i]].superato){best=ord[i];break}
  return {funzione:FUNCS[run.fi].id,seme:run.seed,soglie:th,modelli:out,modello_piu_semplice_che_supera:best,
    perdita_finale:{rete_2_16_16_1:run.lossBig[run.lossBig.length-1],rete_2_4_1:run.lossSmall[run.lossSmall.length-1]}};
}
function selfChecks(){               // controlli del codice, indipendenti dai risultati
  var out=[],r=mulberry32(12345),a=r(),b=r();
  out.push({nome:'Generatore casuale riproducibile',ok:mulberry32(12345)()===a&&a!==b,dettaglio:'primo valore con seme 12345: '+a});
  var X=randomPoints(7,20),Y=targets(FUNCS[4].f,X),net=initNet([2,16,16,1],9),tr=makeTrainer(net,X,Y),g=tr.grad;lossGrad(net,X,Y,g);
  var worst=0,h=1e-6;[[net.W[0],g.W[0]],[net.W[1],g.W[1]],[net.W[2],g.W[2]],[net.b[0],g.b[0]],[net.b[1],g.b[1]],[net.b[2],g.b[2]]].forEach(function(pr){
    var p=pr[0],an=Array.from(pr[1]),tmp={W:net.W.map(function(w){return new Float64Array(w.length)}),b:net.b.map(function(w){return new Float64Array(w.length)}),d:g.d};
    for(var k=0;k<p.length;k+=Math.max(1,Math.floor(p.length/8))){var o=p[k];p[k]=o+h;var lp=lossGrad(net,X,Y,tmp);p[k]=o-h;var lm=lossGrad(net,X,Y,tmp);p[k]=o;worst=Math.max(worst,Math.abs((lp-lm)/(2*h)-an[k]))}});
  out.push({nome:'Gradiente della retropropagazione uguale alle differenze finite',ok:worst<1e-7,dettaglio:'scarto massimo '+worst.toExponential(2)});
  var r1=setupRun(1,5),r2=setupRun(1,5);advance(r1,30);advance(r2,30);
  out.push({nome:'Stesso seme, stesso risultato',ok:r1.lossBig[29]===r2.lossBig[29]&&r1.big.W[1][7]===r2.big.W[1][7],dettaglio:'perdita al passo 30: '+r1.lossBig[29]});
  var te=r1.Xte,tr2=r1.Xtr,dmin=Infinity;for(var i=0;i<tr2.length;i+=2)for(var j=0;j<te.length;j+=2){var d=Math.hypot(tr2[i]-te[j],tr2[i+1]-te[j+1]);if(d<dmin)dmin=d}
  out.push({nome:'Nessun punto di prova fra i punti di addestramento (seme 5)',ok:dmin>0,dettaglio:'distanza minima '+dmin.toExponential(2)});
  var r0=setupRun(0,5),ml=metrics(predictLin(r0.lin,r0.Xte),r0.Yte);
  out.push({nome:'La regressione lineare riproduce una funzione lineare',ok:ml.max<1e-12,dettaglio:'errore massimo sulla somma '+ml.max.toExponential(2)});
  var mm=metrics(new Float64Array([1,2,4]),new Float64Array([1,0,0]));
  out.push({nome:'Metriche corrette su un caso calcolato a mano',ok:Math.abs(mm.mae-2)<1e-15&&Math.abs(mm.rmse-Math.sqrt(20/3))<1e-15&&mm.max===4,dettaglio:'MAE 2, RMSE √(20/3), massimo 4'});
  return out;
}
