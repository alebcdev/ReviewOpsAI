# ReviewOps AI — Project Guide

## 1. Project overview

ReviewOps AI is an AI-powered customer review intelligence application.

Users can upload CSV files containing customer reviews, even when their column names, number of columns, order and data types are unknown.

An AI agent will analyze uploaded reviews and answer natural-language questions about customer sentiment, topics, ratings, products, statistics and trends.

The project is designed as a professional Data & AI portfolio project, demonstrating practical skills in backend development, data engineering, AI orchestration and containerization.

A fundamental design requirement is that the only mandatory field is the review text. All other metadata fields are optional.

## 2. Main objectives

The application must:

1. Accept CSV files with unknown and variable structures.
2. Automatically inspect and profile uploaded datasets.
3. Detect delimiters, encodings, headers and column types.
4. Identify the review text column and optional metadata columns.
5. Allow users to confirm or correct automatic column mappings.
6. Validate and normalize review records.
7. Preserve original data and row-level traceability.
8. Store normalized records in PostgreSQL.
9. Provide a conversational interface powered by an AI agent.
10. Generate reliable statistics, sentiment analysis, topics and reports.
11. Adapt available analytical capabilities to the information actually present in each dataset.

The application must never invent missing dates, ratings, products, trends or other metadata.

## 3. Technology stack

| Layer | Technology |
|---|---|
| Programming language | Python 3.12 |
| Backend API | FastAPI |
| Data validation | Pydantic |
| Configuration | Pydantic Settings |
| Data processing | Pandas |
| Database | PostgreSQL 17 |
| ORM | SQLAlchemy 2.x |
| Database driver | Psycopg 3 |
| Migrations | Alembic |
| AI framework | LangChain |
| Agent orchestration | LangGraph |
| Frontend | Streamlit |
| Containerization | Docker |
| Service orchestration | Docker Compose |
| Testing | Pytest 9.2.0 |
| IDE | Visual Studio Code |

An external LLM API will be used rather than a large locally hosted model.

The LLM provider and model will be configurable through environment variables. API costs and usage limits must be considered.

## 4. Architecture

The application uses three main services:

- **Frontend:** Streamlit user interface.
- **Backend:** FastAPI application containing business logic, CSV processing, database access and the LangGraph agent.
- **Database:** PostgreSQL for datasets and normalized reviews.

Logical architecture:

```text
User
 |
 v
Streamlit Frontend
 |
 v
FastAPI Backend
 |
 +---- CSV Import and Profiling
 |
 +---- Data Validation and Normalization
 |
 +---- Dataset and Review Persistence
 |
 +---- LangGraph Agent
 |       |
 |       +---- Analytical Tools
 |       +---- Sentiment Analysis
 |       +---- Topic Analysis
 |       +---- Reporting
 |
 v
PostgreSQL
```

The frontend communicates with the backend through the API.

The backend owns database access and business logic.

The LLM must not access PostgreSQL directly. It will interact with controlled analytical tools.

Python and SQL will perform deterministic calculations. The LLM will interpret structured results and formulate natural-language answers.

## 5. CSV ingestion strategy

### 5.1 Fundamental requirement

Uploaded CSV files may have unknown structures.

The application must not assume:

- Fixed column names.
- Fixed column order.
- A fixed number of columns.
- Fixed data types.
- That optional metadata fields are present.

The only mandatory information is the review text.

All other fields are optional and must be detected dynamically.

### 5.2 Import pipeline

The intended ingestion workflow will follow these stages:

1. File upload.
2. Original file storage.
3. File hash calculation.
4. Encoding detection.
5. Delimiter detection.
6. Header inspection.
7. Column profiling and type detection.
8. Review text column identification.
9. Optional metadata identification.
10. Automatic column mapping.
11. Manual mapping confirmation or correction.
12. Data validation.
13. Normalization.
14. Persistence in PostgreSQL.
15. Analytical capability detection.
16. Import summary and error reporting.

The inspection, profiling, role detection, mapping, normalization and validation components have initial implementations.

