# ReviewOps AI — Project Status

**Last updated:** 2026-11-25 
**Current phase:** Day 2 — Backend, database and CSV ingestion  
**Overall status:** CSV ingestion workflow, HTTP confirmation endpoint and PostgreSQL persistence implemented and tested. Full test suite passing.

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

Streamlit → FastAPI → Services → PostgreSQL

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
| Testing | Pytest 9.2.0 | Implemented |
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
- [x] CSV upload endpoint implemented: `POST /api/v1/ingestions`.
- [x] CSV extension validation implemented.
- [x] Empty file validation implemented.
- [x] Upload size limit implemented: 25 MB.
- [x] Files stored using UUID-based filenames.
- [x] Original uploaded filename preserved in metadata.
- [x] Ingestion preparation executed through the existing pipeline.
- [x] File cleanup implemented when processing fails.
- [x] Blocking ingestion processing moved to a threadpool.
- [x] HTTP confirmation endpoint implemented: `POST /api/v1/ingestions/{ingestion_id}/confirm`.
- [x] Manual mapping corrections accepted by the confirmation endpoint.
- [x] Confirmed ingestion persisted to PostgreSQL.
- [x] Transaction rollback implemented when persistence fails.
- [x] Upload files and associated metadata cleaned up after successful confirmation.

The ingestion API now exposes two stages:

1. Upload and preparation: inspection, profiling, role detection, mapping proposal and preview.
2. Confirmation: mapping application, normalization, validation and PostgreSQL persistence.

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
- [x] Dataset persistence implemented.
- [x] Normalized review persistence implemented.
- [x] File hash calculation implemented.
- [x] Decimal and datetime conversion handled before persistence.
- [x] Database transaction and rollback behavior tested.
- [x] Real persistence verified through a PostgreSQL query.

Current migration:

`fdffa08233c4_create_datasets_and_reviews`

**Important:** PostgreSQL persistence is now implemented and verified. Duplicate file detection is not yet implemented.

### Frontend

- [x] Streamlit installed.
- [x] Initial Streamlit application created.
- [x] Frontend tested inside Docker.
- [x] Frontend accessible at `http://localhost:8501`.

The frontend remains a placeholder interface and is not yet integrated with the ingestion API.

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
- [x] Persistent upload volume configured for the API.
- [x] Upload directory configurable through `UPLOADS_DIR`.
- [x] Docker Compose configuration validated.

Current upload configuration:

- Application default: `data/uploads`
- Docker container path: `/app/data/uploads`
- Docker volume: `uploads_data`

The original CSV is temporarily stored in the persistent Docker upload volume during ingestion. After successful confirmation and database persistence, the uploaded CSV and its associated metadata files are cleaned up.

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

#### Ingestion pipeline — `pipeline.py`

- [x] Inspection, loading, profiling, role detection and mapping orchestrated.
- [x] Automatic mapping generated.
- [x] Positional preview generated.
- [x] Duplicate column names preserved in the preview.
- [x] Manual mapping corrections supported.
- [x] Normalization and validation executed after mapping confirmation.
- [x] Original DataFrame preserved without modification.
- [x] Valid and invalid records returned with a validation summary.
- [x] Service-level preparation and confirmation stages implemented.
- [x] Pipeline connected to the HTTP confirmation endpoint.
- [x] Confirmed valid records passed to the persistence service.

The prepared ingestion is represented between HTTP requests by the uploaded CSV and its associated metadata. The confirmation endpoint reloads and processes the CSV before applying the final mapping and persisting the result.

### CSV upload and confirmation API

Implemented under `backend/app/api/routes/ingestion.py`.

**Upload endpoint:**

`POST /api/v1/ingestions`

- [x] Multipart CSV upload.
- [x] Filename validation and path sanitization.
- [x] CSV extension validation.
- [x] Empty file rejection.
- [x] 25 MB upload limit.
- [x] UUID-based file storage.
- [x] Persistent upload directory configured.
- [x] Ingestion preparation invoked.
- [x] Metadata and preview returned.
- [x] HTTP 422 returned for pipeline validation errors.
- [x] HTTP 500 behavior tested for unexpected errors.
- [x] Temporary file cleanup on errors.
- [x] File closure guaranteed.

**Confirmation endpoint:**

`POST /api/v1/ingestions/{ingestion_id}/confirm`

- [x] Uploaded ingestion retrieved using its UUID.
- [x] Associated metadata retrieved.
- [x] CSV preparation executed again before confirmation.
- [x] Automatic mapping applied.
- [x] Manual mapping corrections supported.
- [x] Mapping and validation errors handled.
- [x] File SHA-256 hash calculated.
- [x] Dataset and valid reviews persisted to PostgreSQL.
- [x] Transaction rollback handled by the persistence service.
- [x] Dataset identifier and ingestion summary returned.
- [x] Uploaded files cleaned up after successful persistence.

The complete ingestion flow has been tested through the API and verified against the actual PostgreSQL database.

### PostgreSQL persistence

Implemented under `backend/app/services/ingestion/persistence.py`.

- [x] Dataset creation implemented.
- [x] Valid review records converted into database models.
- [x] Original data stored in JSONB.
- [x] Original source row preserved.
- [x] Optional review fields persisted.
- [x] Rating converted to `Decimal` where applicable.
- [x] Pandas timestamps converted to Python datetimes.
- [x] Dataset and reviews saved in a single transaction.
- [x] Commit and refresh implemented.
- [x] Rollback implemented when an exception occurs.
- [x] Invalid persistence input rejected.
- [x] Persistence unit tests implemented.

