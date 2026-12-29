from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG
from airflow.timetables.trigger import MultipleCronTriggerTimetable

PROYEK = "/opt/airflow/proyek"

with DAG(
    dag_id="pipeline_kebakaran",
    schedule=MultipleCronTriggerTimetable("30 5 * * *", "0 17 * * *", timezone="Asia/Jakarta"),
    start_date=datetime(2026, 12, 29),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["kebakaran"],
) as dag:
    titik_panas = BashOperator(
        task_id="ambil_titik_panas",
        bash_command=f"cd {PROYEK} && python -m ingestion.ambil_titik_panas",
    )
    cuaca_udara = BashOperator(
        task_id="ambil_cuaca_udara",
        bash_command=f"cd {PROYEK} && python -m ingestion.ambil_cuaca_udara",
    )
    muat = BashOperator(
        task_id="muat_bigquery",
        bash_command=f"cd {PROYEK} && python -m ingestion.muat_bigquery",
    )
    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=f"cd {PROYEK}/dbt && /home/airflow/dbt_venv/bin/dbt build --profiles-dir . --target-path /tmp/dbt_target",
    )

    ekspor_web = BashOperator(
        task_id="ekspor_web",
        bash_command=f"cd {PROYEK} && python -m ingestion.ekspor_web",
    )

    [titik_panas, cuaca_udara] >> muat >> dbt_build >> ekspor_web
