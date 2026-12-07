# Deploy the ChargeWise dashboard to Vercel

The dashboard is a static Vite app in `dashboard/`. It only needs the JSON already under `dashboard/public/data/`.

## Option A — Vercel website (recommended)

1. Push `main` to GitHub: `git push origin main`
2. Open [vercel.com/new](https://vercel.com/new) and import `SiD-array/ChargeWise`
3. Configure:
   - **Root Directory:** `dashboard`
   - **Framework Preset:** Vite
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
4. Deploy
5. Paste the URL into the README “Live dashboard” line

## Option B — CLI

```bash
cd dashboard
npx vercel login
npx vercel --prod
```

When prompted, set the project root to `dashboard` (or run the commands from inside `dashboard/`).

## After deploy

Confirm in the browser that Results / honest notes match `dashboard/public/data/metrics.json` (e.g. PPO beat Cheapest on 0 of 100 days).
