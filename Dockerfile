# ORGANISMO · imagen única: compila la web y la sirve desde FastAPI.
# Local:               docker build -t organismo . && docker run -p 7860:7860 organismo
# Hugging Face Spaces: SDK "Docker" (usa el puerto 7860 por defecto).

# ---------- 1. web (React + Vite)
FROM node:20-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---------- 2. API (FastAPI)
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=7860 \
    DB_PATH=/data/memoria.db
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=web /web/dist /app/frontend/dist
# usuario sin privilegios (Spaces ejecuta con uid 1000)
RUN useradd -m -u 1000 organismo && mkdir -p /data && chown -R organismo /data /app
USER organismo
EXPOSE 7860
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request,os;urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/api/salud')"
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT}"]
