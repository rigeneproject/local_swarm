// Carica i sorgenti come script globali (non con eval, che in Node rallenta di molte volte l'accesso alle variabili).
const fs=require('fs'),vm=require('vm'),d=__dirname;
for(const f of ['core.js','engine.js','enginec.js','config.js'])vm.runInThisContext(fs.readFileSync(d+'/src/'+f,'utf8'),{filename:f});