They are not yet orchestrated by a complete ingestion pipeline.

The next implementation step is to define the pipeline boundaries and integrate the existing components incrementally.

### 5.3 Optional fields

Potential optional fields include:

- Rating.
- Review date.
- Product.
- User identifier.
- Country.
- Source.

The internal normalized schema provides common fields for these attributes.

Unknown or additional columns must remain accessible through the original row data.

### 5.4 Data quality

The ingestion pipeline must explicitly handle:

- Missing values.
- Empty review text.
- Empty rows.
- Invalid records.
- Duplicate records.
- Invalid dates.
- Invalid ratings.
- Inconsistent data types.
- Unknown columns.

Original values must be preserved to maintain traceability.

The application must distinguish between missing information and invalid information.

The initial validator implements these rules:

- Missing or whitespace-only review text makes a record invalid.
- Missing optional values are not errors.
- Invalid optional ratings and dates generate warnings and are normalized to `None`.
- Invalid optional metadata does not automatically invalidate an otherwise usable review.
- Original values remain available in `raw_data`.
- Valid and invalid records are separated in the validation result.
- Structured validation summaries are generated.

The current MVP rating validation rule accepts values between 1 and 5, including decimals. This is an initial business assumption and may need configuration for other rating scales.

Date parsing currently uses Pandas. Ambiguous date formats may require more explicit handling in a later iteration.

### 5.5 Analytical capabilities

Available analytical capabilities must be determined from the actual dataset.

For example:

- Rating distribution requires usable rating values.
- Temporal trends require usable dates.
- Product comparisons require product information.
- Review text analysis requires valid review text.

The system must explain when an analysis cannot be performed because the required information is unavailable.

## 6. Initial database design

The initial database contains two principal entities.

### 6.1 Dataset

Stores metadata about uploaded CSV files.

| Field | Database type | Purpose |
|---|---|---|
| id | UUID | Primary key |
| filename | VARCHAR(255) | Original filename |
| file_hash | VARCHAR(64) | File identification |
| status | VARCHAR(30) | Processing status |
| row_count | INTEGER | Total records |
| valid_row_count | INTEGER | Valid records |
| invalid_row_count | INTEGER | Invalid records |
| original_columns | JSONB | Original column names |
| column_mapping | JSONB | Original-to-normalized mapping |
| column_profile | JSONB | Column profiling |
| capabilities | JSONB | Available analyses |
| csv_metadata | JSONB | CSV inspection metadata |
| created_at | TIMESTAMPTZ | Creation timestamp |

### 6.2 Review

Stores normalized review records.

| Field | Database type | Purpose |
|---|---|---|
| id | UUID | Primary key |
| dataset_id | UUID | Dataset foreign key |
| review_text | TEXT | Mandatory review text |
| rating | NUMERIC(5,2) | Optional rating |
| review_date | TIMESTAMPTZ | Optional review date |
| product | TEXT | Optional product |
| user_id | TEXT | Optional user identifier |
| country | TEXT | Optional country |
| source | TEXT | Optional source |
| raw_data | JSONB | Original row data |
| source_row | INTEGER | Original record position |
| created_at | TIMESTAMPTZ | Creation timestamp |

The relationship between `datasets` and `reviews` uses `ON DELETE CASCADE`.

The JSONB fields preserve flexible metadata and original values.

The initial database migration has been generated, reviewed and successfully applied using Alembic.

### 6.3 Original file storage

The original CSV file must also be preserved in persistent storage.

This functionality is pending implementation.

The storage design must maintain the association between each original file and its dataset record.

## 7. Database configuration and migrations

Database configuration is managed through Pydantic Settings.

Secrets and environment-specific configuration must remain outside the source code.

The SQLAlchemy engine and session management are implemented in:

```text
backend/app/db/session.py
```

The application configuration is implemented in:

```text
backend/app/core/config.py
```

The SQLAlchemy models are implemented in:

```text
backend/app/db/models.py
```

Alembic configuration:

