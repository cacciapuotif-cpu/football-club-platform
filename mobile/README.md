# NextGoal Mobile MVP

This folder now hosts the Expo MVP scaffold for NextGoal mobile.

## Current status

- Built as an `Expo Router` app
- Uses local mock data aligned to `docs/mobile/MOBILE_API_CONTRACT_V1.md`
- Focused on the first real MVP flows:
  - dashboard
  - player list
  - player detail
  - wellness check-in
  - alerts
  - profile / rollout notes

## Why mocks first

The backend already exposes many useful endpoints, but the production mobile contract is not yet stable.
The scaffold uses contract-shaped mock data so UI, navigation, and product decisions can advance while platform hardening happens in parallel.

## Intended next backend step

Implement `/api/v1/mobile/*` adapters on top of the existing routers after:

- tenant scoping is fixed
- refresh token contract is normalized
- quick input stops trusting `organization_id` from the client

## Structure

- `app/` route tree
- `src/data/mock.ts` local contract-shaped fixtures
- `src/lib/contracts.ts` API contract references used by the UI
- `src/theme/tokens.ts` mobile visual tokens

## Run On Phone With Expo Go

The app supports Expo Go.

1. Create a local env file in `mobile/`:
   - copy `.env.example` to `.env`
2. Set `EXPO_PUBLIC_API_URL` to the LAN URL of the backend machine
   - example: `EXPO_PUBLIC_API_URL=http://192.168.2.161:8000`
3. Make sure the backend is reachable from the phone
   - the backend must listen on `0.0.0.0:8000`, not only `127.0.0.1`
4. Install dependencies:
   - `npm install`
5. Start Expo:
   - `npm start`
6. Open Expo Go on the phone and scan the QR code

If the QR flow does not connect on the local network:

- try `npx expo start --tunnel`
- verify phone and dev machine are on the same Wi-Fi
- verify the backend URL in `.env` is the machine LAN IP, not `localhost`

## Current Local LAN Example

At the time of this update, the machine LAN IP is:

- `192.168.2.161`

If that IP changes, update `.env` before restarting Expo.
