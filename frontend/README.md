# Frontend

Weather dashboard built with React 19, TypeScript, Vite and Tailwind 4.

The browser only talks to the backend through relative `/api/...` URLs (proxied
to http://localhost:8000 by Vite in dev). It holds no API keys.

## Running it

```bash
pnpm install   # .npmrc sets auto-install-peers=true, which the lockfile needs
pnpm dev       # http://localhost:5173, backend expected on :8000
```

## Scripts

| Script           | What it does                         |
| ---------------- | ------------------------------------ |
| `pnpm lint`      | ESLint                               |
| `pnpm typecheck` | `tsc -b`                             |
| `pnpm test`      | Vitest run (jsdom, fetch mocked)     |
| `pnpm build`     | Typecheck and production build       |

## Structure

- `src/api/` typed client (`api`, `ApiError` with `status` and `detail`) and response types
- `src/hooks/useCities.ts` loads `GET /api/cities` (loading, error, retry, refresh)
- `src/hooks/useTone.ts` friendly or flirty assistant, remembered in the browser
- `src/hooks/useChat.ts` chat state, `conversation_id` reuse, retry without duplicating the message
- `src/components/` `CityGrid`, `WeatherCard`, `MetricTile`, `UnavailableCard`, `WeatherAssistant`
