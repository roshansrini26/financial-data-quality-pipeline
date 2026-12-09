// Query: FactQualityResults  (one row per company-year record)
// Company attributes live in DimCompany and issue texts live in IssuesLong, so they are removed here.
let
    Source = stg_QualityResults,
    RemovedColumns = Table.RemoveColumns(
        Source,
        {
            "company", "country", "industry", "ipo_status", "operation_status",
            "flag_completeness_info", "flag_consistency_info", "flag_plausibility_info",
            "flag_uniqueness_info", "flag_rule_anomaly_info"
        }
    ),
    ReorderedColumns = Table.ReorderColumns(
        RemovedColumns,
        {
            "record_id", "providerkey", "year", "fiscal_period_end", "fiscal_period_format",
            "revenue", "currency", "record_status", "issue_count",
            "flag_completeness", "flag_consistency", "flag_plausibility", "flag_uniqueness",
            "flag_rule_anomaly", "flag_any_issue"
        }
    )
in
    ReorderedColumns
