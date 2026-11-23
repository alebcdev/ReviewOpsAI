# ReviewOps AI — Project Status

**Last updated:** 2026-11-23  
**Current phase:** Day 2 — Backend and database foundation
**Overall status:** Initial backend and database foundation implemented and verified. CSV ingestion pending.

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
| Data processing | Pandas | Installed |
| ORM | SQLAlchemy 2.x | Implemented |
| Database | PostgreSQL 17 | Implemented |
| Database driver | Psycopg 3 | Implemented |
| Configuration | Pydantic Settings | Implemented |
| Database migrations | Alembic | Implemented |
| AI orchestration | LangChain / LangGraph | Planned |
| Frontend | Streamlit | Initial implementation |
| Containers | Docker | Implemented |
| Orchestration | Docker Compose | Implemented |
| Testing | Pytest | Planned |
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

The following functionality has not yet been implemented:

- [ ] CSV upload endpoint.
- [ ] Original CSV file storage in a persistent volume.
- [ ] Encoding detection.
- [ ] Delimiter detection.
- [ ] Header detection.
- [ ] CSV profiling and column type detection.
- [ ] Automatic review text identification.
- [ ] Automatic optional column mapping.
- [ ] Manual column mapping correction.
- [ ] Data validation and normalization.
- [ ] Handling of empty rows, nulls and duplicates.
- [ ] Review persistence through the import pipeline.
- [ ] Dataset ingestion status management.
- [ ] Analytical capability detection.
- [ ] LangGraph agent and analytical tools.
- [ ] LLM integration.
- [ ] Frontend-to-backend integration.
- [ ] Automated tests.

The current frontend remains a placeholder interface.

The database schema exists, but the CSV ingestion pipeline has not yet been implemented.

## 9. Next milestone — CSV ingestion

The next development phase will focus on designing and implementing a robust CSV ingestion pipeline.

The pipeline must support unknown CSV structures without assuming fixed column names, column order, number of columns or data types.

Only the review text is mandatory. Optional fields must be detected and mapped when available.

Planned stages:

1. File upload and persistent storage.
2. File hash calculation and duplicate file detection.
3. Encoding and delimiter detection.
4. Header inspection.
5. Column profiling and type detection.
6. Review text identification.
7. Automatic optional field mapping.
8. Manual mapping correction.
9. Validation and normalization.
10. Persistence in PostgreSQL.
11. Dataset capability detection.
12. Import summary and error reporting.

Original data and row-level traceability must be preserved.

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