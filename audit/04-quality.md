# Fase 4 - Qualita e debito tecnico

Data audit: 2026-07-05.

Scope: `backend/app`, `frontend/app`, `frontend/components`, `frontend/lib`, `mobile`.

## Comandi eseguiti

```bash
grep -R -nI --exclude-dir=node_modules --exclude-dir=.venv --exclude-dir=.next --exclude-dir=htmlcov --exclude-dir=__pycache__ --exclude-dir=.pytest_cache --exclude-dir=.expo -E "TODO|FIXME|HACK|XXX" backend/app frontend/app frontend/components frontend/lib mobile 2>/dev/null
```

Risultato: 17 occorrenze.

```bash
grep -R -nI --exclude-dir=node_modules --exclude-dir=.venv --exclude-dir=.next --exclude-dir=htmlcov --exclude-dir=__pycache__ --exclude-dir=.pytest_cache --exclude-dir=.expo -E "console\.log|console\.info|console\.error|print\(" backend/app frontend/app frontend/components frontend/lib mobile 2>/dev/null
```

Risultato: 65 occorrenze.

```bash
grep -R -nI --exclude-dir=node_modules --exclude-dir=.next --exclude-dir=.expo -E "(: any|as any|any\[\]|Record<string, any>)" frontend/app frontend/components frontend/lib mobile 2>/dev/null
```

Risultato: 32 occorrenze.

```bash
grep -R -nI --exclude-dir=node_modules --exclude-dir=.next -E "#[0-9a-fA-F]{3,8}|style=\{\{|bg-(blue|red|green|gray|white|amber|yellow|purple|violet|slate)|text-(blue|red|green|gray|white|amber|yellow|purple|violet|slate)|border-(blue|red|green|gray|amber|yellow|purple|violet|slate)" frontend/app frontend/components frontend/lib 2>/dev/null
```

Risultato: 2.528 occorrenze.

## Executive verdict qualita

| Area | Stato | Evidenza |
|---|---:|---|
| Debito esplicito TODO | HIGH | GDPR incompleto in `backend/app/services/gdpr.py:75`; ML performance/risk non implementato in `backend/app/services/readiness_calculator.py:323` e `backend/app/services/readiness_calculator.py:324`; feature engineering ML rimandato in `backend/app/ml/core/feature_engine.py:172`, `backend/app/ml/core/feature_engine.py:177`, `backend/app/ml/core/feature_engine.py:182`, `backend/app/ml/core/feature_engine.py:187`, `backend/app/ml/core/feature_engine.py:192`, `backend/app/ml/core/feature_engine.py:197`. |
| Debug/log non governati | MEDIUM | `print()` in endpoint player sync in `backend/app/routers/players.py:64` e `backend/app/routers/players.py:164`; diagnostic console in wellness API frontend in `frontend/lib/api/wellness.ts:36`, `frontend/lib/api/wellness.ts:37`, `frontend/lib/api/wellness.ts:63`, `frontend/lib/api/wellness.ts:64`. |
| Design system | HIGH | Grep stili legacy/hardcoded: 2.528 occorrenze. Esempi: `frontend/app/sync-monitoring/page.tsx:47`, `frontend/app/sync-monitoring/page.tsx:135`, `frontend/app/sessions/[id]/page.tsx:180`, `frontend/components/video-analysis/TrackingTab.tsx:18`. |
| Type safety | MEDIUM | `strict` e abilitato in frontend `frontend/tsconfig.json:7` e mobile `mobile/tsconfig.json:3`, ma ci sono 32 `any`/cast ampi, e il mobile non compila per errori TypeScript gia registrati in `audit/02-funzionale.md`. |
| Error handling | MEDIUM | Backend ha handler globale, ma in DEBUG restituisce `str(exc)` al client in `backend/app/main.py:397`-`backend/app/main.py:404`; frontend ha stati loading/error in molte pagine, ma alcuni componenti degradano silenziosamente a OK, es. `frontend/components/alerts/PlayerStatusBadge.tsx:52`-`frontend/components/alerts/PlayerStatusBadge.tsx:54`. |
| Dead/legacy code | HIGH | Esistono pagine alternative non route attive come `frontend/app/sessions/new/page-complete.tsx:1` e `frontend/app/players/[id]/dashboard/page-enhanced.tsx:1`; backup TSX ancora nel tree in `frontend/app/wellness/page.tsx.backup:64`. |

## 1. TODO, FIXME, HACK, XXX

Totale grep: 17 occorrenze.

