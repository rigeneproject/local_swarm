# Misura fisica dei recuperi e consultazione CPM01

La RTX 3060 Laptop da 6 GB ha eseguito 1.080 recuperi misurati in 90 blocchi. I primi sei stati hanno fornito 648 visite per calibrare i profili. Gli ultimi quattro hanno fornito 432 visite per la verifica, 144 per strategia. La simulazione longitudinale su CPU è partita dopo la misura. PyTorch 2.9.1+cu128, CUDA 12.8.

![Joule e MSE di verifica per le tre strategie e per la selezione diretta da punteggio](recuperi.svg)

| Verifica | J GPU per visita | ms per visita | Passi | Successi | MSE | Risparmio su FULL |
|---|---:|---:|---:|---:|---:|---:|
| FULL | 1,05190 | 61,12 | 24 | 144/144 | 0,003197 | — |
| AUTO | 0,61689 | 36,71 | 12,56 | 144/144 | 0,004853 | 41,35% |
| SIMPLE | 0,59539 | 35,46 | 12,83 | 143/144 | 0,009918 | 43,40% |
| Punteggio CPM01 | 0,60018 | 35,08 | 12,44 | 143/144 | 0,009297 | 42,94% |

La riga CPM01 ricombina blocchi già misurati secondo le scelte congelate. La selezione con vincoli coincide con AUTO. Il margine ammesso sulla MSE aggregata è 0,003197 + 0,005. Il punteggio diretto e SIMPLE lo eccedono. La soglia di successo per singola visita è 0,05.

**AUTO evita 62,641 J** sui 151,473 J dei recuperi FULL, consumando 88,832 J. Il risparmio è il complemento del rapporto tra energie totali. Per stato vale 38,29%, 37,20%, 44,77% e 44,92%. L’intervallo descrittivo al 95% è 37,74–44,84% su 10.000 ricampionamenti appaiati dei quattro stati. Quattro stati consentono una verifica limitata, soprattutto degli errori rari. Nessuna garanzia di equivalenza statistica deriva dai 144 successi.

| Funzione | J FULL | J AUTO | MSE FULL | MSE AUTO |
|---|---:|---:|---:|---:|
| Semisomma | 1,0470 | 0,5808 | 0,000493 | 0,003220 |
| Prodotto | 1,0466 | 0,7428 | 0,006499 | 0,007226 |
| Media quadratica | 1,0621 | 0,5271 | 0,002597 | 0,004114 |

## Cosa determina la scelta

Per ogni funzione e strategia il programma consulta CPM01 in modalità adaptive su un solo nodo locale. Il profilo contiene frazione di successi, secondi e joule medi di calibrazione. Il punteggio è la frazione di successi divisa per (1 + secondi/30 + joule/3000). Tutti i metodi ottengono 216 successi su 216 in calibrazione. Le MSE aggregate sono 0,002914 per FULL, 0,005046 per AUTO e 0,011006 per SIMPLE. La soglia binaria nasconde la differenza di precisione.

Il programma confronta i punteggi restituiti e sceglie AUTO per semisomma, SIMPLE per prodotto e media quadratica. Applicando prima i vincoli del [protocollo](protocollo.md) per singola funzione e minimizzando poi i joule proposti, sceglie AUTO tre volte. Questo filtro appartiene all’esperimento. CPM01 resta consultivo, senza modifiche al suo codice o invii remoti. [Profili congelati e digest CPM01](profili.json).

## Come ripetere la misura

[Calibra19](calibra19.py) prepara gli stati 4301–4310, dopo un riscaldamento separato. Per ogni funzione, dopo quattro cicli comuni e tre esposizioni alla versione complementare, si torna alla versione originale. Ogni blocco riparte da copie indipendenti dello stesso stato. Ciascuno dei sei lotti viene usato prima senza copia archiviata e poi con copia. Ordine dei nove blocchi casuale entro stato. Sono eleggibili 143 visite su 144 in verifica. AUTO termina 12 volte a zero passi, 63 a otto, 44 a sedici e 25 a ventiquattro. Richiede in media 152 etichette aggiuntive per visita, mentre SIMPLE usa soltanto il supporto di selezione per decidere se saltare i 24 passi.

Il contatore cumulativo NVML in millijoule viene letto a GPU sincronizzata agli estremi di ciascun blocco. Si includono selezione, inferenza sui controlli, aggiornamenti, SI, E2, gestione della memoria e valutazione delle fusioni. Si escludono costruzione degli stati, generazione e caricamento iniziale dei dati, test finali e consultazione CPM01. Il costo dei controlli è incluso nel totale AUTO, senza misura separata in joule. Il sensore riguarda la GPU intera, inclusi consumi di fondo. Non misura CPU, costo delle etichette o energia alla presa. La miscela bilanciata con e senza copia differisce dal flusso naturale.

[Blocchi NVML](blocchi.jsonl) · [Ricalcolo e controlli](verifica_energia.py) · [Risultati completi](energia.json)
