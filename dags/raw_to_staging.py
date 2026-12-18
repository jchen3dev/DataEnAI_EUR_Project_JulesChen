from datetime import timedelta

import pendulum
from airflow.sdk import Asset, BaseHook, dag, task

TABLES = (
    "afas_medewerker_actueel",
    "afas_medewerker_functie",
    "afas_medewerker_contracten",
    "afas_medewerker_rooster",
    "afas_medewerker_verzuimverloop",
    "afas_organigram_details",
)

COLUMN_PROJECTIONS = {
    "afas_medewerker_rooster": """
        * EXCEPT (Parttime____),
        Parttime____ AS Partime
    """,
    "afas_organigram_details": """
        * EXCEPT (
            `Org._eenheid`, Omschrijving_OE,
            `Bovenliggende_org._eenheid`, `GUID_Leidinggev.`
        ),
        `Org._eenheid` AS organisatie_eenheid,
        Omschrijving_OE AS Omschriving,
        `Bovenliggende_org._eenheid` AS ovenliggende_org_eenheid,
        `GUID_Leidinggev.` AS GUID_Leidinggevende
    """,
    "afas_medewerker_verzuimverloop": """
        * EXCEPT (`Begindatum_-tijd`, `Einddatum_-tijd`, EindDatum, Gewijzigd_op),
        toDate(nullIf(substring(trimBoth(`Begindatum_-tijd`), 1, 10), '')) AS begindatum,
        toDate(nullIf(substring(trimBoth(`Einddatum_-tijd`), 1, 10), '')) AS einddatum,
        toDate(nullIf(substring(trimBoth(EindDatum), 1, 10), '')) AS EindDatum,
        toDate(nullIf(substring(trimBoth(Gewijzigd_op), 1, 10), '')) AS Gewijzigd_op
    """,
}


@dag(
    dag_id="raw_to_staging",
    schedule=[Asset("wijzer_raw_ready")],
    start_date=pendulum.datetime(2026, 12, 7, tz="Europe/Amsterdam"),
    catchup=False,
    max_active_runs=1,
)
def raw_to_staging():
    @task(retries=1, retry_delay=timedelta(minutes=1))
    def refresh_table(table: str):
        import clickhouse_connect
        from airflow.sdk import get_current_context

        conf = get_current_context()["dag_run"].conf or {}
        if conf.get("validation_only") is True:
            return
        contracts = table == "afas_medewerker_contracten"
        if conf.get("contracts_only") is True and not contracts:
            return

        connection = BaseHook.get_connection("wijzer_clickhouse")
        client = clickhouse_connect.get_client(
            host=connection.host or "clickhouse-server",
            port=connection.port or 8123,
            username=connection.login,
            password=connection.password,
            database="wijzer_raw",
        )

        source = f"wijzer_raw.{table}"
        target = f"wijzer_staging.{table}"

        try:
            batches = client.query(f"""
                SELECT batch_id, count() AS source_rows
                FROM {source}
                GROUP BY batch_id
                ORDER BY max(loaded_at) DESC, batch_id DESC
                LIMIT 1
            """).result_rows

            if not batches:
                raise ValueError(f"{source} has no raw batch to load")

            batch_id, source_rows = batches[0]
            select_columns = COLUMN_PROJECTIONS.get(table, "*")

            client.command(
                f"""
                CREATE OR REPLACE TABLE {target}
                ENGINE = MergeTree
                ORDER BY tuple()
                AS
                SELECT * EXCEPT (batch_id, loaded_at)
                FROM (
                    SELECT {select_columns}
                    FROM {source}
                    WHERE batch_id = {{batch_id:String}}
                )
                """,
                parameters={"batch_id": batch_id},
            )

            staging_rows = client.query(
                f"SELECT count() FROM {target}"
            ).result_rows[0][0]

            if staging_rows != source_rows:
                raise ValueError(
                    f"{target}: expected {source_rows}, found {staging_rows}"
                )

            print(f"{target}: loaded {staging_rows} rows from batch {batch_id}")
        finally:
            client.close()

    @task(retries=0)
    def validate_dimensions():
        from airflow.sdk import get_current_context
        from wijzer_quality import validate_all
        import clickhouse_connect

        conf = get_current_context()["dag_run"].conf or {}
        if conf.get("contracts_only") is True:
            return
        conn = BaseHook.get_connection("wijzer_clickhouse")
        client = clickhouse_connect.get_client(
            host=conn.host or "clickhouse-server", port=conn.port or 8123,
            username=conn.login, password=conn.password, database="wijzer_staging")
        try:
            if not conf.get("validation_only"):
                from ingestion import install_views
                install_views(client)
            validate_all(client)
            from wijzer_publish import validate_facts
            validate_facts(client)
        finally:
            client.close()

    @task(outlets=[Asset("wijzer_staging_ready")], retries=0)
    def staging_ready():
        from airflow.sdk import get_current_context
        from airflow.sdk.exceptions import AirflowSkipException
        conf = get_current_context()["dag_run"].conf or {}
        if conf.get("contracts_only") is True or conf.get("validation_only") is True:
            raise AirflowSkipException("Partial or validation-only run")

    load_tasks = [
        refresh_table.override(task_id=f"load_{table}")(table)
        for table in TABLES
    ]
    for upstream_task, downstream_task in zip(load_tasks, load_tasks[1:]):
        upstream_task >> downstream_task
    load_tasks[-1] >> validate_dimensions() >> staging_ready()


raw_to_staging()
