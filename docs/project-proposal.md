# Project proposal

**Jules Chen · Applied data engineering case study · Revised implementation scope**

## 1. Business problem

Stichting Wijzer in Onderwijs needs a consistent way to interpret staffing, contract periods and absence across organisational units. A person can hold multiple appointments. Joining appointment history directly to absence records can therefore multiply events and distort totals. A second risk is an apparently successful refresh based on a partial extract.

## 2. Research questions

1. Can six weekly AFAS snapshots be transformed into a traceable HR model that reconciles workforce FTE and preserves the grain of absence cases?
2. Which errors can deterministic checks identify before publication, and which remain visible only through subsequent monitoring?
3. When several checks fail, does a local model improve the reviewer's choice of first investigation compared with fixed rule order?

## 3. Scope and design choices

The initial proposal considered HR, finance and pupil data, PostgreSQL and a dashboard. This implementation covers HR from ingestion through a monthly HTML dashboard. ClickHouse supports analytical scans and materialised reporting tables. PostgreSQL stores Airflow metadata. No comparative database benchmark, cloud deployment or individual prediction is claimed.

The unit of analysis is a weekly source batch for ingestion, an appointment on a reference date for workforce analysis and an absence notification for absence analysis. The six sources cover employees, contracts, functions, rosters, organisational structure and absence progression.

## 4. Method and acceptance criteria

Use a local ELT pipeline. Retain batch provenance in raw storage, standardise dates and names in staging and validate each reporting copy before release. Reject schema drift, duplicate business keys, invalid employment periods and inconsistent FTE. Test repeat publication against unchanged inputs on the same reference day. Report unresolved absence links separately.

Compare rule order and model prioritisation on the same labelled cases. Keep status fixed and record agreement, time, invalid responses and reviewer feedback. The [evaluation protocol](evaluation.md) defines the evidence needed to answer the questions.

## 5. Deliverables and limitations

Deliver executable source, source contracts, SQL models, orchestration, monitoring, offline tests and an operational guide. Use synthetic fixtures for replication. Production access, retention, validation by HR and instructor approval are separate decisions. This revised proposal does not document formal approval.

## 6. Monthly reporting extension

Can a monthly dashboard retain valid indicators when historical roster coverage is incomplete? Test suppression of incomplete FTE, preservation of headcount and constrained model output using the [monthly reporting protocol](monthly-reporting.md).
