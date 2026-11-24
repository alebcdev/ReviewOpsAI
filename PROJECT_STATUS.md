# ReviewOps AI — Project Status

**Last updated:** 2026-11-24
**Current phase:** Day 2 — Backend, database and CSV ingestion foundation
**Overall status:** Initial backend and database foundation implemented and verified. Eight CSV ingestion components implemented, including the complete in-memory ingestion pipeline. All 43 ingestion tests passing. API integration and PostgreSQL persistence pending.

## 1. Project objective

ReviewOps AI is an AI-powered customer review analysis application.

Users will be able to upload CSV files containing customer reviews, regardless of their original column names or structure, and interact with an AI agent to analyze customer feedback, sentiment, topics, ratings, statistics and trends.

The application is being developed as a professional Data & AI portfolio project.

A fundamental requirement is that CSV files may have unknown and variable structures. The only mandatory information is the review text. All other fields are optional.

## 2. Current architecture

The application uses three Docker Compose services:

- **Frontend:** Streamlit
- **Backend:** FastAPI
- **Database:** PostgreSQL 17

Architecture:

Streamlit → FastAPI → PostgreSQL

The services communicate through the Docker Compose internal network.

The backend owns business logic, data processing, database access and the AI agent.

The LLM will not access PostgreSQL directly. It will interact with controlled analytical tools.

## 3. Technology stack

| Component | Technology | Status |
|---|---|---|
| Language | Python 3.12 | Implemented |
| API | FastAPI | Implemented |
| Data validation | Pydantic | Installed |
| Data processing | Pandas | Implemented |
| ORM | SQLAlchemy 2.x | Implemented |
| Database | PostgreSQL 17 | Implemented |
| Database driver | Psycopg 3 | Implemented |
| Configuration | Pydantic Settings | Implemented |
| Database migrations | Alembic | Implemented |
| AI orchestration | LangChain / LangGraph | Planned |
| Frontend | Streamlit | Initial implementation |
| Containers | Docker | Implemented |
| Orchestration | Docker Compose | Implemented |
| Testing | Pytest 9.2.0 | Installed and ingestion tests implemented |
| IDE | Visual Studio Code | In use |

An external LLM API will be used rather than a large locally hosted model.

## 4. Completed work

### Environment and repository

- [x] Python 3.12.5 installed and verified.
- [x] Python virtual environment created.
- [x] Git repository initialized with `main` branch.
- [x] `.gitignore` configured.
- [x] `.env.example` created.
- [x] Project structure initialized.
- [x] Initial Git commits created.

### Backend

- [x] FastAPI application created.
- [x] Health endpoint implemented: `GET /health`.
- [x] Database health endpoint implemented: `GET /health/db`.
- [x] Swagger documentation available at `/docs`.
- [x] API tested inside Docker.
- [x] PostgreSQL connectivity verified through SQLAlchemy.
- [x] Database configuration implemented using Pydantic Settings.
- [x] SQLAlchemy engine and session management implemented.

### Database

- [x] PostgreSQL 17 configured in Docker Compose.
- [x] SQLAlchemy declarative base implemented.
- [x] `Dataset` model implemented.
- [x] `Review` model implemented.
- [x] UUID primary keys configured.
- [x] JSONB metadata and original data fields configured.
- [x] Optional review metadata fields configured.
- [x] Dataset-review relationship implemented.
- [x] Foreign key with `ON DELETE CASCADE` configured.
- [x] Alembic installed and initialized.
- [x] Alembic connected to application settings and model metadata.
- [x] Initial migration generated and reviewed.
- [x] Initial migration applied successfully.
- [x] Physical database tables verified in PostgreSQL.
- [x] Alembic current revision verified.

Current migration:

`fdffa08233c4_create_datasets_and_reviews`

### Frontend

- [x] Streamlit installed.
- [x] Initial Streamlit application created.
- [x] Frontend tested inside Docker.
- [x] Frontend accessible at `http://localhost:8501`.

### Docker infrastructure

