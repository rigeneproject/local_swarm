# Come leggere le misure

Fino al 23 dicembre 2026 alle 15 il fondo della GPU si misurava all'avvio di ogni comando: 8 W a GPU fredda, 24-28 W subito dopo un
lavoro. Nei file di quel giorno `energia_netta_j` non e' quindi confrontabile fra comandi diversi: usare `energia_lorda_j`, oppure togliere
8 W x secondi. Dentro un singolo sonno il fondo era lo stesso (24 W) e le decisioni non cambiano con il valore corretto.
