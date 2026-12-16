# --- Base image ---
FROM python:3.12-slim

# Prevents Python from buffering stdout/stderr (useful for `docker logs`)
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Install dependencies first so Docker can cache this layer when only
# application code changes (faster rebuilds).
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

EXPOSE 8000

# gunicorn for a production-style container run; app.run()/debug server
# is still available via `python run.py` for local debugging.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "run:app"]
