# ReviewOps AI

ReviewOps AI is a data application for importing and analyzing customer reviews from CSV files with varying schemas. It inspects uploaded files, suggests column mappings, validates and normalizes review records, stores confirmed imports in PostgreSQL, and exposes deterministic dataset analytics alongside a tool-assisted AI assistant.

The application is built with a Streamlit frontend and a FastAPI backend. Analytical calculations run in the backend against persisted data; the language model is used to interpret questions and present results from a restricted set of tools.

## Key features

- Inspect CSV encoding, delimiter, header, and structure before import.
- Detect likely review fields automatically and allow manual mapping corrections.
- Validate review text, ratings, and dates while retaining source-row and raw-value traceability for persisted reviews.
- Show global and per-import dashboards with deterministic record and rating metrics.
- Identify exact duplicate file contents using SHA-256 and report mapping variations.
- Ask questions about the selected dataset using a LangGraph agent and controlled analytics tools.

## Application screenshots

<!-- Add genuine screenshots here when available: Dashboard, CSV import and mapping, Dataset Analytics, and AI Assistant. -->

## Architecture

```mermaid
flowchart LR
    U[User] --> S[Streamlit frontend]
    S --> F[FastAPI backend]
    F --> I[Ingestion services]
    F --> A[Deterministic analytics]
    F --> G[LangGraph agent]
    I --> D[(PostgreSQL)]
    A --> D
    G --> T[Restricted analytics tools]
    T --> D
    G --> M[Google Gemini]
```

The frontend communicates with FastAPI over HTTP. FastAPI coordinates ingestion, analytics, persistence, and chat endpoints. SQLAlchemy accesses PostgreSQL, and Alembic manages schema migrations. The assistant's tools call backend analytics functions using a dataset ID selected by the application; the model does not receive arbitrary database access.

## Data ingestion pipeline

1. The API accepts CSV files up to 25 MB and stores the uploaded CSV temporarily in the uploads directory. A companion JSON file stores the original filename.
2. Inspection recognizes UTF-8 (including UTF-8 BOM) and Windows-1252, detects the delimiter and estimates whether the first row is a header. Supported delimiters include comma, semicolon, tab, and pipe. Header detection is heuristic.
3. The backend profiles columns and suggests roles using normalized column names and sampled content. The UI previews the first five rows and lets users correct ambiguous, conflicting, or low-confidence mappings.
4. `review_text` is required. `rating`, `product`, `review_date`, `user_id`, `country`, and `source` are optional.
5. On confirmation, the CSV inspection is run again against the temporarily stored file. Records are then normalized and validated. Missing or blank review text makes a record invalid. Invalid ratings or dates are recorded as warnings and become null values; they do not by themselves make a record invalid.
6. The dataset and its valid reviews are stored in one database transaction. Invalid rows are counted but are not stored as `Review` records. Persisted valid reviews retain their original row number and original field values in `raw_data`.
7. The completed CSV's SHA-256 hash is used to identify exact-content imports and mapping variations. Re-imports are reported as duplicates; this is not a deduplication or merge of stored review records.

Relevant implementation: `backend/app/api/routes/ingestion.py`, `backend/app/services/ingestion/`, and `backend/app/services/ingestion/persistence.py`.

## Analytics

The Dashboard provides global and dataset views. Global metrics include completed import counts, unique content counts, valid and invalid record counts, data quality, rating statistics and distribution, import activity by day, recent imports, and duplicate-content information.

To avoid counting identical CSV content multiple times in global record and rating totals, the global overview uses one representative completed import per exact SHA-256 hash. Import counts still include every completed import. The dataset view and Dataset Analytics page report metrics for an individual import.

Rating statistics and distributions are calculated deterministically in the backend from persisted records. Optional-field indicators describe the confirmed column mapping; they do not indicate that every row has a value. No review-level filters, search, product/country/source breakdowns, or review-date trends are provided in the UI.

Relevant implementation: `backend/app/services/analytics/dataset_dashboard.py`, `backend/app/services/analytics/review_tools.py`, `backend/app/api/routes/datasets.py`, and `frontend/app_pages/dashboard.py` / `frontend/app_pages/dataset_analytics.py`.

## AI assistant

The assistant uses LangGraph with a Google Gemini chat model. Its available tools are:

- Dataset metadata and available-field capabilities.
- Count of valid persisted reviews.
- Rating count, average, minimum, and maximum.
- Exact rating distribution.
- A page of reviews, with a maximum page size of 100.

Each tool is constructed for the active dataset selected by the application. The agent is instructed to use tool results for factual claims, identify unavailable fields, and not execute arbitrary SQL. Tool access is limited to the operations implemented in `backend/app/services/analytics/review_tools.py`.

Chat history is stored in Streamlit session state under a key scoped to the dataset ID. It is not persisted in PostgreSQL. The assistant requires a configured Gemini API key and connectivity to the external provider.

Relevant implementation: `backend/app/agents/`, `backend/app/api/routes/chat.py`, and `frontend/app_pages/assistant.py`.

