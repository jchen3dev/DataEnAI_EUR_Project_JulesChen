# Monthly HR reporting

## Purpose and workflow boundaries

The dashboard answers three questions for HR. How many people held an active appointment at month end? How long had they worked here? Which staffing changes need review? The local language model prioritises a review topic. ClickHouse calculates every figure.

| Workflow | Inputs | Decision or output |
|---|---|---|
| [Raw volume](../n8n/raw-volume.json) | Two most recent raw batches for each of six feeds | Flag stale data, a missing baseline or a material volume change |
| [Employee checks](../n8n/quality.json) | Monitoring view over raw and reporting | Validate employee keys, dates and feed health |
| [Local triage](../n8n/ollama.json) | Same flags | Select a permitted follow-up while preserving the original status |
| [Monthly dashboard](../n8n/monthly-hr.json) | Reporting workforce fact | Generate a local HTML report for the previous complete month |

These portable workflows reproduce the project logic without instance identifiers, credentials or pinned results. Airflow validates staging and publishes the reporting tables independently. The dashboard checks for the expected reporting date. It does not confirm that all fourteen tables came from the same successful run or wait for the other workflows.

## Run and retrieve a report

1. Follow the [stack setup](technical-documentation.md). Confirm successful publication and the appropriate source cutoff. Import the monthly workflow into a blank n8n canvas.
2. In **Read workforce**, select a dedicated HTTP Basic Auth credential with SELECT on `wijzer_reporting.Fact_Personeelsbestand`. The monitor user cannot read this fact. The supplied Compose hosts are `clickhouse` and `ollama`. Check the service names before using another Docker network.
3. For an immediate test, use the trigger dropdown and select **Manual run**. This skips only the calendar check. A successful scheduled test with no output is expected on other dates.
4. Open **Download HTML**, select **Download** and open the HTML file in a browser. The n8n text preview may show source code. For a scheduled run, open **Executions** and choose the run that reached the final node. Access depends on execution retention. Keep the report private. No separate archive, email or file server is configured.
5. For automation, check the Europe/Amsterdam timezone and publish one workflow. The cron expression `0 0 9 1-10 * *` checks the first ten dates at 09:00. Only the second working day continues. The project excludes weekends, New Year's Day, Good Friday, Easter Monday, King's Day, Liberation Day, Ascension Day, Whit Monday and both Christmas days. Confirm this calendar with HR. The January 2027 report date for December 2026 is 5 January.
6. Keep n8n and ClickHouse available. A missed run or missing month requires a manual rerun after recovery. If Ollama is unavailable or returns an invalid choice, the report labels its rule-based fallback.

## KPI definitions and checks

The [workforce view](../sql/facts/Fact_Personeelsbestand.sql) joins appointments to effective roster and function periods. The query reads up to twelve completed month ends. Duplicate appointment keys, invalid identifiers or missing tenure block output. Comparisons require adjacent months.

| Measure | Definition | Interpretation |
|---|---|---|
| Headcount | Distinct employee identifiers per month end | Multiple appointments count once |
| FTE | Sum across active appointments | Any missing or negative value suppresses that month's total and comparison |
| Mean service | Mean completed service months per person divided by twelve | Each person has equal weight |
| Scheduled exits | Distinct people with a recorded end date one to ninety days ahead | Recorded dates can change. This is not a prediction |

The model receives eligible topics and month-over-month headcount and FTE changes. It returns one allowed label. The renderer chooses fixed wording and discards unexpected replies. No employee identifiers enter the prompt.

## Historical coverage investigation

A manual pilot exposed missing FTE even though overall roster volume increased. The raw month-end batch contained matching assignments. Later extractions dropped expired periods or changed start dates. The [staging DAG](../dags/raw_to_staging.py) selects the latest batch, so reconstructing a prior month from that batch can leave the [roster join](../sql/facts/Fact_Rooster.sql) without a valid interval.

To reproduce with synthetic data, create one appointment active in November and a roster ending on 30 November. In a later batch replace the roster with one starting on 1 December. Compare matches on employee, appointment and effective date in each batch. The November roster matches once in the original batch and zero times in the later batch. Preserve headcount and withhold November FTE. Never replace a missing allocation with zero.

A possible improvement is to preserve month-end snapshots and reconcile late corrections against an agreed cutoff. This remains a design proposal. The investigation did not change warehouse history. Historical trends remain provisional until reconciled with HR.
