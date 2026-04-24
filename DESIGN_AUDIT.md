# NextGoal Design Audit

Aggiornato: 2026-04-24

## Inconsistenze trovate

1. Struttura frontend ibrida:
- Le istruzioni facevano riferimento a `index.html` e `frontend/src/index.css`, ma il progetto reale usa Next.js App Router con `frontend/app/layout.tsx` e `frontend/app/globals.css`.

2. Token design non centralizzati:
- I token principali erano gia presenti in `frontend/src/styles/nextgoal-design-system.css`, ma mancavano variabili status esplicite e fallback dark piu coerenti.

3. UI fuori standard NextGoal:
- `ML Predittivo` usava ancora palette Tailwind generica (`blue/amber/rose`) e tipografia non coerente.
- `Video Analysis` non aveva piu una pagina App Router attiva e alcuni tab restavano demo/placeholder.
- Alcune utility globali per tab, pill, table e card non erano codificate nel layer globale.

4. Gap source of truth:
- Mancava un export unico dei token per web/mobile/documentazione.
- Mancava la base `mobile/` con token TypeScript condivisibili.

## Correzioni applicate

1. Token e global styles:
- Aggiornato `frontend/src/styles/nextgoal-design-system.css` con status tokens e fallback dark.
- Aggiornato `frontend/app/globals.css` con utility condivise: `ng-card`, `ng-table`, `ng-tab-bar`, `ng-tab`, `ng-pill`, `ng-field-shell`.
- Creato `frontend/src/index.css` con import del design system per compatibilita con eventuali entry future non-Next.

2. Web pages allineate:
- Sidebar confermata sul design system attuale.
- Dashboard e Wellness erano gia vicine allo spec e mantengono i token NextGoal.
- Rifatta `frontend/app/ml-predictive/page.tsx` con KPI mono, risk cards, explainability panel e CTA `NextGoal AI`.
- Creata `frontend/app/video-analysis/page.tsx` con 4 tab, upload zone, tracking layout, heatmap SVG e panel eventi/clip.

3. Source of truth:
- Creato `design-tokens.json` nella root.
- Creato `mobile/src/theme/tokens.ts` generato dai token JSON.

4. Mobile base:
- Creato scaffold Expo in `mobile/` con tre schermate NextGoal coerenti: `CheckIn`, `Result`, `WhatsApp`.

## Residuo aperto

1. Molte pagine legacy del repo usano ancora classi Tailwind generiche e meritano un secondo passaggio di sostituzione colore/token su tutta la codebase.
2. Il build verificato in questa sessione riguarda il frontend web. L'app mobile e stata solo scaffolded e non installata/eseguita.
3. Il file `nextgoal-design-system.html` citato nelle istruzioni non e presente nel repository corrente; il CSS locale esistente e stato usato come fonte effettiva.
