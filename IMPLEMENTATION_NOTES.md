# Implementation notes

This project snapshot contains the existing Bronze/Silver validation pipeline and DuckDB warehouse, plus the new feature, planning, evaluation, scheduling, serving, retrieval, governance, monitoring and orchestration components.

## Run locally (PowerShell)

Follow these steps when setting up the project on a new system.

### 1. Prerequisites

- Python 3.13 or a compatible version.
- Git (if cloning the repository).

Verify Python installation:

```powershell
python --version
```

### 2. Clone the Repository

```powershell
git clone <repository-url>
cd AAS_assignment_1
```

### 3. Create a Virtual Environment

```powershell
python -m venv .venv
```

### 4. Activate the Virtual Environment

For Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution, use this temporary session-level setting:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then activate again:

```powershell
.venv\Scripts\Activate.ps1
```

### 5. Install Dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 6. Run the Pipeline

```powershell
python orchestration/run_pipeline.py
```

### 7. Subsequent Runs

For future sessions, navigate to the project directory, activate the existing virtual environment, and run the pipeline:

```powershell
.venv\Scripts\Activate.ps1
python orchestration/run_pipeline.py
```

**Important:** The virtual environment folder `.venv` should not be committed to Git. It is recreated independently on each student's system using the commands above.

## Outputs created by the pipeline

- `data/operational_store/learning_plans.json`
- `data/operational_store/evaluation_queue.json`
- `data/operational_store/training_schedule.json`
- `data/operational_store/training_schedule_baseline.json`
- `data/operational_store/training_schedule_summary.json`
- `data/operational_store/schedule_timeline_diff.json`
- `data/operational_store/aas_operational.db`
- `governance/version_manifest.json`
- `monitoring/drift_baseline.json` and `monitoring/drift_report.json`
- `orchestration/run_logs.json`

The document index is prebuilt from the supplied Silver documents at `data/vector_store/document_store.sqlite`. Rebuild it with `python ingestion/document_ingestion.py` if the Silver documents change.

## Verification boundary

Python syntax compilation, JSON parsing, module import checks, the five new planning/scheduling unit tests, existing schema/privacy/quarantine validation scripts, and local document retrieval were checked while preparing this snapshot. The full DuckDB-dependent orchestration was not executed in this preparation environment because DuckDB was not installed there. Run the orchestration locally to verify the database-dependent stages against your installed DuckDB version.

## Known limitations

- Fairness validation is design/control-based. The synthetic dataset has nine employees, one recorded shift category and no suitable protected-group sample for statistical parity testing.
- Job-description effective dates are checked against the configured prediction date. Some other source records do not include source-availability timestamps, so full historical point-in-time availability cannot be proven from the supplied synthetic data.
- The local document store uses deterministic hashed term vectors and cosine similarity. It is a lightweight retrieval demonstration, not a production embedding model or managed vector database.
- Workload events are treated as weekly learning-capacity adjustments when their date ranges overlap a scheduled week.
