// Query: DimCheck  (one row per quality check, entered as a static table)
// Gives each check a readable name, a fixed sort order and a description for tooltips.
let
    Source = #table(
        type table [check = text, check_name = text, sort_order = Int64.Type, description = text],
        {
            {"completeness", "Completeness", 1, "A required field is empty: company, revenue, currency, fiscal period, country or industry"},
            {"consistency", "Consistency", 2, "Fiscal period is not in DD-Mon format, or revenue and currency are not filled together"},
            {"uniqueness", "Uniqueness", 3, "The same company and year appear more than once"},
            {"plausibility", "Plausibility", 4, "Negative revenue, an outlier beyond 3x IQR within the company, or a year-on-year change above 300%"},
            {"rule_anomaly", "Business rules", 5, "Currency does not match the country, revenue is zero, or revenue is identical in every year"}
        }
    )
in
    Source
