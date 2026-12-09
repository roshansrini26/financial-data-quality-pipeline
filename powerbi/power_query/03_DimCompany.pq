// Query: DimCompany  (one row per company)
// Company name can be missing in some years and one company reports two different countries,
// so the name is taken from the first non-empty value and the country from the most frequent one.
let
    Source = stg_QualityResults,
    Grouped = Table.Group(
        Source,
        {"providerkey"},
        {
            {"company", each List.First(List.RemoveNulls([company]), "Unknown"), type text},
            {"country", each List.Mode(List.RemoveNulls([country])), type text},
            {"industry", each List.First(List.RemoveNulls([industry]), "Unknown"), type text},
            {"countries_reported", each List.Count(List.Distinct(List.RemoveNulls([country]))), Int64.Type},
            {"years_reported", each List.Count(List.Distinct([year])), Int64.Type}
        }
    ),
    SortedRows = Table.Sort(Grouped, {{"company", Order.Ascending}})
in
    SortedRows
