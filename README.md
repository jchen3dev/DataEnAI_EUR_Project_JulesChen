# Wijzer Data Platform | Data & AI Engineering

**Jules Chen · Erasmus University Rotterdam · Data & AI Engineering · December 2026**

This project develops a data platform for **Stichting Wijzer in Onderwijs**. The goal is to bring data from multiple systems into a shared analytical environment where teams can trace each dataset back to its source, verify its quality and reuse it across business domains.

**AFAS is the first connected source system. HR is the first test case.** Six AFAS GetConnectors supply the pilot data. The monthly workforce dashboard demonstrates one application of the platform. Connecting a second system is the next test of how much of the design can be reused.

[Executive report](docs/executive-report.md) · [Project proposal](docs/project-proposal.md) · [Technical guide](docs/technical-documentation.md) · [Evaluation](docs/evaluation.md)

**[Architecture](#architecture-of-the-afas-pilot)** · **[1. Data Engineering](#1-data-engineering)** · **[2. AI Engineering](#2-ai-engineering)** · [Run the offline checks](#run-the-offline-checks)

## Architecture of the AFAS pilot

**Data Engineering** prepares the datasets, checks their integrity and calculates the metrics. **AI Engineering** uses those results to recommend what a reviewer should investigate first.

```mermaid
flowchart TD
    subgraph DE["1. Data Engineering · Python, Airflow and ClickHouse"]
        A["6 AFAS GetConnectors"] -->|Weekly extraction| C["Wijzer Raw · 6 tables"]
        C --> D["Wijzer Staging · 6 tables and 14 views"]
        D --> E{"Keys, dates, current FTE and checksums pass?"}
        E -->|No| G["Stop publication and investigate"]
        E -->|Yes| F["Wijzer Reporting · 8 dimensions and 6 facts"]
        C --> H["Raw volume and freshness"]
        F --> I["Employee key and date checks"]
        H --> J["n8n · collect quality flags"]
        I --> J
        F --> M["n8n · calculate monthly workforce KPIs"]
    end

    subgraph AI["2. AI Engineering · n8n and local Ollama"]
        K["Ollama selects a priority issue"] --> L["Validate the selected issue or use rule order"]
        O["Ollama selects a management topic"] --> Q["Validate the topic or use a default"]
    end

    J -->|Issue labels| K
    M -->|Aggregate changes and allowed topics| O
    L --> R["Recommended investigation"]
    Q --> P["HTML dashboard with quality warnings"]
    M -->|KPI values and warnings| P

    style DE fill:#eff6ff,stroke:#2563eb,color:#17365d
    style AI fill:#f5f3ff,stroke:#7c3aed,color:#4c1d95
    classDef data fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef model fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    classDef result fill:#f1f5f9,stroke:#64748b,color:#0f172a
    class A,C,D,E,F,G,H,I,J,M data
    class K,L,O,Q model
    class R,P result
```

Airflow controls weekly publication. The n8n monitoring workflows run independently. The monthly dashboard runs on the second working day or on demand. Its figures come directly from the data pipeline, so a model failure only changes how the review topic is selected.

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
