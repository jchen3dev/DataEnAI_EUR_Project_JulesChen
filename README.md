# Wijzer HR Data & AI Engineering

**Jules Chen · Erasmus University Rotterdam · Data & AI Engineering · December 2026**

How can an HR team tell whether a weekly workforce report is reliable enough to use? This project follows six AFAS extracts from ingestion to a ClickHouse warehouse. It checks the underlying records before publication and explores whether a local language model can help a reviewer decide which quality issue to investigate first.

[Executive report](docs/executive-report.md) · [Project proposal](docs/project-proposal.md) · [Technical guide](docs/technical-documentation.md) · [Evaluation](docs/evaluation.md)

## Architecture

```mermaid
flowchart TD
    A["Six AFAS GetConnectors"] --> B["Airflow and Python · weekly snapshots"]
    B --> C["ClickHouse raw · append by batch"]
    C --> D["Staging · six tables and fourteen views"]
    D --> E{"Keys, dates, FTE and checksums pass?"}
    E -->|Yes| F["Reporting · eight dimensions and six facts"]
    E -->|No| G["Stop publication and investigate"]
    C --> H["Raw volume and freshness"]
    F --> I["Employee key and date checks"]
    H --> J["n8n · review flags"]
    I --> J
    J --> K["Ollama · optional review priority"]
    C --> L["Six-feed volume comparison"]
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
