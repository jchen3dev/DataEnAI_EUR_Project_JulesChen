# Architecture Design

## System Overview

I used an extract, load, transform (ELT) pipeline for the Wijzer pilot. Loading each AFAS snapshot before transforming it lets me compare deliveries when a report changes unexpectedly.

```mermaid
flowchart TD
    A[AFAS] -->|Python and Airflow| B[ClickHouse Raw]
    B --> C[Staging and validation]
    C -->|Required checks pass| D[Reporting tables]
    B -.-> E[n8n monitoring]
    D -.-> E
    E --> F[AI-assisted issue review]
    D --> G[Monthly KPIs]
    G --> H[HR dashboard]
    G --> I[Ollama selects a topic]
    I --> H
```

The dotted arrows show independent monitoring. Airflow controls publication. The dashboard reads published data and checks the requested month separately.

[Technical documentation](#technical-documentation) · [Monthly HR reporting](#monthly-hr-reporting) · [Evaluation](#evaluation) · [Data dictionary](data_dictionary.md)

## Components

### Data Ingestion Layer

The [Python loader](../src/ingestion.py) checks the API response against the [source contracts](../config/sources.json). It assigns each snapshot a batch ID and checks the inserted count. The [readiness DAG](../dags/afas_raw_ready.py) waits for all six scheduled extractions for the same logical date.

### Data Processing Layer

The [staging DAG](../dags/raw_to_staging.py) selects the latest batch per feed. SQL converts dates, standardises names and matches contracts to rosters and functions. The [validation code](../dags/wijzer_publish.py) checks business keys, effective dates and current FTE. A historical gap can generate a warning even when the current figures reconcile.

### Storage Layer

| Database | Purpose |
|---|---|
| `wijzer_raw` | Retain six source tables with batch IDs and UTC load times. |
| `wijzer_staging` | Prepare six tables and fourteen views for validation. |
| `wijzer_reporting` | Serve eight dimensions and six facts after copy checks. |
| `wijzer_monitoring` | Expose employee checks through a restricted view. |

The [publication DAG](../dags/staging_to_reporting.py) prepares copies before updating reporting tables. A failure during replacement can leave a mixture of refresh dates. Operators must verify the whole release before reopening access.

### Analytics Layer

The HR pilot tests two uses of a local model. The first selects a quality issue for review. The second selects a topic for a monthly dashboard. SQL calculates the figures and n8n checks the model's choice. If the response is invalid, a fixed rule supplies the recommendation.

## Technology Stack

| Technology | Role |
|---|---|
| Python | AFAS API access, validation and tests |
| SQL and ClickHouse | Batch storage, transformations and analytical queries |
| Apache Airflow | Weekly scheduling, dependencies and publication |
| PostgreSQL | Airflow metadata |
| Docker Compose | Local services, networking and persistent volumes |
| n8n | Monitoring and monthly reporting workflows |
| Ollama with Qwen3 4B | Local selection of permitted review topics |

## Technical documentation

### Connecting another source system

The current stack implements one AFAS integration with six feeds. The [source contracts](../config/sources.json) describe tables and columns. The [Python client](../src/ingestion.py) implements the AFAS endpoint and authentication. A new system needs its own extraction logic. Editing the JSON alone is insufficient.

1. Define the source owner, access scope, business keys, expected columns and whether each delivery is a snapshot or a change set.
2. Implement the client and a raw destination. Preserve the batch identifier and ingestion time so an operator can reconcile a delivery.
3. Define Airflow readiness conditions for the new source. Review the existing six-feed dependencies and volume checks before extending them.
4. Model the new domain in SQL. Test missing inputs, duplicate keys, repeat loads and historical coverage with synthetic records.
5. Specify which aggregate signals the model may receive. Test invalid responses and compare its recommendations with a fixed baseline.

The following instructions reproduce the AFAS pilot.

### 1. Isolated deployment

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

### 2. Synthetic demonstration

Leave every extraction and the readiness DAG paused. Use a fresh project with empty databases. The seed checks for existing warehouse tables and refuses to mix records.

```sh
docker compose run --rm scheduler python /opt/airflow/tests/seed.py
docker compose exec scheduler airflow dags unpause staging_to_reporting
docker compose exec scheduler airflow dags unpause raw_to_staging
docker compose exec scheduler airflow dags trigger raw_to_staging
```

Follow the staging tasks and the asset-triggered reporting run in Airflow. Wait for successful publication before installing the monitoring view. Compare the results with the [evaluation protocol](#evaluation). Keep this demonstration separate from authorised AFAS deployments.

```sh
sh config/monitor.sh
docker compose exec ollama ollama pull qwen3:4b
```

Import [quality.json](../n8n/quality.json) and [ollama.json](../n8n/ollama.json) as separate workflows. In each **Read flags** node select an HTTP Basic Auth credential for user `monitor` with the locally generated MONITOR_PASSWORD. Run the quality workflow first and compare its output with the model workflow. Both use a manual trigger. No Airflow callback is required. Stop services with `docker compose down`. Named volumes persist.

### 3. Authorised AFAS configuration

On a separate deployment, create an Airflow connection named `wijzer_afas` using the HTTP type. Enter the OAuth client ID as login and the secret as password. Extra must hold a JSON object with a numeric tenant encoded as a string under `tenant` and a `connectors` object mapping the six keys in [sources.json](../config/sources.json) to their GetConnector names. The Compose environment supplies `wijzer_clickhouse`. Never save populated connection exports.

Verify that the source fields exactly match the contracts. Each loader requests a full snapshot in memory. Confirm that the connector returns all rows by independently comparing AFAS totals. Check capacity and implement pagination before scaling beyond bounded extracts.

Enable both downstream DAGs, all six extraction DAGs and `afas_raw_ready` together. The cron expression targets Mondays at 14:00 Europe/Amsterdam from 21 December 2026. Catch-up is disabled. Readiness sensors compare logical dates and reschedule every minute for up to six days. For a manual trial, run all six extracts successfully and then trigger staging directly. Manual runs may have different logical dates.

### 4. Data model and lineage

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

### 5. Controls and recovery

ClickHouse MergeTree keys define physical order and indexing. Python checks uniqueness and foreign-key coverage explicitly. Unmatched absence employees produce a warning, preserving historical cases. Current allocation gaps and an FTE difference above 0.00001 block release. Reporting prepares copies, checks counts and two aggregate hashes, validates references and replaces changed partitions. Aggregate hashes provide evidence of copy consistency without proving record equality.

- **Failed extraction** — Inspect the schema and source totals. Clear the failed task for its original run. Check the latest raw batch before releasing staging.
- **Failed staging** — Correct the source mapping and rerun the full DAG. A run with `{"validation_only":true}` checks existing views without triggering publication.
- **Interrupted publication** — Suspend reporting, confirm a consistent staging snapshot and rerun the complete reporting DAG. Verify all fourteen fingerprints and key checks before reopening access.
- **Monitoring** — The employee view combines reporting key and date flags with raw freshness and volume. A batch older than eight days, no baseline or an absolute change above 5% requires review. Raw freshness cannot confirm reporting freshness. Check the latest successful publication separately.

### 6. Information governance

Only the monitoring view is granted to the monitor account. For employee triage, Ollama sees a constrained list of issue labels and returns a priority mapped to fixed text. Invalid suggestions fall back to rule order. A ClickHouse read failure must be investigated independently. The workflows are reconstructed for this repository and have no saved credentials or execution history.

The local lab uses a privileged warehouse account and internal HTTP. Before handling real HR data, separate bootstrap and runtime privileges, restrict network access, encrypt transport and storage, agree retention and backup procedures, and test restoration. Raw history, logs, database volumes and n8n state remain sensitive. Deleting a Git checkout does not delete Docker volumes.

### Engineering references

[AFAS documentation](https://docs.afas.help/) · [Airflow](https://airflow.apache.org/docs/) · [ClickHouse](https://clickhouse.com/docs/) · [n8n](https://docs.n8n.io/) · [Ollama](https://docs.ollama.com/) · [Docker Compose](https://docs.docker.com/compose/)

### Additional n8n workflows

Import [raw-volume.json](../n8n/raw-volume.json) for the six-feed comparison. Assign an HTTP Basic Auth credential with read-only access to the six raw tables. This portable manual implementation compares the two most recent batches per feed. It flags absolute changes above 5%, distinguishes a missing baseline and marks empty or older-than-eight-day feeds stale. A retry can count as a batch. An empty extraction that writes no rows remains invisible until the last recorded batch goes stale.

The [monthly reporting guide](#monthly-hr-reporting) covers the separate reporting credential, both triggers and the known historical coverage limitation. Imports are inactive and contain no saved connections. The two employee-check workflows above need only the restricted monitoring view.

## Monthly HR reporting

### Purpose and workflow boundaries

The dashboard answers three questions for HR. How many people held an active appointment at month end? How long had they worked here? Which staffing changes need review? The local language model prioritises a review topic. ClickHouse calculates every figure.

| Workflow | Inputs | Decision or output |
|---|---|---|
| [Raw volume](../n8n/raw-volume.json) | Two most recent raw batches for each of six feeds | Flag stale data, a missing baseline or a material volume change |
| [Employee checks](../n8n/quality.json) | Monitoring view over raw and reporting | Validate employee keys, dates and feed health |
| [Local triage](../n8n/ollama.json) | Same flags | Select a permitted follow-up while preserving the original status |
| [Monthly dashboard](../n8n/monthly-hr.json) | Reporting workforce fact | Generate a local HTML report for the previous complete month |

These portable workflows reproduce the project logic without instance identifiers, credentials or pinned results. Airflow validates staging and publishes the reporting tables independently. The dashboard checks for the expected reporting date. It does not confirm that all fourteen tables came from the same successful run or wait for the other workflows.

### Run and retrieve a report

1. Follow the [stack setup](#technical-documentation). Confirm successful publication and the appropriate source cutoff. Import the monthly workflow into a blank n8n canvas.
2. In **Read workforce**, select a dedicated HTTP Basic Auth credential with SELECT on `wijzer_reporting.Fact_Personeelsbestand`. The monitor user cannot read this fact. The supplied Compose hosts are `clickhouse` and `ollama`. Check the service names before using another Docker network.
3. For an immediate test, use the trigger dropdown and select **Manual run**. This skips only the calendar check. A successful scheduled test with no output is expected on other dates.
4. Open **Download HTML**, select **Download** and open the HTML file in a browser. The n8n text preview may show source code. For a scheduled run, open **Executions** and choose the run that reached the final node. Access depends on execution retention. Keep the report private. No separate archive, email or file server is configured.
5. For automation, check the Europe/Amsterdam timezone and publish one workflow. The cron expression `0 0 9 1-10 * *` checks the first ten dates at 09:00. Only the second working day continues. The project excludes weekends, New Year's Day, Good Friday, Easter Monday, King's Day, Liberation Day, Ascension Day, Whit Monday and both Christmas days. Confirm this calendar with HR. The January 2027 report date for December 2026 is 5 January.
6. Keep n8n and ClickHouse available. A missed run or missing month requires a manual rerun after recovery. If Ollama is unavailable or returns an invalid choice, the report labels its rule-based fallback.

### KPI definitions and checks

The [workforce view](../sql/facts/Fact_Personeelsbestand.sql) joins appointments to effective roster and function periods. The query reads up to twelve completed month ends. Duplicate appointment keys, invalid identifiers or missing tenure block output. Comparisons require adjacent months.

| Measure | Definition | Interpretation |
|---|---|---|
| Headcount | Distinct employee identifiers per month end | Multiple appointments count once |
| FTE | Sum across active appointments | Any missing or negative value suppresses that month's total and comparison |
| Mean service | Mean completed service months per person divided by twelve | Each person has equal weight |
| Scheduled exits | Distinct people with a recorded end date one to ninety days ahead | Recorded dates can change. This is not a prediction |

The model receives eligible topics and month-over-month headcount and FTE changes. It returns one allowed label. The renderer chooses fixed wording and discards unexpected replies. No employee identifiers enter the prompt.

### Historical coverage investigation

A manual pilot exposed missing FTE even though overall roster volume increased. The raw month-end batch contained matching assignments. Later extractions dropped expired periods or changed start dates. The [staging DAG](../dags/raw_to_staging.py) selects the latest batch, so reconstructing a prior month from that batch can leave the [roster join](../sql/facts/Fact_Rooster.sql) without a valid interval.

To reproduce with synthetic data, create one appointment active in November and a roster ending on 30 November. In a later batch replace the roster with one starting on 1 December. Compare matches on employee, appointment and effective date in each batch. The November roster matches once in the original batch and zero times in the later batch. Preserve headcount and withhold November FTE. Never replace a missing allocation with zero.

A possible improvement is to preserve month-end snapshots and reconcile late corrections against an agreed cutoff. This remains a design proposal. The investigation did not change warehouse history. Historical trends remain provisional until reconciled with HR.

## Evaluation

### Pipeline stage evidence

The Erasmus University Rotterdam course handout *Day 1 – assignment* (10 September 2026, slides 16 and 18) sets a minimum of three pipeline steps and describes six. The first three rows document the core ELT implementation. The remaining rows show additional engineering work and its limits.

| Course step | Evidence to inspect | What the evidence establishes |
|---|---|---|
| **1. Ingestion** | [Extraction DAGs](../dags/extract.py) and [Python tests](../tests/test_pipeline.py) | `test_reject_before_insert` rejects malformed input. `test_partial_insert` detects a row-count mismatch using a simulated database response. |
| **2. Transformation** | [Staging](../dags/raw_to_staging.py), [dimension checks](../dags/wijzer_quality.py) and [fact checks](../dags/wijzer_publish.py) | `test_dimension_keys` covers missing and duplicate keys. `test_intervals` checks absence categories. Current FTE reconciliation does not establish historical completeness. |
| **3. Serving** | [Publication](../dags/staging_to_reporting.py) and [dashboard checks](../tests/monthly-hr.js) | `test_incomplete_release` and `test_checksum_difference` exercise publication safeguards. Synthetic dashboard inputs verify that incomplete FTE is withheld. |
| **4. Model design and testing** | [Dimensions](../sql/dimensions/), [facts](../sql/facts/) and [key definitions](../dags/wijzer_keys.py) | `test_lineage` compares the configured feeds, view names and publication tables. Domain owners still need to validate business definitions. |
| **5. Model integration** | [Ollama workflow](../n8n/ollama.json) and [workflow tests](../tests/workflows.cjs) | The pilot integrates one existing local model with rule-based checks. Invalid replies trigger a fallback. Combining several predictive models remains outside the pilot. |
| **6. Deployment and monitoring** | [Docker Compose](../docker-compose.yml), [volume checks](../n8n/raw-volume.json) and [operating guide](#technical-documentation) | Synthetic tests exercise freshness, volume thresholds and missing baselines. The packaged stack still needs a complete deployment trial. |

Run the [offline checks](../README.md#run-the-offline-checks) from the repository root. The tests use synthetic inputs and mocked database responses. The local pilot observations are recorded separately below.

### Platform reuse experiment

The current evidence covers six feeds from one source system. To evaluate reuse, connect a second system with a different authentication or delivery method. For each stage, record unchanged modules, configuration edits, new code and integration effort. Compare batch reconciliation, recovery after a failed load and repeatability for both systems. Evaluate AI topic selection separately from pipeline correctness. Cross-system reuse remains unverified.

### Verification record · 18 December 2026

| Layer | Evidence available | Boundary |
|---|---|---|
| Python | Eight offline tests passed with Python 3.12 | Mocked ClickHouse calls and static manifest checks |
| Workflow logic | JavaScript assertions passed under Node.js 24 | Executes embedded code nodes with synthetic inputs |
| Packaging | Python compilation and Compose configuration validation passed | Containers were not started |
| Deployment | Pending | DAG import, SQL execution, n8n import, model inference and AFAS connectivity |
| Business value | Pending | No HR sign-off, time study or accuracy estimate |

[Continuous integration](../.github/workflows/check.yml) repeats offline verification on pushes and pull requests. A green run cannot establish source completeness.

### Integration experiments

Use a disposable local stack and the [synthetic seed](../tests/seed.py). Record the commit, image digests, model version, Amsterdam reference date, run identifiers and aggregate results. Keep logs outside Git.

| Intervention | Expected observation |
|---|---|
| Single synthetic batch | One employee, one current appointment, 1.0 FTE and one two-day absence. Volume has no baseline |
| Same-day staging rerun with unchanged raw data | Matching counts and fingerprints across all fourteen reporting tables |
| Stop one extraction | Scheduled readiness waits. Inspect the missing logical date before retrying |
| Modify an employment end date to precede its start in a disposable fixture | Validation fails before release |
| Compare 100 rows with 95 and 94 | Exactly 5% is stable. A 6% decline requires review |
| Disable Ollama after importing the workflow | The original flags remain available through fallback |

### Does local AI help?

Construct balanced synthetic cases for clean records, key errors, date errors, missing baselines, stale data and volume changes. Include combinations. Ask two reviewers to label acceptable first actions independently and resolve disagreements before scoring. Randomise the presentation order and hide the recommendation source.

Compare the first rule in fixed order with the model's constrained choice. Measure acceptable first choices divided by all cases, median review time, fallback rate and status changes. Report the paired results and sample size. Score fallbacks separately so that model failures cannot appear as model successes. Any status change is a guardrail failure.

Both arms use identical detection rules. This experiment assesses prioritisation only. To estimate detection precision and recall, independently label affected batches and count false alerts and missed incidents. Calibrate the provisional volume threshold on earlier periods and evaluate on later periods, accounting for school-year transitions. No empirical improvement is assumed.

### Monthly reporting evidence · 21 December 2026

A manual run in the local environment produced an HTML dashboard with an Ollama-selected topic. The date check stopped a run outside the permitted day. The schedule was published. A future unattended delivery has yet to be observed. The portable imports use the academic Compose service names and require separate integration testing.

[Dashboard tests](../tests/monthly-hr.js) exercise 372 calendar months, missing periods, invalid metrics, FTE suppression and model fallback with synthetic values. The [case analysis](#monthly-hr-reporting) describes the historical roster issue without disclosing operational counts. Current completeness and historical completeness need separate tests.
