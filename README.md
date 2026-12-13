# AAS Assignment I --- L&D Competency and Career Development Pipeline

## 1. Project overview

**Project title:** End-to-End Data & Feature Pipeline for an AI-Enabled
L&D Competency, Onboarding & Career Progression System.

This project demonstrates a prototype data and feature pipeline that
helps an enterprise Learning & Development (L&D) team prepare learning
recommendations for three employee journeys:

1.  **New-hire onboarding** --- compares a new employee's resume and
    competencies with the target job description and onboarding
    expectations.
2.  **Internal promotion and role growth** --- identifies competency
    gaps for an employee preparing for a higher-scope role, using
    available competency, appraisal and 360-degree feedback data.
3.  **Work-stack / assignment / PoC shifts** --- compares an employee's
    current skills with the requirements of a temporary project,
    assignment or proof of concept, taking delivery urgency into
    account.

The prototype creates draft learning plans, maps modules to evaluation
rubrics, and recalculates training schedules using available learning
capacity, approved leave and dated workload events.

**Important human-review boundary:** The system generates
recommendations and evaluation templates. It does not approve
promotions, fail probation, assign final evaluation scores or approve
employees automatically. Human reviewers remain responsible for
decisions.

## 2. High-level architecture

``` mermaid
flowchart TD
    A["Synthetic source data<br/>Employee / role / learning / workforce / projects / adhoc"]
    B["Bronze layer<br/>Raw JSON + ingestion manifest"]
    C["Silver layer<br/>Schema validation, quality checks, PII masking, quarantine"]
    D["DuckDB analytical warehouse<br/>Structured Silver tables + offline features"]
    E["Feature registry and quality checks<br/>Definitions, mappings, leakage and fairness controls"]
    F["Learning-plan generator<br/>Skill gaps + prerequisite-aware modules"]
    G["Evaluation workflow<br/>Rubric + practical evidence + human reviewer"]
    H["Schedule engine<br/>Capacity, leave, workload events, baseline and updated timeline"]
    I["SQLite operational store<br/>Online feature records and active operational outputs"]
    J["SQLite document store<br/>Hashed-term document retrieval"]
    K["Monitoring and governance<br/>Drift report, hashes, manifest history"]
    L["Orchestration logs"]

    A --> B --> C --> D --> E --> F --> G --> H
    E --> I
    F --> I
    G --> I
    H --> I
    C --> J
    D --> K
    H --> K
    E --> L
    F --> L
    G --> L
    H --> L
    I --> L
    J --> L
```

The implementation separates five storage responsibilities:

  ---------------------------------------------------------------------------------------------
  Layer                   Location                                      Purpose
  ----------------------- --------------------------------------------- -----------------------
  Raw / Bronze            `data/source_data/`, `data/bronze/`           Keeps source JSON and
                                                                        copies it into Bronze
                                                                        with an ingestion
                                                                        manifest.

  Cleansed / Silver       `data/silver/`                                Stores schema-validated
                                                                        records. Invalid
                                                                        records are routed to
                                                                        quarantine; detected
                                                                        sensitive values are
                                                                        masked in processed
                                                                        records.

  Analytical warehouse    `data/warehouse/aas_warehouse.duckdb`         Stores structured
  (OLAP)                                                                tables and the offline
                                                                        employee feature table
                                                                        for analytical
                                                                        processing.

  Vector / document store `data/vector_store/document_store.sqlite`     Stores document text
                                                                        and deterministic
                                                                        hashed-term vectors for
                                                                        lightweight local
                                                                        retrieval.

  Operational store       `data/operational_store/aas_operational.db`   Supports online feature
  (OLTP)                                                                materialization and
                                                                        operational database
                                                                        tables. JSON outputs
                                                                        alongside it hold
                                                                        plans, evaluations and
                                                                        schedules.
  ---------------------------------------------------------------------------------------------

The document store is a lightweight retrieval prototype based on hashed
terms and cosine similarity. It is not a managed vector database or a
transformer-based semantic embedding service.

## 3. Repository structure

