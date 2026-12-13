# Architecture notes

The pipeline separates source/Bronze/Silver data, the DuckDB analytical warehouse, an SQLite operational feature-serving store, and a local document retrieval store. Feature definitions are registered with version metadata. Learning plans are generated from role and competency gaps, ordered by prerequisites, and paired with human-reviewed evaluation templates. Scheduling allocates module hours under weekly learning capacity, approved leave and dated workload events. A baseline schedule and updated schedule are compared to provide a versioned timeline diff.

Human-in-the-loop controls: expectations pending confirmation are not authoritative; evaluation scores and reviewer decisions are not generated; promotion decisions remain outside the automated pipeline.


## Evaluation limitations

The fairness controls verify that learning capacity, leave and workload are scheduling constraints rather than competency or promotion-readiness inputs. The supplied synthetic dataset contains only nine employees, one shift category and no usable protected-group comparison, so statistical group-parity metrics would not be meaningful. Point-in-time checks validate job-description effective dates; source-availability timestamps are absent from some inputs, so the project records that limitation rather than claiming complete historical leakage proof.
