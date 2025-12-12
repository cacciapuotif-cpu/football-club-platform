# Guida Completa all'Uso della Football Club Platform ⚽

**Versione:** 1.0  
**Data:** 2025  
**Piattaforma:** Football Club Platform - Gestionale per Società di Calcio

---

## 🧭 Come leggere questa guida (per ChatGPT)

Questa guida è pensata per spiegare **come immaginiamo la piattaforma** e **quali parti sono operative oggi** nel repository. La tabella seguente riassume i moduli principali con i relativi riferimenti rapidi.

| Area | Visione Prodotto | Stato Attuale (Nov 2025) | Dove approfondire |
|------|------------------|--------------------------|-------------------|
| Onboarding & Accesso | Signup self-service multi-tenant con ruoli e consensi guidati. | Registrazione via API/console admin, login JWT classico (`/api/v1/auth/login`). | §2, `backend/routers/auth.py`, `README.md` (Prerequisiti). |
| Dashboard Principale | Home con KPI live, notifiche, CTA contestuali e onboarding guidato. | Pagina Next.js `/` con card funzionalità e shortcut (Nuovo Giocatore, Sessione, Wellness). | §3, `frontend/app/page.tsx`. |
| Gestione Roster & Squadre | Gestione gerarchie club, stagioni e ruoli staff con workflow approvazioni. | CRUD completo per squadre (`/teams`) e giocatori (`/players`), assegnazioni base. | §4, `frontend/app/teams`, `backend/routers/teams.py`. |
| Sessioni & Partite | Planner multicalendario con esercizi, carichi e sincronizzazione sensori. | Form multi-step su `/sessions`, storage metriche fisiche/tecniche/mentali. | §5-6, `frontend/app/sessions`, `backend/routers/sessions.py`. |
| Analytics & ML | Modelli LightGBM/XGBoost con explainability, drift e retrain canary. | Endpoint `GET /ml/predict`, `GET /ml/explain`, script `seed_ml_analytics.py`, pagina `/ml-predictive`. | §7, §9 (Machine Learning), `README.md` (ML Predittivo). |
| Video & Tactical | Pipeline video→heatmap→clip + lavagna tattica collaborativa. | Upload e transcode via `POST /api/v1/video/upload`, UI `video-analysis`, clip generator base. | §7, `backend/routers/video.py`, `frontend/app/video-analysis`. |
| Reportistica & PDF | Report auto per atleta/squadra/staff con scheduling e distribuzione email. | Endpoint report `GET /api/v1/reports/...`, azioni manuali via UI, export CSV su dashboard giocatore. | §8, `backend/routers/reports.py`. |
| Privacy & Integrazioni | Console GDPR completa + connettori sensori/CSV con quality gate. | Consensi per player, export/anonymize API, template CSV + endpoint import con validazioni base. | §9 (GDPR e Sensori), `README.md` (GDPR, Sensors). |

> **Nota per ChatGPT:** quando fornisci suggerimenti o analisi, cita se ti riferisci alla *vision* o allo *stato attuale* indicato sopra. In caso di dubbio, verifica nel codice/endpoint collegato.

---

## 📋 Indice

