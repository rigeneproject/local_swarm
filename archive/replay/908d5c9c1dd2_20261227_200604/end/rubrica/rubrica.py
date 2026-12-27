import json
import os

class Rubrica:
    def __init__(self, percorso):
        self.percorso = percorso
        # Se il file non esiste, crealo con una lista vuota
        if not os.path.exists(percorso):
            with open(percorso, 'w') as f:
                json.dump([], f)
    
    def aggiungi(self, nome, telefono):
        """Aggiunge un contatto. Solleva ValueError se il nome è già presente."""
        contatti = self._carica_contatti()
        
        # Controlla se il nome esiste già
        for contatto in contatti:
            if contatto['nome'].lower() == nome.lower():
                raise ValueError("Nome già presente")
        
        # Aggiungi il nuovo contatto
        contatti.append({'nome': nome, 'telefono': telefono})
        self._salva_contatti(contatti)
    
    def cerca(self, testo):
        """Cerca contatti il cui nome contiene il testo (senza distinzione maiuscole/minuscole)."""
        contatti = self._carica_contatti()
        risultati = []
        
        for contatto in contatti:
            if testo.lower() in contatto['nome'].lower():
                risultati.append(contatto)
        
        # Ordina per nome
        risultati.sort(key=lambda x: x['nome'])
        return risultati
    
    def rimuovi(self, nome):
        """Rimuove un contatto. Restituisce True se rimosso, False se non presente."""
        contatti = self._carica_contatti()
        contatti_da_salvare = []
        trovato = False
        
        for contatto in contatti:
            if contatto['nome'].lower() != nome.lower():
                contatti_da_salvare.append(contatto)
            else:
                trovato = True
        
        if trovato:
            self._salva_contatti(contatti_da_salvare)
        
        return trovato
    
    def tutti(self):
        """Restituisce tutti i contatti ordinati alfabeticamente."""
        contatti = self._carica_contatti()
        contatti.sort(key=lambda x: x['nome'])
        return contatti
    
    def _carica_contatti(self):
        """Carica i contatti dal file JSON."""
        try:
            with open(self.percorso, 'r') as f:
                contenuto = f.read().strip()
                if not contenuto:
                    return []
                return json.loads(contenuto)
        except (json.JSONDecodeError, FileNotFoundError):
            # Se il file non esiste o è vuoto, restituisci una lista vuota
            return []
    
    def _salva_contatti(self, contatti):
        """Salva i contatti nel file JSON."""
        with open(self.percorso, 'w') as f:
            json.dump(contatti, f, indent=2)