``` text
AAS_assignment_1/
│
├── config/
│   └── settings.json
│
├── data/
│   ├── source_data/
│   │   ├── employee_role/
│   │   ├── learning/
│   │   ├── workforce/
│   │   ├── projects/
│   │   ├── adhoc/
│   │   └── quality_test/
│   ├── bronze/
│   │   ├── employee_role/
│   │   ├── learning/
│   │   ├── workforce/
│   │   ├── projects/
│   │   ├── adhoc/
│   │   └── ingestion_manifest.json
│   ├── silver/
│   │   ├── employee_role/
│   │   ├── learning/
│   │   ├── workforce/
│   │   ├── projects/
│   │   └── adhoc/
│   ├── quarantine/
│   │   └── quarantined_records.json
│   ├── warehouse/
│   │   └── aas_warehouse.duckdb
│   ├── vector_store/
│   │   └── document_store.sqlite
│   └── operational_store/
│       ├── aas_operational.db
│       ├── learning_plans.json
│       ├── evaluation_queue.json
│       ├── training_schedule.json
│       ├── training_schedule_baseline.json
│       ├── training_schedule_summary.json
│       ├── schedule_timeline_diff.json
│       └── schedule_versions/
│
├── ingestion/
│   ├── bronze_ingestion.py
│   ├── employee_ingestion.py
│   ├── learning_ingestion.py
│   ├── schedule_ingestion.py
│   ├── document_ingestion.py
│   └── document_retrieval.py
│
├── validation/
│   ├── schemas_checks.py
│   ├── schemas/
│   ├── quality_checks.py
│   ├── privacy_checks.py
│   ├── quarantine_handler.py
│   └── silver_transformation.py
│
├── warehouse/
│   ├── duckdb_loader.py
│   └── warehouse_checks.py
│
├── features/
│   ├── feature_definitions.py
│   ├── feature_rules.json
│   ├── feature_engineering.py
│   ├── feature_store.py
│   ├── feature_quality_checks.py
│   └── feature_serving.py
│
├── planning/
│   ├── plan_generator.py
│   └── evaluation_workflow.py
│
├── scheduling/
│   ├── schedule_generator.py
│   ├── input_state.json
│   └── schedule_history.json
│
├── monitoring/
│   ├── quality_monitor.py
│   ├── drift_baseline.json
│   └── drift_report.json
│
├── governance/
│   ├── versioning.py
│   ├── version_manifest.json
│   ├── version_change_report.json
│   └── manifest_history/
│
├── orchestration/
│   ├── run_pipeline.py
│   └── run_logs.json
│
├── utils/
│   └── project_io.py
│
├── tests/
├── reports/
│   ├── architecture/
│   ├── demo/
│   └── sample_outputs/
│
├── requirements.txt
├── IMPLEMENTATION_NOTES.md
└── README.md
```

## 4. Folder and script guide

### `config/` --- project configuration

-   **`settings.json`** --- central settings such as the reproducible
    `as_of_date`, feature/plan/schedule versions, maximum schedule
    horizon, and SQLite database paths.

### `data/` --- synthetic inputs and generated data

-   **`source_data/`** --- simulated source records grouped by business
    domain. `quality_test/` contains intentionally malformed examples
    used to test validation.
-   **`bronze/`** --- source-preserving copies and
    `ingestion_manifest.json`, which records source/target paths,
    category, record count, timestamp and ingestion status.
-   **`silver/`** --- cleaned and schema-validated JSON records used by
    the warehouse and downstream pipeline.
-   **`quarantine/`** --- rejected records with rejection reasons and
    metadata. Sensitive values are masked before storage.
-   **`warehouse/`** --- DuckDB analytical database.
-   **`vector_store/`** --- SQLite document index containing document
    text and hashed-term vectors.
-   **`operational_store/`** --- SQLite operational database and
    generated JSON outputs for plans, evaluation templates, schedules,
    summaries and timeline differences. `schedule_versions/` contains
    preserved schedule snapshots.

### `ingestion/` --- ingestion and document retrieval

  -----------------------------------------------------------------------
  Script                              Responsibility
  ----------------------------------- -----------------------------------
  `bronze_ingestion.py`               Reusable
                                      `ingest_to_bronze(category)`
                                      function. Copies JSON files from
                                      source data to Bronze and updates
                                      the ingestion manifest.

  `employee_ingestion.py`             Convenience entry point for the
                                      `employee_role` category.

  `learning_ingestion.py`             Convenience entry point for the
                                      `learning` category.

  `schedule_ingestion.py`             Convenience entry point for the
                                      `workforce` category.

  `document_ingestion.py`             Builds the local SQLite document
                                      index from selected Silver
                                      documents using deterministic
                                      hashed-term vectors.

  `document_retrieval.py`             Searches indexed documents using a
                                      query vector and cosine similarity.
  -----------------------------------------------------------------------

The reusable Bronze function also supports the `projects` and `adhoc`
categories. The `quality_test` folder is reserved for malformed-record
demonstrations and is not part of the normal business-data ingestion
list.

