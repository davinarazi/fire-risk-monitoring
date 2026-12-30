FROM apache/airflow:3.4.1
RUN pip install --no-cache-dir google-cloud-bigquery requests python-dotenv
RUN python -m venv /home/airflow/dbt_venv \
 && /home/airflow/dbt_venv/bin/pip install --no-cache-dir "dbt-core==1.11.17" "dbt-bigquery<1.12"
RUN pip install --no-cache-dir shapely==2.2.0
