# SPEACE-WSNE-19 · Metacognizione predittiva e autoregolazione dello sforzo

**L’arresto adattivo supera le prove di sforzo e consumo. La correzione della fiducia supera solo la prova sul flusso casuale.** Conviene mantenere AUTO come opzione per recuperi con esempi di controllo disponibili. Nei regimi ricorrenti REG resta il riferimento predittivo. L’abbinamento REG con arresto adattivo richiede una prova separata.

[Protocollo fissato prima delle prove](protocollo.md) · [Misura NVML e CPM01](calibrazione.md) · [Statistiche appaiate](statistiche.json) · [Registro CPU](conferma.jsonl)

| Criterio | Esito | Evidenza |
|---|---|---|
| Energia dei recuperi sulla RTX | Superato | −41,35% rispetto a FULL, 144 successi su 144, MSE +0,00166 |
| Sforzo su 37 cicli | Superato | −12,51% di passi rispetto a CAL24, MSE globale +0,00017, al ritorno −0,00075 |
| Previsione su entrambe le dinamiche | Non superato | Brier −14,20% in IID, peggioramento assoluto +0,03549 in STR oltre il margine 0,02 |

![Energia GPU e MSE dei recuperi](recuperi.svg)

Il 41,35% riguarda un banco di recuperi bilanciato con e senza copia. NVML misura 151,473 J per FULL e 88,832 J per AUTO sui quattro stati di verifica. CPM01 valuta i profili dei primi sei stati. Il solo punteggio risparmia il 42,94% in verifica ma eccede il limite di MSE. Con il filtro esterno di qualità si sceglie AUTO per tutte e tre le funzioni. L’energia del flusso completo e dell’intero computer resta da misurare.

## Quanto fidarsi di una ricorrenza

Si confrontano le previsioni emesse prima di ogni ciclo 8–37 sulla stessa storia REG24. REG assegna 0,90 al candidato quando riconosce una ricorrenza e altrimenti attenua la media delle frequenze di 2, 5 e 12 cicli. CAL registra a posteriori se la funzione prevista coincide con quella rilevata dal massimo errore di supporto sopra 0,08. Un’osservazione assente conta come errore per una struttura annunciata. Il calendario reale serve al simulatore e alla valutazione.

CAL combina la frequenza di successo corretta con pseudoconteggi per motivo, periodo e sequenza corrente dello stesso periodo, con pesi 25%, 25% e 50%. Riparte da probabilità uniforme in assenza di struttura. Il Brier medio sulle tre classi premia valori bassi. Una previsione uniforme vale 0,22222. La copertura conta le previsioni con probabilità massima almeno 0,50 su 900 per flusso.

| Flusso | Metodo | Brier | Copertura | Errori tra le previsioni sopra soglia | Errore di calibrazione |
|---|---|---:|---:|---:|---:|
| Casuale IID | REG | 0,26028 | 177/900 | 126/177 | 0,13477 |
| Casuale IID | CAL | 0,22333 | 24/900 | 18/24 | 0,01782 |
| Strutturato STR | REG | 0,13182 | 552/900 | 60/552 | 0,05778 |
| Strutturato STR | CAL | 0,16731 | 429/900 | 57/429 | 0,11404 |

In IID CAL migliora in dieci semi su dieci, con differenza −0,03695 [−0,04725, −0,02959]. Gran parte del vantaggio deriva dalla prudenza. Anche CAL resta leggermente peggiore della previsione uniforme e sbaglia 18 delle 24 previsioni sopra soglia. L’errore di calibrazione è lo scarto assoluto fra fiducia media e frequenza di successo della classe più probabile, ponderato per numerosità in quattro fasce separate a 0,50, 0,70 e 0,90. Le parità usano la prima classe.

In STR CAL perde in tutti i semi, con differenza +0,03549 [0,03271, 0,03814]. Nella fascia 0,50–0,70 prevede con fiducia media 0,608 e ha ragione nel 92,71% dei casi. Sottostima quindi ricorrenze utili. Ai soli cicli 18 e 28 il Brier migliora da 0,41100 a 0,34853, ancora peggiore del valore uniforme. Un errore meno grave al cambio di regime non dimostra anticipazione della transizione.

## Sforzo e conservazione

