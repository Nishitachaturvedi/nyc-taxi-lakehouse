# NYC Taxi Lakehouse — End-to-End AWS Data Engineering Project

An end-to-end, **cost-managed** AWS **lakehouse + analytics platform** on the public NYC Taxi dataset,
built entirely with **Infrastructure as Code (Terraform)**. It ingests batch + streaming data, refines
it through a **medallion** lake, serves it via **Athena**, **Redshift** and **Snowflake**, and is **orchestrated**,
**quality-gated**, **monitored**, **secured**, and **CI/CD-deployed**.

> Doubles as a **from-zero learning course** — see **[CURRICULUM.md](CURRICULUM.md)** (~55 daily lessons:
> terminal/Git/SQL/Python → the full AWS build → interview prep), plus a **Phase 8 Snowflake extension**
> (S0–S17 + SIV1–3) that serves the same lake through Snowflake.

## Architecture

```mermaid
flowchart LR
  subgraph Ingest
    TLC[NYC TLC files<br/>batch] --> BR
    GEN[trip_events.py<br/>synthetic stream] --> KDS[Kinesis Data Streams]
    KDS --> FH[Firehose] --> BR
    CDC[cdc_dimension.py<br/>CDC source] --> BR
  end
  subgraph Lake[S3 data lake · medallion]
    BR[bronze raw] --> SI[silver clean] --> GO[gold star schema + Iceberg]
  end
  GC[(Glue Data Catalog)] -.schema.- Lake
  BR -- Glue PySpark / Lambda / EMR --> SI
  SI -- CTAS / dbt / Iceberg MERGE --> GO
  GO --> ATH[Athena]
  GO --> RS[Redshift Serverless<br/>dist/sort · Spectrum]
  BR -- storage integration · Snowpipe --> SNF[Snowflake<br/>Streams/Tasks · dbt · masking]
  SF[Step Functions + EventBridge] -.orchestrate.- Lake
  DQ[Glue Data Quality gate] -.validate.- SI
  CW[CloudWatch dashboards/alarms] -.observe.- SF
  SEC[IAM · KMS · Secrets · Lake Formation] -.secure.- Lake
  TF[Terraform + GitHub Actions OIDC] -.deploy.- Lake
```

## What's built (by capability)
| Capability | AWS / tool | Where |
|---|---|---|
| Data lake (bronze/silver/gold) | S3 + Parquet + **Iceberg** | `terraform/modules/s3-lake`, `docs/architecture.md` |
| Catalog & SQL-on-lake | Glue Data Catalog, **Athena** (projection, CTAS) | `terraform/glue.tf`, `sql/athena/` |
| Batch transforms | **Glue PySpark**, Lambda, **EMR Serverless** | `src/glue/`, `src/spark/`, `src/lambda/` |
| Warehouse | **Redshift Serverless** (dist/sort, COPY, **Spectrum**, UNLOAD) | `terraform/redshift.tf`, `sql/redshift/` |
| Warehouse #2 (Phase 8) | **Snowflake** (storage integration, Snowpipe, Streams/Tasks SCD2, dynamic tables, masking/sharing, dbt-snowflake, Snowpark) | `snowflake/`, `terraform/snowflake_integration.tf` |
| Streaming | **Kinesis** → **Firehose** → lake | `data-gen/trip_events.py`, `terraform/kinesis.tf` |
| CDC + SCD1/2 | **Iceberg MERGE** | `data-gen/cdc_dimension.py`, `src/glue/cdc_scd_merge.py` |
| Orchestration | **Step Functions** + EventBridge (+ local Airflow) | `src/stepfunctions/`, `airflow/` |
| Data quality | **Glue Data Quality** / Great Expectations | `dq/`, `src/glue/data_quality.py` |
| Modeling | star schema + **dbt-on-Athena** | `dbt/`, `docs/data-model.md` |
| Observability | **CloudWatch** dashboards/alarms | `terraform/cloudwatch.tf` |
| Security | IAM least-priv · **KMS** · Secrets Manager · Lake Formation | `terraform/{kms,secrets,lakeformation}.tf` |
| CI/CD | **GitHub Actions** (OIDC, no keys) | `.github/workflows/` |

## Quickstart
```bash
# 1) One-time: remote state + guardrails (see lesson P1)
cd terraform/bootstrap && terraform init && terraform apply && cd ..
cp terraform.tfvars.example terraform.tfvars   # set alert_email
terraform init && terraform apply               # budgets + lake + catalog + ...

# 2) Land data + run the pipeline
make download-data
aws stepfunctions start-execution --state-machine-arn <pipeline-arn>

# 3) ALWAYS tear down when done (cost!)
make teardown
```
Full steps: **[docs/runbook.md](docs/runbook.md)**.

## Cost
Target **< $30–50 total**, usually **~$0** after free credits, via: budgets + anomaly detection,
`terraform destroy`/`make teardown`, cost-gated Redshift/Kinesis (off by default), no NAT gateway,
columnar+partitioned data, log retention, one region. See **[docs/cost-report.md](docs/cost-report.md)**.

## Design decisions & trade-offs
ELT over ETL; medallion layers for reprocessability; Parquet + partitioning + projection for cheap
Athena; Iceberg for ACID/MERGE/time-travel; dist/sort keys + Spectrum tiering in Redshift; idempotent
loads (dynamic overwrite / MERGE) for safe retries+backfills; Step Functions for AWS-native
orchestration; KMS + TLS + least-privilege + Lake Formation for security. (Details in `docs/`.)

## Repo map
`curriculum/` lessons · `terraform/` IaC · `snowflake/` (Phase 8) · `src/` (glue/spark/lambda/iceberg/stepfunctions) ·
`sql/` (athena/redshift) · `dbt/` · `data-gen/` · `airflow/` · `dq/` · `docs/` · `interview/` ·
`.github/workflows/` · `foundations/` (local SQL/Python practice).

## Interview prep
Scenario bank: **[interview/scenarios.md](interview/scenarios.md)** + per-week Q&A in `interview/`.
Snowflake: **[interview/snowflake-qa.md](interview/snowflake-qa.md)** · **[snowflake-scenarios.md](interview/snowflake-scenarios.md)** · **[snowflake-sql-drills.md](interview/snowflake-sql-drills.md)**.

🤖 Built with [Claude Code](https://claude.com/claude-code) as a learning + portfolio project.
