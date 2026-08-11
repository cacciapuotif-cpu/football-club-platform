# NextGoal 2.0 — Fase 4

## Loop WhatsApp

La pagina Questionari legge esclusivamente
`GET /api/v1/questionnaires/dispatch-summary?team_id=...&window=7d`. Mostra i
sei campi pubblici `sent`, `delivered`, `opted_out`, `failed`, `responded` e
`response_rate`; non legge né riceve telefoni o righe raw. Il tasso è quello
del producer, già deduplicato per target `athlete × questionnaire × giorno`, e
viene soltanto formattato come percentuale. Sessioni e retry distinti nello
stesso giorno non moltiplicano il denominatore.

Se `response_rate` è null e tutti i conteggi di invio sono zero, la UI mostra
“nessun invio ancora”. Non costruisce uno zero percentuale. `delivered=null`
resta “non disponibile”.

## Sezione Insights unica

La root applicativa è la sezione `Insights` e contiene:

- feed `Da notare`, unica superficie primaria per alert e consigli ammessi dal
  gate;
- readiness individuale e forecast con la semantica onesta della Fase 1;
- assistente ancorato ai tre contratti validati;
- link di drill-down agli strumenti operativi per risolvere alert e consultare
  confronti/raccomandazioni, così le funzioni non vengono eliminate.

La vecchia rotta `/ml-predictive` porta alla vista readiness della sezione. Le
voci Alerts, Consigli e ML non competono più nella navigazione primaria. La
navigazione restante è raccolta in gruppi espandibili Squadra, Attività, Dati
e report.

## Invarianti assistente

- nessun LLM libero e nessun completamento esterno;
- prompt usato solo per scegliere uno scope fisso;
- nessun claim di rischio/infortunio, probabilità nuda, diagnosi o causalità;
- forecast esposto soltanto se `status=validated` e con caveat d'incertezza;
- card ripetute solo dal feed gated e sottoposte a un secondo guard lessicale;
- le headline upstream non vengono mai riecheggiate dall'assistente: la risposta
  espone soltanto il conteggio delle card ammesse e rimanda alla vista validata;
- assenza, mismatch identità o contratto non valido: `Nessun dato.`.
