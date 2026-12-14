# Cost report

**Goal:** keep total real spend **< $30–50** (often ~$0 after the $200 account credits + $300 Redshift
trial). This documents the estimates and the levers — and doubles as proof you think about cost.

## Estimated spend per module (gross, before credits; well-managed)
| Module | Drivers | Est. |
|---|---|---|
| S3 lake + Glue Catalog | few GB storage, catalog free, 1–2 crawls | $0.20–0.50 |
| Glue ETL (2 G.1X FLEX) | ~10 short runs | $0.50–1.50 |
| Athena | ~100 pruned queries | $0.50–1.50 |
| Glue Data Quality | a few 2-DPU evals | $0.30–0.80 |
| Streaming (Kinesis ON_DEMAND + Firehose) | small, torn down | $0.10–0.50 |
| Orchestration (Step Functions/EventBridge/Lambda/SNS) | within free tier | ~$0 |
| Redshift Serverless (P19–P20) | 1 session, 8 RPU, small storage | $3–10 (≈$0 w/ $300 trial) |
| EMR Serverless | 2–3 short jobs | $0.30–1.00 |
| KMS + Secrets Manager | 1 key + 1 secret | ~$1.40/mo (delete at end) |
| CloudWatch (logs w/ retention) | dashboards/alarms free-tier | $0–2 |
| **Contingency** (one "forgot to destroy") | | $5–10 |
| **Total (gross)** | | **~$13–32** |
| **Net after credits** | | **~$0–10 real money** |

> My **actual** spend from Cost Explorer after the project:
> | Service | Actual $ | Notes |
> |---|---|---|
> | Total | ~$0 | $200 free-tier credits + $300 Redshift trial covered everything; `terraform destroy` after every session, KMS key + secret deleted at the end |

## Cost levers applied (the interview list)
1. **Budgets + Cost Anomaly Detection** (monthly $30, daily $3) set on day P1 — *guardrails first*.
2. **`terraform destroy` / `make teardown`** after every session — the #1 control.
3. **Cost-gated expensive services** — Redshift (`enable_redshift`) and Kinesis/Firehose
   (`enable_streaming`) are **off by default**; on for one session, then deleted.
4. **No NAT gateway** (~$32/mo avoided) — default VPC + S3 access without NAT.
5. **Columnar + partitioned + projection** — Athena scans a fraction of the bytes ($5/TB).
6. **EMR Serverless** with no warm pool + auto-stop; **Glue** 2 G.1X + FLEX.
7. **Redshift** base 8 RPU (4 in us-east-1), usage limit `deactivate`, delete after session.
8. **S3 lifecycle** (abort incomplete uploads, expire query results) + **CloudWatch log retention** (7d).
9. **One region** (`us-east-1`) — no cross-region transfer.

## Biggest risks (and the mitigation)
NAT gateway (avoided), forgotten Redshift/Kinesis (toggles + teardown_verify.sh), Glue interactive
sessions (stop them), CloudWatch log growth (retention). `bash scripts/teardown_verify.sh` checks these.
