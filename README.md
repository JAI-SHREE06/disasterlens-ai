# DisasterLens AI

Explainable, evidence-based disaster information verification platform (Hackathon track: **Disaster Management, DIS01**).

DisasterLens AI verifies incoming disaster reports against physical-world evidence and tells people what is safe to act on. It is **not** a fake-news classifier and never outputs bare fake/real labels. Every data source is marked **Live** or **Demo data**.

## Quick Start (Docker Compose — PostgreSQL + Full ML Stack)

```bash
docker compose up --build
```

- **Frontend:** http://localhost:5173
- **Backend API & OpenAPI docs:** http://localhost:8000/docs
- **Health check:** http://localhost:8000/health

## Quick Start (Local — SQLite fallback)

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements-m1.txt Pillow
uvicorn app.main:app --reload --port 8000
```

> **Note on ML dependencies:** `docker-compose.yml` installs the full stack from `requirements.txt` (`sentence-transformers` with `paraphrase-multilingual-MiniLM-L12-v2`, `faiss-cpu`, `easyocr`, `imagehash`, `geopy`, `langdetect`, `psycopg`). On local quick-runs without heavy ML wheels (e.g., Python 3.14 on Windows), DisasterLens AI uses its deterministic multilingual concept-vector fallback for EN/TA/HI clustering and logs the active backend at `/health`.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Click **Run Demo Scenario** on the Live Dashboard to replay the Chennai flood scenario live.

## Running Tests

```bash
cd backend
pytest -v
```

Frontend production build check:

```bash
cd frontend
npm run build
```

## Implemented API Endpoints

- `POST /reports` — Claim Atoms (EN/TA/HI), Disaster DNA, Echo Collapse, GeoTruth, Credibility, Action Signal, TruthTimeline
- `POST /reports/{id}/media` — Witness Mode SHA-256 verification, perceptual hash, Media Déjà Vu archive check, EasyOCR (`en/ta/hi`)
- `GET /reports` — Filterable report list
- `GET /clusters` & `GET /clusters/{id}` — Event clusters, evidence checks, claim atoms, media items, timeline, volunteer reviews
- `GET /claims/{id}/timeline` — TruthTimeline events for a claim atom
- `GET /volunteer/queue` & `POST /volunteer/reviews` — Low-confidence/conflicting human review queue
- `GET /dashboard/stats` — Aggregated status, action signal, echo collapse, and origin counts
- `GET /cards/{cluster_id}?lang=en|ta|hi` — Downloadable WhatsApp-sized PNG share cards
- `GET /demo/scenario` & `POST /demo/reset` — Chennai flood demo replay & reset
- `GET /sources` & `PATCH /sources/{id}` — Editable source reliability scores
- `GET /health` — Health check & active database/embedding backends

## Honesty Note

No invented statistics, accuracy numbers, or performance claims appear anywhere in this application or documentation. Every data source displays a **Live** or **Demo data** badge.
