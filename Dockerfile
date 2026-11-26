
FROM python:3.12-slim

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY .streamlit/ .streamlit/

# Copy application source code
COPY backend/ ./backend/
COPY frontend/ ./frontend/

# Default command (can be overridden by Docker Compose)
CMD ["python", "-m", "uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]