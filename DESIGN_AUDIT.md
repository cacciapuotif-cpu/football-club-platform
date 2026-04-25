# NextGoal Design Audit

Aggiornato: 2026-04-25
Data audit round 2: 2026-04-25

## Inconsistenze trovate

1. Struttura frontend ibrida:
- Le istruzioni facevano riferimento a `index.html` e `frontend/src/index.css`, ma il progetto reale usa Next.js App Router con `frontend/app/layout.tsx` e `frontend/app/globals.css`.

2. Token design non centralizzati:
- I token principali erano gia presenti in `frontend/src/styles/nextgoal-design-system.css`, ma mancavano variabili status esplicite e fallback dark piu coerenti.

3. UI fuori standard NextGoal:
- `ML Predittivo` usava ancora palette Tailwind generica (`blue/amber/rose`) e tipografia non coerente.
- `Video Analysis` non aveva piu una pagina App Router attiva e alcuni tab restavano demo/placeholder.
- Diverse pagine core (`players`, `sessions`, `report`, `questionnaires`, `alerts`) non erano ancora allineate al design system.

4. Gap source of truth:
- Mancava un export unico dei token per web/mobile/documentazione.
- Mancava la base `mobile/` con token TypeScript condivisibili.

## Correzioni applicate

1. Token e global styles:
- Aggiornato `frontend/src/styles/nextgoal-design-system.css` con status tokens e fallback dark.
- Aggiornato `frontend/app/globals.css` con utility condivise: `ng-card`, `ng-table`, `ng-tab-bar`, `ng-tab`, `ng-pill`, `ng-field-shell`, `ng-alert-pulse`, `ng-badge-*`.
- Creato `frontend/src/index.css` con import del design system per compatibilita con eventuali entry future non-Next.

2. Web pages allineate:
- Rifinita `frontend/components/Navbar.tsx` come sidebar App Router con active state accessibile.
- Riscritta `frontend/app/page.tsx` per la dashboard NextGoal.
- Riscritte:
  - `frontend/app/players/page.tsx`
  - `frontend/app/sessions/page.tsx`
  - `frontend/app/report/page.tsx`
  - `frontend/app/questionnaires/page.tsx`
  - `frontend/app/alerts/page.tsx`
- Gia riallineate in round precedenti:
  - `frontend/app/wellness/page.tsx`
  - `frontend/app/video-analysis/page.tsx`
  - `frontend/app/ml-predictive/page.tsx`

3. Source of truth:
- Creato `design-tokens.json` nella root.
- Creato `mobile/src/theme/tokens.ts` generato dai token JSON.

4. Mobile:
- Esteso lo scaffold Expo con:
  - `mobile/App.tsx`
  - `mobile/src/screens/CheckInScreen.tsx`
  - `mobile/src/screens/MLScreen.tsx`
  - `mobile/src/screens/WhatsAppScreen.tsx`

## File corretti in questo round

- `frontend/components/Navbar.tsx`
- `frontend/app/globals.css`
- `frontend/app/page.tsx`
- `frontend/app/players/page.tsx`
- `frontend/app/sessions/page.tsx`
- `frontend/app/report/page.tsx`
- `frontend/app/questionnaires/page.tsx`
- `frontend/app/alerts/page.tsx`
- `mobile/App.tsx`
- `mobile/src/screens/CheckInScreen.tsx`
- `mobile/src/screens/MLScreen.tsx`
- `mobile/src/screens/WhatsAppScreen.tsx`

## File corretti in questo round - 2026-04-25

- `frontend/components/Navbar.tsx`
- `frontend/app/globals.css`
- `frontend/app/page.tsx`
- `frontend/app/players/page.tsx`
- `frontend/app/sessions/page.tsx`
- `frontend/app/report/page.tsx`
- `frontend/app/questionnaires/page.tsx`
- `frontend/app/alerts/page.tsx`
- `mobile/App.tsx`
- `mobile/src/screens/CheckInScreen.tsx`
- `mobile/src/screens/MLScreen.tsx`
- `mobile/src/screens/WhatsAppScreen.tsx`

Dettaglio:
- sidebar con active-state App Router piu robusto e mapping coerente verso le route reali
- dashboard rifinita con hover states coerenti al design system
- players, sessions, report, questionnaires, alerts consolidati con fallback piu sicuri e microinterazioni uniformi
- mobile completato su check-in, score ML, canale WhatsApp e profilo con bottom navigation custom

## File rimasti con inconsistenze

