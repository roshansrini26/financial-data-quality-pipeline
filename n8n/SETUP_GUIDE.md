# n8n workflow setup

The workflow `quality_checks_workflow.json` runs the quality checks every Monday at 08:00 (or on demand) and handles everything after the checks:

```
Every Monday 08:00 / Run manually
        |
Run Quality Checks          HTTP POST http://qc-api:8000/run-checks  (retries 3x on failure)
        |
        +--> Prepare Run Log -> Append to Run Log          one summary row per run  -> sheet tab "Run log"
        |
        +--> Any Records Flagged? -> One Item per Flagged Record -> Append to Review Sheet
        |                                                    one row per flagged record -> sheet tab "Review"
        |
        +--> Build Summary Email -> Send Summary Email     counts per check + top companies
```

The checks themselves stay in Python (`quality_checks.py`). n8n only triggers them and distributes the results, so the rules exist in one place.

## 1. Start the API and n8n

Install Docker Desktop, then from the repo root:

```bash
docker compose up -d --build
```

- API docs: http://localhost:8000/docs. Try `POST /run-checks` there; it should return `"flagged_records": 163`.
- n8n: http://localhost:5678. Create the owner account on first start.

## 2. Create the Google Sheet

Create a Google Sheet (e.g. "Data Quality Review") with two tabs. Put these headers in row 1, exactly as written:

**Tab `Review`**
```
run_at | providerkey | company | year | country | revenue | currency | failed_checks | details
```

**Tab `Run log`**
```
run_at | input_file | total_records | flagged_records | quality_score_pct | issues_found | companies_affected | completeness | consistency | plausibility | uniqueness | business_rules
```

Copy the sheet ID from its URL: `https://docs.google.com/spreadsheets/d/<THIS PART>/edit`.

## 3. Google credentials (one-time)

1. Go to Google Cloud Console and create a project.
2. **APIs & Services > Library**: enable **Google Sheets API** and **Gmail API**.
3. **OAuth consent screen**: choose External, fill in the app name and your email, and add your own Gmail address as a **test user**.
4. **Credentials > Create credentials > OAuth client ID**, type **Web application**. As the redirect URI, paste the "OAuth Redirect URL" that n8n shows when you create a Google credential (for a local install it looks like `http://localhost:5678/rest/oauth2-credential/callback`).
5. In n8n, create a **Google Sheets OAuth2 API** credential and a **Gmail OAuth2 API** credential with that client ID and secret, then click **Sign in with Google** in each.

## 4. Import and configure the workflow

1. In n8n: **Workflows > Import from File** and select `n8n/quality_checks_workflow.json`.
2. **Append to Run Log** and **Append to Review Sheet**: select your Google Sheets credential and replace `PASTE_YOUR_GOOGLE_SHEET_ID` with your sheet ID.
3. **Send Summary Email**: select your Gmail credential and replace `your.email@example.com`.
4. Save.

## 5. Test

Click **Execute workflow** (it starts from "Run manually"). Expected result:

| Where | Expected |
|---|---|
| Run Quality Checks output | `total_records` 372, `flagged_records` 163, `quality_score_pct` 56.2 |
| Sheet tab `Review` | 163 new rows |
| Sheet tab `Run log` | 1 new row |
| Your inbox | "Data quality check: 163 of 372 records flagged (56.2% clean)" |
| `dataset/output_CaseStudy.xlsx` | rewritten, so the Power BI report picks up the new run on refresh |

Then activate the workflow (the toggle or publish button at the top right; the name depends on the n8n version) so the weekly schedule runs. Docker must be running at that time.

Take a screenshot of the workflow canvas and save it as `n8n/workflow.png` for the README.

## Troubleshooting

| Problem | Fix |
|---|---|
| `ECONNREFUSED` in Run Quality Checks | The API container is not running: `docker compose ps`, then `docker compose up -d` |
| API running with `uvicorn` on your Mac instead of Docker | Change the URL in Run Quality Checks to `http://host.docker.internal:8000/run-checks` |
| Google Sheets error about columns | The header row in the tab must match the column names above exactly |
| Google sign-in "access blocked" | Add your Gmail address as a test user on the OAuth consent screen |
| Rather not set up Gmail OAuth | Replace Send Summary Email with the **Send Email** (SMTP) node and a Gmail app password |

## Files

| File | What it is |
|---|---|
| `quality_checks_workflow.json` | The workflow to import |
| `build_summary_email.js` | The code inside the "Build Summary Email" node, as a readable file |
