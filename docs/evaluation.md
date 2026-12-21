# Evaluation protocol and evidence

## Pipeline stage evidence

The Erasmus University Rotterdam course handout *Day 1 – assignment* (10 September 2026, slides 16 and 18) sets a minimum of three pipeline steps and describes six. The first three rows document the core ELT implementation. The remaining rows show additional engineering work and its limits.

| Course step | Evidence to inspect | What the evidence establishes |
|---|---|---|
| **1. Ingestion** | [Extraction DAGs](../dags/extract.py) and [Python tests](../tests/test_pipeline.py) | `test_reject_before_insert` rejects malformed input. `test_partial_insert` detects a row-count mismatch using a simulated database response. |
| **2. Transformation** | [Staging](../dags/raw_to_staging.py), [dimension checks](../dags/wijzer_quality.py) and [fact checks](../dags/wijzer_publish.py) | `test_dimension_keys` covers missing and duplicate keys. `test_intervals` checks absence categories. Current FTE reconciliation does not establish historical completeness. |
| **3. Serving** | [Publication](../dags/staging_to_reporting.py) and [dashboard checks](../tests/monthly-hr.js) | `test_incomplete_release` and `test_checksum_difference` exercise publication safeguards. Synthetic dashboard inputs verify that incomplete FTE is withheld. |
| **4. Model design and testing** | [Dimensions](../sql/dimensions/), [facts](../sql/facts/) and [key definitions](../dags/wijzer_keys.py) | `test_lineage` compares the configured feeds, view names and publication tables. Domain owners still need to validate business definitions. |
| **5. Model integration** | [Ollama workflow](../n8n/ollama.json) and [workflow tests](../tests/workflows.cjs) | The pilot integrates one existing local model with rule-based checks. Invalid replies trigger a fallback. Combining several predictive models remains outside the pilot. |
| **6. Deployment and monitoring** | [Docker Compose](../docker-compose.yml), [volume checks](../n8n/raw-volume.json) and [operating guide](technical-documentation.md) | Synthetic tests exercise freshness, volume thresholds and missing baselines. The packaged stack still needs a complete deployment trial. |

Run the [offline checks](../README.md#run-the-offline-checks) from the repository root. The tests use synthetic inputs and mocked database responses. The local pilot observations are recorded separately below.

## Platform reuse experiment

The current evidence covers six feeds from one source system. To evaluate reuse, connect a second system with a different authentication or delivery method. For each stage, record unchanged modules, configuration edits, new code and integration effort. Compare batch reconciliation, recovery after a failed load and repeatability for both systems. Evaluate AI topic selection separately from pipeline correctness. Cross-system reuse remains unverified.

## Verification record · 18 December 2026

| Layer | Evidence available | Boundary |
|---|---|---|
| Python | Eight offline tests passed with Python 3.12 | Mocked ClickHouse calls and static manifest checks |
| Workflow logic | JavaScript assertions passed under Node.js 24 | Executes embedded code nodes with synthetic inputs |
| Packaging | Python compilation and Compose configuration validation passed | Containers were not started |
| Deployment | Pending | DAG import, SQL execution, n8n import, model inference and AFAS connectivity |
| Business value | Pending | No HR sign-off, time study or accuracy estimate |

[Continuous integration](../.github/workflows/check.yml) repeats offline verification on pushes and pull requests. A green run cannot establish source completeness.

## Integration experiments

Use a disposable local stack and the [synthetic seed](../tests/seed.py). Record the commit, image digests, model version, Amsterdam reference date, run identifiers and aggregate results. Keep logs outside Git.

| Intervention | Expected observation |
|---|---|
| Single synthetic batch | One employee, one current appointment, 1.0 FTE and one two-day absence. Volume has no baseline |
| Same-day staging rerun with unchanged raw data | Matching counts and fingerprints across all fourteen reporting tables |
| Stop one extraction | Scheduled readiness waits. Inspect the missing logical date before retrying |
| Modify an employment end date to precede its start in a disposable fixture | Validation fails before release |
| Compare 100 rows with 95 and 94 | Exactly 5% is stable. A 6% decline requires review |
| Disable Ollama after importing the workflow | The original flags remain available through fallback |

## Does local AI help?

Construct balanced synthetic cases for clean records, key errors, date errors, missing baselines, stale data and volume changes. Include combinations. Ask two reviewers to label acceptable first actions independently and resolve disagreements before scoring. Randomise the presentation order and hide the recommendation source.

Compare the first rule in fixed order with the model's constrained choice. Measure acceptable first choices divided by all cases, median review time, fallback rate and status changes. Report the paired results and sample size. Score fallbacks separately so that model failures cannot appear as model successes. Any status change is a guardrail failure.

Both arms use identical detection rules. This experiment assesses prioritisation only. To estimate detection precision and recall, independently label affected batches and count false alerts and missed incidents. Calibrate the provisional volume threshold on earlier periods and evaluate on later periods, accounting for school-year transitions. No empirical improvement is assumed.

## Monthly reporting evidence · 21 December 2026

A manual run in the local environment produced an HTML dashboard with an Ollama-selected topic. The date check stopped a run outside the permitted day. The schedule was published. A future unattended delivery has yet to be observed. The portable imports use the academic Compose service names and require separate integration testing.

[Dashboard tests](../tests/monthly-hr.js) exercise 372 calendar months, missing periods, invalid metrics, FTE suppression and model fallback with synthetic values. The [case analysis](monthly-reporting.md) describes the historical roster issue without disclosing operational counts. Current completeness and historical completeness need separate tests.