- [x] Dockerfile created and tested.
- [x] Docker Compose configured.
- [x] PostgreSQL persistent volume configured.
- [x] PostgreSQL healthcheck configured.
- [x] API, frontend and database services started successfully.
- [x] Services verified using `docker compose ps`.
- [x] FastAPI health endpoint verified.
- [x] Database health endpoint verified.
- [x] Streamlit and Swagger UI verified through browser.

### CSV ingestion foundation

Eight ingestion components have been implemented under `backend/app/services/ingestion/`.

#### CSV inspection — `inspector.py`

- [x] Basic file existence and file type checks.
- [x] Empty file detection.
- [x] UTF-8 BOM-aware encoding detection.
- [x] Windows-1252 fallback.
- [x] Delimiter detection using `csv.Sniffer`.
- [x] Structural delimiter fallback when Sniffer fails.
- [x] Ambiguous delimiter detection requiring user confirmation.
- [x] Header detection using `csv.Sniffer`.
- [x] Original column names preserved.
- [x] Column count and data record count calculated.
- [x] Multiline quoted records supported by the structural fallback.
- [x] Tested with semicolon, comma, tab and pipe-delimited CSV examples.
- [x] Tested with files containing headers and without headers.

Header and encoding detection remain heuristic and may require user confirmation.

#### Column profiling — `profiler.py`

- [x] Per-column profiling implemented.
- [x] Original Pandas dtype preserved in profiling metadata.
- [x] Semantic text and numeric type inference implemented.
- [x] Numeric strings conservatively identified.
- [x] Null count and null percentage calculated.
- [x] Unique value count calculated.
- [x] Sample values extracted.
- [x] Average text length calculated.
- [x] Numeric minimum, maximum, mean and median calculated.
- [x] Duplicate column names handled by positional indexing.
- [x] Original DataFrame is not modified.

#### Column role detection — `role_detector.py`

- [x] Column name normalization implemented.
- [x] Multilingual role synonyms implemented.
- [x] Review text identification using column names.
- [x] Review text identification using content heuristics.
- [x] Confidence scores and confidence levels implemented.
- [x] Detection method and explanation recorded.
- [x] Conflicting role suggestions identified.
- [x] Duplicate column names handled by column position.
- [x] Tests performed with long reviews, short reviews, numeric values and product names.

Content-based detection is heuristic and its confidence scores are not statistically calibrated.

#### Column mapping — `mapper.py`

- [x] Supported semantic roles defined.
- [x] Automatic mapping generated from role detections.
- [x] Conflicting automatic assignments are not accepted.
- [x] Manual mapping corrections implemented.
- [x] Unknown roles rejected.
- [x] Invalid column positions rejected.
- [x] Duplicate role assignments rejected.
- [x] Mandatory `review_text` assignment enforced.
- [x] Mapping metadata and assignment details generated.
- [x] Manual conflict resolution tested.

Supported roles:

- `review_text`
- `rating`
- `product`
- `review_date`
- `user_id`
- `country`
- `source`

Only `review_text` is mandatory.

#### Data normalization — `normalizer.py`

- [x] Normalized DataFrame structure implemented.
- [x] Mapping based on column positions rather than column names.
- [x] Duplicate original column names supported.
- [x] Empty original column names supported.
- [x] Optional fields represented as `None` when not mapped.
- [x] Original row values preserved in `raw_data`.
- [x] Original columns preserved using positional JSON keys.
- [x] Missing values converted to Python `None` for JSON compatibility.
- [x] `source_row` assigned using a 1-based data record ordinal.
- [x] Original DataFrame is not modified.
- [x] Invalid mappings rejected.
- [x] Five automated pytest cases implemented for invalid mappings.

The normalizer does not perform data cleaning, type correction or record rejection. These responsibilities belong to the validation stage.

#### Data validation — `validator.py`

- [x] Mandatory review text validation implemented.
- [x] Missing and whitespace-only review text classified as invalid.
- [x] Review text whitespace normalized.
- [x] Optional rating validation implemented.
- [x] Numeric ratings between 1 and 5 accepted, including decimals.
- [x] Non-numeric, boolean, non-finite and out-of-range ratings generate warnings.
- [x] Optional review date parsing implemented.
- [x] Invalid dates generate warnings.
- [x] Missing optional values are not treated as errors.
- [x] Invalid optional metadata is set to `None` without invalidating an otherwise usable review.
- [x] Original values preserved in `raw_data`.
- [x] `source_row` preserved.
- [x] Valid and invalid records separated.
- [x] Structured validation errors and warnings generated.
- [x] Validation summary generated.
- [x] Empty DataFrame handling implemented.
- [x] Original DataFrame is not modified.

