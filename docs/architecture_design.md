# Architecture Design

## System Overview

Airflow loads six AFAS extracts into ClickHouse each week. Once the data passes the required checks, n8n can use it for reporting.

```mermaid
flowchart TD
    A[AFAS] --> B[Raw data]
    B --> C[Staging and checks]
    C -->|Checks pass| D[Reporting tables]
    D --> E[Monthly dashboard]
    B -.-> F[Quality monitoring]
    D -.-> F
```

The dotted arrows show which data the separate monitoring workflow reads.

## Components

### Data Ingestion Layer

Python checks the columns and saves each delivery with a batch ID and timestamp. Airflow waits for all six extracts from the same scheduled run.

### Data Processing Layer

SQL standardises dates and joins records. The pipeline checks keys, date ranges and current FTE totals. It stops publication if a required check fails.

### Storage Layer

| ClickHouse database | Purpose |
|---|---|
| `wijzer_raw` | Keeps the original batches. |
| `wijzer_staging` | Prepares the latest data in six tables and fourteen views. |
| `wijzer_reporting` | Stores eight dimensions and six fact tables. |
| `wijzer_monitoring` | Provides quality check results. |

### Analytics Layer

n8n checks for changes in data volume and creates the monthly report. Ollama suggests which issue or topic to review. SQL calculates the figures. If Ollama is unavailable, n8n uses a fixed rule.

## Technology Stack

| Tool | Purpose |
|---|---|
| Python | Extraction and validation |
| SQL | Data querying and transformation |
| ClickHouse | Online Analytical Processing and Storage |
| Apache Airflow | Scheduling and workflow metadata |
| Docker Compose | Local deployment and Containerisation |
| n8n and Ollama | Monitoring, reporting and AI assistance |

## Technical documentation

For a local test, use a fresh checkout and empty Docker volumes. Keep the AFAS extraction and readiness workflows paused.

```sh
python3 config/setup.py
docker compose up -d --build
```

Once Airflow is ready, load synthetic records and run the pipeline.

```sh
docker compose run --rm scheduler python /opt/airflow/tests/seed.py
docker compose exec scheduler airflow dags unpause staging_to_reporting
docker compose exec scheduler airflow dags unpause raw_to_staging
docker compose exec scheduler airflow dags trigger raw_to_staging
```

Check the run in Airflow on port 18080. Keep credentials, employee data and generated reports outside Git.

### Monthly HR reporting

Import `n8n/monthly-hr.json` into n8n on port 15678. Select a read-only ClickHouse credential in **Read workforce**. For AI suggestions, install the model with `docker compose exec ollama ollama pull qwen3:4b`.

Choose **Manual run** to test, then open **Download HTML**. Publish the workflow to run at 09:00 Amsterdam time on the second working day of each month. The dashboard covers the previous month.

## Evaluation

### Pipeline stage evidence

| Stage | What I checked |
|---|---|
| Ingestion | Reject empty or incomplete batches. |
| Transformation | Detect duplicate keys and invalid absence categories. |
| Serving | Detect copy differences and withhold incomplete FTE totals. |
| Model design | Check that the views match the reporting tables. |
| AI integration | Use a fixed rule if the model returns an invalid answer. |
| Monitoring | Flag stale data and volume changes above 5%. |

The offline tests passed. A manual pilot produced a dashboard. The full Docker setup still needs an end-to-end test. To evaluate the AI, I would compare review time and correct first choices with and without model suggestions.
