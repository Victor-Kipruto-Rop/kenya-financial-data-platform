FROM python:3.14-slim

RUN useradd --create-home --uid 10001 appuser
WORKDIR /app

COPY pyproject.toml requirements.txt README.md ./
COPY src ./src
COPY scripts ./scripts
COPY dashboards ./dashboards
COPY warehouse ./warehouse
COPY data ./data
COPY transformations ./transformations

RUN pip install --no-cache-dir -e . streamlit
RUN chown -R appuser:appuser /app
USER appuser

EXPOSE 8501
ENV PROJECT_ROOT=/app
ENV DUCKDB_PATH=/app/warehouse/database/financial.duckdb
CMD ["python", "scripts/run_pipeline.py", "--count", "1000", "--formats", "csv", "jsonl", "parquet"]
