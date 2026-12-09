# Building the Power BI report

This folder holds everything needed to build the data quality report on top of the output of `main.py`:

| File | What it is |
|---|---|
| `power_query/00_DataFolder.pq` | Parameter with the path to the `dataset` folder |
| `power_query/01_stg_QualityResults.pq` | Staging query: loads `output_CaseStudy.xlsx`, renames, types, adds record ID, issue count and status |
| `power_query/02_FactQualityResults.pq` | Fact table: one row per company-year record |
| `power_query/03_DimCompany.pq` | Company dimension: one row per company |
| `power_query/04_IssuesLong.pq` | Issue list: one row per failed check (unpivoted from the flag columns) |
| `power_query/05_DimCheck.pq` | Check dimension: readable names, sort order, descriptions |
| `dax_measures.dax` | All DAX measures |

Power BI Desktop runs on Windows only.

## 1. Load the data with Power Query

1. Run `python main.py` so that `dataset/output_CaseStudy.xlsx` exists.
2. Open Power BI Desktop > **Transform data** (opens the Power Query Editor).
3. For each file in `power_query/`, in order: **New Source > Blank Query**, open **Advanced Editor**, paste the file content, and rename the query to the name in the file's first comment line (`DataFolder`, `stg_QualityResults`, `FactQualityResults`, `DimCompany`, `IssuesLong`, `DimCheck`).
4. In `DataFolder`, replace the path with your own path to the `dataset` folder (keep the trailing backslash).
5. Right-click `stg_QualityResults` > uncheck **Enable load**. It only feeds the other queries.
6. **Close & Apply**.

## 2. Model

In **Model view**, create these relationships (all one-to-many, single cross-filter direction):

| From (one side) | To (many side) |
|---|---|
| `DimCompany[providerkey]` | `FactQualityResults[providerkey]` |
| `FactQualityResults[record_id]` | `IssuesLong[record_id]` |
| `DimCheck[check]` | `IssuesLong[check]` |

Then:
- `DimCheck[check_name]` > **Sort by column** > `sort_order`
- Hide technical columns from report view: `record_id`, `providerkey` in the fact table, `sort_order`, `check` in `IssuesLong`

## 3. Measures

**Home > Enter data**, name the empty table `_Measures`, load it. Add each measure from `dax_measures.dax` with **New measure**. Format `Data Quality Score` and `Share of Issues` as percentage with one decimal.

## 4. Report pages

**Page 1 - Data Quality Overview**
- Cards: `Total Records`, `Data Quality Score`, `Flagged Records`, `Companies Affected`
- Clustered bar chart: Y = `DimCheck[check_name]`, X = `Issues Found`, tooltip = `DimCheck[description]`, `Share of Issues`
- Stacked column chart: X = `FactQualityResults[year]`, Y = `Total Records`, legend = `FactQualityResults[record_status]`
- Slicers: `DimCompany[country]`, `DimCompany[industry]`, `FactQualityResults[year]`

**Page 2 - Issue Details**
- Matrix: rows = `DimCompany[company]`, columns = `DimCheck[check_name]`, values = `Issues Found`, background colour conditional formatting (heatmap)
- Table: `DimCompany[company]`, `FactQualityResults[year]`, `DimCheck[check_name]`, `IssuesLong[issue_detail]`
- Slicer: `DimCheck[check_name]`

**Page 3 - Revenue on Clean Data**
- Slicer: `FactQualityResults[currency]` (single select)
- Slicer: `DimCompany[company]`
- Line chart: X = `FactQualityResults[year]`, Y = `Clean Revenue (Single Currency)`
- Card: `Records Excluded From Revenue`

Revenue is in several currencies, so the revenue measure only returns a value when one currency is selected.

## 5. Check your numbers

With no filters applied, the report should show:

| Measure | Expected |
|---|---|
| Total Records | 372 |
| Flagged Records | 163 |
| Clean Records | 209 |
| Data Quality Score | 56.2% |
| Issues Found | 210 |
| Companies Checked | 81 |
| Companies Affected | 48 |
| Avg Issues per Flagged Record | 1.29 |

Issues by check:

| Check | Issues | Share |
|---|---|---|
| Completeness | 93 | 44.3% |
| Consistency | 80 | 38.1% |
| Business rules | 33 | 15.7% |
| Plausibility | 4 | 1.9% |
| Uniqueness | 0 | 0.0% |

Data quality score by year: 2019 46.8% (47 records), 2020 58.8% (80), 2021 59.3% (81), 2022 55.6% (81), 2023 58.0% (81), 2024 0.0% (2).

Other checks: `fiscal_period_format` = "Full date" on 69 records, "DD-Mon" on 303. `DimCompany` has 81 rows.

If a number differs, the step where it goes wrong is usually the data types in `stg_QualityResults` (e.g. flags loaded as text instead of TRUE/FALSE).

## 6. Save

- Save the report as `powerbi/quality_checks_report.pbix`
- Export each page as an image to `powerbi/screenshots/` (GitHub cannot preview `.pbix` files, so the screenshots are what most people will see)
