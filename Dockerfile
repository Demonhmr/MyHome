# MyHome hub image: builds the React frontend and serves it from FastAPI.

# ── Stage 1: build frontend ──────────────────────────────────────────────────
FROM node:20-alpine AS webbuild
WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
# vite outDir is ../server/static → lands in /app/server/static
RUN npm run build

# ── Stage 2: server ──────────────────────────────────────────────────────────
FROM python:3.12-slim
WORKDIR /app

COPY server/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server/app ./app
COPY --from=webbuild /app/server/static ./static

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