Finding principali:

- HIGH - GDPR export/delete incompleto: `backend/app/services/gdpr.py:75` contiene `# TODO: Add related data (sessions, wellness, injuries, etc.)`. Per una piattaforma con dati wellness/sanitari, questo significa che export/cancellazione non coprono tutti i dati sensibili.
- HIGH - ML readiness incompleto: `backend/app/services/readiness_calculator.py:323` imposta `"predicted_performance_today": None` con `# TODO: ML model`, e `backend/app/services/readiness_calculator.py:324` imposta `"injury_risk_probability": None` con `# TODO: ML model`.
- HIGH - feature engineering ML non reale: `backend/app/ml/core/feature_engine.py:172`, `backend/app/ml/core/feature_engine.py:177`, `backend/app/ml/core/feature_engine.py:182`, `backend/app/ml/core/feature_engine.py:187`, `backend/app/ml/core/feature_engine.py:192`, `backend/app/ml/core/feature_engine.py:197` dichiarano query/algoritmi ancora da implementare.
- MEDIUM - report non legato all'organizzazione reale: `backend/app/routers/reports.py:626` usa `organization_name="Organization"` con `# TODO: Get from organization`.
- MEDIUM - ingestion senza user audit reale: `backend/app/routers/data_ingestion.py:89` passa `user_id=None` con `# TODO: Get from auth when implemented`.
- MEDIUM - router futuri non montati: `backend/app/main.py:374` marca `# FUTURE ROUTERS (TODO)`, quindi la superficie API dichiarata e quella attiva non coincidono.

## 2. Debug print, console e logging sporco

Totale grep `console.*|print(`: 65 occorrenze.

Evidenze:

- `backend/app/routers/players.py:64` e `backend/app/routers/players.py:164` usano `print(f"Warning: Failed to sync player to athlete: {e}")` dentro request path backend. Questo bypassa log strutturati, livelli, correlazione request e redazione dati.
- `backend/app/ml/player_progress/train.py:268`, `backend/app/ml/player_progress/train.py:312`, `backend/app/ml/player_progress/train.py:319`, `backend/app/ml/player_progress/train.py:355`, `backend/app/ml/player_progress/train.py:364` usano `print()` per training/validazione.
- `backend/app/ml/player_progress/seed_demo.py:514` stampa completamento seed demo. Accettabile in script, ma va separato dai path runtime.
- `frontend/lib/api/wellness.ts:36` e `frontend/lib/api/wellness.ts:63` marcano `// DIAGNOSTICS: Log API call`; `frontend/lib/api/wellness.ts:37`, `frontend/lib/api/wellness.ts:40`, `frontend/lib/api/wellness.ts:64`, `frontend/lib/api/wellness.ts:67` loggano chiamate e conteggi in console.
- `frontend/app/players/[id]/dashboard/page.tsx:225`, `frontend/app/players/[id]/wellness/page.tsx:157`, `frontend/app/players/[id]/wellness/page.tsx:174`, `frontend/app/players/[id]/wellness/page.tsx:191`, `frontend/app/players/[id]/wellness/page.tsx:206`, `frontend/app/players/[id]/wellness/page.tsx:220` loggano errori applicativi lato browser.

Impatto: in produzione si rischiano log rumorosi, dati utente nei browser, debugging non centralizzato e assenza di trace request-to-error.

## 3. Duplicazione e copia-incolla

Duplicazione strutturale verificata:

- Token/localStorage ripetuto: `frontend/lib/http.ts:25`-`frontend/lib/http.ts:29` legge `access_token`; `frontend/lib/http.ts:52`-`frontend/lib/http.ts:64` legge/scrive/rimuove refresh e access token. La stessa scelta architetturale compare nel mobile web fallback in `mobile/src/lib/token-store.ts:16`-`mobile/src/lib/token-store.ts:29` e `mobile/src/lib/token-store.ts:44`-`mobile/src/lib/token-store.ts:47`.
- Stili alert duplicati invece di token design: `frontend/app/alerts/page.tsx:54`-`frontend/app/alerts/page.tsx:58` definisce colori manuali e `frontend/app/alerts/page.tsx:97`-`frontend/app/alerts/page.tsx:106` applica inline style.
- Video analysis UI placeholder duplicata come componenti statici: `frontend/components/video-analysis/TrackingTab.tsx:30`-`frontend/components/video-analysis/TrackingTab.tsx:45` hardcoda video/giocatori; `frontend/components/video-analysis/TrackingTab.tsx:60`-`frontend/components/video-analysis/TrackingTab.tsx:78` hardcoda metriche movimento.
- Form sessione "complete" e form sessione standard convivono: `frontend/app/sessions/new/page.tsx:1` e `frontend/app/sessions/new/page-complete.tsx:1`; la variante complete contiene decine di campi manuali in `frontend/app/sessions/new/page-complete.tsx:10`-`frontend/app/sessions/new/page-complete.tsx:78`.
- Pattern loading/error ripetuto in pagine: `frontend/app/sessions/page.tsx:31`-`frontend/app/sessions/page.tsx:50`, `frontend/app/players/page.tsx:68`-`frontend/app/players/page.tsx:86`, `frontend/app/players/[id]/page.tsx:177`-`frontend/app/players/[id]/page.tsx:230`.

