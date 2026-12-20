// Test del meccanismo di regolazione (specifica 0.3), indipendenti dal motore di ricerca.  Uso: node test_regolazione.js
const fs=require('fs'),vm=require('vm');vm.runInThisContext(fs.readFileSync(__dirname+'/src/regolazione.js','utf8'));
function rng(a){return function(){a|=0;a=a+0x6D2B79F5|0;var t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const T=[],ok=(n,c,d)=>T.push([n,!!c,d||'']),U=()=>new Array(13).fill(2),Z=()=>new Array(13).fill(0),eq=(a,b)=>a.length===b.length&&a.every((v,i)=>Math.abs(v-b[i])<1e-12),TH=RD.soglia_base;
const one=(i,v)=>{const e=Z();e[i]=v;return e};
// ---- dinamica
{const S=regNew(U());let any=0;for(let t=0;t<50;t++)any+=regStep(S,Z()).filter(x=>x).length;ok('1. Evidenza nulla: nessun impulso e costi invariati',any===0&&eq(S.c,U())&&eq(S.u,Z()))}
{const S=regNew(U());regStep(S,one(0,0.5*TH));const u1=S.u[0];regStep(S,Z());ok('2. Sotto soglia il potenziale si accumula e poi decade di α',u1===0.5*TH&&S.u[0]===0.25*TH&&S.c[0]===2)}
{const S=regNew(U()),sp=regStep(S,one(3,1.2*TH));ok('3. Sopra soglia: impulso eccitatorio, costo −1, potenziale azzerato',sp[3]===1&&S.c[3]===1&&S.u[3]===0&&sp.filter(x=>x).length===1)}
{const S=regNew(U()),sp=regStep(S,one(3,-1.2*TH));ok('4. Evidenza negativa: impulso inibitorio, costo +1',sp[3]===-1&&S.c[3]===3)}
{const S=regNew(U()),a=regStep(S,one(5,0.75*TH))[5],b=regStep(S,one(5,0.75*TH))[5];ok('5. Due evidenze deboli consecutive superano la soglia, una sola no',a===0&&b===1)}
{const S=regNew(U()),e=one(1,20*TH),s=[regStep(S,e)[1],regStep(S,e)[1],regStep(S,e)[1]];ok('6. Periodo refrattario: dopo un impulso il passo successivo è bloccato',s[0]===1&&s[1]===0&&s[2]===1,'impulsi: '+s.join(', '))}
{const S=regNew(U());regStep(S,one(2,1.2*TH));const t1=S.th[2];for(let t=0;t<40;t++)regStep(S,Z());ok('7. Soglia adattativa: sale di δ dopo l\'impulso e ritorna alla base',Math.abs(t1-(TH+RD.delta))<1e-12&&Math.abs(S.th[2]-TH)<1e-6&&S.th[0]===TH,'soglia dopo l\'impulso: '+t1)}
{const r=rng(7),S=regNew(U());let bad=0;for(let t=0;t<2000;t++){regStep(S,Z().map(()=>(r()-0.5)*100));if(S.c.some(c=>c<1||c>4||c!==Math.round(c)))bad++}ok('8. I costi restano interi fra 1 e 4 con evidenze casuali estreme',bad===0)}
{const r1=rng(3),r2=rng(3),A=regNew(U()),B=regNew(U());for(let t=0;t<200;t++){regStep(A,Z().map(()=>r1()*12-6));regStep(B,Z().map(()=>r2()*12-6))}ok('9. Stesse evidenze, stesso stato finale',eq(A.c,B.c)&&eq(A.u,B.u)&&eq(A.th,B.th))}
{const r=rng(11),p=regDerangement(13,rng(5)),A=regNew(U()),B=regNew(U());for(let t=0;t<100;t++){const e=Z().map(()=>r()*16-8);regStep(A,e);regStep(B,regPermute(e,p))}
 ok('10. Permutare le evidenze permuta lo stato: F ha gli stessi impulsi di E, su simboli diversi',!p.some((v,i)=>v===i)&&eq(regPermute(A.c,p),B.c)&&eq(regPermute(A.u,p),B.u)&&A.impulsi_totali===B.impulsi_totali,'impulsi totali '+A.impulsi_totali+' in entrambi')}
{const P1=Object.assign({},RD,{soglia_adattativa:false,refrattarieta:false}),S=regNew(U()),e=one(1,20*TH),s=[regStep(S,e,P1)[1],regStep(S,e,P1)[1]];ok('11. Ablazione: senza refrattarietà né soglia mobile gli impulsi si ripetono',s[0]===1&&s[1]===1&&S.th[1]===TH&&S.c[1]===1)}
// ---- forme distinte
const R=rng(42),vec=()=>Array.from({length:24},()=>R()*2-1);
{const f=vec(),g=vec(),sf=regSignature(f);
 ok('12. Firma: f, 2f+3, −f e −0,5f+1 hanno la stessa forma; una funzione diversa no; una costante non ha firma',sf===regSignature(f.map(v=>2*v+3))&&sf===regSignature(f.map(v=>-v))&&sf===regSignature(f.map(v=>-0.5*v+1))&&sf!==regSignature(g)&&regSignature(new Array(24).fill(0.7))===null)}
{// due funzioni diverse con la stessa correlazione con l'obiettivo: devono restare due forme
 const Y=vec(),m=Y.reduce((a,b)=>a+b)/24,Yc=Y.map(v=>v-m),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),orth=(w,bs)=>{let o=w.map((v,i)=>v-w.reduce((a,b)=>a+b)/24);for(const b of bs){const k=dot(o,b)/dot(b,b);o=o.map((v,i)=>v-k*b[i])}const nrm=Math.sqrt(dot(o,o));return o.map(v=>v/nrm)};
 const w1=orth(vec(),[Yc]),w2=orth(vec(),[Yc,w1]),a=Math.sqrt(dot(Yc,Yc))*0.33,v1=Yc.map((v,i)=>v+a*w1[i]),v2=Yc.map((v,i)=>v+a*w2[i]),c1=regCorr(v1,Y),c2=regCorr(v2,Y);
 const col=regCollector(Y,13);col.add(v1,1<<0);col.add(v2,1<<1);const out=col.finish(50);
 ok('13. Stessa correlazione, forme diverse: restano due forme distinte',Math.abs(c1-c2)<1e-9&&regSignature(v1)!==regSignature(v2)&&out.forme===2,'correlazioni '+c1.toFixed(6)+' e '+c2.toFixed(6))}
{const Y=vec(),f=vec(),col=regCollector(Y,13);col.add(f,1<<4);col.add(f.map(v=>2*v+1),(1<<4)|(1<<9));col.add(f.map(v=>-v),1<<4);const out=col.finish(50);
 ok('14. Presenza in una forma = frazione delle sue formule che contengono il simbolo',out.forme===1&&Math.abs(out.p_tutte[4]-1)<1e-12&&Math.abs(out.p_tutte[9]-1/3)<1e-12&&out.p_tutte[0]===0)}
{// simbolo 0 nelle forme vicine all'obiettivo, simbolo 1 in quelle lontane, simbolo 2 a caso; 300 varianti affini di una forma lontana non devono pesare
 const Y=vec(),col=regCollector(Y,13),r=rng(8),m=Y.reduce((a,b)=>a+b)/24;let far=null;
 for(let j=0;j<400;j++){const near=j<60,noise=near?0.2:3,v=Y.map(y=>(y-m)+noise*(r()*2-1));if(!near&&!far)far=v;col.add(v,(near?1:2)|(r()<0.5?4:0))}
 const before=col.finish(50).p_tutte[1];for(let j=0;j<300;j++)col.add(far.map(v=>(1+j)*v+j),2);const out=col.finish(50);
 ok('15. Evidenza del round: positiva per il simbolo delle forme migliori, negativa per quello delle peggiori, piccola per quello casuale; le varianti affini non contano due volte',out.e[0]>RD.soglia_base&&out.e[1]<-RD.soglia_base&&Math.abs(out.e[2])<RD.soglia_base&&out.forme===400&&Math.abs(out.p_tutte[1]-before)<1e-12,'e = '+out.e.slice(0,3).map(v=>v.toFixed(1)).join(' · ')+'; forme '+out.forme)}
{const e=regEvidence([[1,0,0.5],[1,0,0.5]],[1,0,0.5],[0,0,0]);ok('16. Simbolo presente in tutte le forme o in nessuna: evidenza zero, nessun impulso possibile',eq(e,[0,0,0])&&eq(regEvidence([],[0.3],[0.2]),[0]))}
{const Y=vec(),mk=()=>{const col=regCollector(Y,13),r=rng(77);for(let j=0;j<300;j++)col.add(Y.map(y=>y+2*(r()*2-1)),Math.floor(r()*8192));return col.finish(50).e};ok('17. Il raccoglitore è deterministico',eq(mk(),mk()))}
// ---- controllo statistico dell'intero meccanismo, senza informazione
{const o=Object.assign({},NULL_OPTS,{problemi:2000}),r=regNullSimulation(RD,o,rng(555));
 ok('18. Sistema completo senza informazione (13 simboli, 3 aggiornamenti): al più il 5% dei problemi con almeno un impulso spurio',r.problemi_con_impulso<=0.05,(100*r.problemi_con_impulso).toFixed(2)+'% dei problemi; '+r.impulsi_per_problema.toFixed(4)+' impulsi per problema')}
{const P3=Object.assign({},RD,{soglia_base:3,delta:3}),r=regNullSimulation(P3,Object.assign({},NULL_OPTS,{problemi:2000}),rng(555));
 ok('19. La soglia 3 della bozza 0.2 non rispetta quel limite (controllo che il test 18 sappia fallire)',r.problemi_con_impulso>0.05,(100*r.problemi_con_impulso).toFixed(1)+'% dei problemi')}
console.log(T.map(t=>(t[1]?'OK   ':'FAIL ')+t[0]+(t[2]?' — '+t[2]:'')).join('\n'));process.exit(T.every(t=>t[1])?0:1);
