FROM python:3.13-slim
WORKDIR /app
COPY backend/requirements.txt /app/requirements.txt
COPY deploy/requirements-postgres.txt /app/requirements-postgres.txt
RUN pip install --no-cache-dir -r requirements.txt -r requirements-postgres.txt && useradd --create-home appuser
COPY backend /app/backend
USER appuser
EXPOSE 8001
CMD ["uvicorn","backend.app:app","--host","0.0.0.0","--port","8001"]
