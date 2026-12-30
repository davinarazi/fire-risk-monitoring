from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG
from airflow.timetables.trigger import CronTriggerTimetable

PROYEK = "/opt/airflow/proyek"

with DAG(
    dag_id="titik_panas_tiap_jam",
    schedule=CronTriggerTimetable("0 * * * *", timezone="Asia/Jakarta"),
    start_date=datetime(2026, 12, 29),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(minutes=5)},
    tags=["kebakaran"],
) as dag:
    BashOperator(
        task_id="titik_terbaru",
        bash_command=f"cd {PROYEK} && python -m ingestion.titik_terbaru",
    )
