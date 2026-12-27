FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    M3MES_ENV=prod

WORKDIR /app
COPY pyproject.toml ./
RUN pip install --no-cache-dir "fastapi>=0.110" "uvicorn[standard]>=0.29" \
    "pydantic>=2.6" "psycopg2-binary>=2.9" "PyYAML>=6.0" "httpx>=0.27"

COPY app ./app
COPY config ./config
COPY db ./db
COPY deploy ./deploy
COPY scripts ./scripts

EXPOSE 23079
CMD ["python", "deploy/start.py", "--host", "0.0.0.0", "--port", "23079"]
