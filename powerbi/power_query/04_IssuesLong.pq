// Query: IssuesLong  (one row per failed check per record)
// Turns the five wide flag columns into a long list: record_id | check | issue_detail.
// A record that fails two checks appears twice.
let
    Source = stg_QualityResults,
    FlagColumns = {"flag_completeness", "flag_consistency", "flag_plausibility", "flag_uniqueness", "flag_rule_anomaly"},

    // 1) Unpivot the TRUE/FALSE flags and keep only failed checks
    Flags = Table.SelectColumns(Source, {"record_id"} & FlagColumns),
    UnpivotedFlags = Table.UnpivotOtherColumns(Flags, {"record_id"}, "check", "is_flagged"),
    OnlyFlagged = Table.SelectRows(UnpivotedFlags, each [is_flagged] = true),
    CheckNames = Table.TransformColumns(OnlyFlagged, {{"check", each Text.AfterDelimiter(_, "flag_"), type text}}),

    // 2) Unpivot the matching *_info text columns
    InfoColumns = List.Transform(FlagColumns, each _ & "_info"),
    Info = Table.SelectColumns(Source, {"record_id"} & InfoColumns),
    UnpivotedInfo = Table.UnpivotOtherColumns(Info, {"record_id"}, "check", "issue_detail"),
    InfoCheckNames = Table.TransformColumns(UnpivotedInfo, {{"check", each Text.BetweenDelimiters(_, "flag_", "_info"), type text}}),

    // 3) Attach the detail text to each failed check
    Merged = Table.NestedJoin(CheckNames, {"record_id", "check"}, InfoCheckNames, {"record_id", "check"}, "info", JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(Merged, "info", {"issue_detail"}),
    RemovedFlag = Table.RemoveColumns(Expanded, {"is_flagged"}),
    ChangedTypes = Table.TransformColumnTypes(
        RemovedFlag,
        {{"record_id", Int64.Type}, {"check", type text}, {"issue_detail", type text}}
    )
in
    ChangedTypes
