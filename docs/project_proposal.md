# Project Proposal

## Student Information

| Field | Details |
|---|---|
| Name | Jules Chen |
| Student ID | Omitted from the public repository |
| Email | Omitted from the public repository |
| Programme | Data & AI Engineering, Erasmus University Rotterdam |
| Project | Wijzer Data Platform |

## Business Context

**Industry** — Education

**Organisation** — Stichting Wijzer in Onderwijs

Wijzer needs a way to combine information from different systems and check whether it is reliable enough for reporting. My goal is to build a data platform that can support more than one department. I chose HR as the first test case because a single employee can have several appointments, and their roster can change over time. Both situations affect the figures a manager sees.

## Data Sources

1. **Primary source.** Six AFAS GetConnectors provide weekly snapshots of employees, contracts, functions, rosters, organisational units and absence records.
2. **Secondary source.** A second system is planned for a later phase. I will use it to test which parts of the platform can be reused. All six current feeds come from AFAS.
3. **Supporting data.** SQL generates the calendar and absence duration categories. [Synthetic records](../tests/seed.py) allow testing without access to employee data.

## Project Objectives

**Primary goal.** Build a repeatable pipeline that takes data from a source system through validation to reporting. Keep the original batches so a reviewer can trace an unexpected result.

**Secondary goals.** Detect incomplete deliveries, preserve historical context and evaluate whether a local language model helps a reviewer choose which issue to investigate first.

| Success metric | Acceptance criterion |
|---|---|
| Ingestion | All six scheduled feeds succeed for the same logical date. Each inserted batch matches the number of records received. |
| Data integrity | Reject missing or duplicate required keys and invalid date ranges. Reconcile current workforce FTE with active rosters within 0.00001 FTE. |
| Publication | Verify row counts and checksums for all fourteen reporting tables. |
| Reporting | Withhold incomplete FTE while retaining valid headcount. |
| AI assistance | A model response must never change a validation result. Compare review time and decision quality with a fixed rule order. |

These are acceptance criteria. The [evaluation](architecture_design.md#evaluation) distinguishes completed checks from planned experiments.

## Technical Approach

| Area | Approach |
|---|---|
| Data ingestion | Python retrieves weekly snapshots through the AFAS API. Airflow waits for all six feeds. |
| Data processing | SQL standardises fields, joins records by effective date and builds dimensions and facts. Python checks the resulting tables. |
| Data storage | ClickHouse holds raw batches, staging tables and views, and reporting tables. PostgreSQL stores Airflow metadata. |
| Analytics/ML | n8n generates a monthly dashboard. A pretrained Ollama model selects a review topic from permitted options. The pilot does not train a model or predict individual behaviour. |

See the [architecture design](architecture_design.md) and [data dictionary](data_dictionary.md).

## Timeline

The twelve-week plan groups the work into four phases.

| Weeks | Planned activities | Deliverable |
|---|---|---|
| 1–3 | Agree the pilot scope with Wijzer, identify users and define source fields and access requirements. | Proposal and source contracts |
| 4–6 | Set up Docker, connect AFAS and schedule weekly loads into ClickHouse. | Repeatable ingestion |
| 7–9 | Build staging views and reporting tables. Test dates, keys, FTE and copies. | Validated reporting model |
| 10–12 | Configure monitoring and AI-assisted reporting, test failure cases and document limitations. | Demonstration, evaluation and executive report |

## Approval

Instructor approval and the approval date are unconfirmed in this repository.

## Executive report

**Objective** — Build a shared platform for Stichting Wijzer in Onderwijs that can ingest data from multiple systems, verify it and make it available for analysis. AFAS provides the first test data. HR reporting demonstrates how one team can use the platform.

**Recommendation** — Validate the first pipeline with the HR data owner and a technical operator. Then connect a second source and measure how much engineering work can be reused. Keep publication under supervision during these trials.

### One record through three pipeline stages

The AFAS pilot demonstrates the three required engineering steps through a single reporting question. Can Wijzer report staffing capacity for a past month when a later extract omits an expired roster?

1. **Ingestion.** Python stores each roster extract with a batch identifier and loading time. An operator can compare the original month-end delivery with a later delivery.
2. **Transformation.** SQL matches each appointment to the roster valid on the reporting date. Staging uses the latest batch, so a historical appointment can remain visible even when its earlier roster is missing.
3. **Serving.** The dashboard keeps headcount visible and withholds the affected FTE total. This lets a reviewer see which figure needs reconciliation before using it for planning.

The [evaluation matrix](architecture_design.md#pipeline-stage-evidence) links these stages to implementation and tests. The [roster investigation](architecture_design.md#historical-coverage-investigation) explains how to reproduce the issue with synthetic records.

### Engineering decisions

Airflow coordinates extraction and publication. ClickHouse retains source batches and separates transformations from reporting tables. Independent n8n workflows monitor data quality and generate reports. A local language model selects an investigation topic from a restricted list. The team can evaluate its usefulness against fixed rules while keeping data validation deterministic.

### What the HR pilot tests

A staffing report can show more positions than people because one employee may hold two appointments. Counting those positions as employees inflates headcount. A missing roster can also depress total FTE while leaving headcount unchanged. Both errors can affect staffing discussions.

The prototype addresses these risks by separating people, appointments and events. HR can count distinct employees for headcount and sum appointment FTE at a single reference date. It can also distinguish a registered future departure from a completed departure. The system makes no prediction about individual employees.

### What the pilot delivers

Six AFAS feeds supply a weekly warehouse. Airflow waits for the scheduled extracts and checks each staging copy. Before release, the pipeline tests identifiers, dates, relationships, current staffing allocations and FTE totals. If a candidate table fails validation, the publication process stops. A separate monitor checks employee records and flags large changes in raw employee volume.

For example, a decline from 100 to 94 rows triggers review under the proposed 5% rule. A reviewer should first confirm whether the source selection changed or six records genuinely left the extract. A volume alert alone cannot establish that six employees left.

### Evidence and risk

Offline tests demonstrate that selected code paths reject malformed batches and mismatched copies. They also show that a model reply cannot change the review status. The full packaged deployment still needs integration testing. Historical accuracy, operating costs and time savings remain unmeasured.

A successful refresh can still omit records already missing in AFAS. The employee monitor checks one feed in detail. A separate volume check compares consecutive batches across all six feeds, which may include retries. Publication replaces tables individually. A failure during replacement can leave different refresh dates in the same report. HR should suspend use until the operator verifies all fourteen tables.

### Pilot decision and ownership

| Owner | Pilot action | Evidence for wider use |
|---|---|---|
| Platform engineer | Connect a second system and repeat the recovery tests | Inventory of reused components and source-specific changes |
| HR data owner | Reconcile headcount, FTE and departures against approved source reports | Signed explanation for every difference |
| Data engineer | Rehearse a missing feed, failed copy and same-day rerun | Recovery log and matching totals |
| Privacy and platform leads | Review roles, retention, backups and local model access | Approved controls and restoration test |
| HR reviewer | Compare rule order with local model suggestions | Measured review time, agreement and exceptions |

Start with fixed checks. Retain the model only if it improves review decisions or saves time without reducing accuracy. Budget for maintenance, model compute and recovery support before expanding the pilot.

### Monthly management reporting

The local pilot produced a [monthly workforce dashboard](architecture_design.md#monthly-hr-reporting). It kept headcount visible and withheld incomplete FTE. This matters because a larger current roster can still omit historical assignments. HR should reconcile historical coverage before interpreting staffing trends. A model-selected topic is a prompt for investigation. It does not establish a cause or recommend action on an individual.