```text
alembic.ini
migrations/
    env.py
    versions/
```

### Common Alembic commands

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

The initial migration is:

```text
fdffa08233c4_create_datasets_and_reviews.py
```

Its revision ID is:

```text
fdffa08233c4
```

The migration has been successfully applied and verified in PostgreSQL.

## 8. AI agent design

The project will use one LangGraph agent with controlled tools.

Planned capabilities:

- Dataset statistics.
- Rating distribution and averages.
- Negative review analysis.
- Topic extraction and categorization.
- Sentiment analysis.
- Product comparisons.
- Temporal trends when dates are available.
- Report generation.

Important constraints:

- No arbitrary SQL generation or execution by the LLM.
- Analytical calculations must be deterministic whenever possible.
- Missing metadata must not be fabricated.
- The agent must communicate when a requested analysis is unsupported by the available data.
- Tools must expose structured inputs and outputs.
- Database access must remain under backend control.

Multi-agent architecture is explicitly out of scope for the MVP.

## 9. Docker environment

The application is orchestrated with Docker Compose.

Services:

| Service | Technology | Port |
|---|---|---:|
| frontend | Streamlit | 8501 |
| api | FastAPI / Uvicorn | 8000 |
| db | PostgreSQL 17 | 5432 |

The frontend and API share the same Python Docker image but run different startup commands.

PostgreSQL uses a named Docker volume for persistent storage.

### Common commands

Start services:

```powershell
docker compose up --build -d
```

Inspect services:

```powershell
docker compose ps
```

View all logs:

```powershell
docker compose logs -f
```

View API logs:

```powershell
docker compose logs -f api
```

View database logs:

```powershell
docker compose logs -f db
```

Stop services:

```powershell
docker compose down
```

The command below removes containers and volumes, including persisted database data. Use it only when intentionally resetting the database:

```powershell
docker compose down -v
```

### Local access

- Frontend: http://localhost:8501
- API: http://localhost:8000
- API health: http://localhost:8000/health
- Database health: http://localhost:8000/health/db
- API documentation: http://localhost:8000/docs

## 10. Development principles

- Develop one task at a time.
- Verify each implementation step before proceeding.
- Keep code modular and maintainable.
- Use environment variables for configuration and secrets.
- Never commit `.env` or credentials.
- Preserve original data and traceability.
- Support unknown CSV structures.
- Treat all metadata except review text as optional.
- Prefer deterministic Python and SQL calculations.
- Keep the LLM responsible for interpretation rather than data computation.
- Avoid unnecessary infrastructure and architectural complexity.
- Prioritize a functional MVP that can be explained and defended in technical interviews.

## 11. MVP scope and exclusions

The MVP should be completed in approximately five intensive development days while maintaining reasonable engineering quality.

Explicitly excluded from the initial scope:

- Multi-agent architecture.
- Kubernetes.
- Kafka.
- Redis without a demonstrated need.
- Complex authentication.
- Complex cloud infrastructure.
- Large locally hosted LLMs.
- Vector databases and embeddings unless a concrete requirement emerges.

## 12. Current implementation status

**Last updated: 2026-11-24**

### Completed and verified

#### Environment and infrastructure

- Python environment configured.
- Git repository initialized.
- Initial project structure created.
- FastAPI application created.
- API health endpoint implemented.
- Database health endpoint implemented.
- Streamlit application created and tested.
- Dockerfile created and tested.
- Docker Compose configured.
- PostgreSQL 17 container running and healthy.
- SQLAlchemy installed and configured.
- PostgreSQL connection verified through SQLAlchemy.
- Pydantic Settings configured.

#### Database foundation

- SQLAlchemy declarative base implemented.
- Dataset and Review models implemented.
- Alembic initialized and configured.
- Initial migration generated and reviewed.
- Initial migration applied successfully.
- `datasets` and `reviews` tables verified in PostgreSQL.
- Foreign key, JSONB fields and relationships implemented.
- Alembic current revision verified.

#### CSV ingestion foundation

