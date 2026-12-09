# Automated Financial Data Quality Pipeline

Rule-based data quality checks on company revenue data (372 company-year records, 81 companies, 2019-2024), automated with n8n and reported in Power BI.

## Architecture

```
            n8n (weekly schedule or manual run)
                          |
                 HTTP POST /run-checks
                          |
        FastAPI  ->  quality_checks.py (Python, pandas)
                          |
         dataset/output_CaseStudy.xlsx  +  JSON summary back to n8n
              |                                   |
     Power Query -> Power BI report      Google Sheets "Review" tab (flagged records)
                                         Google Sheets "Run log" tab (one row per run)
                                         Summary email to reviewers
```

| Part | Tool | Job |
|---|---|---|
| Check engine | Python, pandas | Runs five types of checks and writes a flag plus a reason for every record |
| API | FastAPI | Lets n8n trigger the checks over HTTP and get a JSON summary back |
| Automation | n8n | Runs the checks on a schedule, sends flagged records to a review sheet, logs each run, emails a summary |
| Reporting | Power Query, DAX, Power BI | Star schema model and report on data quality by check, company and year |
| Deployment | Docker Compose | Starts the API and n8n together |

## Quality checks

| Check | Rule |
|---|---|
| Completeness | Company name, revenue, currency, fiscal period end, country and industry must all be filled |
| Consistency | Fiscal period end must be in `DD-Mon` format; revenue and currency must be filled together |
| Uniqueness | Only one record per company (`providerkey`) and year |
| Plausibility | No negative revenue; no outliers beyond 3x IQR within a company; no year-on-year change above 300% |
| Business rules | Currency must match the company's country; no zero revenue; revenue must not be identical in every year |

Each check writes a TRUE/FALSE flag and a short explanation, so every flagged record can be reviewed without rerunning the analysis.

## Results

| | |
|---|---|
| Records checked | 372 |
| Records flagged | 163 (43.8%) |
| Data quality score (clean records) | 56.2% |
| Issues found | 210 |
| Companies with at least one issue | 48 of 81 |

| Check | Issues |
|---|---|
| Completeness | 93 |
| Consistency | 80 |
| Business rules | 33 |
| Plausibility | 4 |
| Uniqueness | 0 |

## Findings

- **Missing revenue is the biggest issue.** 77 records are missing both revenue and currency, which points to values not being reported for that year rather than entry errors.
- **Fiscal period format.** 69 records hold a full date (e.g. 2025-06-30) instead of the `DD-Mon` format used elsewhere. All of them fall in 2025, which suggests a tool such as Excel converted text like "30-Jun" into a date of the current year.
- **Country, not currency.** For one company the currency flag is triggered by its country changing from India to Indonesia in a single year, while the currency stays INR. The underlying issue is the country field.
- **Flags are candidates for review, not confirmed errors.** Some UK companies report in USD or EUR, which can be legitimate. That is why flagged records go to a review sheet with the reason attached.

## How to run

**Command line**
```bash
pip install -r requirements.txt
python main.py
```

**API**
```bash
uvicorn api:app --port 8000
# open http://localhost:8000/docs and try POST /run-checks
```

**API + n8n with Docker**
```bash
docker compose up -d --build
```
Then follow [`n8n/SETUP_GUIDE.md`](n8n/SETUP_GUIDE.md) to import the workflow and connect Google Sheets and Gmail.

**Power BI report**
Follow [`powerbi/BUILD_GUIDE.md`](powerbi/BUILD_GUIDE.md).

## Power BI report

| Page | Content |
|---|---|
| Data Quality Overview | KPI cards, issues by check, clean vs. flagged records by year, filters by country, industry and year |
| Issue Details | Company x check heatmap, list of every flagged record with its reason |
| Revenue on Clean Data | Revenue trend per company using clean records only, one currency at a time |

## Tools used

- **Python** (pandas, NumPy, openpyxl): quality checks and output file
- **FastAPI, Uvicorn**: HTTP endpoint for triggering the checks
- **n8n**: scheduling, HTTP request, IF, Split Out, Google Sheets, Code (JavaScript) and Gmail nodes
- **Docker Compose**: runs the API and n8n together
- **Power Query (M)**: loading, type handling, unpivoting the flag columns, building the dimension tables
- **DAX**: measures for the data quality score, issue counts and clean revenue
- **Power BI Desktop**: data model and report
- **Jupyter Notebook**: exploratory analysis (`scripts/EDA.ipynb`)

## Repository structure

```
quality_checks.py           check logic (run_checks)
main.py                     command-line entry point
api.py                      FastAPI app: GET /health, POST /run-checks
requirements.txt
Dockerfile, docker-compose.yml
scripts/EDA.ipynb           exploratory analysis
dataset/
  CaseStudy_Quality_sample25.xlsx   input data
  output_CaseStudy.xlsx             check results
n8n/
  quality_checks_workflow.json      workflow to import
  build_summary_email.js            code of the email node
  SETUP_GUIDE.md
powerbi/
  BUILD_GUIDE.md
  dax_measures.dax
  power_query/*.pq
```
