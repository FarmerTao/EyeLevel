FROM node:22-bookworm-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV EYELEVEL_WEB_DIST=/app/web/dist
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .
COPY --from=web /web/dist ./web/dist
EXPOSE 8742
CMD ["sh", "-c", "uvicorn eyelevel.api:app --host 0.0.0.0 --port ${PORT:-8742}"]