The current MVP rating validation rule accepts values between 1 and 5. This is an explicit initial business assumption and may require configuration for datasets using other rating scales.

Date parsing uses Pandas and may interpret ambiguous date formats heuristically. More explicit date-format handling can be considered when integrating the ingestion workflow.

#### CSV loader — `loader.py`

- [x] CSV loading based on inspection metadata.
- [x] Detected encoding and delimiter applied.
- [x] Files with and without headers supported.
- [x] Original column names restored.
- [x] Duplicate column names preserved.
- [x] Leading zeros preserved by loading values as objects.
- [x] Literal `NA` values preserved.
- [x] Empty CSV files handled.
- [x] Invalid metadata rejected.
- [x] Column count consistency checked.
- [x] Fourteen automated pytest cases implemented.

#### Ingestion pipeline — `pipeline.py`

- [x] Inspection, loading, profiling, role detection and mapping orchestrated.
- [x] Automatic mapping generated.
- [x] Positional preview generated.
- [x] Duplicate column names preserved in the preview.
- [x] Manual mapping corrections supported.
- [x] Normalization and validation executed after mapping confirmation.
- [x] Original DataFrame preserved without modification.
- [x] Valid and invalid records returned with a validation summary.
- [x] Ten automated pytest cases implemented.

The pipeline currently keeps the DataFrame in memory between preparation and confirmation. This is suitable for the current service-level implementation but is not yet a persistent workflow across independent HTTP requests.

#### Automated ingestion tests

- [x] Pytest 9.2.0 installed.
- [x] Loader tests implemented.
- [x] Normalizer mapping validation tests implemented.
- [x] Validator tests implemented.
- [x] Complete pipeline tests implemented.
- [x] Parameterized tests used for invalid mappings and ratings.
- [x] Manual and automatic mapping tested.
- [x] Original data preservation tested.
- [x] Full ingestion test suite executed successfully.

Latest verified command:

`python -m pytest tests/ingestion/ -v`

Latest result:

**43 passed in 1.47s**

Test distribution:

| Component | Tests | Result |
|---|---:|---|
| Loader | 14 | Passed |
| Normalizer mapping checks | 5 | Passed |
| Validator | 14 | Passed |
| Pipeline | 10 | Passed |
| Total | 43 | Passed |

## 5. Current database design

Two principal tables have been created and verified.

### Dataset

Stores uploaded dataset metadata and ingestion information.

Fields:

- `id`: UUID primary key.
- `filename`: Original filename.
- `file_hash`: File hash.
- `status`: Processing status.
- `row_count`: Total records.
- `valid_row_count`: Valid records.
- `invalid_row_count`: Invalid records.
- `original_columns`: Original CSV columns (JSONB).
- `column_mapping`: Original-to-normalized mapping (JSONB).
- `column_profile`: Column profiling information (JSONB).
- `capabilities`: Available analytical capabilities (JSONB).
- `csv_metadata`: CSV inspection metadata (JSONB).
- `created_at`: Creation timestamp.

### Review

Stores normalized review records.

Fields:

- `id`: UUID primary key.
- `dataset_id`: Foreign key to `datasets.id`.
- `review_text`: Mandatory review text.
- `rating`: Optional numeric rating.
- `review_date`: Optional review date.
- `product`: Optional product.
- `user_id`: Optional user identifier.
- `country`: Optional country.
- `source`: Optional source.
- `raw_data`: Original row data (JSONB).
- `source_row`: Original record position.
- `created_at`: Creation timestamp.

The relationship between datasets and reviews uses `ON DELETE CASCADE`.

The database schema supports optional metadata and preservation of unknown CSV attributes through JSONB.

The original CSV file itself still needs to be implemented in persistent file storage.

## 6. Current Docker services

