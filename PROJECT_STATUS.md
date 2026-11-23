# ReviewOps AI — Project Status

**Last updated:** 2026-11-23  
**Current phase:** Day 1 — Environment and Docker infrastructure  
**Overall status:** Day 1 infrastructure completed and verified

## 1. Project objective

ReviewOps AI is an AI-powered customer review analysis application.

Users will be able to upload CSV files containing customer reviews and interact with an AI agent to analyze customer feedback, sentiment, topics, ratings, statistics and trends.

The application is being developed as a professional Data & AI portfolio project.

## 2. Current architecture

The application uses three Docker Compose services:

- **Frontend:** Streamlit
- **Backend:** FastAPI
- **Database:** PostgreSQL 17

Architecture:

Streamlit → FastAPI → PostgreSQL

The services communicate through the Docker Compose internal network.

The backend will own the business logic, data processing and AI agent. The LLM will not access PostgreSQL directly.

## 3. Technology stack

| Component | Technology |
|---|---|
| Language | Python 3.12 |
| API | FastAPI |
| Data validation | Pydantic |
| Data processing | Pandas |
| ORM | SQLAlchemy 2.x (planned) |
| Database | PostgreSQL 17 |
| AI orchestration | LangChain / LangGraph (planned) |
| Frontend | Streamlit |
| Containers | Docker |
| Orchestration | Docker Compose |
| Testing | Pytest (planned) |
| IDE | Visual Studio Code |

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

- [x] FastAPI installed.
- [x] Initial FastAPI application created.
- [x] Health endpoint implemented: `GET /health`.
- [x] Swagger documentation available at `/docs`.
- [x] API tested locally.
- [x] API tested inside Docker.

### Frontend

- [x] Streamlit installed.
- [x] Initial Streamlit application created.
- [x] Frontend tested inside Docker.
- [x] Frontend accessible at `http://localhost:8501`.

### Docker infrastructure

- [x] Dockerfile created and tested.
- [x] Docker image `reviewops-ai:v1` built and executed.
- [x] Docker image `reviewops-ai:v2` built and API tested.
- [x] Docker image `reviewops-ai:v3` built with Streamlit.
- [x] `docker-compose.yml` created.
- [x] PostgreSQL 17 service configured.
- [x] PostgreSQL healthcheck configured.
- [x] Persistent PostgreSQL volume configured.
- [x] API, frontend and database services started successfully.
- [x] All three services verified with `docker compose ps`.
- [x] FastAPI health endpoint verified through Docker Compose.
- [x] Streamlit and Swagger UI verified through browser.

## 5. Current Docker services

| Service | Container port | Host port | Status |
|---|---:|---:|---|
| Frontend | 8501 | 8501 | Verified |
| API | 8000 | 8000 | Verified |
| PostgreSQL | 5432 | 5432 | Healthy |

Start the application:

```powershell
docker compose up --build -d
```

Check service status:

```powershell
docker compose ps
```

Stop services:

```powershell
docker compose down
```

The PostgreSQL data volume is persistent and is not removed by `docker compose down`.

## 6. Current limitations

The following functionality has not yet been implemented:

- [ ] SQLAlchemy database integration.
- [ ] Database connection from FastAPI.
- [ ] Database models and migrations.
- [ ] CSV upload endpoint.
- [ ] CSV encoding and delimiter detection.
- [ ] CSV profiling and column detection.
- [ ] Manual column mapping.
- [ ] Data validation and normalization.
- [ ] Review persistence in PostgreSQL.
- [ ] LangGraph agent and analytical tools.
- [ ] LLM integration.
- [ ] Frontend-to-backend integration.
- [ ] Automated tests.

The current frontend is only an initial placeholder interface.

The API and PostgreSQL containers are running, but an actual database connection has not yet been implemented or verified.

## 7. Next milestone — Day 2

Backend and database foundation.

Planned tasks:

1. Review and finalize project dependencies.
2. Configure environment variables and database settings.
3. Integrate SQLAlchemy 2.x with PostgreSQL.
4. Implement database connection management.
5. Create initial database models.
6. Verify database connectivity through FastAPI.
7. Begin CSV ingestion architecture.

## 8. Development principles

- Build incrementally and verify each task.
- Keep the architecture simple and maintainable.
- Use Python/SQL for deterministic calculations.
- Use the LLM for interpretation and natural-language responses.
- Never allow the LLM to execute arbitrary SQL.
- Preserve original CSV data and traceability.
- Do not invent missing review metadata.
- Prioritize a functional, demonstrable MVP over unnecessary complexity.