The following components have been implemented under:

`backend/app/services/ingestion/`

- `inspector.py`: Basic CSV inspection, encoding detection, delimiter detection, header detection and record counting.
- `profiler.py`: Column profiling, semantic type inference, null statistics, sample values and numeric statistics.
- `role_detector.py`: Semantic column role detection using column names and content-based heuristics.
- `mapper.py`: Automatic column mapping, conflict detection, manual corrections and mapping validation.
- `normalizer.py`: Conversion into a common internal DataFrame structure, preservation of original row values and source record positions.
- `validator.py`: Mandatory review text validation, optional rating and date validation, valid/invalid classification, warnings, errors and validation summaries.

Verified ingestion component scenarios include:

- CSV files with different delimiters.
- UTF-8 and Windows-1252 encoding support.
- Files with and without headers.
- Duplicate and unnamed columns.
- Numeric strings and missing values.
- Automatic role detection and conflicting suggestions.
- Manual mapping corrections.
- Invalid mapping rejection.
- Normalization without modifying the original DataFrame.
- Preservation of original values using positional JSON keys.
- Missing and invalid review text handling.
- Optional rating and date validation.
- Separation of validation errors and warnings.
- Empty DataFrame validation.
- Preservation of original data and source row numbers.

#### Automated tests

Pytest 9.2.0 is installed.

The ingestion test suite currently contains:

- Five automated normalizer tests.
- Fourteen automated validator tests.

Latest verified command:

```powershell
python -m pytest tests/ingestion/ -v
```

Latest result:

```text
19 passed in 1.30s
```

The normalizer and validator have automated pytest coverage. The other ingestion components have been tested individually but do not yet have equivalent automated test coverage.

Important limitations:

- Header and encoding detection remain heuristic.
- Content-based role detection is heuristic and its confidence scores are not statistically calibrated.
- Rating validation currently assumes a 1–5 scale.
- Date parsing may be ambiguous for some input formats.
- The components have not yet been integrated into a complete ingestion workflow.
- Data persistence through the ingestion pipeline is still pending.

### Not yet implemented

- CSV upload endpoint.
- Persistent original CSV file storage.
- File hash calculation and duplicate file detection.
- Complete ingestion pipeline orchestration.
- Explicit user confirmation workflow for uncertain CSV inspection results.
- Duplicate review handling.
- Review persistence through the ingestion pipeline.
- Dataset ingestion status management.
- Analytical capability detection.
- Import summary and error reporting.
- Broader automated test coverage for all ingestion components and the complete pipeline.
- LangGraph agent.
- Analytical tools.
- LLM integration.
- Full frontend/backend integration.

The current frontend is still a placeholder.

The CSV ingestion components are implemented and the normalizer and validator have automated tests, but the complete end-to-end import workflow is not yet available.

## 13. Immediate next development phase

**Day 2 — Integrate the CSV ingestion pipeline**

The next task is to design and implement the orchestration of the existing ingestion components.

The initial pipeline must coordinate:

1. CSV inspection.
2. Column profiling.
3. Semantic role detection.
4. Automatic column mapping.
5. Manual mapping correction.
6. Normalization.
7. Validation.

The workflow must distinguish between the mapping preview stage and the confirmed import stage.

The system must not silently accept uncertain mappings. The user must be able to review and correct the proposed mapping before normalization and validation are executed as a confirmed import.

The pipeline must preserve:

- Original CSV values.
- Original column positions.
- `raw_data`.
- `source_row`.
- Inspection metadata.
- Mapping information.
- Validation errors and warnings.

After pipeline orchestration, the next milestones are:

1. Implement persistent CSV file storage.
2. Implement file hashing and duplicate file detection.
3. Implement the CSV upload endpoint.
4. Persist datasets and valid reviews in PostgreSQL.
5. Detect available analytical capabilities.
6. Generate import summaries and error reports.
7. Expand automated test coverage to the complete ingestion workflow.

Implementation must remain incremental, with each component tested before moving to the next stage.