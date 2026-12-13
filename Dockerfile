FROM node:22-bookworm-slim AS web
WORKDIR /build
COPY package*.json ./
RUN npm ci --no-audit --no-fund
COPY ui/ ./ui/
RUN npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 10001 --create-home pilot \
    && install -d -o pilot -g pilot /app/data
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY *.py events.csv reports.csv channel-source.json cover.bin ./
COPY ui/index.html ./ui/index.html
COPY --from=web /build/dist/ ./dist/
USER pilot
EXPOSE 8000
HEALTHCHECK --interval=20s --timeout=5s --start-period=15m --retries=3 CMD ["python","-c","from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health',timeout=3)"]
CMD ["python","container_start.py"]
