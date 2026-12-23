# Project Proposal

## Student Information

**Jules Chen** · Data & AI Engineering · Erasmus University Rotterdam

Student ID and email are private.

## Business Context

I am building a data platform for Stichting Wijzer in Onderwijs. The aim is to bring data from different systems together so that departments can use consistent figures. HR is the first test case.

## Data Sources

AFAS is the first connected system. Six weekly extracts cover employees, contracts, jobs, rosters, organisational units and absence. I use synthetic data for testing.

## Project Objectives

- Load all six extracts before processing starts.
- Check for missing records, duplicate keys and invalid dates.
- Publish reliable figures and flag missing information.
- Test whether AI helps reviewers decide what to investigate first.

## Technical Approach

Python collects the data. Airflow schedules the work. ClickHouse stores the data and runs the SQL transformations. n8n creates the monthly dashboard and asks Ollama to suggest a review topic.

## Timeline

| Weeks | Planned work |
|---|---|
| 1–3 | Agree on the scope and data requirements with Wijzer. |
| 4–6 | Connect AFAS and automate the weekly loads. |
| 7–9 | Build and test the reporting tables. |
| 10–12 | Test monitoring and AI, then document the results. |

## Approval

Instructor approval and date are unconfirmed.

## Executive report

The pilot produced a monthly HR dashboard. It also exposed a risk in historical reporting. A newer roster can leave out an appointment that was active last month. This can make the total staffing capacity look too low.

### One record through three pipeline stages

1. **Ingestion.** The platform saves each weekly roster.
2. **Transformation.** SQL looks for the roster that covers each appointment on the reporting date.
3. **Serving.** If a roster is missing, the dashboard still shows headcount and marks full-time equivalents (FTE) as unavailable.

I recommend checking historical figures with HR before using them for planning. Connecting a second source will show how much of the platform can be reused.
