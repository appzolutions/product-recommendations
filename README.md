# Game Picks: product recommendation web app (Group 10)

Steps 5 and 6 of the group project: a web page where you enter an Amazon user ID and see the 10 products the ALS model recommends for that user, next to what they rated before.

```
React page  ->  FastAPI back end  ->  MongoDB Atlas (team cluster, read-only user team_reader)
(frontend/)     (backend/)            filled by step 3–4 in Databricks
```

Live: page https://game-picks-qhlk.onrender.com · API https://game-picks-api.onrender.com/docs

Without a database connection, the back end uses **sample data** in `backend/fixtures/` (same layout as Atlas, made-up products; the 3 demo users exist there too). Connecting to Atlas is only a setting: `MONGODB_URI`.

| File | What it is |
|---|---|
| `api_contract.md` | The Atlas layout, the API responses, the demo users |
| `backend/app/main.py` | The API (endpoints, timing) |
| `backend/app/repository.py` | Reads data from the sample files or from MongoDB |
| `backend/tests/test_api.py` | Automatic tests (sample data and a simulated MongoDB in the Atlas layout) |
| `backend/scripts/measure_latency.py` | Measures response and MongoDB lookup times (proposal objective 4) |
| `frontend/` | The React page (Vite) |
| `render.yaml` | Settings to host both parts on Render for free |

## 1. Run it on your Mac

You need **Python 3.10+** and **Node.js 18+**.

**Terminal window 1: back end**
```
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```
Open http://localhost:8000/docs to try the API.

**Terminal window 2: front end**
```
cd frontend
cp .env.example .env
npm install
npm run dev
```
Open http://localhost:5173 and click a demo user.

## 2. Connect to the team's MongoDB Atlas
In `backend/.env` (never committed):
```
MONGODB_URI=mongodb+srv://team_reader:<password>@group10-recommender.0qekcpg.mongodb.net/
MONGODB_DB=recommender
```
Use the `team_reader` password from the private group chat. If the password contains special characters (`@ : / ? # %`), they must be URL-encoded.
Restart the back end: http://localhost:8000/health should say `"data_source": "mongodb"`.

## 3. Tests and timing
With the virtual environment active, in `backend/`:
```
pytest
python scripts/measure_latency.py                                    # local
python scripts/measure_latency.py https://game-picks-api.onrender.com --requests 100   # live
```
`pytest` should end with **16 passed**. The timing script prints the median and 95th-percentile total time, server time, and MongoDB lookup time.

## 4. Hosting on Render
Both services are created from `render.yaml` (New + > Blueprint). Environment settings:
- **game-picks-api:** `MONGODB_URI` (as above), `MONGODB_DB=recommender`, `ALLOWED_ORIGINS=https://game-picks-qhlk.onrender.com`
- **game-picks:** `VITE_API_URL=https://game-picks-api.onrender.com` (then Manual Deploy, because the page reads it at build time)

The free back end sleeps after 15 minutes idle; the first request then takes about a minute. Open the page before a demo, and measure times only once it's awake.
