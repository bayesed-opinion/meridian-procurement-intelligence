# Meridian

Reviews contracts, purchase orders and vendor bids, and shows the evidence behind each warning.

![Purchase orders ranked by risk](docs/img/watchlist.png)

Meridian was built by a team for a hackathon in July and August 2026. This is Antareep Ghosh's copy of the project. All vendors, contracts, orders and bids are made up.

## Features

Checked in December 2026 without a Google Cloud account.

| Feature | Status | Notes |
| --- | --- | --- |
| Purchase order watchlist | Working | Scores each order on delivery history, disputes, prices, order size, contract clauses and invoices |
| Invoice checks | Working | Finds overcharges, late invoices and payment terms that differ from the contract |
| Collusion graph | Working | Links bidders that share an address, IP range, bank prefix or bid pattern. Reads bids from a file |
| Audit trail | Working | Records the reason and source for each score |
| Google sign-in | Working | Every API route needs it except the health check. Sign-in with a real Google account was not rechecked |
| Vendor comparison | Partial | Four of the five criteria are graded by Gemini. Without it they score zero and the ranking means nothing |
| Negotiation page | Partial | Plays a scripted call. The live check of a recording exists only as an API route |
| Contract upload and clause scoring | Needs Google Cloud | Not rechecked. Only the upload limits have tests |
| Voice questions and spoken briefing | Needs Google Cloud | Not rechecked |
| Cloud Run deployment | Not verified | The workflow runs only when started by hand |

## Quick start

To look at the screens with example data, you need only Node.js 20 or newer:

```bash
git clone https://github.com/bayesed-opinion/meridian-procurement-intelligence.git
cd meridian-procurement-intelligence/frontend
npm ci
VITE_USE_MOCK=true npm run dev
```

Open <http://localhost:3000>. A "Demo data" label shows that the figures are examples.

To run the whole app you also need Python 3.12 and Docker. From the project folder:

```bash
cp .env.example .env
docker compose up -d db

cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt    # add -r requirements-speech.txt for voice
alembic upgrade head
python ../scripts/demo_reset.py    # loads the example data
uvicorn app.main:app --reload --port 8000
```

In a second terminal:

```bash
cd frontend
cp .env.example .env
npm ci
npm run dev
```

Signing in needs a Google OAuth client that allows `http://localhost:3000`. Put its ID in `GOOGLE_CLIENT_ID` in `.env` and `VITE_GOOGLE_CLIENT_ID` in `frontend/.env`. Clause scoring, vendor grades and speech also need a Google Cloud service account, set in `GOOGLE_APPLICATION_CREDENTIALS`. Scanned contracts need Tesseract, and voice needs ffmpeg.

Outside development, set `APP_ENV=production` and a private `SECRET_KEY`. The API refuses to start with the default key.

## Tests

The tests need the database from the steps above, and they load the example data into it. They never call Google.

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

## Layout

```text
backend/app/api/       routes
backend/app/engines/   scoring for orders, vendors, invoices and collusion
backend/app/voice/     speech to text, question routing, text to speech
backend/app/workers/   contract reading and clause scoring
frontend/              React app
data/                  example data, contracts and the scripts that made them
scripts/               database seeding, demo reset and manual checks
docs/                  design documents from the hackathon
meridian-demo/         early front-end prototype, not connected to the API
```

Start with [the architecture](docs/04_system_architecture.md) and [the API](docs/06_api_specification.md). The design documents describe the plan, and some parts were not built.

## Limitations

- Any Google account can sign in, and every user sees the same data.
- Order and collusion scores use weights chosen by hand. The example data has risks planted in it, so finding them does not show how well the scores work on real data.
- The accuracy of clause scoring was never measured.
- The backend Docker image does not include `data/`, so the collusion graph fails on Cloud Run. Docker Compose adds the folder.

## Team

From the Git history: Hiruthik Sudhakar (database, API and deployment), Antareep Ghosh (prompts, voice, negotiation and briefing), Vishal Sharma (contract pipeline and collusion scoring), Prashant (scoring engines and data) and Preeti (front end).
