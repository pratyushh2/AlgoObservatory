# Algo Observatory

Algo Observatory is a snapshot-first algorithm observability tool. The Python backend runs CPU scheduling and network routing engines; the Next.js frontend configures runs, replays snapshots, visualizes state, compares policies, and measures parameter sweeps.

## Architecture

```text
frontend (Next.js / TypeScript)
        -> typed client (frontend/lib/api.ts)
        -> FastAPI (src/algo_observatory/api/app.py)
        -> pure-Python simulation engines
        -> ordered snapshots + summary metrics
```

The frontend never calculates algorithm behavior. It renders the snapshots returned by the backend.

## Run locally

Start the API from the repository root:

```powershell
$env:PYTHONPATH="src"
python -m uvicorn algo_observatory.api.app:app --reload --port 8000
```

Start the frontend in a second terminal:

```powershell
npm --prefix frontend install
npm --prefix frontend run dev -- --port 3000
```

Open `http://localhost:3000`.

Set `NEXT_PUBLIC_API_URL` when the API is hosted somewhere other than `http://localhost:8000`.

## Verification

```powershell
python -m pytest -q
npm --prefix frontend run build
```

## Routes

- `/`: simulator workspace for Round Robin, MLFQ, Priority, Dijkstra, and Distance Vector
- `/compare`: live Round Robin versus Priority comparison
- `/lab`: live Round Robin quantum sweep

The current backend does not expose `/explain`; the Decision Inspector therefore displays an explicit fail-closed grounding state until an evidence service is implemented.

## Deployment

Deploy the `frontend` directory as a Next.js application on Vercel and configure `NEXT_PUBLIC_API_URL` to the deployed FastAPI origin. Deploy the Python package with a host that runs `uvicorn algo_observatory.api.app:app` and provides `PYTHONPATH=src`.