## 4. Coerenza design system

Il design system esiste come CSS dedicato: `frontend/src/styles/nextgoal-design-system.css` e import globale in `frontend/app/globals.css` sono gia inventariati in `audit/01-inventario.md`.

Copertura reale: parziale. Il grep su `frontend/app`, `frontend/components`, `frontend/lib` trova 2.528 occorrenze di colori hex, inline style e classi Tailwind legacy.

Esempi critici:

- `frontend/app/sync-monitoring/page.tsx:47`-`frontend/app/sync-monitoring/page.tsx:49` definisce colori status con hex hardcoded; `frontend/app/sync-monitoring/page.tsx:135`-`frontend/app/sync-monitoring/page.tsx:146` usa inline style di layout e colori.
- `frontend/app/sessions/page.tsx:14`-`frontend/app/sessions/page.tsx:17` definisce accent hex per tipi sessione; `frontend/app/sessions/page.tsx:86` e `frontend/app/sessions/page.tsx:88` usano inline style sulla pagina.
- `frontend/app/sessions/[id]/page.tsx:180` usa `rounded-lg border border-red-200 bg-red-50`; `frontend/app/sessions/[id]/page.tsx:231` usa `rounded-lg border border-gray-200 bg-white`; `frontend/app/sessions/[id]/page.tsx:342` usa `rounded-lg border border-blue-100 bg-blue-50/50`.
- `frontend/app/alerts/page.tsx:54`-`frontend/app/alerts/page.tsx:58` hardcoda palette; `frontend/app/alerts/page.tsx:97`-`frontend/app/alerts/page.tsx:106` fa layout interamente inline.
- `frontend/components/video-analysis/TrackingTab.tsx:18`, `frontend/components/video-analysis/TrackingTab.tsx:60`, `frontend/components/video-analysis/TrackingTab.tsx:85`, `frontend/components/video-analysis/TrackingTab.tsx:94`, `frontend/components/video-analysis/TrackingTab.tsx:108` usano card Tailwind legacy invece di classi `ng-*`.
- `frontend/components/ml/MLPredictiveGuideModal.tsx:35` e `frontend/components/ml/MLPredictiveGuideModal.tsx:105` usano gradienti Tailwind legacy.

Conclusione: il claim "pagine refactorate col design system" e solo parzialmente vero. Molti file usano classi `ng-*`, ma convivono con inline style e Tailwind hardcoded.

## 5. Error handling

Backend:

- Esiste handler globale `@app.exception_handler(Exception)` in `backend/app/main.py:397`-`backend/app/main.py:404`.
- Rischio: se `settings.DEBUG` e true, il response body include `str(exc)` in `backend/app/main.py:403`, quindi stack/error internals possono essere esposti al client.
- Non e verificata una policy uniforme di error code/domain errors; molti endpoint sollevano direttamente `HTTPException` locale.

Frontend:

- Pattern buoni presenti: session list gestisce `loading` e `error` in `frontend/app/sessions/page.tsx:31`-`frontend/app/sessions/page.tsx:50` e renderizza error/loading in `frontend/app/sessions/page.tsx:186`-`frontend/app/sessions/page.tsx:198`.
- Pattern buoni presenti: player list gestisce `loading` e `error` in `frontend/app/players/page.tsx:68`-`frontend/app/players/page.tsx:86` e renderizza error/loading in `frontend/app/players/page.tsx:146`-`frontend/app/players/page.tsx:180`.
- Pattern pericoloso: `frontend/components/alerts/PlayerStatusBadge.tsx:52`-`frontend/components/alerts/PlayerStatusBadge.tsx:54` logga errore e imposta `setStatus('ok')`, quindi un errore di fetch viene visualizzato come stato sano.
- HTTP client centralizzato presente in `frontend/lib/http.ts:22`-`frontend/lib/http.ts:78`, ma mescolato a molte chiamate `fetch()` dirette in pagine e componenti, es. `frontend/app/sessions/[id]/edit/page.tsx:53`, `frontend/app/players/[id]/page.tsx:212`, `frontend/components/analytics/SquadTable.tsx:30`.

