// Genoma tipizzato, versione 0. Descrive soltanto i parametri che il sistema può regolare:
// costi iniziali dei simboli, parametri della regolazione, suddivisione del budget in round.
// Restano fuori per costruzione, e nessuna funzione di questo file li tocca: verificatore, tolleranze,
// budget per problema, insiemi di problemi, soglie di accettazione, analisi statistica.
var GENOMA_SCHEMA='sml-genoma/0';
var GENOMA_CAMPI={alpha:[0,1],beta:[0,10],soglia_base:[0.5,20],gamma:[0,1],delta:[0,20],refrattario:[0,10],top_k:[1,10000]};
function genomaDaConfig(costi,cfg){var P=paramsD(cfg);return {schema:GENOMA_SCHEMA,costi:costi.slice(),
  regolazione:{alpha:P.alpha,beta:P.beta,soglia_base:P.soglia_base,gamma:P.gamma,delta:P.delta,refrattario:P.refrattario,top_k:P.top_k},round:cfg.round.slice()}}
// Restituisce l'elenco degli errori; vuoto se il genoma è valido.
function genomaValida(g,budget){
  var e=[],k,i;if(!g||typeof g!=='object')return ['non è un oggetto'];
  var attese=['costi','regolazione','round','schema'],chiavi=Object.keys(g).sort();if(chiavi.join()!==attese.join())e.push('campi: attesi '+attese.join(', ')+'; trovati '+chiavi.join(', '));
  if(g.schema!==GENOMA_SCHEMA)e.push('schema sconosciuto');
  if(!Array.isArray(g.costi)||g.costi.length!==13)e.push('costi: servono 13 valori');else for(i=0;i<13;i++)if(!Number.isInteger(g.costi[i])||g.costi[i]<1||g.costi[i]>4)e.push('costo '+i+' fuori da 1..4');
  if(!g.regolazione||typeof g.regolazione!=='object')e.push('regolazione mancante');else{
    var rk=Object.keys(g.regolazione).sort();if(rk.join()!==Object.keys(GENOMA_CAMPI).sort().join())e.push('regolazione: campi non ammessi o mancanti');
    for(k in GENOMA_CAMPI){var v=g.regolazione[k];if(typeof v!=='number'||!isFinite(v)||v<GENOMA_CAMPI[k][0]||v>GENOMA_CAMPI[k][1])e.push(k+' fuori intervallo')}
    if(!Number.isInteger(g.regolazione.refrattario)||!Number.isInteger(g.regolazione.top_k))e.push('refrattario e top_k devono essere interi')}
  if(!Array.isArray(g.round)||g.round.length>8)e.push('round: elenco di al più 8 valori');else{var s=0;for(i=0;i<g.round.length;i++){if(!Number.isInteger(g.round[i])||g.round[i]<1)e.push('round '+i+' non valido');s+=g.round[i]}
    if(s>=budget)e.push('i round regolati devono lasciare budget al round finale')}
  return e;
}
// Scrittura canonica: campi in ordine fisso, numeri nella forma più breve di JavaScript, nessuno spazio. Stesso genoma, stessa stringa.
function genomaCanonico(g){var r=g.regolazione;return JSON.stringify({schema:g.schema,costi:g.costi,regolazione:{alpha:r.alpha,beta:r.beta,soglia_base:r.soglia_base,gamma:r.gamma,delta:r.delta,refrattario:r.refrattario,top_k:r.top_k},round:g.round})}
// Registro delle versioni: una proposta entra solo se valida; la promozione richiede un esito di verifica fornito dall'esterno;
// il ritorno alla versione precedente è sempre possibile. hash è una funzione stringa → stringa passata da chi lo usa.
function genomaRegistro(iniziale,budget,hash){
  var err=genomaValida(iniziale,budget);if(err.length)throw new Error('genoma iniziale non valido: '+err.join('; '));
  var storia=[{genoma:genomaCanonico(iniziale),hash:hash(genomaCanonico(iniziale)),motivo:'iniziale'}];
  return {corrente:function(){return JSON.parse(storia[storia.length-1].genoma)},hash:function(){return storia[storia.length-1].hash},storia:function(){return storia.map(function(x){return {hash:x.hash,motivo:x.motivo}})},
    promuovi:function(g,verifica){var e=genomaValida(g,budget);if(e.length)return {accettato:false,errori:e};if(!verifica||verifica.superata!==true)return {accettato:false,errori:['verifica indipendente non superata']};
      var c=genomaCanonico(g);storia.push({genoma:c,hash:hash(c),motivo:verifica.motivo||''});return {accettato:true,hash:hash(c)}},
    annulla:function(){if(storia.length<2)return false;storia.pop();return true}};
}
