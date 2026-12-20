// Carica i sorgenti congelati della Fase C e quelli della Fase D come script globali.
const fs=require('fs'),vm=require('vm'),path=require('path'),d=__dirname;
for(const f of ['core.js','engine.js','enginec.js','config.js'])vm.runInThisContext(fs.readFileSync(path.join(d,'..','fase_c_esml','src',f),'utf8'),{filename:f});
for(const f of ['regolazione.js','engine_d.js','genoma.js'])vm.runInThisContext(fs.readFileSync(path.join(d,'src',f),'utf8'),{filename:f});
