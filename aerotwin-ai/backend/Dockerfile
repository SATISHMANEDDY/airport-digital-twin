FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend backend
COPY simulator simulator
COPY alembic.ini .
COPY ai-engine/surface-wait.joblib ai-engine/surface-wait.joblib
RUN useradd --create-home twin
USER twin
CMD ["uvicorn","backend.main:app","--host","0.0.0.0","--port","8000","--workers","1"]
