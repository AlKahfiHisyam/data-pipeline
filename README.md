# Data Pipeline

A data pipeline with 3 Docker services working together:

```
┌──────────────────┐      ┌────────────────────┐      ┌──────────────────┐
│   Flask API       │      │   FastAPI Pipeline  │      │   PostgreSQL     │
│   (Mock Server)   │─────▶│   (Data Ingestion)  │─────▶│   (Storage)      │
│   Port 5001       │ JSON │   Port 8000         │ SQL  │   Port 5432      │
└──────────────────┘      └────────────────────┘      └──────────────────┘
```

---

## Prerequisites

Make sure these are installed before you start:

| Tool | Minimum Version | Check |
|------|-----------------|-------|
| Docker Desktop | Latest | `docker --version` |
| Docker Compose | Any | `docker-compose --version` |

> **macOS users:** Port 5000 is reserved by AirPlay. Go to **System Settings → General → AirDrop & Handoff → AirPlay Receiver → Off** if you want to use port 5000. This project uses **port 5001** for Flask by default.

---

## Quick Start

### 1. Clone & enter the project

```bash
git clone <repo-url>
cd acumen
```

### 2. Build & start all services

```bash
docker-compose up -d --build
```

First run takes ~2 minutes to build images. Subsequent starts are fast.

### 3. Verify all services are running

```bash
docker-compose ps
```

All three services (`postgres`, `mock-server`, `pipeline-service`) should show status `Up`.

### 4. Run the pipeline

```bash
# Check Flask mock server is healthy
curl http://localhost:5001/api/health

# Ingest all data from Flask into PostgreSQL
curl -X POST http://localhost:8000/api/ingest
```

Expected response from ingest:
```json
{"status": "success", "records_processed": 20}
```

That's it — your data is now in PostgreSQL.

---

## Testing the Endpoints

### Flask Mock Server (port 5001)

```bash
# Health check
curl http://localhost:5001/api/health

# List customers (paginated)
curl "http://localhost:5001/api/customers?page=1&limit=5"

# Single customer by ID
curl http://localhost:5001/api/customers/CUST-001

# Customer not found → 404
curl http://localhost:5001/api/customers/CUST-999
```

### FastAPI Pipeline Service (port 8000)

```bash
# Trigger ingestion (Flask → PostgreSQL)
curl -X POST http://localhost:8000/api/ingest

# List customers from DB (paginated)
curl "http://localhost:8000/api/customers?page=1&limit=5"

# Single customer from DB
curl http://localhost:8000/api/customers/CUST-001

# Customer not found → 404
curl http://localhost:8000/api/customers/CUST-999
```

### Interactive API Docs (Swagger UI)

Open in your browser:

```
http://localhost:8000/docs
```

Try all FastAPI endpoints directly from the browser — no curl needed.

---

## Project Structure

```
acumen/
├── docker-compose.yml
├── README.md
├── mock-server/
│   ├── app.py                  # Flask REST API
│   ├── Dockerfile
│   ├── requirements.txt
│   └── data/
│       └── customers.json      # 20 sample customers
└── pipeline-service/
    ├── main.py                 # FastAPI app & endpoints
    ├── database.py             # SQLAlchemy engine & session
    ├── Dockerfile
    ├── requirements.txt
    ├── models/
    │   └── customer.py         # SQLAlchemy ORM model
    └── services/
        └── ingestion.py        # Fetch + upsert logic
```

---

## Stopping & Cleanup

```bash
# Stop all services
docker-compose down

# Stop and delete all data (database volume included)
docker-compose down -v
```

---

## Troubleshooting

**Port already in use**
```bash
# Find what's using the port
lsof -i :5001
lsof -i :8000

# Kill the process (replace PID)
kill -9 <PID>
```

**Service not starting / connection refused**
```bash
# Check logs for a specific service
docker-compose logs mock-server
docker-compose logs pipeline-service
docker-compose logs postgres
```

**Ingest returns 502 (can't reach mock server)**

Wait a few seconds after `docker-compose up` and retry — the mock server may still be initializing.

**Reset everything and start fresh**
```bash
docker-compose down -v
docker-compose up -d --build
```