REG24 e CAL24 usano 24 aggiornamenti per visita. Quando l’archivio è pieno possono usare il segnale corrente per stimare la richiesta successiva e combinare al 40% il valore MIX con il 60% della previsione se riconoscono una struttura sopra soglia. Questa scelta è successiva alla previsione valutata. AUTO usa la stessa regola di CAL24. Decide lo sforzo con un secondo segnale di incertezza, indipendente dalla probabilità del regime.

| Gruppo | Passi per traiettoria | MSE al ritorno STR / IID | MSE dopo la visita di ritorno | MSE globale | MSE al rientro delle sospese | MSE finale bilanciata |
|---|---:|---:|---:|---:|---:|---:|
| REG24 | 4.296 | 0,05250 / 0,06536 | 0,00100 | 0,00478 | 0,01515 | 0,02923 |
| CAL24 | 4.296 | 0,05550 / 0,06507 | 0,00103 | 0,00479 | 0,01515 | 0,02910 |
| AUTO | 3.758,53 | 0,05424 / 0,06484 | 0,00343 | 0,00497 | 0,01477 | 0,02932 |

Il ritorno si misura dopo la selezione con 16 esempi e prima di aggiornare i pesi. La MSE globale include le cinque funzioni ai cicli 5–37. Passando da REG24 a CAL24 la MSE al ritorno aumenta di 0,00136 [0,00021, 0,00265]. Aggiungendo l’arresto si risparmia il 12,51% [12,07%, 12,90%] dei passi. La differenza al ritorno è −0,00075 [−0,00297, 0,00193], quella globale +0,00017 [0,00006, 0,00029]. Il costo più visibile è subito dopo l’adattamento, +0,00240 [0,00230, 0,00251]. Tutti i 1.800 ritorni per gruppo restano entro MSE 0,05 dopo la visita.

AUTO esamina in media 34,25 visite eleggibili su 179 e usa circa 4.079 esempi extra per traiettoria. La media degli errori quadratici su 64 esempi freschi più due errori standard deve scendere a 0,01 o meno per fermarsi a 0, 8 o 16 passi. Il margine è euristico. A zero passi il costo storico usa come sostituto dell’errore a otto passi quello del lotto senza aggiornamenti. Non si aggiunge una mappa SI. E2 avanza solo per finestre eseguite.

Al rientro di differenza assoluta e seno dopo tre cicli senza ripasso, la differenza AUTO meno CAL24 è −0,00039 [−0,00120, 0,00008]. All’esame finale congelato AUTO conserva in media due coppie di versioni entro soglia sui due posti disponibili. La MSE fuori dominio resta elevata, 0,15665 contro 0,15571 di CAL24.

## Portata e replica

Rete sintetica FG da 4.735 pesi attivi più due copie da 883, come in [WSNE-18](../SPEACE-WSNE-18/README.md). Nessuna inferenza su Theta-200M. In STR, semisomma, prodotto e media quadratica alternano le versioni secondo un motivo di tre funzioni, una fase persistente e il ritorno del motivo, dieci cicli per fase. In IID cambia una funzione estratta uniformemente. Dieci semi nuovi, tre politiche E2, due flussi e tre gruppi danno 180 traiettorie CPU, 32.220 visite, 5.400 ritorni e 17.280 episodi finali. Intervalli descrittivi al 95% da 10.000 ricampionamenti appaiati per seme dopo la media sulle politiche, senza correzioni multiple.

Dalla radice di symbolic_math_lab, il primo comando ricostruisce le statistiche in una cartella temporanea e le confronta byte per byte. Il secondo esegue una nuova campagna completa GPU e poi CPU. Richiede Windows, NVML, CUDA e la versione di CPM01 verificata dal digest. Le nuove misure hardware possono variare.

~~~powershell
& .venv-wsne/Scripts/python.exe SPEACE-WSNE-19/replica.py
& .venv-wsne/Scripts/python.exe SPEACE-WSNE-19/replica.py --cpm (Join-Path $HOME "Desktop/GenAI Lab/CPM01")
~~~

[Verifica](verifica.py) controlla dati, separazione dei campioni, causalità e replica di 37 cicli REG di WSNE-18 per il seme 2101 e la politica 51. [Analisi](analisi.py) ricostruisce previsioni, archivio, protezioni e arresti dai registri. [Simulazione](esperimento19.py) · [Aggiornamenti](sforzo.py) · [Replica](replica.py)
