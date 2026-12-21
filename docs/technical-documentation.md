# Wijzer Data Platform | Technical guide

## Connecting another source system

The current stack implements one AFAS integration with six feeds. The [source contracts](../config/sources.json) describe tables and columns. The [Python client](../src/ingestion.py) implements the AFAS endpoint and authentication. A new system needs its own extraction logic. Editing the JSON alone is insufficient.

1. Define the source owner, access scope, business keys, expected columns and whether each delivery is a snapshot or a change set.
2. Implement the client and a raw destination. Preserve the batch identifier and ingestion time so an operator can reconcile a delivery.
3. Define Airflow readiness conditions for the new source. Review the existing six-feed dependencies and volume checks before extending them.
4. Model the new domain in SQL. Test missing inputs, duplicate keys, repeat loads and historical coverage with synthetic records.
5. Specify which aggregate signals the model may receive. Test invalid responses and compare its recommendations with a fixed baseline.

The following instructions reproduce the AFAS pilot.

## 1. Isolated deployment

Use Docker Compose v2 or newer and Python 3.12. The project name is `wijzer-academic`. It uses dedicated named volumes and loopback ports 18080 and 15678. No existing Wijzer network or database is required. Image downloads require network access. The n8n and Ollama tags float, so record the actual image digests for a reproducible trial.

From a fresh checkout, generate a private environment once. Skip the first command if the local file already exists. The generator refuses to overwrite it.

```sh
python3 config/setup.py
docker compose config --quiet
docker compose up -d --build
docker compose ps -a
docker compose exec scheduler airflow dags list-import-errors
docker compose exec scheduler airflow dags list
```

