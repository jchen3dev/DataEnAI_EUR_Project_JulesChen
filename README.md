# Wijzer Data Platform | Data & AI Engineering

**Jules Chen · Erasmus University Rotterdam · Data & AI Engineering · December 2026**

This project develops a data platform for **Stichting Wijzer in Onderwijs**. The goal is to bring data from multiple systems into a shared analytical environment where teams can trace each dataset back to its source, verify its quality and reuse it across business domains.

**AFAS is the first connected source system. HR is the first test case.** Six AFAS GetConnectors supply the pilot data. The monthly workforce dashboard demonstrates one application of the platform. Connecting a second system is the next test of how much of the design can be reused.

[Executive report](docs/executive-report.md) · [Project proposal](docs/project-proposal.md) · [Technical guide](docs/technical-documentation.md) · [Evaluation](docs/evaluation.md)

**[Architecture](#architecture-of-the-afas-pilot)** · **[1. Data Engineering](#1-data-engineering)** · **[2. AI Engineering](#2-ai-engineering)** · [Run the offline checks](#run-the-offline-checks)

## Architecture of the AFAS pilot

Follow the **solid arrows** from AFAS to the dashboard. **Dotted arrows** show which tables the independent monitoring workflow reads.

```mermaid
flowchart TD
    subgraph DE["1. Data Engineering · Airflow and ClickHouse"]
        A["AFAS · 6 weekly feeds"] --> B["Raw · Store snapshots"]
        B --> C["Staging · Transform data"]
        C --> D{"Required checks pass?"}
        D -->|No| X["Stop publication"]
        D -->|Yes| E["Reporting · 8 dimensions and 6 facts"]
        B -.->|Volume and freshness| M["n8n · Monitor data quality"]
        E -.->|Employee keys and dates| M
        E --> K["Calculate and validate monthly KPIs"]
    end

    subgraph AI["2. AI Engineering · n8n and Ollama"]
        I["Prioritise a quality issue"]
        T["Select a management topic"]
    end

    M -->|Quality flags| I
    I --> R["Recommended investigation"]
    K -->|Aggregate changes| T
    T -->|Review note| H["Monthly HR dashboard"]
    K -->|Figures and warnings| H

    style DE fill:transparent,stroke:#388bfd,stroke-width:2px
    style AI fill:transparent,stroke:#a371f7,stroke-width:2px
    classDef data stroke:#388bfd,stroke-width:2px
    classDef model stroke:#a371f7,stroke-width:2px
    class A,B,C,D,E,K,M data
    class I,T model
```

**Before publication**, Airflow checks keys, dates, current FTE totals and copy integrity. A failed required check stops publication.

**After publication**, the monthly dashboard calculates and validates KPIs from Reporting. It can run independently of the quality monitor. Ollama helps choose what to review. If the model is unavailable, n8n applies a predefined rule and keeps the same figures.

## 1. Data Engineering

The platform uses an extract, load, transform (ELT) approach. Python loads each source batch into ClickHouse before SQL transforms it. Airflow coordinates the weekly refresh and checks the data before publication.

### Data quality and reuse across sources

| Component | How it works in the pilot | What changes for another source |
|---|---|---|
| [Source contracts](config/sources.json) | Python validates AFAS responses against expected columns. | Define the schema, authentication and extraction logic. |
| [Orchestration](dags/) | Airflow waits for six successful extractions before releasing staging. | Set dependencies, refresh frequency and batch boundaries. |
| [Dimensions](sql/dimensions/) and [facts](sql/facts/) | Effective dates connect people, appointments and rosters at a reporting date. | Define business keys, relationships and the meaning of each row. |
| [Integrity checks](dags/wijzer_keys.py) | Key checks detect duplicates and broken references. Row counts and checksums verify copies. | Define required relationships and test recovery from failed loads. |
| [Volume monitoring](n8n/raw-volume.json) and [quality rules](sql/checks/monitor.sql) | Compare raw batches, check freshness and flag employee key or date issues. | Choose thresholds and quality rules for the new domain. |

### Pipeline stages and academic requirements

> [!IMPORTANT]
> The EUR assignment requires at least three data engineering pipeline steps. The Wijzer pilot demonstrates **1. Ingestion → 2. Transformation → 3. Serving** in one end-to-end ELT pipeline.

| Stage | What the platform delivers | Implementation and evidence |
|---|---|---|
| **1. Ingestion** | Python loads six AFAS feeds into ClickHouse Raw. Airflow waits for all six extractions for the same scheduled date. | [Loader](src/ingestion.py) · [Readiness checks](dags/afas_raw_ready.py) · [Batch tests](tests/test_pipeline.py) |
| **2. Transformation** | SQL turns raw batches into staging views for eight dimensions and six facts. Validation checks keys, dates and current FTE totals. | [Staging DAG](dags/raw_to_staging.py) · [Workforce SQL](sql/facts/Fact_Personeelsbestand.sql) · [Validation](dags/wijzer_publish.py) |
| **3. Serving** | Airflow publishes verified tables to ClickHouse Reporting. The monthly n8n dashboard reads those tables and flags incomplete FTE coverage. | [Publication DAG](dags/staging_to_reporting.py) · [Dashboard](n8n/monthly-hr.json) · [Dashboard tests](tests/monthly-hr.js) |

[See the evidence for all six course steps](docs/evaluation.md#pipeline-stage-evidence), including model testing, AI integration and monitoring. The [executive report](docs/executive-report.md#one-record-through-three-pipeline-stages) follows a roster record through the platform.


## 2. AI Engineering

The pilot tests whether a local language model can help a reviewer decide what to investigate first. n8n prepares the inputs, calls Ollama and checks the response against a list of permitted choices.

### Two applications of the local model

| Application | Input to Ollama | How the workflow uses the response |
|---|---|---|
| [Data quality triage](n8n/ollama.json) | Issue labels from deterministic checks | Selects one issue for investigation and displays the corresponding review action. The [rules-only workflow](n8n/quality.json) provides a baseline for comparison. |
| [Monthly reporting](n8n/monthly-hr.json) | Aggregate changes in headcount and FTE, plus eligible review topics | Selects a management topic. The workflow inserts the associated text into the HTML dashboard. The [operating guide](docs/monthly-reporting.md) covers manual and scheduled runs. |

### Guardrails and evaluation

SQL and JavaScript calculate the figures and determine whether data passes validation. Ollama receives no employee identifiers and cannot execute SQL, publish data or override a quality decision. If the model is unavailable or returns an invalid choice, the workflow uses a predefined rule and labels the fallback.

The [workflow tests](tests/workflows.cjs) check that model output cannot change the review status. The [dashboard tests](tests/monthly-hr.js) check that incomplete FTE remains hidden. The [evaluation protocol](docs/evaluation.md) describes how to compare model suggestions with fixed rules using reviewer agreement and review time.

## Run the offline checks

From the repository root with Python 3.12 and Node.js 22 or later, run

```sh
python3 -m unittest discover -s tests -v
node tests/workflows.cjs
node tests/monthly-hr.js
```

These checks need no HR records, network connection or API credentials. The [technical guide](docs/technical-documentation.md) describes the isolated [Docker Compose](docker-compose.yml) demonstration. The packaged stack still requires end-to-end verification.

## Scope and provenance

This academic implementation adapts the Wijzer project code to the [course repository structure](https://github.com/eurdiede/data-and-ai-engineering). It consolidates six loaders and rebuilds the monitoring workflows as portable, inactive imports. The repository uses local Docker service names. It excludes live credentials, execution history, employee records and generated reports. Generative AI assisted with refactoring, workflow design, tests and writing. The proposed evaluation separates software checks from evidence of business impact.
