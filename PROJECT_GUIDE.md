# ReviewOps AI — Project Guide

## 1. Project overview

ReviewOps AI is an AI-powered customer review intelligence application.

The application allows users to upload CSV files containing customer reviews, regardless of their original column names or structure.

An AI agent will analyze the uploaded reviews and answer natural-language questions about customer sentiment, topics, ratings, products and trends.

The project is designed as a professional Data & AI portfolio project, demonstrating practical skills in backend development, data engineering, AI orchestration and containerization.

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

The review text is the only mandatory field. Optional fields determine which analytical capabilities are available.

The application must never invent missing dates, ratings, products or trends.

## 3. Technology stack

| Layer | Technology |
|---|---|
| Programming language | Python 3.12 |
| Backend API | FastAPI |
| Data validation | Pydantic |
| Data processing | Pandas |
| Database | PostgreSQL 17 |
| ORM | SQLAlchemy 2.x |
| AI framework | LangChain |
| Agent orchestration | LangGraph |
| Frontend | Streamlit |
| Containerization | Docker |
| Service orchestration | Docker Compose |
| Testing | Pytest |
| IDE | Visual Studio Code |

An external LLM API will be used rather than a large locally hosted model.

## 4. Architecture

The application will use three main services:

- **Frontend:** Streamlit user interface.
- **Backend:** FastAPI application containing business logic, CSV processing and the LangGraph agent.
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

The LLM must not access PostgreSQL directly.

The agent will use controlled analytical tools. Python and SQL will perform deterministic calculations, while the LLM will interpret results and formulate natural-language answers.

## 5. CSV ingestion strategy

Uploaded CSV files may contain unknown column names and structures.

The ingestion pipeline will follow these stages:

1. File upload.
2. Encoding and delimiter detection.
3. Header and column inspection.
4. Data profiling.
5. Automatic column mapping.
6. Manual mapping confirmation.
7. Data validation.
8. Normalization into a common schema.
9. Persistence in PostgreSQL.

Potential optional fields include:

- Rating
- Review date
- Product
- User identifier
- Country
- Source

Original values must be preserved to maintain traceability.

Invalid rows, missing values and duplicates must be handled explicitly.

## 6. Initial database design

The initial data model will contain two principal entities.

### Dataset

Stores metadata about uploaded CSV files:

- id
- filename
- upload date
- file hash
- number of records
- detected columns
- confirmed column mapping
- available analytical capabilities
- processing status

### Review

Stores normalized review records:

- id
- dataset_id
- review_text
- rating
- review_date
- product
- user_id
- country
- raw_data (JSONB)
- source_row

The original CSV file will also be preserved in persistent storage.

The schema may evolve as implementation requirements become clearer.

## 7. AI agent design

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
- Analytical calculations must be deterministic.
- Missing metadata must not be fabricated.
- The agent must communicate when a requested analysis is not supported by the available data.

Multi-agent architecture is explicitly out of scope for the MVP.

## 8. Docker environment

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

View logs:

```powershell
docker compose logs -f
```

View a specific service:

```powershell
docker compose logs -f api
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
- API documentation: http://localhost:8000/docs

## 9. Development principles

- Develop one task at a time.
- Verify each implementation step before proceeding.
- Keep code modular and maintainable.
- Use environment variables for configuration and secrets.
- Never commit `.env` or credentials.
- Preserve source data and traceability.
- Prefer deterministic Python/SQL calculations.
- Keep the LLM responsible for interpretation rather than data computation.
- Avoid unnecessary infrastructure and architectural complexity.
- Prioritize a functional MVP that can be explained and defended in technical interviews.

## 10. MVP scope and exclusions

The MVP should be completed in approximately five intensive development days, while maintaining reasonable engineering quality.

Explicitly excluded from the initial scope:

- Multi-agent architecture.
- Kubernetes.
- Kafka.
- Redis without a demonstrated need.
- Complex authentication.
- Complex cloud infrastructure.
- Large locally hosted LLMs.
- Vector databases and embeddings unless a concrete requirement emerges.

## 11. Current implementation status

As of 2026-11-23:

### Completed and verified

- Python environment configured.
- Git repository initialized.
- Initial project structure created.
- FastAPI application created.
- Health endpoint implemented and tested.
- Streamlit application created and tested.
- Dockerfile created and tested.
- Docker Compose configured.
- PostgreSQL 17 container running and healthy.
- Frontend, API and database containers started successfully.
- Frontend and API access verified through the host machine.

### Not yet implemented

- SQLAlchemy integration.
- Actual FastAPI-to-PostgreSQL connection.
- Database models and migrations.
- CSV upload and ingestion.
- Data profiling and mapping.
- Review persistence.
- LangGraph agent.
- Analytical tools.
- LLM integration.
- Full frontend/backend integration.
- Automated tests.

The current frontend is a placeholder. The current API only exposes the initial health endpoint.

## 12. Immediate next development phase

**Day 2 — Backend and database foundation**

The next tasks are:

1. Review dependencies and configuration.
2. Configure PostgreSQL connection settings.
3. Integrate SQLAlchemy 2.x.
4. Implement database session management.
5. Create initial database models.
6. Verify actual database connectivity through FastAPI.
7. Design the CSV ingestion service.

All implementation work must be verified before being marked complete.