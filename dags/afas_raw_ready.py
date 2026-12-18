"""Release staging once all six scheduled AFAS DAGs succeed for the same logical date."""
from datetime import timedelta

import pendulum
from airflow.providers.standard.sensors.external_task import ExternalTaskSensor
from airflow.sdk import Asset, dag, task

EXTRACTIONS = (
    "afas_actueel",
    "afas_functie",
    "afas_contracten",
    "afas_rooster",
    "afas_verzuimverloop",
    "afas_organigram",
)


@dag(
    dag_id="afas_raw_ready",
    # Match the extraction schedules so each sensor checks this week's run.
    schedule="0 14 * * 1",
    start_date=pendulum.datetime(2026, 12, 21, tz="Europe/Amsterdam"),
    catchup=False,
    is_paused_upon_creation=True,
    max_active_runs=1,
)
def afas_raw_ready():
    @task(outlets=[Asset("wijzer_raw_ready")], retries=0)
    def release_staging():
        print("All six AFAS extractions succeeded for this scheduled run.")

    release = release_staging()
    for extraction in EXTRACTIONS:
        # Wait through failures so clearing a failed extraction can unblock the run.
        # Reschedule between checks because this deployment has no triggerer.
        ExternalTaskSensor(
            task_id=f"wait_for_{extraction}",
            external_dag_id=extraction,
            allowed_states=["success"],
            mode="reschedule",
            deferrable=False,
            poke_interval=60,
            timeout=timedelta(days=6),
            retries=0,
        ) >> release


afas_raw_ready()
