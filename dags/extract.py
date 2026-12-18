"""Generate one independent weekly DAG per GetConnector."""
import pendulum
from airflow.sdk import BaseHook, dag, task
from ingestion import SOURCES, fetch, load
from wijzer_publish import connection


def extract(source):
    @task(retries=0)
    def snapshot(name):
        auth = BaseHook.get_connection("wijzer_afas")
        settings = auth.extra_dejson
        rows = fetch(settings["tenant"], settings["connectors"][name], auth.login, auth.password)
        with connection() as client:
            load(client, name, rows)

    snapshot(source)


for key in sorted(SOURCES):
    build = dag(
        dag_id="afas_" + key,
        schedule="0 14 * * 1",
        start_date=pendulum.datetime(2026, 12, 21, tz="Europe/Amsterdam"),
        catchup=False,
        max_active_runs=1,
        is_paused_upon_creation=True,
    )(extract)
    globals()["afas_" + key] = build(key)
