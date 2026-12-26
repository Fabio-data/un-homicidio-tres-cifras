from datetime import timedelta

import pendulum
from airflow.sdk import dag, task

FUENTES = ["mindefensa", "medicina_legal", "fiscalia"]


@dag(
    schedule="17 11 20 * *",
    start_date=pendulum.datetime(2026, 12, 1, tz="America/Bogota"),
    catchup=False,
    max_active_runs=1,
    tags=["datos-abiertos"],
)
def un_homicidio_tres_cifras():
    @task.bash(
        cwd="/opt/homicidios",
        retries=3,
        retry_delay=timedelta(minutes=5),
        execution_timeout=timedelta(minutes=15),
    )
    def tomar_foto(fuente):
        return f"uv run --frozen python ingesta.py {fuente}"

    @task.bash(
        cwd="/opt/homicidios", retries=0, execution_timeout=timedelta(minutes=10)
    )
    def conciliar():
        return "uv run --frozen dbt build"

    fotos = [
        tomar_foto.override(task_id=f"foto_{fuente}")(fuente) for fuente in FUENTES
    ]
    fotos >> conciliar()


un_homicidio_tres_cifras()
