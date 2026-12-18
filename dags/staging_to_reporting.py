"""Sequential, full-copy publication of validated Wijzer views."""
import pendulum
from airflow.sdk import Asset, dag, task

TABLES = (
    "Dim_Datum", "Dim_Functie", "Dim_Werkgever", "Dim_Medewerker",
    "Dim_Contract", "Dim_Verzuimsoort", "Dim_Organisatie", "Dim_VerzuimCategorie",
    "Fact_Contracten", "Fact_Rooster", "Fact_Functiehistorie", "Fact_Verzuim",
    "Fact_Personeelsbestand", "Fact_In_Door_Uitstroom",
)


@dag(dag_id="staging_to_reporting", schedule=[Asset("wijzer_staging_ready")], catchup=False,
     start_date=pendulum.datetime(2026, 12, 14, tz="Europe/Amsterdam"),
     is_paused_upon_creation=True, max_active_runs=1)
def staging_to_reporting():
    @task(retries=0)
    def validate_staging():
        from wijzer_publish import connection, validate_facts
        from wijzer_quality import validate_all
        with connection() as client:
            validate_all(client)
            validate_facts(client)

    @task(retries=0)
    def copy_view(table):
        from wijzer_publish import connection, prepare
        with connection() as client:
            prepare(client, table)

    @task(retries=0)
    def publish():
        from wijzer_publish import connection, publish_all
        with connection() as client:
            publish_all(client, TABLES)

    previous = validate_staging()
    for name in TABLES:
        current = copy_view.override(task_id="load_" + name)(name)
        previous >> current
        previous = current
    previous >> publish()


staging_to_reporting()