### `validation/` --- data quality, privacy and Silver processing

  -----------------------------------------------------------------------
  Script / folder                     Responsibility
  ----------------------------------- -----------------------------------
  `schemas_checks.py`                 Pydantic schemas used to validate
                                      the expected structure and types of
                                      records.

  `schemas/`                          Individual schema definitions for
                                      employee, journey, resume, JD,
                                      learning, rubric, schedule, leave,
                                      project and adhoc records.

  `quality_checks.py`                 Reusable checks for duplicate IDs,
                                      mandatory fields, invalid ratings,
                                      outdated versions and conflicting
                                      feedback.

  `privacy_checks.py`                 Detects sensitive field names and
                                      email/phone-like values in free
                                      text; provides masking functions.

  `quarantine_handler.py`             Stores rejected records with
                                      source, category, timestamp and
                                      rejection reasons; masks sensitive
                                      values and prevents duplicate
                                      quarantine entries.

  `silver_transformation.py`          Validates Bronze datasets, applies
                                      quality/privacy checks, writes
                                      valid records to Silver and sends
                                      rejected records to quarantine.
  -----------------------------------------------------------------------

### `warehouse/` --- analytical storage

-   **`duckdb_loader.py`** --- reads Silver JSON files and
    creates/replaces category-specific DuckDB tables.
-   **`warehouse_checks.py`** --- contains warehouse verification logic.

### `features/` --- feature engineering and feature store

  -----------------------------------------------------------------------
  Script                              Responsibility
  ----------------------------------- -----------------------------------
  `feature_definitions.py`            Defines the 11 business features,
                                      their journey, source, category and
                                      stated leakage risk.

  `feature_rules.json`                Stores feature-engineering rules
                                      and configuration used by the
                                      feature pipeline.

  `feature_engineering.py`            Builds the offline employee/journey
                                      feature table in DuckDB. The
                                      current output contains 32 columns
                                      for nine journey cases.

  `feature_store.py`                  Registers feature metadata in
                                      DuckDB and verifies the mapping
                                      between feature definitions and
                                      output columns.

  `feature_quality_checks.py`         Checks required fields, known
                                      future-outcome columns, feature
                                      mapping, dates, direct PII columns,
                                      JD effective dates, capacity
                                      separation and pending expectation
                                      handling.

  `feature_serving.py`                Materializes online feature records
                                      in SQLite and checks offline/online
                                      row, key and feature-hash parity.
  -----------------------------------------------------------------------

The feature catalogue covers resume-role fit, onboarding competency
gaps, interview feedback status, responsibility deltas, promotion
readiness, appraisal trends, 360 feedback, work-stack gaps, PoC urgency,
weekly available learning hours and workload/schedule information.

### `planning/` --- learning plans and evaluation workflow

-   **`plan_generator.py`** --- identifies journey-specific skill gaps,
    selects catalogue modules with exact case-insensitive skill
    matching, adds prerequisites and orders modules. It reports skills
    that have no matching module instead of silently treating them as
    covered.
-   **`evaluation_workflow.py`** --- maps assigned modules to evaluation
    rubrics and creates evaluation templates with practical evidence
    requirements, pass thresholds and reviewer roles. Scores and
    reviewer decisions remain pending human review.

### `scheduling/` --- schedule calculation and version history

-   **`schedule_generator.py`** --- allocates learning modules against
    weekly learning capacity, approved leave and dated workload events.
    It creates a baseline without disruptions, an updated schedule with
    disruptions, a summary and a timeline diff. It checks input
    fingerprints and reuses the existing schedule version when inputs
    are unchanged.
-   **`input_state.json`** --- stores fingerprints of scheduling inputs
    from the last successful schedule build.
-   **`schedule_history.json`** --- records schedule versions, changed
    inputs, row counts, timeline-change counts and snapshot locations.

The current implementation detects changed input files when the schedule
generator is run again. It demonstrates recalculation and versioned
differences, but it does not include a production message broker or
continuously running event listener.

### `monitoring/` --- feature quality and drift monitoring

-   **`quality_monitor.py`** --- checks that feature rows exist,
    employee IDs are populated, capacity is non-negative and journey
    labels are valid. It profiles selected numeric features and compares
    the current profile with a stored baseline.
-   **`drift_baseline.json`** --- stored reference profile.
-   **`drift_report.json`** --- latest monitoring results and alerts.

The current drift monitor uses simple thresholds on relative mean change
and null-rate change. It is a prototype monitor, not a complete
production continual-learning system.

### `governance/` --- artifact versioning and integrity