**Real PostgreSQL verification:**

A CSV containing four reviews was uploaded and confirmed through the API.

The confirmation response returned:

- Dataset ID: `7adc713f-395e-4694-a0ba-13d82658a189`
- Status: `completed`
- Total records: 4
- Valid records: 4
- Invalid records: 0

A direct SQL query against PostgreSQL confirmed:

| Database field | Verified value |
|---|---:|
| Row count | 4 |
| Valid row count | 4 |
| Invalid row count | 0 |
| Stored reviews | 4 |

This confirms that the ingestion workflow successfully persists the dataset and its normalized reviews in PostgreSQL.

### Automated ingestion tests

- [x] Pytest 9.2.0 installed.
- [x] Loader tests implemented.
- [x] Normalizer mapping validation tests implemented.
- [x] Validator tests implemented.
- [x] Complete pipeline tests implemented.
- [x] API upload tests implemented.
- [x] CSV inspector fallback tests implemented.
- [x] Ambiguous delimiter behavior tested.
- [x] Multiline quoted fields tested.
- [x] API error handling and file cleanup tested.
- [x] Persistence tests implemented.
- [x] Persistence rollback tested.
- [x] Full test suite executed successfully after persistence integration.

Latest verified command:

`python -m pytest -v`

Latest result:

**54 passed in 4.24s**

Test distribution:

| Component | Tests | Result |
|---|---:|---|
| API | 6 | Passed |
| Inspector | 2 | Passed |
| Loader | 14 | Passed |
| Normalizer mapping checks | 5 | Passed |
| Persistence | 3 | Passed |
| Pipeline | 10 | Passed |
| Validator | 14 | Passed |
| **Total** | **54** | **Passed** |

### Sample CSV files

The following sample files are version-controlled under `data/samples/`:

- `api_upload_reviews.csv`
- `test_encoding.csv`
- `test_no_header.csv`
- `test_pipe.csv`
- `test_reviews.csv`
- `test_tab.csv`

`test_encoding.csv` currently contains UTF-8 with BOM. It does not yet test Windows-1252 encoding specifically.

Two manual diagnostic scripts for delimiter fallback were removed after their scenarios were converted into automated tests in `tests/ingestion/test_inspector.py`.

## 5. Current database design

Two principal tables have been created and verified.

### Dataset

Stores uploaded dataset metadata and ingestion information.

Fields:

- `id`: UUID primary key.
- `filename`: Original filename.
- `file_hash`: SHA-256 file hash.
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

The original uploaded CSV is temporarily stored in the persistent Docker upload volume during ingestion. The normalized dataset and valid reviews are persisted in PostgreSQL.

## 6. Current Docker services

| Service | Container port | Host port | Status |
|---|---:|---:|---|
| Frontend | 8501 | 8501 | Running |
| API | 8000 | 8000 | Running |
| PostgreSQL | 5432 | 5432 | Running |

The user has confirmed that the services have already been running.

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

The PostgreSQL and upload volumes are persistent and are not removed by `docker compose down`.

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

- [ ] Duplicate file detection using the calculated SHA-256 hash.
- [ ] Explicit user confirmation workflow for uncertain encoding, delimiter and header detection.
- [ ] Dataset capability detection.
- [ ] More complete handling and reporting of invalid records.
- [ ] Duplicate review detection and handling.
- [ ] Frontend integration with the ingestion API.
- [ ] LangGraph agent and analytical tools.
- [ ] LLM integration.
- [ ] Chat interface.
- [ ] Analytical reports.

The current frontend remains a placeholder interface.

The backend ingestion and persistence workflow is implemented and verified, but the complete user-facing application is not yet available.

## 9. Next milestone — AI agent and analytical capabilities

The next development phase will focus on building the AI analysis layer on top of the existing ingestion and database foundation.

The agent must operate on persisted datasets and use controlled analytical tools. It must not execute arbitrary SQL or access PostgreSQL directly.

Planned implementation:

1. Review the existing backend architecture and dependencies.
2. Install and configure LangChain and LangGraph.
3. Define the agent state and workflow.
4. Implement controlled analytical tools using Python and SQLAlchemy.
5. Support dataset-aware analysis.
6. Integrate an external LLM API.
7. Implement natural-language responses grounded in actual dataset results.
8. Add tests for the agent and its analytical tools.

The agent must adapt its responses to the information actually available in each dataset.

It must not invent missing ratings, dates, products, trends or other analytical results.

The frontend chat interface and reporting capabilities will follow once the backend agent is functional.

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

## 11. Git status and latest commit

Latest known commit:

`fcf72c4 feat: add CSV ingestion API endpoint`

This commit includes:

- CSV upload endpoint.
- Upload directory configuration.
- Persistent upload volume in Docker Compose.
- `python-multipart` dependency.
- API tests.
- Inspector fallback tests.
- CSV sample files.
- `.gitignore` updates.

The persistence implementation and its tests have passed the full test suite and have been verified against PostgreSQL.

**Pending:** Commit the persistence and confirmation endpoint changes together with this status update.

Latest verified full test suite:

`54 passed in 4.24s`

**Current development milestone: Day 2 — CSV ingestion, HTTP confirmation and PostgreSQL persistence implemented and verified.**