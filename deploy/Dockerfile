FROM python:3.13-slim
WORKDIR /app
COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home appuser
COPY backend /app/backend
USER appuser
EXPOSE 8001
CMD ["uvicorn","backend.app:app","--host","0.0.0.0","--port","8001"]
