# Gestione Squadre - Guida Utente

## Panoramica

Il modulo di gestione squadre ti permette di:
- ✅ **Visualizzare** tutte le squadre della tua organizzazione
- ✅ **Creare** nuove squadre con nome e categoria
- ✅ **Modificare** squadre esistenti
- ✅ **Eliminare** squadre (solo se non hanno giocatori associati)
- ✅ **Associare** squadre a stagioni sportive

## Come Accedere

Dalla **Home page**, clicca sul pulsante:
```
🏆 Gestione Squadre
```

Oppure vai direttamente a: `http://localhost:3000/teams`

## Funzionalità Principali

### 1. Visualizzare le Squadre

Nella pagina principale (`/teams`) vedrai una tabella con:
- **Nome Squadra**: Il nome completo della squadra
- **Categoria**: Es. U15, U17, U19, Serie D, Primavera
- **N° Giocatori**: Numero di giocatori associati
- **Data Creazione**: Quando è stata creata la squadra

### 2. Creare una Nuova Squadra

1. Clicca su **"+ Nuova Squadra"**
2. Compila i campi:
   - **Nome Squadra** (obbligatorio): es. "U17 Aurora", "Prima Squadra"
   - **Categoria** (opzionale): es. "U17", "Serie D"
   - **Stagione** (opzionale): Seleziona una stagione dal menu a tendina
3. Clicca su **"Crea Squadra"**

### 3. Modificare una Squadra

1. Dalla lista squadre, clicca su **"Modifica"** accanto alla squadra desiderata
2. Modifica i campi che vuoi aggiornare
3. Clicca su **"Salva Modifiche"**

### 4. Eliminare una Squadra

1. Dalla lista squadre, clicca su **"Elimina"**
2. Conferma l'eliminazione

**⚠️ Nota Importante**: Non puoi eliminare una squadra che ha giocatori associati. Rimuovi prima i giocatori o assegnali ad un'altra squadra.

## Esempi di Utilizzo

### Esempio 1: Creare Squadre Giovanili

```
Nome: U15 Aurora
Categoria: U15
Stagione: 2024-2025

Nome: U17 Aurora
Categoria: U17
Stagione: 2024-2025

Nome: U19 Aurora
Categoria: U19
Stagione: 2024-2025
```

### Esempio 2: Creare Prima Squadra

```
Nome: Prima Squadra
Categoria: Serie D
Stagione: 2024-2025
```

### Esempio 3: Creare Squadra Femminile

```
Nome: Femminile Under 17
Categoria: U17 Femminile
Stagione: 2024-2025
```

## Integrazione con Altre Funzionalità

### Giocatori
Quando modifichi un giocatore, puoi assegnarlo a una delle squadre create qui.

### Sessioni di Allenamento
Le sessioni possono essere associate a squadre specifiche.

### Report e Statistiche
I report possono essere filtrati per squadra.

## API Endpoints

Se vuoi integrare con altri sistemi, gli endpoint disponibili sono:

- **GET** `/api/v1/teams/` - Lista tutte le squadre
- **POST** `/api/v1/teams/` - Crea una nuova squadra
- **GET** `/api/v1/teams/{team_id}` - Dettagli di una squadra
- **PUT** `/api/v1/teams/{team_id}` - Modifica una squadra
- **DELETE** `/api/v1/teams/{team_id}` - Elimina una squadra

Documentazione completa: `http://localhost:8000/docs`

## Risoluzione Problemi

### Errore: "Cannot delete team with X players"
La squadra ha giocatori associati. Vai su **Giocatori** e riassegna o rimuovi i giocatori prima di eliminare la squadra.

### Errore: "Organization ID required"
Assicurati di aver fatto il login o di avere configurato correttamente l'autenticazione.

### Le squadre non si vedono nella lista
Controlla che il backend sia in esecuzione su `http://localhost:8000`

## Suggerimenti

- 📌 Usa categorie consistenti (es. sempre "U15" e non "Under 15")
- 📌 Associa le squadre alle stagioni per una migliore organizzazione
- 📌 Mantieni nomi descrittivi per facilitare la ricerca

## Prossimi Sviluppi

Funzionalità in arrivo:
- 📊 Statistiche dettagliate per squadra
- 👥 Gestione staff tecnico per squadra
- 📅 Calendario partite per squadra
- 🏆 Classifica e risultati