| Service | Container port | Host port | Status |
|---|---:|---:|---|
| Frontend | 8501 | 8501 | Verified |
| API | 8000 | 8000 | Verified |
| PostgreSQL | 5432 | 5432 | Healthy |

Start services:

```powershell
docker compose up --build -d
```

Check service status:

```powershell
docker compose ps
```

View logs:

```powershell
docker compose logs -f
```

Stop services:

```powershell
docker compose down
```

The PostgreSQL data volume is persistent and is not removed by `docker compose down`.

## 7. Database migration commands

Generate a migration:

```powershell
alembic revision --autogenerate -m "migration description"
```

Apply migrations:

```powershell
alembic upgrade head
```

Check current revision:

```powershell
alembic current
```

View migration history:

```powershell
alembic history
```

The first migration has been successfully applied and verified.

## 8. Current limitations and pending functionality

The following functionality has not yet been implemented or fully integrated:

- [ ] Complete CSV upload endpoint.
- [ ] Original CSV file storage in a persistent volume.
- [ ] File hash calculation and duplicate file detection.
- [ ] Explicit user confirmation workflow for uncertain encoding, delimiter and header detection.
- [ ] Integration of inspection, profiling, detection, mapping, normalization and validation.
- [ ] Duplicate review detection and handling.
- [ ] Review persistence through the import pipeline.
- [ ] Dataset ingestion status management.
- [ ] Dataset capability detection.
- [ ] Import summary and error reporting.
- [ ] HTTP integration of the ingestion preparation and confirmation stages.
- [ ] Temporary or persistent storage to maintain prepared datasets between HTTP requests.
- [ ] Broader automated coverage for CSV inspection and semantic role detection.
- [ ] LangGraph agent and analytical tools.
- [ ] LLM integration.
- [ ] Frontend-to-backend integration.

The current frontend remains a placeholder interface.

The eight ingestion components are implemented and orchestrated by a service-level pipeline. The complete end-to-end workflow is not yet available through the API, and PostgreSQL persistence has not been integrated into the pipeline.

## 9. Next milestone — Complete CSV ingestion

The next development phase will focus on integrating the existing CSV ingestion components into a controlled pipeline.

The pipeline must support unknown CSV structures without assuming fixed column names, column order, number of columns or data types.

Only `review_text` is mandatory. Optional fields must be detected and mapped when available.

Current implementation progress:

1. File upload and persistent storage — Pending.
2. File hash calculation and duplicate file detection — Pending.
3. Encoding and delimiter detection — Basic implementation completed.
4. Header inspection — Basic implementation completed.
5. Column profiling and type detection — Basic implementation completed.
6. Review text identification — Basic implementation completed.
7. Automatic optional field mapping — Basic implementation completed.
8. Manual mapping correction — Basic implementation completed.
9. Data normalization — Implemented and covered by automated tests.
10. Data validation — Implemented and covered by automated tests.
11. Pipeline orchestration — Implemented and covered by automated tests.
12. Persistence in PostgreSQL — Pending.
13. Dataset capability detection — Pending.
14. Import summary and error reporting — Pending.

Original data and row-level traceability must be preserved.

The service-level pipeline exposes two stages:

- `prepare_ingestion()`: inspects, loads and profiles the CSV, detects semantic roles, proposes a mapping and generates a preview.
- `confirm_ingestion()`: applies automatic or manually corrected mappings, normalizes the records and validates them.

The current implementation retains the Pandas DataFrame in memory between these stages. An HTTP-compatible mechanism for preserving this state must be designed before exposing the workflow through separate API requests.

## 10. Development principles

- Build incrementally and verify each task.
- Keep architecture simple and maintainable.
- Support CSV files with unknown structures.
- Never assume optional fields exist.
- Preserve original CSV data and traceability.
- Never invent missing dates, ratings, products or trends.
- Use Python and SQL for deterministic calculations.
- Use the LLM for interpretation and natural-language responses.
- Never allow the LLM to execute arbitrary SQL.
- Prioritize a functional, demonstrable MVP over unnecessary complexity.
- Keep normalization separate from validation and persistence.
- Use column positions to preserve the identity of duplicate or unnamed original columns.