# 10 - Auth UI Hotfix

Data: 2026-07-13

## Esito

Hotfix completato. Il frontend App Router espone `/login`, protegge le route applicative, usa access token solo in memoria e conserva in `localStorage` solo il refresh token come fallback temporaneo finche' il backend non emette cookie httpOnly.

## Implementazione

- Aggiunta pagina `/login` con form email/password, stato loading ed errori in italiano.
- Aggiunto `AuthProvider` client-side con route guard per tutte le route non pubbliche.
- Route pubbliche escluse dal guard: `/login`, `/forms/[token]`, `/q/[token]`.
- Aggiunto logout nella sidebar.
- Aggiornato client axios `http` per allegare `Authorization: Bearer` dall'access token in memoria.
- Aggiunto retry 401 una sola volta tramite `POST /api/v1/auth/refresh`; se fallisce, sessione pulita e redirect a `/login`.
- Aggiunto wrapper browser `fetch` per allegare lo stesso bearer anche alle chiamate legacy con `fetch` diretto.
- Rimossa la dipendenza legacy da `localStorage.getItem('access_token')` nelle pagine/client principali.
- `fetchPlayers()` ora usa `GET /players?limit=1000` per caricare la rosa reale completa.
- La pagina Giocatori non usa piu' squadre mock; se `/teams` fallisce mostra errore ma non cancella la rosa reale.
- La dashboard non mostra piu' KPI demo su errore API.
- Corretto `lib/api.ts`: su browser deriva l'API host dall'hostname corrente anche per `localhost`, evitando CORS con env LAN non coerente.

## Verifiche eseguite

### Build production

```bash
docker exec football_club_platform_frontend npm run build
```

Esito: OK. Route `/login` presente nell'elenco build.

### Backend/docs/auth smoke

```bash
curl -sS -o /tmp/nextgoal_backend_health.txt -w "%{http_code}\n" http://127.0.0.1:8000/healthz
curl -sS -o /tmp/nextgoal_docs_head.txt -w "%{http_code}\n" http://127.0.0.1:8000/docs
# login/refresh/players eseguiti leggendo NEXTGOAL_DEV_* da .env, senza stampare token
```

Esito: health `200`, docs `200`, `POST /auth/login 200`, `POST /auth/refresh 200`, `GET /players?limit=1000 200`, conteggio players `204`.

Nota: `/openapi.json` in questo runtime risponde `404`; `/docs` e il router backend confermano comunque `POST /api/v1/auth/refresh`.

### Browser smoke Playwright

Eseguito con immagine Docker Playwright e network host:

```bash
docker run --rm --network host \
  -e NODE_PATH=/node_modules \
  -e NEXTGOAL_TEST_EMAIL=... \
  -e NEXTGOAL_TEST_PASSWORD=... \
  -v 22e5b07d2b3c7f70acb2bbeec08e284b9887079cc91e0abdf4a8f9db64b68194:/node_modules:ro \
  -v /tmp/nextgoal_auth_smoke_host.js:/tmp/nextgoal_auth_smoke_host.js:ro \
  mcr.microsoft.com/playwright:v1.56.1-noble \
  node /tmp/nextgoal_auth_smoke_host.js
```

Esito finale:

```json
{
  "redirectUrl": "http://localhost:3000/login?next=%2F",
  "login200": true,
  "players200": true,
  "playerRows": 204,
  "playersText": "204 atleti registrati",
  "normal401Count": 0,
  "accessTokenInLocalStorage": false,
  "legacyRefreshTokenInLocalStorage": false,
  "refreshTokenStored": true,
  "badLogin401": true,
  "badError": "Email o password non corretti.",
  "badStayedOnLogin": true
}
```

### Backend log

```bash
journalctl -u nextgoal-backend.service --since '15 minutes ago' --no-pager | grep -E 'auth/login|/players' | tail -60
```

Evidenza finale rilevante:

```text
POST /api/v1/auth/login HTTP/1.1 200 OK
GET /api/v1/players?limit=1000 HTTP/1.1 200 OK
POST /api/v1/auth/login HTTP/1.1 401 Unauthorized
```

La 401 e' solo il test credenziali errate. Durante la navigazione normale post-login lo smoke browser ha registrato `normal401Count: 0`.

## Note residue

- `/api/v1/teams` nel runtime corrente puo' rispondere `500` per permessi DB PostgreSQL (`could not open file ... Permission denied`). Non e' causato dall'hotfix auth. La pagina Giocatori ora resta comunque popolata con i 204 atleti reali e mostra errore separato per le squadre.
- Il refresh token resta in `localStorage` solo come fallback esplicito. TODO sicurezza: migrare a cookie httpOnly/Secure/SameSite quando il backend lo supporta.
- `npx tsc --noEmit` su host resta non affidabile: `npx` risolve il pacchetto errato `tsc@2.0.4`. La verifica valida eseguita e' `next build` nel container runtime.
