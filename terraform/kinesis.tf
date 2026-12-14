###############################################################################
# kinesis.tf — streaming ingestion (P25/P26): a Kinesis Data Stream fed by the
# synthetic generator, with Firehose delivering to the lake's bronze/streaming/.
#
# COST-SAFE: gated behind var.enable_streaming. ON_DEMAND stream mode = NO
# provisioned shard-hours to forget. Turn the toggle off (delete) after the session.
###############################################################################

# Kinesis Data Stream — custom consumers can read it; replayable; ordered per shard.
resource "aws_kinesis_stream" "trip_events" {
  count            = var.enable_streaming ? 1 : 0
  name             = "${var.project_name}-trip-events"
  retention_period = 24 # hours (minimum)

  stream_mode_details {
    stream_mode = "ON_DEMAND" # no fixed shard-hour cost; scales automatically
  }
}

# ── Firehose: the managed consumer that batches the stream into S3 ────────────
resource "aws_iam_role" "firehose" {
  count = var.enable_streaming ? 1 : 0
  name  = "${var.project_name}-firehose"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "firehose.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "firehose" {
  count = var.enable_streaming ? 1 : 0
  name  = "read-stream-write-s3"
  role  = aws_iam_role.firehose[0].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:PutObject", "s3:GetBucketLocation", "s3:ListBucket"]
        Resource = [module.lake.bucket_arn, "${module.lake.bucket_arn}/*"]
      },
      {
        Effect = "Allow"
        Action = [
          "kinesis:DescribeStream", "kinesis:GetShardIterator",
          "kinesis:GetRecords", "kinesis:ListShards"
        ]
        Resource = aws_kinesis_stream.trip_events[0].arn
      }
    ]
  })
}

resource "aws_kinesis_firehose_delivery_stream" "to_lake" {
  count       = var.enable_streaming ? 1 : 0
  name        = "${var.project_name}-to-lake"
  destination = "extended_s3"

  kinesis_source_configuration {
    kinesis_stream_arn = aws_kinesis_stream.trip_events[0].arn
    role_arn           = aws_iam_role.firehose[0].arn
  }

  extended_s3_configuration {
    role_arn   = aws_iam_role.firehose[0].arn
    bucket_arn = module.lake.bucket_arn
    # Date-partitioned landing path (Firehose substitutes the timestamp tokens).
    prefix              = "bronze/streaming/trip_events/year=!{timestamp:yyyy}/month=!{timestamp:MM}/day=!{timestamp:dd}/"
    error_output_prefix = "bronze/streaming/_errors/"
    buffering_size      = 5  # MB
    buffering_interval  = 60 # seconds (deliver at least every minute)
    compression_format  = "GZIP"
    # (Firehose can also convert records to Parquet given a Glue table schema via
    #  data_format_conversion_configuration; we keep GZIP-JSON here for simplicity.)
  }
}
