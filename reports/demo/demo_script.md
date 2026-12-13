# Five-Minute Video Demonstration Script

**Project:** End-to-End Data & Feature Pipeline for an AI-Enabled L&D
Competency, Onboarding & Career Progression System

**Target duration:** 4 minutes 40 seconds to 5 minutes\
**Recording style:** Screen recording with voice-over. Keep the terminal
font large enough to read. Close unrelated windows and avoid showing
personal information.

## Before recording

1.  Open the project root in VS Code.
2.  Open a PowerShell terminal in the project root.
3.  Activate the virtual environment.
4.  Confirm the prepared DuckDB database and generated output files
    exist.
5.  Run `python orchestration/run_pipeline.py` once before recording if
    you want to refresh the outputs. During the recording, you can show
    the command and its successful output; do not spend time waiting for
    long stages if the run was already captured.
6.  Keep these files ready in VS Code:
    -   `data/source_data/quality_test/malformed_records.json`
    -   `data/quarantine/quarantined_records.json`
    -   `features/feature_definitions.py`
    -   `data/operational_store/learning_plans.json`
    -   `data/operational_store/evaluation_queue.json`
    -   `data/operational_store/training_schedule_baseline.json`
    -   `data/operational_store/training_schedule.json`
    -   `data/operational_store/schedule_timeline_diff.json`
    -   `governance/version_manifest.json`
    -   `orchestration/run_logs.json`

## Recording script

### 0:00--0:25 --- Introduction

**Show:** Project title in VS Code and the top-level folders.

**Say:**

"Hello. This is our Architecting AI Systems Assignment I prototype: an
end-to-end data and feature pipeline for an AI-enabled Learning and
Development system.

The solution supports three employee journeys: new-hire onboarding,
internal promotion and role growth, and temporary work-stack or PoC
assignments. The objective is to identify skill gaps, prepare draft
learning plans, attach evaluation criteria and adjust learning schedules
when availability changes."

### 0:25--0:55 --- Architecture and repository structure

**Show:** `README.md` architecture diagram, then the `data/` and main
Python folders.

**Say:**

"The architecture separates raw Bronze data, validated Silver data, a
DuckDB analytical warehouse, a SQLite operational store and a local
document retrieval store.

The code is organized by responsibility. Ingestion handles source data,
validation handles schemas and privacy checks, features builds the
feature table, planning creates learning plans and evaluation templates,
scheduling recalculates timelines, and monitoring and governance provide
operational checks and artifact history."

### 0:55--1:35 --- Quality gates and quarantine

**Run in the terminal:**

``` powershell
python tests/test_quality_gate.py
```

**Show:** The test output and, briefly,
`data/quarantine/quarantined_records.json`.

**Say:**

"Before records are used downstream, the validation layer checks their
schemas and selected quality conditions. This test uses four
intentionally malformed records.

The examples cover missing mandatory fields, an outdated or incomplete
job description, sensitive personal information and invalid competency
values. Rejected records are sent to quarantine with reasons and
metadata. Sensitive values are masked, and duplicate quarantine entries
are prevented.

This demonstrates a quality gate rather than allowing malformed data to
flow into the feature pipeline."

### 1:35--2:05 --- Feature engineering and safeguards

**Run in the terminal:**

``` powershell
python features/feature_quality_checks.py
```

**Show:** The successful checks, then briefly open
`features/feature_definitions.py`.

**Say:**

"The feature pipeline creates 32 columns for nine employee journey
cases. The feature registry contains 11 business features, including
resume-role fit, competency gaps, promotion readiness, work-stack gaps,
PoC urgency and learning capacity.

The quality checks look for known future-outcome fields, invalid as-of
dates, direct PII columns and job descriptions that are not yet
effective. Learning capacity is kept separate from competency and
promotion-readiness measures. These are prototype safeguards, and the
documentation explains the limits of the available historical data."

### 2:05--2:55 --- Learning plans and evaluation criteria

