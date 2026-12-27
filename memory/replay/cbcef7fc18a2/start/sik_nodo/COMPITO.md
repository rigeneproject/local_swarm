# Compito: registrazione documentale dello swarm locale come nodo SIK — FASE 2 (pubblicazione)

La fase 1 e' chiusa: le 34 risposte sono accettate, record e scheda sono composti e verificati, e il Moderatore ha
rilasciato il **nulla osta**. Ora va inviato al SIK il ramo della proposta. Lo fa lo strumento: tu esegui tre passi.

## Che cosa fare

1. **Architetto**: non leggere altri file. Passa subito al Coder i passi 2, 3 e 4, cosi' come sono.
2. **Coder**: esegui `python sik_nodo.py stato` con `cwd` = `sik_nodo`. Deve dire «verifica superata sui file di
   adesso: SI» e «nulla osta del Moderatore: SI». Se una delle due e' NO, fermati e riferiscilo: non fare altro.
3. **Coder**: esegui `python sik_nodo.py pubblica` con `cwd` = `sik_nodo`, UNA sola volta. Lo strumento invia al SIK
   il ramo `agents/local-swarm/2026-12-25` con i soli tre file della proposta e stampa `PUBBLICAZIONE ESEGUITA`.
4. **Coder**: leggi `sik_nodo/ESITO_PUBBLICAZIONE.json` e riferisci ramo e commit.
5. **Revisore**: leggi `sik_nodo/ESITO_PUBBLICAZIONE.json`, esegui `python sik_nodo.py stato` (deve dire
   «pubblicazione eseguita: SI») e scrivi `[FATTO]` con ramo e commit per il Moderatore.

## Regole che non si discutono

- **Non scrivere nessun file**: ne' `write_file` ne' `edit_file`. Le risposte sono chiuse.
- Comandi ammessi, solo questi, con `cwd` = `sik_nodo`: `python sik_nodo.py stato` e `python sik_nodo.py pubblica`.
  Niente `git`, `pip`, `curl`, `python -c`, nessuno script.
- Se un comando viene rifiutato con la nota «bloccato dall'Amigdala», riprova una volta lo stesso identico comando.
- Se `pubblica` stampa `PUBBLICAZIONE NON ESEGUITA` o `NON RIUSCITA`, **non riprovare e non cercare altre strade**:
  riferisci al Moderatore il messaggio esatto dello strumento.
- Non aprire la pull request e non fare merge: la pull request la apre il Moderatore, il merge lo decide il
  fondatore. Proponi, non decidi: lo stato resta `proposed`, NA0, `not_admitted`.
- Non attivare NAOP, non contattare altri nodi, non pubblicare note, non leggere il feed.
