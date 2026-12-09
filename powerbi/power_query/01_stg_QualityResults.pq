// Query: stg_QualityResults  (staging query - right-click > uncheck "Enable load")
// Loads the output of main.py and prepares it once; the model tables below all reference this query.
let
    Source = Excel.Workbook(File.Contents(DataFolder & "output_CaseStudy.xlsx"), null, true),
    Sheet = Source{[Item = "Sheet1", Kind = "Sheet"]}[Data],
    PromotedHeaders = Table.PromoteHeaders(Sheet, [PromoteAllScalars = true]),

    // Tag the fiscal period format BEFORE changing types.
    // Most rows hold "DD-Mon" text (e.g. "31-May"); some hold full dates (e.g. 2025-06-30),
    // which is what the consistency check in main.py flags.
    AddedPeriodFormat = Table.AddColumn(
        PromotedHeaders,
        "fiscal_period_format",
        each
            if [fiscalperiodend] = null then "Missing"
            else if Value.Is([fiscalperiodend], type datetime) or Value.Is([fiscalperiodend], type date) then "Full date"
            else "DD-Mon",
        type text
    ),

    RenamedColumns = Table.RenameColumns(
        AddedPeriodFormat,
        {
            {"timevalue", "year"},
            {"companynameofficial", "company"},
            {"fiscalperiodend", "fiscal_period_end"},
            {"operationstatustype", "operation_status"},
            {"ipostatustype", "ipo_status"},
            {"geonameen", "country"},
            {"industrycode", "industry"},
            {"REVENUE", "revenue"},
            {"unit_REVENUE", "currency"}
        }
    ),

    ChangedTypes = Table.TransformColumnTypes(
        RenamedColumns,
        {
            {"year", Int64.Type},
            {"providerkey", type text},
            {"company", type text},
            {"fiscal_period_end", type text},
            {"operation_status", type text},
            {"ipo_status", type text},
            {"country", type text},
            {"industry", type text},
            {"revenue", type number},
            {"currency", type text},
            {"flag_completeness", type logical},
            {"flag_completeness_info", type text},
            {"flag_consistency", type logical},
            {"flag_consistency_info", type text},
            {"flag_plausibility", type logical},
            {"flag_plausibility_info", type text},
            {"flag_uniqueness", type logical},
            {"flag_uniqueness_info", type text},
            {"flag_rule_anomaly", type logical},
            {"flag_rule_anomaly_info", type text},
            {"flag_any_issue", type logical}
        }
    ),

    // Unique key per record, used to link the fact table to the issue list
    AddedRecordId = Table.AddIndexColumn(ChangedTypes, "record_id", 1, 1, Int64.Type),

    // How many of the five checks failed for this record
    AddedIssueCount = Table.AddColumn(
        AddedRecordId,
        "issue_count",
        each List.Count(
            List.Select(
                {[flag_completeness], [flag_consistency], [flag_plausibility], [flag_uniqueness], [flag_rule_anomaly]},
                each _ = true
            )
        ),
        Int64.Type
    ),

    AddedStatus = Table.AddColumn(
        AddedIssueCount,
        "record_status",
        each if [flag_any_issue] then "Flagged" else "Clean",
        type text
    )
in
    AddedStatus
