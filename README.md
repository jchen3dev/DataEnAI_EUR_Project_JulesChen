# Wijzer Data Platform | Data & AI Engineering

**Jules Chen · Erasmus University Rotterdam · Data & AI Engineering · December 2026**

This project develops a data platform for **Stichting Wijzer in Onderwijs**. The goal is to bring data from multiple systems into a shared analytical environment where teams can trace each dataset back to its source, verify its quality and reuse it across business domains.

The engineering work combines Python ingestion, Airflow orchestration and a layered ClickHouse warehouse. It also explores how a local language model can help reviewers prioritise data quality issues and select relevant findings for a report. SQL and code calculate the metrics and enforce the quality rules.

**AFAS is the first connected source system. HR is the first test case.** Six AFAS GetConnectors supply the pilot data. The monthly workforce dashboard demonstrates one application of the platform. Connecting a second system is the next test of how much of the design can be reused.

[Executive report](docs/executive-report.md) · [Project proposal](docs/project-proposal.md) · [Technical guide](docs/technical-documentation.md) · [Evaluation](docs/evaluation.md)

## Pipeline stages and academic requirements

> [!IMPORTANT]
> The EUR assignment requires at least three data engineering pipeline steps. The Wijzer pilot demonstrates **1. Ingestion → 2. Transformation → 3. Serving** in one end-to-end ELT pipeline.

| Stage | What the platform delivers | Implementation and evidence |
|---|---|---|
| **1. Ingestion** | Python loads six AFAS feeds into ClickHouse Raw. Airflow waits for all six extractions for the same scheduled date. | [Loader](src/ingestion.py) · [Readiness checks](dags/afas_raw_ready.py) · [Batch tests](tests/test_pipeline.py) |
| **2. Transformation** | SQL turns raw batches into staging views for eight dimensions and six facts. Validation checks keys, dates and current FTE totals. | [Staging DAG](dags/raw_to_staging.py) · [Workforce SQL](sql/facts/Fact_Personeelsbestand.sql) · [Validation](dags/wijzer_publish.py) |
| **3. Serving** | Airflow publishes verified tables to ClickHouse Reporting. The monthly n8n dashboard reads those tables and flags incomplete FTE coverage. | [Publication DAG](dags/staging_to_reporting.py) · [Dashboard](n8n/monthly-hr.json) · [Dashboard tests](tests/monthly-hr.js) |

[See the evidence for all six course steps](docs/evaluation.md#pipeline-stage-evidence), including model testing, AI integration and monitoring. The [executive report](docs/executive-report.md#one-record-through-three-pipeline-stages) follows a roster record through the platform.

## Engineering approach

| Technique | Implementation in the pilot | What changes for another source |
|---|---|---|
| Source contracts | Python validates AFAS responses against expected columns | Define the schema, authentication and extraction logic |
| ELT and orchestration | Airflow coordinates snapshots, readiness checks and SQL transformations | Set dependencies, refresh frequency and batch boundaries |
| Data modelling | ClickHouse separates raw batches, staging views and reporting tables | Define business keys, relationships and effective dates |
| Data quality | Reconcile row counts, verify copies and monitor freshness | Choose domain rules, thresholds and recovery tests |
| AI engineering | n8n sends limited inputs to Ollama, validates its choice and falls back to fixed rules | Define allowed topics and evaluate recommendations against reviewer decisions |

## Architecture of the AFAS pilot

```mermaid
flowchart TD
    A["AFAS GetConnectors"] --> C["Wijzer Raw · 6 tables"]
    C --> D["Wijzer Staging · 6 tables and 14 views"]
    D --> E{"Keys, dates, FTE and checksums pass?"}
    E -->|Yes| F["Wijzer Reporting · 8 dimensions and 6 facts"]
    E -->|No| G["Stop publication and investigate"]
    C --> H["Raw volume and freshness"]
    F --> I["Employee key and date checks"]
    H --> J["n8n · review flags"]
    I --> J
    J --> K["Ollama · optional review priority"]
    F --> M["Monthly workforce KPIs"]
    N["Second working day or manual run"] --> M
    M --> O["Ollama selects a review topic"]
    O --> P["HTML dashboard with quality warnings"]
```

The weekly pipeline and n8n run independently. Monitoring sends issue labels to the local model. Monthly reporting sends aggregate changes and permitted topics. The model selects a message from a controlled list. It cannot publish data, execute SQL or override a quality decision.

## Review the implementation

| Area | Entry point | What to inspect |
|---|---|---|
| Ingestion | [Python](src/ingestion.py) and [source contracts](config/sources.json) | OAuth, schema enforcement, batch reconciliation |
| Orchestration | [Airflow DAGs](dags/) | Six extractions, same-date readiness, sequential staging, publication |
| Modelling | [Dimensions](sql/dimensions/) and [facts](sql/facts/) | Effective dates, monthly workforce positions, movement and absence |
| Integrity | [Key definitions](dags/wijzer_keys.py) and [publication](dags/wijzer_publish.py) | Grain, references, copy verification and partition replacement |
| Monitoring | [SQL](sql/checks/monitor.sql) and [n8n](n8n/) | Missing or duplicate keys, dates, freshness and volume changes |
| Monthly reporting | [Workflow](n8n/monthly-hr.json) and [operating guide](docs/monthly-reporting.md) | Working-day schedule, KPI definitions, FTE coverage and model fallback |
| Reproduction | [Docker Compose](docker-compose.yml) and [tests](tests/) | Isolated local stack and synthetic fixtures |

## Run the offline checks

From the repository root with Python 3.12 and Node.js 22 or later, run

```sh
python3 -m unittest discover -s tests -v
node tests/workflows.cjs
node tests/monthly-hr.js
```

These checks need no HR records, network connection or API credentials. The [technical guide](docs/technical-documentation.md) describes the separate Docker demonstration. The packaged stack still requires end-to-end verification.

## Scope and provenance

This academic implementation adapts the Wijzer project code to the [course repository structure](https://github.com/eurdiede/data-and-ai-engineering). It consolidates six loaders and rebuilds the monitoring workflows as portable, inactive imports. The repository uses local Docker service names. It excludes live credentials, execution history, employee records and generated reports. Generative AI assisted with refactoring, workflow design, tests and writing. The proposed evaluation separates software checks from evidence of business impact.
