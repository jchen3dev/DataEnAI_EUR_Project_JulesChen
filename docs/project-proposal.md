# Project proposal | Wijzer Data Platform

**Jules Chen · Applied data engineering case study · Revised implementation scope**

## 1. Platform objective

The objective is to build a data platform for Stichting Wijzer in Onderwijs that can integrate multiple source systems and support different analytical applications. The engineering challenge is to separate the logic specific to each system from common tasks such as tracking batches, validating transformations, publishing datasets and monitoring quality.

The first pilot uses HR data from AFAS. Multiple appointments per employee test whether the data model preserves the meaning of each record. Changes to roster coverage test whether a successful refresh can still produce incomplete historical results.

## 2. Research questions

1. Which ingestion, orchestration and validation components can Wijzer reuse when connecting a second source system, and which require changes?
2. Can the pilot trace records through raw, staging and reporting while preserving appointment and absence counts? Which errors remain visible only through subsequent monitoring?
3. When several checks fail, does a local model improve the reviewer's choice of first investigation compared with fixed rule order?

## 3. Scope and design choices

The initial proposal considered HR, finance and pupil data, PostgreSQL and a dashboard. The first implementation connects one system, AFAS, and tests the platform with HR data through a monthly HTML dashboard. Finance and pupil data remain outside the pilot. ClickHouse supports analytical scans and materialised reporting tables. PostgreSQL stores Airflow metadata. No comparative database benchmark, cloud deployment or individual prediction is claimed.

The unit of analysis is a weekly source batch for ingestion, an appointment on a reference date for workforce analysis and an absence notification for absence analysis. The six AFAS feeds cover employees, contracts, functions, rosters, organisational structure and absence progression.

## 4. Method and acceptance criteria

Evaluate reuse by adding a second system with a different interface and schema. Record which modules remain unchanged, which require configuration and which require new code. Repeat the missing-batch, duplicate-key and recovery tests for both systems. This experiment remains open.

For the AFAS pilot, use a local ELT pipeline. Retain batch provenance in raw storage, standardise dates and names in staging and validate each reporting copy before release. Reject schema drift, duplicate business keys, invalid employment periods and inconsistent FTE. Test repeat publication against unchanged inputs on the same reference day. Report unresolved absence links separately.

Compare rule order and model prioritisation on the same labelled cases. Keep status fixed and record agreement, time, invalid responses and reviewer feedback. The [evaluation protocol](evaluation.md) defines the evidence needed to answer the questions.

## 5. Deliverables and limitations

Deliver executable source, source contracts, SQL models, orchestration, monitoring, offline tests and an operational guide. Use synthetic fixtures for replication. Production access, retention, validation by HR and instructor approval are separate decisions. This revised proposal does not document formal approval.

## 6. Monthly reporting extension

Can a monthly dashboard retain valid indicators when historical roster coverage is incomplete? Test suppression of incomplete FTE, preservation of headcount and constrained model output using the [monthly reporting protocol](monthly-reporting.md).