## 6. Type safety

Stato dichiarato:

- Frontend ha `strict: true` in `frontend/tsconfig.json:7`.
- Mobile ha `strict: true` in `mobile/tsconfig.json:3`.

Debito reale:

- Il comando `npx tsc --noEmit` sul mobile fallisce per `mobile/app/(tabs)/profile.tsx`, come documentato in `audit/02-funzionale.md`.
- Grep TypeScript: 32 occorrenze di `any`/cast ampi.
- Esempi: `frontend/app/forms/[token]/page.tsx:36`, `frontend/app/forms/[token]/page.tsx:82`, `frontend/app/players/[id]/dashboard/page-enhanced.tsx:50`, `frontend/app/players/[id]/dashboard/page-enhanced.tsx:51`, `frontend/app/players/[id]/dashboard/page.tsx:231`, `frontend/app/questionnaires/new/page.tsx:75`, `frontend/app/q/[token]/page.tsx:119`, `mobile/src/data/mock.ts:43`, `mobile/src/data/mock.ts:102`, `mobile/app/players/[id].tsx:73`.
- Frontend consente JS: `frontend/tsconfig.json:5` ha `allowJs: true`; `frontend/tsconfig.json:6` ha `skipLibCheck: true`. Questo riduce il valore di `strict`.

## 7. Dead code, legacy file e route sospette

Finding:

- `frontend/app/sessions/new/page-complete.tsx:1` e un file pagina alternativo con nome non-route standard per App Router; Next non lo monta come route `page.tsx`.
- `frontend/app/players/[id]/dashboard/page-enhanced.tsx:1` e un'altra pagina alternativa non route standard; coesiste con `frontend/app/players/[id]/dashboard/page.tsx:1`.
- `frontend/app/wellness/page.tsx.backup:64` e un backup TypeScript dentro il tree sorgente con cast `as any`; non dovrebbe stare nel repo applicativo.
- `frontend/components/video-analysis/TrackingTab.tsx:89` dichiara "Video Player (da implementare con libreria video)" e `frontend/components/video-analysis/TrackingTab.tsx:101` dichiara "Tracking Path Visualization (Canvas 2D)", quindi il componente e placeholder funzionale.
- `frontend/components/video-analysis/TrackingTab.tsx:108`-`frontend/components/video-analysis/TrackingTab.tsx:110` elenca "Prossimi sviluppi" per Video.js/Plyr, Canvas 2D e sync real-time.

NON VERIFICABILE: senza un tool statico tipo `ts-prune`, `depcheck` o build Next funzionante non posso affermare l'elenco completo dei file non importati. La build frontend non parte per dipendenze mancanti, come riportato in `audit/02-funzionale.md`.

## 8. Priorita di bonifica tecnica

1. P0 - Rimuovere TODO GDPR da export/delete: completare copertura dati collegati indicata in `backend/app/services/gdpr.py:75`.
2. P0 - Eliminare mock/placeholder video/ML dalle schermate vendibili: `frontend/components/video-analysis/TrackingTab.tsx:89` e `frontend/components/video-analysis/TrackingTab.tsx:101`.
3. P1 - Bloccare `console.*`/`print()` in CI: i casi runtime principali sono `backend/app/routers/players.py:64`, `backend/app/routers/players.py:164`, `frontend/lib/api/wellness.ts:37`, `frontend/lib/api/wellness.ts:64`.
4. P1 - Concludere migrazione design system: ridurre le 2.528 occorrenze legacy, iniziando da `frontend/app/sync-monitoring/page.tsx`, `frontend/app/sessions/[id]/page.tsx`, `frontend/app/alerts/page.tsx`, `frontend/components/video-analysis/TrackingTab.tsx`.
5. P1 - Rimuovere file backup/varianti non route: `frontend/app/wellness/page.tsx.backup`, `frontend/app/sessions/new/page-complete.tsx`, `frontend/app/players/[id]/dashboard/page-enhanced.tsx`.
6. P1 - Rendere `npx tsc --noEmit` obbligatorio su frontend e mobile; oggi mobile e rotto, come riportato in `audit/02-funzionale.md`.