-   **`versioning.py`** --- builds an artifact manifest with SHA-256
    hashes and versions, compares the current artifact set with the
    previous manifest, and stores history snapshots and a change report.
    The drift report comparison ignores its volatile `generated_at`
    field while retaining a raw file hash for integrity.
-   **`version_manifest.json`** --- latest artifact inventory and
    hashes.
-   **`version_change_report.json`** --- added, modified and removed
    artifact summary.
-   **`manifest_history/`** --- timestamped historical manifest
    snapshots.

### `orchestration/` --- downstream pipeline runner

-   **`run_pipeline.py`** --- runs ten downstream stages in sequence:
    feature engineering, feature registry, feature quality, learning
    plans, evaluation queue, dynamic scheduling, online feature serving,
    document indexing, monitoring and governance versioning. It captures
    stage output, return codes and status in `run_logs.json`, and stops
    if a stage fails.
-   **`run_logs.json`** --- execution history with stage-level standard
    output/error and status.

**Scope note:** Bronze ingestion, Silver transformation and DuckDB
loading are bootstrap/preparation commands run before this orchestrator.
They are not currently included as stages in `run_pipeline.py`.

### `utils/`, `tests/` and `reports/`

-   **`utils/project_io.py`** --- shared JSON read/write and
    settings-loading helpers.
-   **`tests/`** --- targeted tests for schemas, quality gates,
    quarantine, privacy, planning logic, schedule capacity, drift and
    governance change detection.
-   **`reports/architecture/`** --- architecture notes.
-   **`reports/demo/`** --- video walkthrough script.
-   **`reports/sample_outputs/`** --- intended location for selected
    evidence outputs.

## 5. Data flow and how to run the project

### A. Environment setup (Windows PowerShell)

Use Python 3.11+ (the project was developed and tested with Python 3.13
in the working environment).

``` powershell
# From the project root
python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, use the Python executable inside
`.venv` directly or follow your institution's approved PowerShell
execution-policy guidance.

### B. Quick run using the supplied prepared data

The repository snapshot includes Bronze/Silver data and the DuckDB
warehouse. With dependencies installed, run:

``` powershell
python orchestration/run_pipeline.py
```

The runner executes the ten downstream stages and writes a run record to
`orchestration/run_logs.json`.

### C. Rebuild Bronze, Silver and the warehouse from source JSON

If source JSON is changed and the prepared layers need to be rebuilt,
run these commands from the project root:

``` powershell
python -c "from ingestion.bronze_ingestion import ingest_to_bronze; [ingest_to_bronze(c) for c in ('employee_role', 'learning', 'workforce', 'projects', 'adhoc')]"

python validation/silver_transformation.py

python warehouse/duckdb_loader.py

python orchestration/run_pipeline.py
```

The intentionally malformed records in `data/source_data/quality_test/`
are used by the quality-gate tests and are not included in the normal
category-ingestion command.

### D. Useful individual commands

``` powershell
# Quality-gate demonstration on malformed records
python tests/test_quality_gate.py

# Quarantine metadata and duplicate-prevention demonstration
python tests/test_quarantine.py

# Feature registry verification
python features/feature_store.py

# Feature leakage / quality checks
python features/feature_quality_checks.py

# Document retrieval example
python ingestion/document_retrieval.py "Kubernetes deployment"

# Drift-detection test using an artificial 50% profile change
python tests/test_drift_detection.py

# Timestamp-only versus genuine drift-report change test
python tests/test_drift_report_comparison.py