Check that the migration service exited successfully, that there are no import errors and that nine project DAGs are visible. Use [Airflow](http://localhost:18080) and [n8n](http://localhost:15678). Retrieve the generated Airflow simple-auth password privately from the API service startup logs. Complete n8n owner registration locally. Keep logs, credentials and expanded Compose output out of source control.

## 2. Synthetic demonstration

Leave every extraction and the readiness DAG paused. Use a fresh project with empty databases. The seed checks for existing warehouse tables and refuses to mix records.

```sh
docker compose run --rm scheduler python /opt/airflow/tests/seed.py
docker compose exec scheduler airflow dags unpause staging_to_reporting
docker compose exec scheduler airflow dags unpause raw_to_staging
docker compose exec scheduler airflow dags trigger raw_to_staging
```

Follow the staging tasks and the asset-triggered reporting run in Airflow. Wait for successful publication before installing the monitoring view. Compare the results with the [evaluation protocol](evaluation.md). Keep this demonstration separate from authorised AFAS deployments.

```sh
sh config/monitor.sh
docker compose exec ollama ollama pull qwen3:4b
```

Import [quality.json](../n8n/quality.json) and [ollama.json](../n8n/ollama.json) as separate workflows. In each **Read flags** node select an HTTP Basic Auth credential for user `monitor` with the locally generated MONITOR_PASSWORD. Run the quality workflow first and compare its output with the model workflow. Both use a manual trigger. No Airflow callback is required. Stop services with `docker compose down`. Named volumes persist.

## 3. Authorised AFAS configuration

On a separate deployment, create an Airflow connection named `wijzer_afas` using the HTTP type. Enter the OAuth client ID as login and the secret as password. Extra must hold a JSON object with a numeric tenant encoded as a string under `tenant` and a `connectors` object mapping the six keys in [sources.json](../config/sources.json) to their GetConnector names. The Compose environment supplies `wijzer_clickhouse`. Never save populated connection exports.

Verify that the source fields exactly match the contracts. Each loader requests a full snapshot in memory. Confirm that the connector returns all rows by independently comparing AFAS totals. Check capacity and implement pagination before scaling beyond bounded extracts.

Enable both downstream DAGs, all six extraction DAGs and `afas_raw_ready` together. The cron expression targets Mondays at 14:00 Europe/Amsterdam from 21 December 2026. Catch-up is disabled. Readiness sensors compare logical dates and reschedule every minute for up to six days. For a manual trial, run all six extracts successfully and then trigger staging directly. Manual runs may have different logical dates.

## 4. Data model and lineage

Raw tables retain a UUID batch and UTC ingestion timestamp. Staging selects the latest batch per source and checks its count. A normal run reinstalls all dimension views, followed by fact views in dependency order. Staging removes batch metadata, so retain Airflow logs for traceability. Avoid overlapping manual and scheduled extractions because a newer batch can supersede the one that passed readiness.

The eight dimensions represent calendar dates (1990–2050), employees, employers, functions, contract types, effective-dated organisation versions, absence types and absence duration categories. School years begin in August. Absence durations use inclusive calendar days and bands of 1–7, 8–42, 43–365 and 366 or more.

| Fact | Grain and interpretation |
|---|---|
| Fact_Contracten | Employee, appointment and contract start |
| Fact_Rooster | Employee, appointment and schedule start. FTE is additive across appointments at one date |
| Fact_Functiehistorie | Employee, appointment and function start |
| Fact_Verzuim | Employee, appointment and notification. Multiple progression records form one case |
| Fact_Personeelsbestand | Employee and appointment at month-end or today. Count distinct employees for headcount |
| Fact_In_Door_Uitstroom | Date, employee, movement type and applicable appointment. Transfers require consecutive periods and changed role or unit |

Registered future exits are planned events. Current dates are computed at query time. A rerun on another date can legitimately change open absence durations and current positions.

## 5. Controls and recovery

ClickHouse MergeTree keys define physical order and indexing. Python checks uniqueness and foreign-key coverage explicitly. Unmatched absence employees produce a warning, preserving historical cases. Current allocation gaps and an FTE difference above 0.00001 block release. Reporting prepares copies, checks counts and two aggregate hashes, validates references and replaces changed partitions. Aggregate hashes provide evidence of copy consistency without proving record equality.

- **Failed extraction** — Inspect the schema and source totals. Clear the failed task for its original run. Check the latest raw batch before releasing staging.
- **Failed staging** — Correct the source mapping and rerun the full DAG. A run with `{"validation_only":true}` checks existing views without triggering publication.
- **Interrupted publication** — Suspend reporting, confirm a consistent staging snapshot and rerun the complete reporting DAG. Verify all fourteen fingerprints and key checks before reopening access.
- **Monitoring** — The employee view combines reporting key and date flags with raw freshness and volume. A batch older than eight days, no baseline or an absolute change above 5% requires review. Raw freshness cannot confirm reporting freshness. Check the latest successful publication separately.

## 6. Information governance

Only the monitoring view is granted to the monitor account. For employee triage, Ollama sees a constrained list of issue labels and returns a priority mapped to fixed text. Invalid suggestions fall back to rule order. A ClickHouse read failure must be investigated independently. The workflows are reconstructed for this repository and have no saved credentials or execution history.

The local lab uses a privileged warehouse account and internal HTTP. Before handling real HR data, separate bootstrap and runtime privileges, restrict network access, encrypt transport and storage, agree retention and backup procedures, and test restoration. Raw history, logs, database volumes and n8n state remain sensitive. Deleting a Git checkout does not delete Docker volumes.

## Engineering references

[AFAS documentation](https://docs.afas.help/) · [Airflow](https://airflow.apache.org/docs/) · [ClickHouse](https://clickhouse.com/docs/) · [n8n](https://docs.n8n.io/) · [Ollama](https://docs.ollama.com/) · [Docker Compose](https://docs.docker.com/compose/)

## Additional n8n workflows

Import [raw-volume.json](../n8n/raw-volume.json) for the six-feed comparison. Assign an HTTP Basic Auth credential with read-only access to the six raw tables. This portable manual implementation compares the two most recent batches per feed. It flags absolute changes above 5%, distinguishes a missing baseline and marks empty or older-than-eight-day feeds stale. A retry can count as a batch. An empty extraction that writes no rows remains invisible until the last recorded batch goes stale.

The [monthly reporting guide](monthly-reporting.md) covers the separate reporting credential, both triggers and the known historical coverage limitation. Imports are inactive and contain no saved connections. The two employee-check workflows above need only the restricted monitoring view.