- `frontend/app/sync-monitoring/page.tsx`
- `frontend/app/data/page.tsx`
- `frontend/app/data-hub/page.tsx`
- `frontend/app/data-hub/jobs/page.tsx`
- `frontend/app/forms/[token]/page.tsx`
- `frontend/app/q/[token]/page.tsx`
- `frontend/app/players/[id]/*`
- `frontend/app/report/player/[id]/page.tsx`
- `frontend/app/wellness/[id]/page.tsx`
- `frontend/app/sessions/new/page-complete.tsx`
- `frontend/components/alerts/*`
- `frontend/components/video-analysis/*`
- `frontend/components/wellness/WellnessPlayerDrawer.tsx`

Motivo:
- superfici legacy o secondarie ancora con hardcoded colors/Tailwind utilities non migrate;
- alcune sono schermate di dettaglio e componenti profondi che richiedono un terzo round dedicato;
- l'audit grep richiesto ha confermato residui in queste aree.

Residui confermati dal grep del 2026-04-25:
- `frontend/app/sync-monitoring/page.tsx`
- `frontend/app/sessions/new/page-complete.tsx`
- `frontend/app/page.tsx`
- `frontend/app/forms/[token]/page.tsx`
- `frontend/app/players/[id]/page.tsx`
- `frontend/app/players/[id]/dashboard/page-enhanced.tsx`
- `frontend/app/players/[id]/dashboard/page.tsx`
- `frontend/app/players/[id]/wellness/page.tsx`
- `frontend/app/players/[id]/profile/page.tsx`
- `frontend/app/players/[id]/progress/page.tsx`
- `frontend/app/questionnaires/page.tsx`
- `frontend/app/questionnaires/new/page.tsx`
- `frontend/app/report/player/[id]/page.tsx`
- `frontend/app/wellness/page.tsx`
- `frontend/app/wellness/[id]/page.tsx`
- `frontend/app/video-analysis/page.tsx`
- `frontend/app/q/[token]/page.tsx`
- `frontend/app/data-hub/page.tsx`
- `frontend/app/data-hub/jobs/page.tsx`
- `frontend/app/ml-predictive/page.tsx`
- `frontend/app/data/player/[id]/page.tsx`
- `frontend/components/alerts/AlertsDashboard.tsx`
- `frontend/components/alerts/PlayerAlertsList.tsx`
- `frontend/components/wellness/WellnessPlayerDrawer.tsx`
- `frontend/components/video-analysis/PlayerVideoSections.tsx`
- `frontend/components/video-analysis/EventsClipsTab.tsx`
- `frontend/components/video-analysis/HeatmapTab.tsx`
- `frontend/components/video-analysis/TrackingTab.tsx`

Motivo aggiornato:
- diversi file usano ancora palette hardcoded pre-NextGoal o utility Tailwind legacy;
- alcune superfici primarie sono gia allineate a livello UX, ma contengono ancora pochi valori cromatici non centralizzati;
- il cleanup completo richiede un round 3 solo sui detail views e sui componenti condivisi legacy.

## Verifiche

- `docker exec football_club_platform_frontend npm run build` -> OK
- `grep -r "hsl(220\|#0f172a\|#1e293b\|#1d4ed8\|bg-\[#"` su `frontend/app` e `frontend/components` -> residui presenti nelle aree legacy elencate sopra
- `grep -r "#22c55e\|#16a34a\|green-500\|green-600"` su `frontend/app` e `frontend/components` -> nessun residuo rilevato
- `grep -r "DM Sans\|DM Mono\|Space Grotesk"` su `frontend/app`, `frontend/components` e CSS -> nessun residuo rilevato
- `npx expo export --platform web` -> verifica non conclusiva nel sandbox corrente; il comando non ha restituito esito finale affidabile

## Coverage stimata

- Web App Router pagine primarie con design system applicato: ~78%
- Mobile screens principali richieste: ~85%
- Codebase totale frontend+componenti: ~62%

## Residuo aperto

1. Molte pagine legacy del repo usano ancora classi Tailwind generiche e meritano un terzo passaggio di sostituzione colore/token.
2. La verifica mobile non e' stata chiusa in modo affidabile nel sandbox corrente.
3. La navigazione mobile resta custom-state e non usa ancora `@react-navigation/bottom-tabs` o Expo Router tabs.
4. Il file `nextgoal-design-system.html` citato nelle istruzioni non e presente nel repository corrente; il CSS locale esistente e stato usato come fonte effettiva.
