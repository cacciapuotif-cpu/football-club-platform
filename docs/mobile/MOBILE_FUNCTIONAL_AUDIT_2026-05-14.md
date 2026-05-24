# NextGoal Mobile - Functional Audit 2026-05-14

## Obiettivo

Allineare la app mobile ai moduli reali della piattaforma web, evitando:

- home demo non coerente
- testi misti italiano/inglese
- assenza di slot visibili per moduli esistenti sul web
- percezione di prodotto incompleto o arbitrario

## Moduli web rilevati

Dalla struttura reale del frontend web risultano presenti questi moduli principali:

1. Dashboard
2. Giocatori
3. Sessioni
4. Wellness
5. Squadre
6. Alert
7. Questionari
8. Report
9. Video Analysis
10. ML Predittivo
11. Data Hub
12. Sync Monitoring

## Gap osservato nel mobile precedente

La build mobile precedente esponeva solo:

- dashboard MVP
- players
- check-in
- alerts
- profile

Problemi principali:

- nomenclatura non coerente con la piattaforma
- testi in inglese
- moduli web fondamentali invisibili
- dashboard mobile percepita come demo e non come hub operativo

## Nuova struttura mobile decisa

### Tab bar

1. Home
2. Giocatori
3. Wellness
4. Alert
5. Piattaforma

### Home

La Home mobile diventa un centro operativo con:

- KPI sintetici
- azioni rapide
- griglia moduli piattaforma
- punti di attenzione
- giocatori focus

### Strategia moduli

- moduli gia coperti da mobile: `native`
- moduli non ancora portati: `slot`

Questo evita che i moduli web spariscano dal mobile.

## Mappa moduli mobile

### Native

- Giocatori
- Wellness
- Alert

### Slot navigabili

- Sessioni
- Squadre
- Questionari
- Report
- Video Analysis
- ML Predittivo
- Data Hub
- Sync Monitoring

## Decisioni UX

- lingua primaria italiana
- mobile come hub operativo staff, non replica compressa del desktop
- moduli mancanti comunque visibili nell'app
- esplicitare lo stato di porting invece di nasconderlo

## Prossimi passi

1. portare `Squadre` a schermata nativa mobile
2. portare `Sessioni` a schermata nativa mobile
3. portare `Questionari` con inbox assegnazioni reali
4. ridefinire `Wellness` in chiave staff + atleta se necessario
5. trasformare progressivamente gli slot rimanenti in superfici native
