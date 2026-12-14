resource "aws_glue_data_quality_ruleset" "trips" {
  name = "${var.project_name}-trips-rules"

  ruleset = <<-EOT
    Rules = [
      RowCount > 0,
      IsComplete "fare_amount",
      ColumnValues "fare_amount" >= 0,
      ColumnValues "trip_distance" >= 0,
      ColumnValues "payment_type" in [1, 2, 3, 4, 5, 6]
    ]
  EOT

  target_table {
    database_name = aws_glue_catalog_database.nyc_taxi.name
    table_name    = "silver_yellow_trips" # created by CTAS on P10
  }
}