**Show:** `data/operational_store/learning_plans.json`, then
`evaluation_queue.json`.

**Say:**

"The plan generator processes all three journey types. It identifies
skill gaps, selects matching catalogue modules and places prerequisites
before dependent modules. If a required skill has no matching module, it
is explicitly listed as uncovered.

For the nine cases, the current output contains nine draft plans and 23
module assignments.

Each assigned module is then mapped to an evaluation template. The
template includes practical evidence requirements, rubric criteria, a
pass threshold and a reviewer role. Scores and approval decisions remain
pending human review; the system does not make employee decisions
automatically."

### 2:55--3:45 --- Dynamic schedule and disruption comparison

**Show these files in order:** 1. `training_schedule_baseline.json` 2.
`training_schedule.json` 3. `schedule_timeline_diff.json` 4.
`training_schedule_summary.json`

**Say:**

"The scheduling engine allocates learning hours using each employee's
available learning capacity. It accounts for approved leave and dated
workload events.

The baseline schedule represents the plan without disruption
adjustments. The updated schedule applies the available leave and
workload signals. The timeline-diff output records the weeks where
capacity or module allocations changed.

The current sample contains 46 schedule rows and 10 disruption-related
weekly changes. The scheduler checks input fingerprints and can create a
new schedule version when its inputs change. In this prototype,
recalculation is triggered by running the scheduler after input changes;
a production message broker or continuously running event listener is
outside the current scope."

### 3:45--4:10 --- Document retrieval and operational outputs

**Run in the terminal:**

``` powershell
python ingestion/document_retrieval.py "Kubernetes deployment"
```

**Say:**

"The document component indexes selected Silver documents in a local
SQLite database. It uses deterministic hashed-term vectors and cosine
similarity to retrieve relevant records. This is a lightweight local
retrieval demonstration rather than a production semantic embedding
service."

### 4:10--4:45 --- Orchestration, monitoring and governance

**Show:** The latest successful output from
`python orchestration/run_pipeline.py`, or run it if time permits. Then
open `orchestration/run_logs.json`, `monitoring/drift_report.json` and
`governance/version_change_report.json`.

**Say:**

"Finally, the orchestration runner executes ten downstream stages and
records each stage's output, return code and status. Monitoring checks
feature-table health and compares selected numeric feature profiles with
a stored baseline.

The governance module maintains an artifact manifest with SHA-256
integrity hashes, comparison hashes and historical snapshots. The latest
pipeline run completed successfully, and when no substantive artifact
changes are detected, the change report shows no changes."

### 4:45--5:00 --- Closing

**Show:** Project folder or README summary.

**Say:**

"To conclude, this prototype demonstrates a governed data pipeline
across onboarding, promotion and work-stack journeys, from source
validation through feature engineering, learning-plan generation,
evaluation mapping and schedule recalculation.

It is an academic proof of concept using synthetic data. Human review
remains essential, and the known limitations are documented in the
README. Thank you."

## Quick command reference

Run these from the project root:

``` powershell
# Quality gate demonstration
python tests/test_quality_gate.py

# Feature quality / leakage checks
python features/feature_quality_checks.py

# Document retrieval demonstration
python ingestion/document_retrieval.py "Kubernetes deployment"

# Full downstream pipeline
python orchestration/run_pipeline.py
```

## Recording tips

-   Keep the video below five minutes; avoid reading code line by line.
-   Zoom in on terminal output and JSON fields that support the
    explanation.
-   Show one example from each journey, but do not try to explain all
    nine employees.
-   Show the before/after schedule files and the timeline diff; do not
    claim that a live event broker is running.
-   Describe the document index as hashed-term retrieval, not semantic
    AI embeddings.
-   Do not claim full DPDP compliance or implemented role-based access
    control. Explain that PII detection/masking is a prototype privacy
    control.
-   End by showing the README, which explains the folder structure,
    scripts, setup and limitations.