## Tech stack

| Technology | Role |
|---|---|
| Python 3.12 | Application runtime and Docker base image |
| Streamlit | Frontend and page navigation |
| FastAPI | HTTP API |
| PostgreSQL 17 | Persistent database |
| SQLAlchemy 2 | ORM and database access |
| Alembic | Database schema migrations |
| Pandas | CSV processing, normalization, profiling, and chart data |
| LangChain and LangGraph | Agent and tool orchestration |
| Google Gemini | External chat model provider |
| Pytest | Automated tests |
| Docker Compose | Local multi-service orchestration |

Dependency versions are not pinned in `requirements.txt`; the table identifies the technologies used, not a fully locked set of package versions.

## Getting started

### Prerequisites

- Git.
- Docker with Docker Compose support.
- Available host ports `5432`, `8000`, and `8501`.
- A Gemini API key if you intend to use the AI Assistant.

Docker builds the Python application image, so a separate local Python installation is not required for the Compose workflow.

### Configuration

Clone the repository and create a local environment file:

```powershell
git clone <repository-url>
cd ReviewOpsAI
Copy-Item .env.example .env
```

Edit `.env` locally before starting the stack:

- Set `POSTGRES_PASSWORD`; Docker Compose requires it and does not provide an insecure fallback.
- Set `LLM_API_KEY` to use the Gemini-powered assistant. The rest of the application can run without the assistant's provider credentials.
- Keep `.env` private and do not commit it.

Compose configures the database host as the `db` service and its internal port as `5432`. The example file is intended for Compose; local, non-Docker execution may require different host settings.

### Run with Docker Compose

From the repository root:

```powershell
docker compose up --build -d
docker compose ps
```

Compose starts PostgreSQL and waits for its healthcheck before running Alembic migrations and initializing ownership of the uploads volume. Those initialization services can run in parallel; the API waits for both to complete successfully. The frontend waits for the API healthcheck. The application image defaults to the unprivileged `appuser`; only the one-shot `init-permissions` service runs as root to set ownership of the uploads volume.

### Access the application

- Frontend: <http://localhost:8501>
- API: <http://localhost:8000>
- Swagger UI: <http://localhost:8000/docs>

Compose persists PostgreSQL data in `postgres_data` and uploaded/pending files in `uploads_data`.

## API reference

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/v1/ingestions` | Upload, inspect, and preview a CSV before confirmation. |
| `POST` | `/api/v1/ingestions/{ingestion_id}/confirm` | Apply mapping corrections, validate records, and persist the completed dataset. |
| `GET` | `/api/v1/datasets` | List imports and their duplicate-content metadata. |
| `GET` | `/api/v1/datasets/overview` | Return deterministic global import, record, rating, and recent-import metrics. |
| `GET` | `/api/v1/datasets/{dataset_id}/summary` | Return metrics and mapped-field availability for one completed import. |
| `POST` | `/api/v1/datasets/{dataset_id}/chat` | Submit a question to the AI assistant for a completed dataset. |
| `GET` | `/health` | Report whether the FastAPI application responds. |
| `GET` | `/health/db` | Check database connectivity with a `SELECT 1`. |

The API also exposes its OpenAPI documentation at `/docs`.

## Database and migrations

The database contains two main entities:

- `Dataset` stores import metadata, counts, file hash, column mapping, profile, and CSV metadata.
- `Review` stores valid normalized reviews and references its dataset. Deleting a dataset cascades to its reviews.

Alembic configuration is in `alembic.ini`; migration scripts are in `migrations/versions/`. In Compose, the `migrate` service runs `alembic upgrade head` before the API starts.

## Testing

Install the requirements in a Python environment, then run tests from the repository root:

```bash
python -m pytest
```

Tests are organized under `tests/` for ingestion, analytics, API, agent, and frontend behavior. Frontend tests use Streamlit's `AppTest`; API and service tests use test clients and mocks. This suite does not constitute a full integration validation against a live PostgreSQL server or the real Gemini service.

## Current limitations

- The interface has no review search or filters and no paginated review explorer.
- Paginated review retrieval exists as an AI-agent tool, not as a review-browsing UI or public review-list endpoint.
- Chat history is session-scoped and is not stored in PostgreSQL.
- The assistant depends on Gemini credentials and external network connectivity.
- There is no user authentication or authorization.
- There are no formal LLM response-quality evaluations.
- Dependencies are declared without exact version pins.
- Automated tests do not replace end-to-end integration checks with real PostgreSQL and Gemini services.
- Analytics do not currently provide review-level date trends or grouped product, country, and source breakdowns.

## Potential future improvements

The following are possible future directions, not current features:

- Add authenticated users and authorization boundaries for datasets.
- Provide a paginated review explorer with search and filters.
- Add deterministic product, country, source, and review-date analytics where data supports them.
- Persist conversation history and add an evaluation suite for assistant responses.
- Add a dependency lockfile and expand integration testing against PostgreSQL and the external model provider.
