FROM apache/airflow:3.4.0

RUN pip install --no-cache-dir "uv==0.11.15"

ENV UV_TOOL_BIN_DIR=/home/airflow/.local/bin
ENV PATH="/home/airflow/.local/bin:${PATH}"

RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" \
    "apache-airflow-providers-snowflake==6.19.0"

RUN uv tool install --python "$(command -v python)" "dbt==2.0.9"