
# ReviewOps AI — Project Guide

## 1. Project overview

ReviewOps AI is an AI-powered application for analyzing customer reviews.

Users will upload CSV files with unknown structures, map their columns to a common schema, and interact with an AI agent to explore review data and generate insights.

## 2. Main objectives

- Import CSV files with unknown schemas.
- Profile and validate uploaded datasets.
- Detect review text and optional metadata columns.
- Allow users to confirm or correct column mappings.
- Normalize records while preserving original data and traceability.
- Analyze reviews using deterministic Python/SQL tools.
- Use an LLM to interpret results and answer questions.

## 3. Technology stack

- Python 3.12
- FastAPI
- Pydantic
- Pandas
- PostgreSQL
- SQLAlchemy 2.x
- LangChain and LangGraph
- Streamlit
- Docker and Docker Compose
- Pytest

## 4. Architecture

The planned architecture has three main containers:

1. **Frontend:** Streamlit user interface.
2. **API:** FastAPI, data processing services and LangGraph agent.
3. **Database:** PostgreSQL.

The frontend communicates with the backend through HTTP.
The backend is responsible for data processing, database access and AI orchestration.

The LLM must not execute arbitrary SQL or access the database directly. Analytical calculations will be performed by controlled Python/SQL tools.

## 5. Data principles

- The review text is the only mandatory field.
- Other fields, such as rating, date, product or country, are optional.
- Never invent missing data or unsupported trends.
- Preserve original values and source-row traceability.
- Make analytical capabilities depend on the fields actually available.

## 6. Development principles

- Build incrementally and verify each task.
- Prefer simple, maintainable solutions.
- Use Docker as part of the development workflow.
- Keep secrets in `.env`, never in Git.
- Add tests for important functionality.
- Avoid unnecessary infrastructure and premature complexity.

## 7. Local development

Activate the virtual environment in PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Run the API from the repository root:

```powershell
python -m uvicorn backend.app.main:app --reload
```

API documentation:

- http://127.0.0.1:8000/docs

Health check:

- http://127.0.0.1:8000/health

## 8. Environment configuration

Use `.env.example` as the reference for environment variables.

Create a local `.env` file for development.
Never commit `.env` or real credentials.