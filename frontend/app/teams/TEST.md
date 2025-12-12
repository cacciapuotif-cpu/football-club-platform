# Test dell'Interfaccia Gestione Squadre

## Pre-requisiti

Prima di testare l'interfaccia, assicurati che:

1. ✅ **Backend in esecuzione** su `http://localhost:8000`
2. ✅ **Frontend in esecuzione** su `http://localhost:3000`
3. ✅ **Database popolato** con seed data (organizzazione + stagioni)

### Verifica Backend

Apri il browser e vai a:
```
http://localhost:8000/docs
```

Dovresti vedere l'interfaccia Swagger con tutti gli endpoints disponibili.

### Verifica Database Seeding

```bash
# Dalla cartella backend
cd backend
python -m seeds.runner demo  # Popola il database con dati demo
```

Oppure controlla che ci siano organizzazioni nel DB:
```bash
# Testa l'endpoint teams
curl http://localhost:8000/api/v1/teams/
```

## Test Case 1: Visualizzare le Squadre

1. Vai su `http://localhost:3000/teams`
2. **Risultato Atteso**: 
   - Vedi una tabella con le squadre esistenti
   - Se non ci sono squadre, vedi il messaggio "Nessuna squadra registrata"

## Test Case 2: Creare una Nuova Squadra

### Scenario A: Squadra con solo nome

1. Clicca su **"+ Nuova Squadra"**
2. Compila:
   - Nome Squadra: `Test U16`
3. Clicca **"Crea Squadra"**
4. **Risultato Atteso**: 
   - Reindirizzamento a `/teams`
   - Nuova squadra visibile nella lista

### Scenario B: Squadra completa

1. Clicca su **"+ Nuova Squadra"**
2. Compila:
   - Nome Squadra: `Test Primavera`
   - Categoria: `U19`
   - Stagione: `2024-2025` (se disponibile)
3. Clicca **"Crea Squadra"**
4. **Risultato Atteso**: 
   - Reindirizzamento a `/teams`
   - Nuova squadra visibile con categoria e stagione

### Scenario C: Validazione - Nome vuoto

1. Clicca su **"+ Nuova Squadra"**
2. Lascia il nome vuoto
3. Clicca **"Crea Squadra"**
4. **Risultato Atteso**: 
   - Messaggio di errore: "Il nome della squadra è obbligatorio"

## Test Case 3: Modificare una Squadra

1. Dalla lista squadre, clicca **"Modifica"** su una squadra esistente
2. Modifica il nome (es. da "Test U16" a "Test U16 Elite")
3. Modifica la categoria (es. aggiungi "U16" se era vuoto)
4. Clicca **"Salva Modifiche"**
5. **Risultato Atteso**: 
   - Reindirizzamento a `/teams`
   - Squadra aggiornata con le nuove informazioni

## Test Case 4: Eliminare una Squadra

### Scenario A: Squadra senza giocatori

1. Crea una nuova squadra "Test Delete"
2. Clicca **"Elimina"** sulla squadra appena creata
3. Conferma l'eliminazione
4. **Risultato Atteso**: 
   - Squadra rimossa dalla lista

### Scenario B: Squadra con giocatori

1. Assegna un giocatore a una squadra (tramite `/players/{id}/edit`)
2. Prova a eliminare quella squadra
3. **Risultato Atteso**: 
   - Messaggio di errore: "Cannot delete team with X players. Remove players first."

## Test Case 5: Navigazione

### Test 5.1: Link dalla Home
1. Vai su `http://localhost:3000/`
2. Clicca su **"🏆 Gestione Squadre"**
3. **Risultato Atteso**: Arrivi alla pagina `/teams`

### Test 5.2: Annulla creazione
1. Da `/teams`, clicca **"+ Nuova Squadra"**
2. Compila alcuni campi
3. Clicca **"Annulla"**
4. **Risultato Atteso**: Torni a `/teams` senza creare la squadra

### Test 5.3: Annulla modifica
1. Da `/teams`, clicca **"Modifica"** su una squadra
2. Modifica alcuni campi
3. Clicca **"Annulla"**
4. **Risultato Atteso**: Torni a `/teams` senza salvare le modifiche

## Test Case 6: Integrazione con Stagioni

1. Vai su `/teams/new`
2. Verifica che il menu a tendina "Stagione" contenga le stagioni disponibili
3. **Risultato Atteso**: 
   - Vedi le stagioni dal seed (es. "2024-2025 (Attiva)")

## Test Case 7: Gestione Errori

### Scenario A: Backend non raggiungibile
1. Ferma il backend
2. Vai su `/teams`
3. **Risultato Atteso**: 
   - Messaggio di errore: "Errore nel caricamento delle squadre"

### Scenario B: Nessuna organizzazione
1. Database vuoto (no seed)
2. Prova a creare una squadra
3. **Risultato Atteso**: 
   - Messaggio di errore: "Nessuna organizzazione trovata. Esegui prima il seed del database."

## Test Case 8: UI/UX

1. Verifica che:
   - ✅ I pulsanti cambiano colore al passaggio del mouse
   - ✅ I campi del form hanno bordi blu quando sono in focus
   - ✅ La tabella è responsive su schermi piccoli
   - ✅ I messaggi di errore sono chiari e visibili
   - ✅ Gli spinner di caricamento sono visibili durante le operazioni

## Test di Regressione

Verifica che le altre funzionalità non siano state impattate:

1. **Giocatori**: Vai su `/players` - deve funzionare normalmente
2. **Sessioni**: Vai su `/sessions` - deve funzionare normalmente
3. **Home**: Vai su `/` - deve mostrare tutti i link correttamente

## Checklist Finale

- [ ] Tutte le squadre sono visibili nella lista
- [ ] Posso creare una nuova squadra
- [ ] Posso modificare una squadra esistente
- [ ] Posso eliminare una squadra vuota
- [ ] Non posso eliminare una squadra con giocatori
- [ ] I link di navigazione funzionano correttamente
- [ ] Le validazioni dei form funzionano
- [ ] I messaggi di errore sono chiari
- [ ] La UI è responsive e professionale
- [ ] Le stagioni sono caricate correttamente nel form

## Comandi Rapidi per il Testing

```bash
# Avvia il backend
cd backend
python -m uvicorn app.main:app --reload --port 8000

# Avvia il frontend
cd frontend
npm run dev

# Popola il database con dati demo
cd backend
python -m seeds.runner demo

# Controlla le squadre esistenti
curl http://localhost:8000/api/v1/teams/ | jq

# Controlla le stagioni esistenti
curl http://localhost:8000/api/v1/teams/seasons/ | jq
```

## Risultati Attesi

Tutti i test dovrebbero passare senza errori. Se incontri problemi:

1. Verifica che il backend sia in esecuzione
2. Verifica che il database sia popolato
3. Controlla la console del browser per errori JavaScript
4. Controlla i log del backend per errori API

