# Imagen única para los tres servicios (bróker, activo simulado y gemelo); docker-compose.yml elige el
# comando de cada uno. Python 3.11 como en desarrollo; dependencias fijadas en requirements.lock.
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update && apt-get install -y --no-install-recommends netcat-openbsd openssl curl \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.lock pyproject.toml ./
RUN pip install -r requirements.lock
COPY . .
RUN pip install --no-deps -e . && useradd -m -u 10001 aquatwin && mkdir -p data/lake config/secretos run \
    && chown -R aquatwin /app/data /app/config/secretos /app/run /app/results /app/model
USER aquatwin
EXPOSE 8765 8766 1883 8883
CMD ["python", "-m", "uvicorn", "--app-dir", "backend/app", "aquatwin.api.main:app", "--host", "0.0.0.0", "--port", "8765"]
