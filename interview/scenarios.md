# Scenario interview bank (consolidated)

The classic scenario questions this project prepares you for. Each: a crisp answer outline + the repo
artifact you point to. (Per-week detail in `week1-qa.md` … `week5-qa.md`.)

### 1. "Our Athena bill jumped 5×. Investigate and fix it."
Check workgroup/CloudWatch for high-scan queries. Root causes: raw CSV/unpartitioned data, `SELECT *`,
missing partition filters, tiny files. Fix: partitioned **Parquet**, column projection, partition
filters, compaction, a workgroup **bytes-scanned cap**. Parquet alone cut scans ~5× here.
→ `docs/file-formats.md`, `sql/athena/03_optimization.sql`, P9.

### 2. "Design a data lake on S3."
Medallion (bronze/silver/gold) prefixes; Hive date partitions; Parquet/Iceberg; block-public +
versioning + KMS; lifecycle rules. → `terraform/modules/s3-lake`, `docs/architecture.md`, P2.

### 3. "Model a source with updates AND deletes needing full history."
Ingest **CDC** (op + seq), dedupe to latest per key, apply **SCD Type 2** via Iceberg **MERGE** (close
old version, insert new current; deletes close versions) → point-in-time queries; keyed MERGE is
idempotent. → `src/glue/cdc_scd_merge.py`, `src/spark/scd_demo.py` (verified), P27.

### 4. "Make a batch load idempotent / safe to retry and backfill."
Dynamic **partition overwrite** (replace touched partitions) for append data; Iceberg **MERGE** for
keyed data; never blind-append. Verified: overwrite stays 100k on re-run; append doubles to 200k.
→ `src/spark/idempotency_demo.py`, `docs/incremental-loads.md`, P17/P22.

### 5. "A Spark/Glue task runs 10× longer than the rest."
**Data skew** — hot key concentrates work. Fix: salting, AQE skew-join, repartition; confirm in Spark
UI. Also broadcast small-table joins; prune columns/partitions. → `src/glue/pyspark_tuning_patterns.py`, P14.

### 6. "Batch vs streaming; Kinesis Streams vs Firehose; exactly-once into the lake."
Stream only when seconds matter. Streams = custom consumers/replay; Firehose = managed delivery to S3.
At-least-once → dedupe by key / Iceberg MERGE; late data → event-time + idempotent reprocessing.
→ `docs/streaming.md`, `terraform/kinesis.tf`, P25/P26.

### 7. "Optimize a slow Redshift query / load 500GB efficiently."
Distribution (DISTKEY on join col / DISTSTYLE ALL small dims) to avoid shuffles; SORTKEY on filter col;
bulk **COPY** (parallel) not INSERTs; ANALYZE/VACUUM; consider **Spectrum** for cold data instead of
loading. → `sql/redshift/`, `docs/redshift-design.md`, P19/P20.

### 8. "Orchestrate with retries/error handling; backfill 6 months safely."
Step Functions: `.sync` tasks, **Retry** w/ backoff, **Catch** → notify; EventBridge schedule;
backfills are safe re-runs because writes are idempotent. → `src/stepfunctions/pipeline.asl.json`,
`scripts/backfill.sh`, P21/P22.

### 9. "Ensure a bad upstream load doesn't corrupt downstream."
A DQ **gate** between silver and gold (Glue DQ / Great Expectations / dbt tests): completeness,
validity, referential integrity, freshness; on fail → stop run + quarantine + alert. Found 3,013 bad
rows on real data. → `src/spark/dq_checks.py`, `src/glue/data_quality.py`, P28.

### 10. "Monitor pipeline health & data SLAs."
CloudWatch dashboards + alarms on execution failures, Lambda/Glue errors, DQ failures, and a
**data-freshness** metric vs SLA; SNS alerts; log retention. → `terraform/cloudwatch.tf`, P29.

### 11. "Secure a data lake."
Block Public Access; least-privilege IAM scoped to resources; **KMS** at rest (every consumer granted
kms:Decrypt) + **TLS-only** in transit; Secrets Manager; **Lake Formation** column/row grants.
→ `terraform/{kms,secrets,lakeformation}.tf`, `docs/security.md`, P30.

### 12. "Glue vs EMR vs Lambda — pick the compute."
Glue = simplest managed Spark, catalog-native (default ETL); EMR Serverless = OSS Spark control;
EMR-on-EC2 = huge/long jobs; Lambda = light event-driven. → `docs/emr-vs-glue.md`, P13/P15/P16.

### 13. "How is this deployed safely (CI/CD)?"
Terraform + GitHub Actions with **OIDC** (no long-lived keys): PR runs fmt/validate/plan + tests;
main applies via an approved environment. → `.github/workflows/`, `terraform/github_oidc.tf`, P31.

### 14. "ETL vs ELT; data lake vs warehouse vs lakehouse."
ELT (load raw, transform in place) suits cheap cloud storage + scalable compute; lakehouse = warehouse
reliability (ACID/Iceberg) on a cheap lake; warehouse (Redshift) for fast modeled SQL; tier hot/cold
with Spectrum. → `docs/architecture.md`, F6.
