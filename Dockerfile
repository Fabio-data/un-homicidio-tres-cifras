FROM apache/airflow:3.4.1

ENV UV_PROJECT_ENVIRONMENT=/home/airflow/homicidios
WORKDIR /opt/homicidios

COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen
