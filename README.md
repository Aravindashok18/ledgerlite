# LedgerLite

A FastAPI service that ingests bank statement CSVs, auto-categorizes transactions with a rule-based engine, and writes them in a single batched insert.

**[Live demo](https://aravindashok18.github.io/ledgerlite/)**: try a transaction, or load your own statement. The demo runs the same rules in your browser.

## Architecture

- **`POST /api/imports`** accepts a CSV upload (`date,description,amount` columns), parses it with pandas, runs every row through the categorizer, and writes all rows in one `bulk_insert_mappings` call instead of a row-by-row insert loop.
- **Rule-based categorizer** (`app/categorizer.py`): 14 spending categories, matched by case-insensitive substring rules against the transaction description (robust to the card-network prefixes and transaction IDs real statements wrap merchant names in — e.g. `SQ *STARBUCKS #4471`). Transactions matching no rule are flagged `needs_review` rather than guessed at.
- **Env-based config** (`app/config.py`): `DATABASE_URL`, `ENV`, `LOG_LEVEL`, `MAX_UPLOAD_ROWS`, loaded from `.env` / environment.
- **Request logging middleware** (`app/logging_middleware.py`): logs method, path, status, and duration for every request.
- **`GET /health`**: health-check endpoint.
- Models are plain SQLAlchemy (`app/models.py`) — the same model definitions generate correct DDL for either SQLite or Postgres depending on `DATABASE_URL`, so there's one schema source, not two.

## About the database and deployment

LedgerLite is written for **Postgres**: set `DATABASE_URL=postgresql+psycopg2://...` and SQLAlchemy generates the right tables from the same models. The runs, tests and benchmarks in this README used **SQLite**, the default `DATABASE_URL`.

The API has not been deployed to a server. The repo includes what a deployment needs: env-based config, a health-check endpoint, request logging, a `Dockerfile`, and reference configs for systemd (`deploy/ledgerlite.service`) and nginx (`deploy/nginx.conf.example`).

## Running it locally

```bash
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
./venv/bin/uvicorn app.main:app --reload --port 8000
```

Interactive API docs: `http://localhost:8000/docs`.

## Verification performed

**Sample data** (`scripts/generate_sample_statement.py`) generates a realistic 12-month, 3,000-row statement: each row is either a recognizable (but noisy — prefixes, transaction IDs) merchant string, or one of several genuinely generic entries (`ACH DEBIT REF12345`, `CHECK 1042`, `WIRE TRANSFER OUT 88213`, ...) that a keyword rule engine legitimately can't resolve, so the categorization rate below is a real measurement, not a guaranteed number:

```bash
./venv/bin/python scripts/generate_sample_statement.py 3000 data/sample_statement_3000.csv
./venv/bin/python scripts/benchmark_import.py data/sample_statement_3000.csv
```

Measured on that 3,000-row file:

| Metric | Result |
|---|---|
| Auto-categorized | **2,556 / 3,000 (85.2%)** |
| Flagged for review | 444 / 3,000 (14.8%) |
| Full pipeline (parse → categorize → batched write), 3,000 rows | **41.6ms** (well under the 2s target) |
| Row-by-row insert + commit per row | 1,113.8ms |
| Single batched insert (`bulk_insert_mappings`) | 19.3ms |
| Batched vs. row-by-row | **57.7x faster** |

These timings use a local SQLite file. Against a remote Postgres database, saving row by row would take longer, because every commit adds a network round trip.

**Smoke test** (`scripts/smoke_test.py`) exercises every endpoint against a running server, including the 400 response for a malformed CSV:

```bash
./venv/bin/uvicorn app.main:app --port 8000 &
./venv/bin/python scripts/smoke_test.py
```

Measured: **11/11 checks passed**.

## API

- `POST /api/imports` — upload a CSV, returns `{import_batch_id, row_count, categorized_count, needs_review_count, categorized_pct, import_duration_ms}`
- `GET /api/imports` — list past import batches
- `GET /api/transactions?page=&limit=&category=&needs_review=&import_batch_id=` — paginated, filterable
- `GET /api/categories` — the 14 categories
- `GET /health` — health check

## Project structure

```
app/
  main.py                FastAPI app, startup category seeding
  config.py               Env-based settings
  db.py                   SQLAlchemy engine/session (SQLite locally, Postgres via DATABASE_URL)
  models.py                Category, ImportBatch, Transaction
  categorizer.py           14-category rule-based engine
  import_service.py        CSV parsing, categorization, row-by-row vs batched insert
  logging_middleware.py    Per-request logging
  routers/                 imports, transactions, categories, health
scripts/
  generate_sample_statement.py   Realistic 3,000-row / 12-month sample CSV
  benchmark_import.py             Row-by-row vs batched insert timing
  smoke_test.py                   Exercises every endpoint
deploy/
  ledgerlite.service        Reference systemd unit (not installed)
  nginx.conf.example        Reference reverse-proxy config (not installed)
Dockerfile                  Container build for deployment
```
