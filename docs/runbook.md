# Runbook — stand up, run, tear down

A repeatable demo script (great for rehearsing before an interview). Assumes P1 setup done
(AWS CLI configured, Terraform, remote state bootstrapped, `terraform.tfvars` with `alert_email`).

## 1. Stand up the always-on core (cheap)
```bash
make tf-apply          # budgets, lake (KMS), Glue catalog/crawler, Athena WG, Glue job,
                       # Lambda, Step Functions, EventBridge (disabled), CloudWatch, OIDC
make download-data     # land NYC TLC batch data in bronze/
aws glue start-crawler --name tlc-lakehouse-bronze
```

## 2. Run the batch pipeline
```bash
SM=$(aws stepfunctions list-state-machines \
  --query "stateMachines[?name=='tlc-lakehouse-pipeline'].stateMachineArn" --output text)
aws stepfunctions start-execution --state-machine-arn "$SM" --name "demo-$(date +%s)"
# Then build gold (Athena CTAS): run sql/athena/05_ctas_silver.sql, 06_dimensions.sql, 07_gold_fact.sql
# Or via dbt:  cd dbt && dbt run && dbt test
```

## 3. (Optional, cost-gated) warehouse session — P19/P20
```bash
# terraform.tfvars: enable_redshift = true ; redshift_admin_password = "Strong_Pass1"
make tf-apply
# run sql/redshift/01..04 in Query Editor v2
# THEN: enable_redshift = false ; make tf-apply   (deletes Redshift)
```

## 4. (Optional, cost-gated) streaming session — P25/P26
```bash
# terraform.tfvars: enable_streaming = true
make tf-apply
python3 data-gen/trip_events.py --stream tlc-lakehouse-trip-events --count 500 --rate 50
# THEN: enable_streaming = false ; make tf-apply   (deletes Kinesis + Firehose)
```

## 5. Validate the outputs
- Athena: `SELECT ... FROM nyc_taxi.gold_daily_borough WHERE trip_month='2024-01' ...`
- S3: `aws s3 ls s3://<lake>/silver/ --recursive | head`
- CloudWatch: dashboard `tlc-lakehouse`.

## 6. 💸 TEAR DOWN (every session)
```bash
make teardown          # terraform destroy + scripts/teardown_verify.sh
```
Verify all-clear (no Redshift workgroups, no Kinesis streams, no EMR apps, no NAT, schedule disabled).
At project end this also schedules the KMS key for deletion and force-deletes the secret.

## Troubleshooting
- **AccessDenied after enabling KMS** → the role lacks `kms:Decrypt`/`GenerateDataKey` (P30).
- **Athena returns 0 rows** → register partitions (`MSCK REPAIR`) or use the crawler/projection (P8/P10).
- **`terraform destroy` fails on a bucket** → `force_destroy=true` is set; re-run; ensure no new objects.
- **Glue session still billing** → `aws glue list-sessions` and stop any.
