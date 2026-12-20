# DisasterLens AI — Architecture & Honesty Notes

## Design Goal

DisasterLens AI answers one practical question during a crisis: **"What is safe to act on right now, and why?"**

Instead of emitting a black-box `fake` / `real` score, every event cluster surfaces:

- **Status:** `Corroborated`, `Unverified`, `Conflicting`, or `Outdated`
- **Action Signal:** `Act Now`, `Verify First`, or `Don't Forward`
- **Data origin badge:** `Live` or `Demo data`
- **Plain-language explanation** and **what evidence would change this verdict**

## Milestone Status

| Capability | Status |
|---|---|
| Repo, Docker Compose (PostgreSQL), SQLite fallback, Alembic schema | Live (M1) |
| Seeded Chennai flood scenario (`Demo data`) & dashboard shell | Live (M1) |
| Disaster DNA (`paraphrase-multilingual-MiniLM-L12-v2` + FAISS) | Planned for M2 |
| Echo Collapse (cosine threshold 0.75) & Claim Atoms (EN/TA/HI) | Planned for M2 |
| GeoTruth (Open-Meteo, USGS, cached Nominatim) & Credibility Engine | Planned for M3 |
| Witness Mode (SHA-256 stamping), Media Déjà Vu (pHash), EasyOCR | Planned for M4 |
| Share Cards (EN/TA/HI PNG), Demo Scenario replay, About page | Planned for M5 |
| Satellite imagery, river gauges, official CAP feeds, deepfake detection | Planned (post-hackathon) |