1. [Introduzione alla Football Club Platform](#1-introduzione-alla-football-club-platform)
2. [Registrazione e Accesso](#2-registrazione-e-accesso)
3. [Dashboard Principale](#3-dashboard-principale)
4. [Gestione del Team](#4-gestione-del-team)
5. [Programmazione e Gestione degli Allenamenti](#5-programmazione-e-gestione-degli-allenamenti)
6. [Organizzazione e Gestione delle Partite](#6-organizzazione-e-gestione-delle-partite)
7. [Tactical Analysis](#7-tactical-analysis)
8. [Report e Statistiche](#8-report-e-statistiche)
9. [Strumenti Aggiuntivi](#9-strumenti-aggiuntivi)
10. [Domande Frequenti (FAQ)](#10-domande-frequenti-faq)

---

## 1. Introduzione alla Football Club Platform

> **Come è pensata:** diventare il centro digitale unico per club dilettantistici e giovanili, coprendo le 6 aree di miglioramento (Tecnico → Medico) con workflow condivisi tra staff tecnico, medico e dirigenza.  
> **Stato attuale (Nov 2025):** il repository contiene backend FastAPI + frontend Next.js + infrastruttura Docker per erogare le funzionalità core (dashboard, sessioni, ML, report) alimentate dal seed `DEMO_10x10` e dalle API documentate in `README.md`.

### Cos'è la Football Club Platform?

La **Football Club Platform** è un gestionale innovativo, semplice e production-ready progettato specificamente per società di calcio dilettantistiche, settori giovanili e Serie C. La piattaforma offre un sistema completo per il monitoraggio degli atleti, l'analisi video, il machine learning predittivo, piani personalizzati e reportistica automatica.

### Perché è utile per i club di calcio?

La piattaforma risolve le principali sfide che i club di calcio devono affrontare quotidianamente:

- ✅ **Gestione Centralizzata**: Tutti i dati di giocatori, squadre, allenamenti e partite in un unico posto
- ✅ **Monitoraggio Performance**: Tracciamento completo delle prestazioni individuali e di squadra
- ✅ **Prevenzione Infortuni**: Sistema ML predittivo per identificare rischi di sovraccarico e infortuni
- ✅ **Analisi Tattica**: Strumenti avanzati per l'analisi video e la pianificazione tattica
- ✅ **Report Automatici**: Generazione automatica di report PDF professionali
- ✅ **Multi-Tenant**: Supporto per più organizzazioni con isolamento dati completo
- ✅ **Mobile-First**: Interfaccia ottimizzata per dispositivi mobili per inserimento dati rapido

### Panoramica delle Principali Funzionalità

La piattaforma è organizzata in **6 Aree di Miglioramento**:

1. **Tecnico**: Passaggi, tiri, dribbling, possesso palla
2. **Tattico/Cognitivo**: Posizionamento, decision-making, xG/xA
3. **Fisico**: Antropometria, cardio, velocità, test fisici
4. **Psicologico/Mentale**: Stato mentale, caratteristiche personali, umore
5. **Lifestyle/Recupero**: Sonno, fatica, recupero muscolare
6. **Medico/Prevenzione**: Tracciamento infortuni, prevenzione, monitoraggio ACWR

**Funzionalità Avanzate:**

- 📹 **Pipeline Video**: Tracking automatico, heatmap, eventi e clip generator
- 📊 **Sensori GPS/IMU/BLE**: Integrazione via REST, webhook e import CSV
- 🤖 **ML Predittivo**: Previsioni performance con explainability operativa
- 📄 **Report PDF**: Generazione automatica di report atleta, squadra e staff
- 🔒 **GDPR Compliant**: Consensi, audit log, export e pseudonimizzazione

---

## 2. Registrazione e Accesso

> **Come è pensata:** onboarding self-service con provisioning organizzazioni, ruoli e consensi guidati, più eventuali SSO/2FA per club pro.  
> **Stato attuale:** onboarding gestito via API (`POST /api/v1/auth/signup`) o interfaccia admin; in ambienti demo si usano utenti seed e autenticazione JWT classica documentata in `README.md`.

### Come Registrarsi alla Piattaforma

> **Nota**: Attualmente la piattaforma supporta autenticazione JWT. La pagina di registrazione può essere accessibile tramite l'API backend o tramite interfaccia amministrativa.

**Passaggi per la Registrazione:**

1. **Accesso alla Pagina di Registrazione**
   - Naviga verso la pagina di registrazione (se disponibile nell'interfaccia)
   - Oppure utilizza l'endpoint API: `POST /api/v1/auth/signup`

2. **Compilazione del Form**
   - **Email**: Inserisci la tua email valida (verrà utilizzata per il login)
   - **Password**: Scegli una password sicura (minimo 8 caratteri)
   - **Nome**: Il tuo nome completo
   - **Organizzazione**: Seleziona o crea la tua organizzazione/club
   - **Ruolo**: Seleziona il tuo ruolo (es. Admin, Coach, Player, etc.)

3. **Conferma Registrazione**
   - Clicca su "Registrati" o "Crea Account"
   - Riceverai una conferma via email (se configurato)

> 📸 **Screenshot Consigliato**: Pagina di registrazione con tutti i campi compilati

### Come Accedere al Proprio Account

**Metodo 1: Accesso tramite Interfaccia Web**

1. Vai alla homepage della piattaforma: `http://localhost:3000`
2. Clicca sul pulsante **"Accedi"** o **"Login"** (se disponibile)
3. Inserisci le tue credenziali:
   - **Email**: La tua email di registrazione
   - **Password**: La tua password
4. Clicca su **"Accedi"**

**Metodo 2: Accesso tramite API**

```bash
POST /api/v1/auth/login
{
  "email": "tuo@email.com",
  "password": "tua_password"
}
```

La risposta conterrà un **token JWT** che dovrai utilizzare per le richieste successive.

### Recupero Password

Se hai dimenticato la password:

1. Clicca su **"Password dimenticata?"** nella pagina di login
2. Inserisci la tua email
3. Riceverai un'email con le istruzioni per reimpostare la password
4. Segui il link nell'email e crea una nuova password

> 📸 **Screenshot Consigliato**: Pagina di login con evidenziato il link "Password dimenticata?"

---

## 3. Dashboard Principale

> **Come è pensata:** una control room con KPI live, onboarding contestuale e notifiche azionabili per tutte le aree (training, wellness, ML, video).  
> **Stato attuale:** la homepage Next.js (`frontend/app/page.tsx`) mostra card descrittive, CTA rapide (giocatore, sessione, wellness) e link diretti alle aree chiave elencate in questa guida.

### Panoramica della Dashboard

La **Dashboard Principale** è il punto di ingresso della piattaforma. Dalla homepage (`http://localhost:3000`) puoi accedere rapidamente a tutte le funzionalità principali.

**Elementi Principali della Homepage:**

- 🏠 **Header**: Logo e nome della piattaforma "Football Club Platform ⚽"
- 📊 **Sezioni Informative**: 4 card che descrivono le funzionalità principali:
  - ⚽ Dashboard: Monitoraggio carichi, KPI tecnici, rischio overload
  - 🤖 ML Predittivo: Performance attesa, explainability, drift monitoring
  - 📊 Report PDF: Report atleta, squadra, staff weekly automatici
  - 📹 Video Analysis: Tracking, heatmap, eventi, clip generator

### Navigazione Principale

La **barra di navigazione** (Navbar) è sempre visibile in alto e contiene i seguenti link:

| Sezione | Percorso | Descrizione |
|---------|----------|-------------|
| **Home** | `/` | Torna alla homepage principale |
| **Giocatori** | `/players` | Gestione completa dei giocatori |
| **Squadre** | `/teams` | Gestione delle squadre |
| **Sessioni** | `/sessions` | Gestione sessioni di allenamento |
| **Wellness** | `/wellness` | Monitoraggio benessere e recupero |
| **Report** | `/report` | Generazione report e statistiche |
| **ML Predittivo** | `/ml-predictive` | Previsioni e analisi ML |

> 📸 **Screenshot Consigliato**: Navbar completa con tutti i link evidenziati

### Accesso Rapido dalla Homepage

Dalla homepage puoi accedere rapidamente a:

**Pulsanti Principali:**
- ➕ **Nuovo Giocatore** (`/players/new`): Aggiungi un nuovo giocatore
- 🏃 **Nuova Sessione** (`/sessions/new`): Crea una nuova sessione di allenamento
- 💪 **Dati Wellness** (`/wellness/new`): Inserisci dati di benessere

**Link Secondari:**
- 📋 **Vedi Lista Giocatori** (`/players`): Visualizza tutti i giocatori
- 🏆 **Gestione Squadre** (`/teams`): Accedi alla gestione squadre
- 📚 **API Documentation** (`http://localhost:8101/docs`): Documentazione API completa

> 📸 **Screenshot Consigliato**: Homepage completa con tutti i pulsanti di accesso rapido

---

## 4. Gestione del Team

> **Come è pensata:** gestione organigramma completo (squadre, staff, stagioni, ruoli dinamici) con workflow di approvazione e sincronizzazione automatica verso sessioni e report.  
> **Stato attuale:** CRUD squadre e giocatori pienamente funzionanti (`/teams`, `/players`), assegnazione ruoli base e filtri per categoria/stagione; alcune logiche (multi-squadra per giocatore, approvazioni) sono pianificate ma non ancora nel codice.

### Panoramica della Gestione Squadre

La sezione **Squadre** (`/teams`) ti permette di gestire tutte le squadre della tua organizzazione. Puoi creare squadre per diverse categorie (U15, U17, U19, Prima Squadra, etc.) e associarle alle stagioni sportive.

### Visualizzare le Squadre

**Come Accedere:**
1. Dalla homepage, clicca su **"🏆 Gestione Squadre"**
2. Oppure naviga direttamente a: `http://localhost:3000/teams`

**Informazioni Visualizzate:**
La tabella mostra:
- **Nome Squadra**: Il nome completo della squadra
- **Categoria**: Es. U15, U17, U19, Serie D, Primavera
- **N° Giocatori**: Numero di giocatori associati alla squadra
- **Data Creazione**: Quando è stata creata la squadra

> 📸 **Screenshot Consigliato**: Tabella delle squadre con esempio di dati

### Creare una Nuova Squadra

**Procedura Completa:**

1. **Aprire il Form**
   - Dalla pagina `/teams`, clicca sul pulsante **"+ Nuova Squadra"**

2. **Compilare i Campi**
   - **Nome Squadra** (obbligatorio): 
     - Esempi: "U17 Aurora", "Prima Squadra", "Femminile Under 17"
   - **Categoria** (opzionale): 
     - Esempi: "U17", "Serie D", "U15 Femminile"
   - **Stagione** (opzionale): 
     - Seleziona una stagione dal menu a tendina (es. "2024-2025")

3. **Salvare**
   - Clicca su **"Crea Squadra"**
   - La squadra verrà aggiunta alla lista

**Esempi Pratici:**

**Esempio 1: Squadra Giovanile**
```
Nome: U15 Aurora
Categoria: U15
Stagione: 2024-2025
```

**Esempio 2: Prima Squadra**
```
Nome: Prima Squadra
Categoria: Serie D
Stagione: 2024-2025
```

**Esempio 3: Squadra Femminile**
```
Nome: Femminile Under 17
Categoria: U17 Femminile
Stagione: 2024-2025
```

> 📸 **Screenshot Consigliato**: Form di creazione squadra con campi compilati

### Modificare una Squadra Esistente

1. Dalla lista squadre, individua la squadra che vuoi modificare
2. Clicca sul pulsante **"Modifica"** accanto alla squadra
3. Modifica i campi desiderati (nome, categoria, stagione)
4. Clicca su **"Salva Modifiche"**

> 📸 **Screenshot Consigliato**: Form di modifica con evidenziate le modifiche

### Eliminare una Squadra

1. Dalla lista squadre, clicca su **"Elimina"** accanto alla squadra
2. Conferma l'eliminazione nel dialog di conferma

**⚠️ Nota Importante**: 
Non puoi eliminare una squadra che ha giocatori associati. Prima di eliminare una squadra:
- Rimuovi tutti i giocatori dalla squadra, oppure
- Assegna i giocatori ad un'altra squadra

### Gestione dei Giocatori

**Aggiungere Giocatori a una Squadra:**

1. Vai alla sezione **Giocatori** (`/players`)
2. Clicca su un giocatore per aprire i dettagli
3. Nella sezione "Squadra", seleziona la squadra dal menu a tendina
4. Salva le modifiche

**Visualizzare i Giocatori di una Squadra:**

1. Dalla pagina `/teams`, clicca sul numero nella colonna "N° Giocatori"
2. Verrai reindirizzato alla lista dei giocatori filtrata per quella squadra

> 📸 **Screenshot Consigliato**: Dettaglio giocatore con selezione squadra

### Suggerimenti per la Gestione Squadre

- 📌 **Usa categorie consistenti**: Mantieni sempre lo stesso formato (es. sempre "U15" e non "Under 15")
- 📌 **Associa le squadre alle stagioni**: Questo facilita l'organizzazione e la ricerca
- 📌 **Mantieni nomi descrittivi**: Usa nomi chiari che facilitano la ricerca
- 📌 **Organizza per categorie**: Raggruppa le squadre per categoria per una migliore visualizzazione

---

## 5. Programmazione e Gestione degli Allenamenti

> **Come è pensata:** planner multicalendario che combina obiettivi tecnici, carichi fisici, note psicologiche e dati sensori in un'unica timeline collaborativa.  
> **Stato attuale:** form multi-step già operativo (frontend `/sessions` + backend `routers/sessions.py`) con oltre 50 metriche; integrazione sensori e scheduler automatici sono documentati ma ancora manuali.

### Panoramica delle Sessioni di Allenamento

La sezione **Sessioni** (`/sessions`) ti permette di creare, pianificare e monitorare tutte le sessioni di allenamento. Ogni sessione può includere metriche dettagliate su performance fisiche, tecniche, tattiche e psicologiche.

### Visualizzare le Sessioni

**Come Accedere:**
1. Dalla navbar, clicca su **"Sessioni"**
2. Oppure naviga a: `http://localhost:3000/sessions`

**Vista Lista:**
- Visualizza tutte le sessioni in formato tabella
- Filtra per data, squadra, tipo di sessione
- Ordina per data, tipo, o altre colonne

**Vista Calendario:**
- Visualizza le sessioni in formato calendario mensile
- Clicca su una data per vedere le sessioni programmate

> 📸 **Screenshot Consigliato**: Vista lista e vista calendario delle sessioni

### Creare una Nuova Sessione di Allenamento

**Procedura Completa (Form Multi-Step):**

Il form di creazione sessione è organizzato in **5 step** con una progress bar visuale:

#### **Step 1: Informazioni Sessione** (12 campi)

1. **Tipo di Sessione**: Seleziona tra:
   - Allenamento
   - Partita
   - Test
   - Recupero

2. **Data e Ora**: 
   - Data della sessione
   - Ora di inizio e fine

3. **Squadra**: Seleziona la squadra coinvolta

4. **Luogo**: Campo di allenamento o stadio

5. **Condizioni Meteo**: (opzionale)

6. **Note Generali**: (opzionale)

> 📸 **Screenshot Consigliato**: Step 1 del form con campi compilati

#### **Step 2: Metriche Fisiche** (15 campi)

**Antropometria:**
- Peso (kg)
- Altezza (cm)
- Massa grassa (%)
- Massa muscolare (kg)

**Cardio:**
- Frequenza cardiaca media (bpm)
- Frequenza cardiaca massima (bpm)
- Zone di frequenza cardiaca

**Velocità:**
- Velocità massima (km/h)
- Velocità media (km/h)
- Sprint totali

**Test Fisici:**
- VO2max
- Test di agilità
- Test di forza

**Recupero:**
- Tempo di recupero
- RPE (Rate of Perceived Exertion)

> 📸 **Screenshot Consigliato**: Step 2 con esempio di metriche fisiche

#### **Step 3: Metriche Tecniche** (13 campi)

**Passaggi:**
- Passaggi totali
- Passaggi completati
- Precisione passaggi (%)
- Passaggi chiave

**Tiri:**
- Tiri totali
- Tiri in porta
- Precisione tiri (%)

**Dribbling:**
- Tentativi di dribbling
- Dribbling riusciti
- Successo dribbling (%)

**Possesso Palla:**
- Tempo di possesso (%)
- Controlli palla
- Perdite palla

> 📸 **Screenshot Consigliato**: Step 3 con metriche tecniche

#### **Step 4: Metriche Tattiche** (9 campi)

**xG/xA:**
- Expected Goals (xG)
- Expected Assists (xA)
- Differenza xG - Gol reali

**Fase Difensiva:**
- Intercetti
- Tackle
- Contrasti vinti

**Posizionamento:**
- Posizione media campo
- Copertura spazi
- Decision-making

> 📸 **Screenshot Consigliato**: Step 4 con metriche tattiche

#### **Step 5: Metriche Psicologiche** (10 campi)

**Stato Mentale:**
- Livello di concentrazione (1-10)
- Livello di motivazione (1-10)
- Livello di stress (1-10)

**Caratteristiche Personali:**
- Leadership
- Comunicazione
- Resilienza

**Umore:**
- Umore generale
- Energia mentale
- Fiducia

> 📸 **Screenshot Consigliato**: Step 5 con metriche psicologiche

**Salvataggio:**
- Clicca su **"Salva Sessione"** per completare la creazione
- La sessione verrà aggiunta alla lista e sarà disponibile per analisi

### Modificare una Sessione Esistente

1. Dalla lista sessioni, clicca sulla sessione che vuoi modificare
2. Clicca sul pulsante **"Modifica"**
3. Naviga tra gli step e modifica i campi desiderati
4. Clicca su **"Salva Modifiche"**

### Eliminare una Sessione

1. Dalla lista sessioni, clicca su **"Elimina"**
2. Conferma l'eliminazione

**⚠️ Nota**: L'eliminazione di una sessione rimuoverà anche tutte le metriche associate.

### Assegnare Esercizi e Valutare il Progresso

**Assegnare Esercizi:**

1. Apri una sessione esistente
2. Nella sezione "Esercizi", clicca su **"+ Aggiungi Esercizio"**
3. Seleziona il tipo di esercizio:
   - Esercizi tecnici
   - Esercizi tattici
   - Esercizi fisici
4. Compila i dettagli:
   - Nome esercizio
   - Durata
   - Intensità
   - Note
5. Salva l'esercizio

**Valutare il Progresso:**

1. Dalla dashboard di un giocatore (`/players/[id]/dashboard`), vai alla tab **"Training"**
2. Visualizza i grafici delle metriche nel tempo:
   - Carico di allenamento (sRPE)
   - ACWR (Acute:Chronic Workload Ratio)
   - Trend delle performance
3. Analizza gli alert di rischio sovraccarico

> 📸 **Screenshot Consigliato**: Dashboard giocatore con grafici di progresso

### Esempio Pratico: Creare un Allenamento Completo

**Scenario**: Creare un allenamento tecnico-tattico per la U17

1. **Step 1**: 
   - Tipo: Allenamento
   - Data: 15/01/2025, 16:00-18:00
   - Squadra: U17 Aurora
   - Luogo: Campo Principale

2. **Step 2**: 
   - RPE: 7/10
   - Distanza totale: 5.2 km
   - Velocità massima: 28 km/h

3. **Step 3**: 
   - Passaggi: 120 completati su 135 tentativi (89%)
   - Tiri: 15 totali, 8 in porta (53%)

4. **Step 4**: 
   - xG: 2.3
   - Intercetti: 12
   - Posizionamento medio: Centrocampo

5. **Step 5**: 
   - Concentrazione: 8/10
   - Motivazione: 9/10
   - Umore: Positivo

---

## 6. Organizzazione e Gestione delle Partite

> **Come è pensata:** match center completo con scouting live, sincronizzazione video e collegamento automatico ai report tattici.  
> **Stato attuale:** le partite vengono gestite come sessioni di tipo `match`, con registrazione manuale degli eventi e generazione report via endpoint FastAPI/documentazione Playwright.

### Panoramica della Gestione Partite

La gestione delle partite nella Football Club Platform ti permette di programmare partite, registrare risultati, analizzare performance e utilizzare funzionalità di scouting.

### Programmare una Partita

**Metodo 1: Creare come Sessione**

1. Vai a **Sessioni** → **"+ Nuova Sessione"**
2. Nel **Step 1**, seleziona **"Tipo di Sessione: Partita"**
3. Compila i campi:
   - **Data e Ora**: Data e orario della partita
   - **Squadra**: La tua squadra
   - **Avversario**: Nome della squadra avversaria
   - **Competizione**: Campionato, Coppa, Amichevole
   - **Luogo**: Casa o Trasferta
   - **Stadio**: Nome dello stadio
4. Procedi con gli step successivi per inserire le metriche della partita

**Metodo 2: Creare tramite API**

```bash
POST /api/v1/sessions/
{
  "session_type": "match",
  "date": "2025-01-20T15:00:00",
  "team_id": 1,
  "opponent": "Squadra Avversaria",
  "competition": "Campionato",
  "venue": "home"
}
```

> 📸 **Screenshot Consigliato**: Form di creazione partita con tutti i campi

### Registrare il Risultato di una Partita

**Durante la Partita:**

1. Apri la sessione partita creata
2. Durante la partita, inserisci in tempo reale:
   - **Gol segnati**: Clicca su "+ Gol" ogni volta che la tua squadra segna
   - **Gol subiti**: Inserisci i gol dell'avversario
   - **Eventi**: Cartellini, sostituzioni, etc.

**Dopo la Partita:**

1. Completa tutte le metriche nei vari step:
   - **Metriche Tecniche**: Passaggi, tiri, dribbling
   - **Metriche Tattiche**: xG, xA, posizionamento
   - **Metriche Fisiche**: Distanza percorsa, velocità, frequenza cardiaca
2. Inserisci il **risultato finale**:
   - Gol fatti: X
   - Gol subiti: Y
   - Risultato: Vittoria/Pareggio/Sconfitta
3. Salva la partita

> 📸 **Screenshot Consigliato**: Form di registrazione risultato con metriche compilate

### Analizzare le Performance del Team

**Visualizzare le Partite Precedenti:**

1. Vai a **Sessioni** → Filtra per **"Tipo: Partita"**
2. Clicca su una partita per vedere i dettagli completi

**Analisi delle Performance:**

1. Dalla dashboard squadra o giocatore, vai alla tab **"Matches"**
2. Visualizza:
   - **Statistiche Aggregate**: Media gol, passaggi, tiri per partita
   - **Grafici Temporali**: Trend delle performance nel tempo
   - **Confronto Partite**: Confronta performance tra diverse partite
   - **Heatmap**: Visualizza le zone del campo più frequentate

**Report Partita:**

1. Dalla pagina dettaglio partita, clicca su **"Genera Report"**
2. Il sistema genererà un PDF con:
   - Risultato e statistiche principali
   - Performance individuali dei giocatori
   - Analisi tattica
   - Grafici e visualizzazioni

> 📸 **Screenshot Consigliato**: Dashboard con analisi partite e grafici

### Utilizzo delle Funzionalità di Scouting

**Scouting Avversari:**

1. Crea una nuova sessione di tipo **"Partita"**
2. Nel campo **"Avversario"**, inserisci il nome della squadra avversaria
3. Durante o dopo la partita, registra:
   - **Formazione avversaria**: Posizioni e giocatori chiave
   - **Punti di forza**: Cosa fa bene la squadra avversaria
   - **Punti deboli**: Aree di vulnerabilità
   - **Tattica**: Schema di gioco utilizzato
4. Salva le note di scouting nella sezione "Note"

**Scouting Giocatori:**

1. Dalla pagina di un giocatore, vai alla sezione **"Scouting"**
2. Visualizza:
   - Performance nelle partite
   - Statistiche comparative
   - Trend di miglioramento
   - Valutazioni degli allenatori

**Report di Scouting:**

1. Vai a **Report** → **"Scouting Report"**
2. Seleziona:
   - Squadra o giocatore da analizzare
   - Periodo di riferimento
   - Tipo di analisi
3. Genera il report PDF

> 📸 **Screenshot Consigliato**: Pagina scouting con note e analisi

### Esempio Pratico: Analizzare una Partita

**Scenario**: Analizzare la partita U17 Aurora vs. Squadra Avversaria (3-1)

1. **Aprire la Partita**: Dalla lista sessioni, clicca sulla partita
2. **Visualizzare le Statistiche**:
   - Possesso palla: 58%
   - Tiri totali: 18 (vs 8 avversari)
   - Passaggi completati: 420/480 (87.5%)
3. **Analizzare i Gol**:
   - Gol 1: xG 0.8 (tiro da dentro area)
   - Gol 2: xG 0.3 (tiro da fuori)
   - Gol 3: xG 0.9 (azione corale)
4. **Identificare Punti Chiave**:
   - Alta efficacia nei tiri (3 gol da 18 tiri)
   - Buon possesso palla
   - Difesa solida (solo 1 gol subito)
5. **Generare Report**: Clicca su "Genera Report" per PDF completo

---

## 7. Tactical Analysis

> **Come è pensata:** pipeline end-to-end (upload → tracking → heatmap → clip → piano tattico condiviso) con automazione GPU-ready.  
> **Stato attuale:** upload e transcode HLS funzionano tramite `POST /api/v1/video/upload`, con UI `video-analysis`; tracking avanzato (pose/event detection) è opzionale e non abilitato di default negli ambienti demo.

### Introduzione alla Sezione di Analisi Tattica

La sezione **Tactical Analysis** (Analisi Tattica) ti permette di analizzare approfonditamente le strategie di gioco, creare schemi tattici e utilizzare strumenti di video analisi per migliorare le performance della squadra.

### Accesso alla Video Analisi

**Come Accedere:**

1. Dalla navbar, cerca il link **"Video Analysis"** (se disponibile)
2. Oppure naviga a: `http://localhost:3000/video-analysis`
3. Dalla homepage, clicca sulla card **"📹 Video Analysis"**

**Funzionalità Disponibili:**

- 📹 **Caricamento Video**: Carica video delle partite o allenamenti
- 🎯 **Tracking Automatico**: Rilevamento automatico di giocatori e palla
- 🗺️ **Heatmap**: Visualizzazione delle zone del campo più frequentate
- 📊 **Eventi**: Rilevamento automatico di eventi (gol, passaggi, tiri)
- ✂️ **Clip Generator**: Genera clip automatiche degli eventi chiave

> 📸 **Screenshot Consigliato**: Interfaccia video analysis con video caricato

### Utilizzare le Funzioni di Video Analisi

#### **Caricare un Video**

1. Clicca su **"Carica Video"** o **"Upload Video"**
2. Seleziona il file video dal tuo computer
3. Attendi il caricamento (il progresso sarà mostrato)
4. Una volta caricato, il video sarà disponibile per l'analisi

**Formati Supportati:**
- MP4
- AVI
- MOV
- Altri formati video comuni

#### **Tracking Automatico**

1. Dopo il caricamento, il sistema inizierà automaticamente il tracking
2. Il sistema rileverà:
   - **Posizioni dei giocatori**: Tracciamento di ogni giocatore
   - **Posizione della palla**: Tracciamento continuo della palla
   - **Formazioni**: Rilevamento automatico delle formazioni

3. Puoi visualizzare:
   - **Traiettorie**: Linee che mostrano il movimento dei giocatori
   - **Velocità**: Codifica colori per la velocità di movimento
   - **Zone di attività**: Aree dove i giocatori passano più tempo

> 📸 **Screenshot Consigliato**: Video con tracking attivo e traiettorie visibili

#### **Heatmap**

1. Dalla pagina video analysis, clicca su **"Heatmap"**
2. Seleziona:
   - **Giocatore**: Per vedere la heatmap di un giocatore specifico
   - **Squadra**: Per vedere la heatmap dell'intera squadra
   - **Periodo**: Primo tempo, secondo tempo, o partita intera
3. La heatmap mostrerà:
   - **Zone calde** (rosso/arancione): Aree frequentate spesso
   - **Zone fredde** (blu/verde): Aree poco frequentate

**Utilizzo Pratico:**
- Identifica zone del campo poco coperte
- Analizza il posizionamento dei giocatori
- Confronta heatmap tra partite diverse

> 📸 **Screenshot Consigliato**: Heatmap del campo con zone evidenziate

#### **Rilevamento Eventi**

1. Il sistema rileva automaticamente eventi come:
   - ⚽ **Gol**: Momenti in cui viene segnato un gol
   - 🎯 **Tiri**: Tutti i tentativi di tiro
   - 📤 **Passaggi**: Passaggi chiave
   - 🛑 **Falli**: Situazioni di fallo
   - 🟨 **Cartellini**: Cartellini gialli e rossi

2. Clicca su un evento per:
   - Vedere il momento esatto nel video
   - Visualizzare dettagli aggiuntivi
   - Aggiungere annotazioni

> 📸 **Screenshot Consigliato**: Lista eventi rilevati con timestamp

#### **Generazione Clip**

1. Dalla lista eventi, seleziona gli eventi di interesse
2. Clicca su **"Genera Clip"**
3. Il sistema creerà automaticamente clip video di:
   - 10-15 secondi prima dell'evento
   - L'evento stesso
   - 5-10 secondi dopo l'evento
4. Scarica le clip o condividile con il team

> 📸 **Screenshot Consigliato**: Clip generate con anteprima

### Creazione di Schemi e Piani di Gioco

#### **Creare uno Schema Tattico**

1. Vai alla sezione **"Schemi Tattici"** (se disponibile)
2. Clicca su **"+ Nuovo Schema"**
3. Disegna lo schema:
   - **Formazione**: Seleziona la formazione (4-3-3, 4-4-2, etc.)
   - **Posizionamento**: Posiziona i giocatori sul campo
   - **Movimenti**: Aggiungi frecce per indicare movimenti
   - **Zone**: Evidenzia zone importanti
4. Salva lo schema con un nome descrittivo

**Esempi di Schemi:**
- **Fase Offensiva**: Come attaccare
- **Fase Difensiva**: Come difendere
- **Calci Piazzati**: Schemi su calci d'angolo e punizioni
- **Transizioni**: Passaggio da difesa ad attacco

> 📸 **Screenshot Consigliato**: Editor di schemi con formazione disegnata

#### **Creare un Piano di Gioco**

1. Vai a **"Piani di Gioco"** → **"+ Nuovo Piano"**
2. Compila le sezioni:

   **Informazioni Generali:**
   - Nome del piano
   - Data della partita
   - Avversario
   - Tipo di partita

   **Formazione:**
   - Seleziona la formazione da utilizzare
   - Assegna i giocatori alle posizioni

   **Strategia Offensiva:**
   - Obiettivi offensivi
   - Schemi di attacco
   - Giocatori chiave in attacco

   **Strategia Difensiva:**
   - Obiettivi difensivi
   - Schemi di difesa
   - Pressing e marcature

   **Note Aggiuntive:**
   - Istruzioni specifiche per i giocatori
   - Sostituzioni programmate
   - Varianti tattiche

3. Salva il piano di gioco

> 📸 **Screenshot Consigliato**: Piano di gioco completo con tutte le sezioni

#### **Utilizzare Schemi nelle Partite**

1. Prima della partita, apri il piano di gioco creato
2. Condividi lo schema con i giocatori (stampa o invia digitalmente)
3. Durante la partita, consulta lo schema per:
   - Ricordare le posizioni
   - Applicare le strategie
   - Fare sostituzioni tattiche

### Analisi Tattica Avanzata

#### **Confronto Formazioni**

1. Vai a **"Analisi Tattica"** → **"Confronto Formazioni"**
2. Seleziona due formazioni da confrontare
3. Visualizza:
   - Punti di forza e debolezza
   - Zone di sovrapposizione
   - Vantaggi tattici

#### **Analisi delle Transizioni**

1. Dalla video analysis, seleziona momenti di transizione
2. Analizza:
   - Velocità di transizione
   - Efficacia del pressing
   - Organizzazione difensiva

#### **Statistiche Tattiche**

1. Dalla dashboard squadra, vai a **"Statistiche Tattiche"**
2. Visualizza:
   - Possesso palla medio
   - Profondità media del gioco
   - Larghezza del campo utilizzata
   - Velocità di gioco

> 📸 **Screenshot Consigliato**: Dashboard con statistiche tattiche e grafici

---

## 8. Report e Statistiche

> **Come è pensata:** reportistica automatica (atleta, squadra, staff) schedulata e distribuita via email/notification center con insight ML contestuali.  
> **Stato attuale:** gli endpoint PDF e le dashboard Next.js sono pronti; export CSV e generazione report avvengono on-demand, mentre il scheduling automatico è in backlog.

### Panoramica dei Report

La sezione **Report** (`/report`) ti permette di generare report completi sulle performance del team, analizzare statistiche individuali e di squadra, e creare report PDF professionali automatici.

### Generare Report sulle Performance del Team

**Accesso ai Report:**

1. Dalla navbar, clicca su **"Report"**
2. Oppure naviga a: `http://localhost:3000/report`

**Tipi di Report Disponibili:**

#### **1. Report Squadra**

1. Clicca su **"Report Squadra"**
2. Seleziona:
   - **Squadra**: La squadra da analizzare
   - **Periodo**: Settimana, mese, stagione
   - **Tipo di Report**: 
     - Performance generale
     - Statistiche offensive
     - Statistiche difensive
     - Analisi tattica
3. Clicca su **"Genera Report"**
4. Il sistema genererà un PDF con:
   - Statistiche aggregate della squadra
   - Grafici e visualizzazioni
   - Confronti con periodi precedenti
   - Raccomandazioni

> 📸 **Screenshot Consigliato**: Form di generazione report squadra

#### **2. Report Giocatore**

1. Clicca su **"Report Giocatore"**
2. Seleziona:
   - **Giocatore**: Il giocatore da analizzare
   - **Periodo**: Periodo di riferimento
   - **Metriche**: Quali metriche includere
3. Genera il report

**Contenuto del Report:**
- Statistiche individuali complete
- Trend delle performance nel tempo
- Confronto con la media della squadra
- Aree di miglioramento
- Raccomandazioni personalizzate

> 📸 **Screenshot Consigliato**: Report giocatore PDF con grafici

#### **3. Report Staff Weekly**

1. Clicca su **"Report Staff Weekly"**
2. Seleziona la settimana di riferimento
3. Genera il report

**Contenuto:**
- Riepilogo settimanale delle attività
- Performance della squadra
- Eventi importanti
- Prossimi impegni
- Note per lo staff

> 📸 **Screenshot Consigliato**: Report staff settimanale

### Analisi delle Statistiche Individuali

**Dashboard Giocatore:**

1. Vai a **Giocatori** → Seleziona un giocatore
2. Clicca su **"Dashboard"** o naviga a `/players/[id]/dashboard`

**Tab Disponibili:**

#### **Tab Overview**

Visualizza:
- **KPI Principali**: 
  - Carico di allenamento medio
  - Performance media
  - Disponibilità (% partite giocate)
- **Data Completeness**: Qualità dei dati inseriti
- **Alert**: Avvisi su rischi o anomalie

> 📸 **Screenshot Consigliato**: Tab Overview con KPI

#### **Tab Wellness**

Visualizza grafici temporali di:
- **Qualità del sonno**: Trend nel tempo
- **Fatica**: Livelli di fatica giornalieri
- **Umore**: Variazioni dell'umore
- **Recupero**: Tempi di recupero

**Filtri:**
- Raggruppamento: Giorno, Settimana, Mese
- Periodo: Seleziona date di inizio e fine

> 📸 **Screenshot Consigliato**: Grafici wellness con trend

#### **Tab Training**

Visualizza:
- **Carico di Allenamento (sRPE)**: Session-RPE nel tempo
- **ACWR (Acute:Chronic Workload Ratio)**: 
  - Verde: Carico ottimale
  - Giallo: Attenzione
  - Rosso: Rischio sovraccarico
- **Distanza Totale**: Chilometri percorsi
- **Intensità Media**: RPE medio

**Alert ACWR:**
- Il sistema avvisa automaticamente quando l'ACWR supera soglie di sicurezza

> 📸 **Screenshot Consigliato**: Grafico ACWR con zone di rischio evidenziate

#### **Tab Matches**

Visualizza:
- **Performance nelle Partite**: Statistiche per partita
- **Trend**: Miglioramento o peggioramento nel tempo
- **Confronti**: Confronto con altre partite

> 📸 **Screenshot Consigliato**: Tab Matches con statistiche partite

#### **Tab Progress**

Visualizza metriche di progresso:
- **Metriche Fisiche**: Trend di peso, forza, velocità
- **Metriche Tecniche**: Miglioramento passaggi, tiri
- **Metriche Tattiche**: Evoluzione posizionamento, decision-making

> 📸 **Screenshot Consigliato**: Grafici di progresso multi-metrica

### Analisi delle Statistiche di Squadra

**Dashboard Squadra:**

1. Vai a **Squadre** → Seleziona una squadra
2. Clicca su **"Statistiche"** o **"Dashboard"**

**Statistiche Disponibili:**

#### **Statistiche Generali**

- **Partite Giocate**: Totale partite nel periodo
- **Vittorie/Pareggi/Sconfitte**: Record della squadra
- **Gol Fatti/Subiti**: Media gol per partita
- **Possesso Palla Medio**: % possesso medio

#### **Statistiche Offensive**

- **Tiri per Partita**: Media tiri
- **Precisione Tiri**: % tiri in porta
- **xG Medio**: Expected Goals medio
- **Passaggi Chiave**: Assist e passaggi decisivi

#### **Statistiche Difensive**

- **Tackle**: Media tackle per partita
- **Intercetti**: Media intercetti
- **Gol Subiti**: Media gol subiti
- **Pulizia**: % partite senza gol subiti

#### **Grafici e Visualizzazioni**

- **Trend Temporali**: Performance nel tempo
- **Confronti**: Confronto con altre squadre o periodi
- **Heatmap**: Zone del campo più utilizzate
- **Formazioni**: Formazioni più utilizzate

> 📸 **Screenshot Consigliato**: Dashboard squadra con tutte le statistiche

### Esportare e Condividere Report

**Esportare Report:**

1. Dopo aver generato un report, clicca su **"Scarica PDF"**
2. Il file PDF verrà scaricato sul tuo computer
3. Puoi anche cliccare su **"Invia via Email"** per inviare il report direttamente

**Condividere Report:**

1. Clicca su **"Condividi"**
2. Seleziona il metodo di condivisione:
   - Link condivisibile
   - Email
   - Esporta come immagine
3. Invia il report ai destinatari

**Programmare Report Automatici:**

1. Vai a **"Impostazioni Report"**
2. Configura report ricorrenti:
   - Frequenza: Settimanale, Mensile
   - Destinatari: Email degli staff
   - Tipo di Report: Squadra, Giocatore, Staff
3. Salva la configurazione
4. I report verranno generati e inviati automaticamente

> 📸 **Screenshot Consigliato**: Configurazione report automatici

### Esempio Pratico: Analizzare le Performance

**Scenario**: Analizzare le performance della U17 nell'ultimo mese

1. **Accedere ai Report**: Vai a Report → Report Squadra
2. **Selezionare Parametri**:
   - Squadra: U17 Aurora
   - Periodo: Ultimo mese
   - Tipo: Performance generale
3. **Generare Report**: Clicca su "Genera Report"
4. **Analizzare i Risultati**:
   - Vittorie: 4 su 5 partite (80%)
   - Gol fatti: 12 (media 2.4 per partita)
   - Gol subiti: 5 (media 1.0 per partita)
   - Possesso palla: 58% medio
5. **Identificare Aree di Miglioramento**:
   - Precisione tiri: 45% (da migliorare)
   - Transizioni difensive: Lente
6. **Creare Piano d'Azione**: Basato sui risultati del report

---

## 9. Strumenti Aggiuntivi

> **Come è pensata:** ecosistema di tool (staff, comunicazioni, integrazioni, privacy) completamente orchestrato con automazioni e notifiche.  
> **Stato attuale:** esistono calendario condiviso, gestione staff/ruoli, note, import/export dati e primi hook privacy; molte automazioni (notifiche push, SMS, quality gate avanzati) sono documentate ma ancora manuali.

### Gestione Risorse

#### **Calendario Condiviso**

**Accesso:**
- Dalla navbar, cerca **"Calendario"** (se disponibile)
- Oppure dalla pagina Sessioni, usa la vista calendario

**Funzionalità:**
- Visualizza tutte le sessioni, partite e eventi in formato calendario
- Filtra per squadra, tipo di evento, periodo
- Esporta calendario (iCal, Google Calendar)
- Condividi calendario con il team

**Utilizzo:**
1. Vai a **Sessioni** → Vista **"Calendario"**
2. Visualizza il mese corrente con tutti gli eventi
3. Clicca su un evento per vedere i dettagli
4. Usa i filtri per vedere solo eventi specifici

> 📸 **Screenshot Consigliato**: Vista calendario con eventi evidenziati

#### **Gestione Staff**

**Aggiungere Membri dello Staff:**

1. Vai a **"Staff"** o **"Utenti"** (se disponibile)
2. Clicca su **"+ Nuovo Membro Staff"**
3. Compila i campi:
   - Nome e cognome
   - Email
   - Ruolo: Allenatore, Preparatore, Medico, etc.
   - Permessi: Cosa può fare nella piattaforma
4. Salva

**Assegnare Ruoli:**

La piattaforma supporta **8 ruoli** con permessi granulari:
- **Admin**: Accesso completo
- **Coach**: Gestione allenamenti e partite
- **Physio**: Accesso dati medici e wellness
- **Analyst**: Accesso analisi e report
- **Player**: Visualizzazione dati personali
- E altri...

> 📸 **Screenshot Consigliato**: Gestione staff con ruoli assegnati

### Comunicazione tra Membri del Team

#### **Sistema di Notifiche**

La piattaforma invia notifiche automatiche per:
- Nuove sessioni programmate
- Report generati
- Alert di rischio (ACWR alto, infortuni)
- Aggiornamenti importanti

**Gestire le Notifiche:**

1. Vai a **"Impostazioni"** → **"Notifiche"**
2. Seleziona quali notifiche ricevere:
   - Email
   - Notifiche in-app
   - SMS (se configurato)
3. Salva le preferenze

#### **Note e Commenti**

**Aggiungere Note a Sessioni:**

1. Apri una sessione
2. Vai alla sezione **"Note"**
3. Aggiungi note o commenti
4. Tagga altri membri dello staff (se supportato)
5. Salva

**Note Condivise:**

- Le note sono visibili a tutti i membri autorizzati
- Puoi aggiungere note a giocatori, sessioni, partite
- Le note possono includere file allegati

> 📸 **Screenshot Consigliato**: Sezione note con commenti

### Integrazione Sensori e Dati Esterni

#### **Sensori GPS/IMU/BLE**

**Importare Dati da Sensori:**

1. Vai a **"Dati"** → **"Import Sensori"**
2. Seleziona il metodo di import:
   - **REST API**: Endpoint per invio dati automatico
   - **Webhook**: Configura webhook per ricevere dati
   - **CSV Import**: Carica file CSV con dati sensori
3. Mappa i campi del file alle metriche della piattaforma
4. Importa i dati

**Formato Dati Supportato:**

- **GPS**: Coordinate, velocità, distanza
- **IMU**: Accelerazione, giroscopio
- **BLE**: Frequenza cardiaca, altri dati biometrici

> 📸 **Screenshot Consigliato**: Form di import dati sensori

#### **Import/Export Dati**

**Esportare Dati:**

1. Vai a **"Dati"** → **"Esporta"**
2. Seleziona:
   - Tipo di dati: Giocatori, Sessioni, Partite, etc.
   - Formato: CSV, JSON, Excel
   - Periodo: Range di date
3. Clicca su **"Esporta"**
4. Scarica il file

**Importare Dati:**

1. Vai a **"Dati"** → **"Importa"**
2. Seleziona il file da importare
3. Mappa i campi
4. Verifica i dati
5. Importa

> 📸 **Screenshot Consigliato**: Form di import/export dati

### Machine Learning Predittivo

#### **Accesso alle Previsioni ML**

1. Dalla navbar, clicca su **"ML Predittivo"**
2. Oppure naviga a: `http://localhost:3000/ml-predictive`

**Funzionalità Disponibili:**

#### **Previsioni Performance**

1. Seleziona un giocatore
2. Clicca su **"Prevedi Performance"**
3. Il sistema mostrerà:
   - Performance attesa (0-100)
   - Rischio sovraccarico (low/med/high)
   - Spiegazione delle previsioni (explainability)
   - Raccomandazioni

**Explainability:**

Il sistema spiega perché ha fatto quella previsione:
- "Performance attesa alta (85/100) perché:
  - Carico di allenamento ottimale (ACWR 1.2)
  - Wellness positivo (sonno 8/10, umore positivo)
  - Trend positivo nelle ultime 3 settimane"

> 📸 **Screenshot Consigliato**: Dashboard ML con previsioni e spiegazioni

#### **Monitoraggio Drift**

Il sistema monitora automaticamente:
- Cambiamenti nei dati nel tempo
- Degradazione delle performance del modello
- Alert quando il modello necessita riaddestramento

### GDPR e Privacy

#### **Gestione Consensi**

1. Vai a **"Privacy"** → **"Consensi"**
2. Visualizza i consensi di ogni giocatore:
   - Consenso trattamento dati
   - Consenso condivisione dati
   - Consenso benchmark anonimo
3. Gestisci i consensi

#### **Export Dati Personali**

1. Vai a **"Privacy"** → **"Export Dati"**
2. Seleziona un giocatore
3. Clicca su **"Esporta Dati Personali"**
4. Riceverai un file con tutti i dati del giocatore

#### **Audit Log**

Tutte le azioni importanti sono registrate:
- Chi ha modificato cosa
- Quando è stata fatta la modifica
- Dettagli dell'operazione

Accesso: **"Privacy"** → **"Audit Log"**

> 📸 **Screenshot Consigliato**: Audit log con registrazioni

---

## 10. Domande Frequenti (FAQ)

> **Come è pensata:** una knowledge base viva che si auto-aggiorna dai log d'uso e dalle conversazioni di supporto.  
> **Stato attuale:** la sezione raccoglie le domande più frequenti degli sprint correnti; aggiornarla manualmente quando emergono nuove casistiche aiuta ChatGPT a rispondere con contesto reale.

### Domande Generali

#### **Q: Come posso iniziare a usare la piattaforma?**

**R:** Dopo la registrazione e il login:
1. Crea la tua prima squadra nella sezione "Squadre"
2. Aggiungi i giocatori nella sezione "Giocatori"
3. Crea la tua prima sessione di allenamento
4. Esplora le altre funzionalità gradualmente

#### **Q: La piattaforma funziona su mobile?**

**R:** Sì! La piattaforma è **mobile-first** e ottimizzata per dispositivi mobili. Puoi accedere da smartphone e tablet per inserire dati rapidamente durante gli allenamenti.

#### **Q: Quanti giocatori posso gestire?**

**R:** Non ci sono limiti al numero di giocatori. La piattaforma supporta organizzazioni di qualsiasi dimensione, da piccoli club a grandi società.

#### **Q: I miei dati sono sicuri?**

**R:** Sì. La piattaforma è **GDPR compliant** con:
- Isolamento dati multi-tenant
- Crittografia dei dati sensibili
- Audit log completo
- Consensi gestiti correttamente

### Domande su Giocatori e Squadre

#### **Q: Posso assegnare un giocatore a più squadre?**

**R:** Attualmente ogni giocatore può essere assegnato a una squadra alla volta. Se un giocatore gioca in più squadre, puoi cambiare l'assegnazione quando necessario.

#### **Q: Come elimino una squadra che ha giocatori associati?**

**R:** Non puoi eliminare direttamente una squadra con giocatori. Prima:
1. Vai alla sezione Giocatori
2. Riassegna i giocatori ad altre squadre
3. Poi elimina la squadra vuota

#### **Q: Posso importare giocatori da un file Excel?**

**R:** Sì! Vai a **"Dati"** → **"Importa"** e seleziona il file Excel con i dati dei giocatori. Assicurati che il formato corrisponda ai campi richiesti.

### Domande su Sessioni e Allenamenti

#### **Q: Quante metriche devo inserire per ogni sessione?**

**R:** Puoi inserire tutte le metriche disponibili o solo quelle che hai a disposizione. Il sistema funziona anche con dati parziali. Più dati inserisci, più accurate saranno le analisi.

#### **Q: Cosa significa ACWR?**

**R:** **ACWR** (Acute:Chronic Workload Ratio) è il rapporto tra il carico acuto (ultima settimana) e il carico cronico (ultime 4 settimane). Valori tra 0.8-1.3 sono ottimali. Valori >1.5 indicano rischio di sovraccarico.

#### **Q: Come interpreto gli alert di rischio?**

**R:** 
- 🟢 **Verde**: Tutto ok, carico ottimale
- 🟡 **Giallo**: Attenzione, monitora il giocatore
- 🔴 **Rosso**: Rischio alto, considera ridurre il carico

### Domande su Report e Statistiche

#### **Q: Con che frequenza vengono generati i report automatici?**

**R:** Puoi configurare report settimanali o mensili. Vai a **"Impostazioni Report"** per configurare la frequenza e i destinatari.

#### **Q: Posso personalizzare i report?**

**R:** Sì, quando generi un report puoi selezionare:
- Quali metriche includere
- Periodo di riferimento
- Tipo di visualizzazioni
- Formato (PDF, Excel, etc.)

#### **Q: I report includono confronti con altri club?**

**R:** Solo se hai attivato il **benchmark anonimo** (opt-in). I dati sono anonimizzati e aggregati per confronti statistici.

### Domande Tecniche

#### **Q: Come posso integrare i dati GPS dei miei sensori?**

**R:** Hai tre opzioni:
1. **REST API**: Invia dati via API POST
2. **Webhook**: Configura un webhook per ricevere dati automaticamente
3. **CSV Import**: Carica file CSV periodicamente

Consulta la documentazione API: `http://localhost:8101/docs`

#### **Q: Il sistema ML funziona senza GPU?**

**R:** Sì! La piattaforma è ottimizzata per funzionare su CPU. La GPU è opzionale e migliora le performance per analisi video complesse.

#### **Q: Come posso accedere all'API?**

**R:** 
1. Vai a `http://localhost:8101/docs` per la documentazione interattiva
2. Fai login per ottenere un token JWT
3. Usa il token nelle richieste API (header `Authorization: Bearer <token>`)

### Domande su Video Analysis

#### **Q: Quali formati video sono supportati?**

**R:** I formati più comuni: MP4, AVI, MOV. Il sistema convertirà automaticamente se necessario.

#### **Q: Quanto tempo ci vuole per processare un video?**

**R:** Dipende dalla lunghezza del video e dalla complessità. Un video di 90 minuti può richiedere 10-30 minuti di processing.

#### **Q: Posso analizzare video di partite avversarie?**

**R:** Sì! Carica qualsiasi video e il sistema lo analizzerà. Puoi creare note di scouting direttamente nella piattaforma.

### Assistenza Tecnica

#### **Q: Come ottengo assistenza?**

**R:** 
1. **Documentazione**: Consulta questa guida e la documentazione API
2. **FAQ**: Controlla questa sezione FAQ
3. **Supporto**: Contatta il supporto tecnico tramite email o ticket system (se disponibile)

#### **Q: Dove trovo la documentazione completa dell'API?**

**R:** Vai a `http://localhost:8101/docs` per la documentazione interattiva Swagger/OpenAPI completa.

#### **Q: Come segnalo un bug?**

**R:** 
1. Vai a **"Supporto"** → **"Segnala Bug"**
2. Descrivi il problema in dettaglio
3. Includi screenshot se possibile
4. Invia la segnalazione

### Domande su Privacy e GDPR

#### **Q: Come gestisco i consensi dei giocatori?**

**R:** Vai a **"Privacy"** → **"Consensi"** per visualizzare e gestire tutti i consensi. Puoi esportare i consensi per audit.

#### **Q: Un giocatore può richiedere l'eliminazione dei suoi dati?**

**R:** Sì, è un diritto GDPR. Vai a **"Privacy"** → **"Elimina Dati"** e segui la procedura. I dati verranno eliminati o pseudonimizzati secondo le normative.

#### **Q: I dati sono condivisi con altri club?**

**R:** Solo se attivi il **benchmark anonimo** (opt-in). I dati sono completamente anonimizzati e aggregati. Non vengono mai condivisi dati identificabili.

---

## 📞 Contatti e Supporto

Per ulteriore assistenza o domande non coperte da questa guida:

- 📚 **Documentazione API**: `http://localhost:8101/docs`
- 📧 **Supporto Email**: [Inserisci email supporto]
- 🌐 **Sito Web**: [Inserisci URL sito]

---

## 📝 Note Finali

Questa guida è stata creata per aiutarti a utilizzare al meglio la **Football Club Platform**. La piattaforma è in continua evoluzione, quindi alcune funzionalità potrebbero essere aggiunte o modificate nel tempo.

**Suggerimenti Finali:**

- ✅ Inizia con le funzionalità base (giocatori, squadre, sessioni)
- ✅ Esplora gradualmente le funzionalità avanzate
- ✅ Usa i report per prendere decisioni basate sui dati
- ✅ Monitora regolarmente gli alert di rischio
- ✅ Consulta la documentazione API per integrazioni avanzate

**Buon lavoro con la Football Club Platform! ⚽**

---

*Ultima revisione: 2025*  
*Versione Guida: 1.0*