# Planning and schedule-capacity unit tests
python -m unittest discover -s tests -p "test_planning_logic.py"
```

Some demonstration tests write to project output files (for example,
quarantine or drift reports). The drift-report comparison test restores
the original report bytes after it finishes.

## 6. Main generated outputs

  ----------------------------------------------------------------------------------------------
  Output                                                     What it demonstrates
  ---------------------------------------------------------- -----------------------------------
  `data/operational_store/learning_plans.json`               Draft plans for the nine employee
                                                             journey cases.

  `data/operational_store/evaluation_queue.json`             Module-level evaluation templates
                                                             with rubric, pass threshold and
                                                             reviewer role.

  `data/operational_store/training_schedule.json`            Schedule allocations after approved
                                                             leave and workload adjustments.

  `data/operational_store/training_schedule_baseline.json`   Comparison schedule without
                                                             disruption adjustments.

  `data/operational_store/training_schedule_summary.json`    Estimated completion date, deadline
                                                             status and uncovered skills per
                                                             plan.

  `data/operational_store/schedule_timeline_diff.json`       Weekly differences between baseline
                                                             and updated schedules.

  `data/operational_store/schedule_versions/`                Preserved schedule snapshots and
                                                             input fingerprints.

  `data/vector_store/document_store.sqlite`                  Indexed document text and
                                                             hashed-term vectors.

  `monitoring/drift_report.json`                             Latest feature-quality and
                                                             drift-monitoring result.

  `governance/version_manifest.json`                         Artifact inventory, integrity
                                                             hashes and version metadata.

  `governance/version_change_report.json`                    Latest artifact change summary.

  `orchestration/run_logs.json`                              End-to-end downstream stage logs.
  ----------------------------------------------------------------------------------------------

## 7. Technology choices

  -----------------------------------------------------------------------
  Technology                          Use in this prototype
  ----------------------------------- -----------------------------------
  Python                              Pipeline logic, validation, feature
                                      engineering, planning and
                                      orchestration.

  Pydantic                            Typed record schemas and
                                      validation.

  Pandas                              Converts structured Silver records
                                      into tabular data for loading.

  DuckDB                              Local analytical warehouse and
                                      offline feature processing.

  SQLite                              Lightweight operational feature
                                      serving and local document index.

  JSON                                Synthetic source data, intermediate
                                      outputs, plans, evaluations and
                                      audit artifacts.
  -----------------------------------------------------------------------

These tools were selected to keep the prototype reproducible and
runnable locally without requiring a cloud account or external embedding
service.

## 8. Design controls and known limitations

The following limitations should be understood when interpreting the
outputs:

1.  **Synthetic sample size:** The sample contains nine employee journey
    cases and 102 normal source records. It demonstrates the workflow,
    not production-scale performance.
2.  **Interview feedback:** The supplied interview-feedback JSON is
    empty. The onboarding interview feature therefore records
    unavailable feedback rather than inventing strengths or gaps.
3.  **Uncovered skills:** The current catalogue does not cover every
    identified skill. The generated plans explicitly report uncovered
    skill instances.
4.  **Human decisions:** Plans are drafts. Evaluation scores, reviewer
    decisions and approvals are not fabricated. Promotion and probation
    decisions remain outside the system.
5.  **Privacy and DPDP:** The prototype detects and masks selected PII
    patterns and quarantines problematic records. It does not implement
    a complete DPDP compliance programme, encryption/key management,
    consent workflow, retention policy or role-based access-control
    service.
6.  **Fairness:** Capacity, approved leave and workload are treated as
    scheduling constraints rather than competency scores. The sample is
    too small and lacks suitable group coverage for meaningful
    statistical fairness-parity claims.
7.  **Point-in-time data:** Job-description effective dates are checked.
    Some source records do not contain source-availability timestamps,
    so complete historical point-in-time correctness cannot be proven.
8.  **Document retrieval:** Hashed-term vectors and cosine similarity
    provide a local retrieval demonstration, not semantic understanding
    equivalent to a production embedding model.
9.  **Event-driven scheduling:** The scheduler detects changed input
    fingerprints and recalculates when run. A continuously running event
    listener, queue or message broker is not included.
10. **Orchestration scope:** The ten-stage orchestrator begins with
    feature engineering. Initial ingestion, Silver validation and
    warehouse loading are executed separately.
11. **Drift monitoring:** The monitor uses simple numeric-feature
    profile thresholds. It does not automatically retrain models or
    implement a complete concept-drift response process.

## 9. Suggested Git preparation

Before pushing the project:

-   Keep source code, synthetic JSON, configuration, tests and selected
    generated evidence.
-   Do not commit `.venv/`, `.git/`, `__pycache__/` or `.pyc` files.
-   Do not include real employee information or confidential
    organizational data. The supplied dataset is synthetic.
-   Keep the README and demo script in the repository.
-   Confirm that the project can be installed and the quick-run command
    works from a clean clone.

``` powershell
git status
git add README.md reports/demo/demo_script.md
git add config data features governance ingestion monitoring orchestration planning reports scheduling tests utils validation warehouse requirements.txt
git commit -m "Document AAS L&D pipeline prototype"
git push
```

If your repository already tracks the project files, `git add .` can be
used after reviewing `git status` and confirming that temporary files
are excluded.

------------------------------------------------------------------------

**Project status:** This is an academic prototype demonstrating a
multi-layer data pipeline, feature registry, draft learning-plan and
evaluation generation, schedule recalculation, local document retrieval,
monitoring and artifact governance. Known gaps are stated explicitly so
that the implementation is not mistaken for a production HR platform.
