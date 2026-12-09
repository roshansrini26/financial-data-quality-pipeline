

import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(BASE_DIR, "dataset")
DEFAULT_INPUT = os.path.join(DATASET_DIR, "CaseStudy_Quality_sample25.xlsx")
DEFAULT_OUTPUT = os.path.join(DATASET_DIR, "output_CaseStudy.xlsx")

# flag column -> readable check name
CHECKS = {
    "flag_completeness": "Completeness",
    "flag_consistency": "Consistency",
    "flag_plausibility": "Plausibility",
    "flag_uniqueness": "Uniqueness",
    "flag_rule_anomaly": "Business rules",
}

REQUIRED_COLUMNS = [
    "companynameofficial", "REVENUE", "unit_REVENUE",
    "fiscalperiodend", "geonameen", "industrycode",
]

COUNTRY_CURRENCY = {
    "United Kingdom": ["GBP"], "Sweden": ["SEK"], "Denmark": ["DKK"],
    "India": ["INR"], "United States": ["USD"], "Indonesia": ["IDR"],
}

OUT_COLS = [
    "timevalue", "providerkey", "companynameofficial", "fiscalperiodend",
    "operationstatustype", "ipostatustype", "geonameen", "industrycode", "REVENUE", "unit_REVENUE",
    "flag_completeness", "flag_completeness_info",
    "flag_consistency", "flag_consistency_info",
    "flag_plausibility", "flag_plausibility_info",
    "flag_uniqueness", "flag_uniqueness_info",
    "flag_rule_anomaly", "flag_rule_anomaly_info",
    "flag_any_issue",
]


# ---------------------------------------------------------------- checks

def check_datetime(val):
    """True if the fiscal period end is a full date instead of the expected DD-Mon text."""
    return isinstance(val, datetime) or (not pd.isnull(val) and hasattr(val, "year"))


def add_completeness(df):
    df["flag_completeness"] = df[REQUIRED_COLUMNS].isnull().any(axis=1)
    df["flag_completeness_info"] = df.apply(
        lambda row: "Missing: " + ", ".join([c for c in REQUIRED_COLUMNS if pd.isnull(row[c])])
        if row["flag_completeness"] else "",
        axis=1,
    )


def add_consistency(df):
    period_wrong = df["fiscalperiodend"].apply(check_datetime)
    unit_mismatch = (
        (df["REVENUE"].notna() & df["unit_REVENUE"].isnull())
        | (df["REVENUE"].isnull() & df["unit_REVENUE"].notna())
    )
    df["flag_consistency"] = period_wrong | unit_mismatch
    df["flag_consistency_info"] = [
        "; ".join(filter(None, [
            f"fiscal period format wrong: {fpe}" if pw else "",
            "revenue unit mismatch" if um else "",
        ]))
        for fpe, pw, um in zip(df["fiscalperiodend"], period_wrong, unit_mismatch)
    ]


def add_uniqueness(df):
    df["flag_uniqueness"] = df.duplicated(subset=["providerkey", "timevalue"], keep=False)
    df["flag_uniqueness_info"] = df.apply(
        lambda r: f"duplicate entry: providerkey={r['providerkey']} timevalue={r['timevalue']}"
        if r["flag_uniqueness"] else "",
        axis=1,
    )


def _iqr_flag(grp):
    rev = grp["REVENUE"].dropna()
    if len(rev) < 3:
        return pd.Series(False, index=grp.index)
    q1, q3 = rev.quantile(0.25), rev.quantile(0.75)
    iqr = q3 - q1
    lo, hi = q1 - 3 * iqr, q3 + 3 * iqr
    return grp["REVENUE"].apply(lambda x: False if pd.isnull(x) else not (lo <= x <= hi))


def _yoy_flag(grp):
    grp = grp.sort_values("timevalue")
    prev = grp["REVENUE"].shift(1)
    result = [
        False if pd.isnull(c) or pd.isnull(p) or p == 0 else abs(c - p) / abs(p) > 3.0
        for c, p in zip(grp["REVENUE"], prev)
    ]
    return pd.Series(result, index=grp.index)


def _per_company(df, func):
    parts = [func(grp) for _, grp in df.groupby("providerkey")]
    return pd.concat(parts).reindex(df.index).fillna(False).astype(bool)


def add_plausibility(df):
    negative = df["REVENUE"].notna() & (df["REVENUE"] < 0)
    iqr = _per_company(df, _iqr_flag)
    yoy = _per_company(df, _yoy_flag)
    df["flag_plausibility"] = negative | iqr | yoy
    df["flag_plausibility_info"] = [
        "; ".join(filter(None, [
            "negative_revenue" if n else "",
            "iqr_outlier" if i else "",
            "yoy_spike_>300pct" if y else "",
        ]))
        for n, i, y in zip(negative, iqr, yoy)
    ]


def _rule_anomaly_check(country, grp):
    issues = []
    expected = COUNTRY_CURRENCY.get(country)
    units = grp["unit_REVENUE"].dropna().unique()
    if expected:
        bad = [u for u in units if u not in expected]
        if bad:
            issues.append(f"currency mismatch: {country} expects {expected} but found {bad}")
    valid_rev = grp["REVENUE"].dropna()
    zero_years = len(valid_rev[valid_rev == 0])
    if zero_years > 0:
        issues.append(f"zero revenue in {zero_years} year (s)")
    if len(valid_rev) >= 3 and valid_rev.nunique() == 1:
        issues.append("revenue identical across all years")
    return (True, " | ".join(issues)) if issues else (False, "")


def add_business_rules(df):
    results = {
        pk: _rule_anomaly_check(grp["geonameen"].iloc[0], grp)
        for pk, grp in df.groupby("providerkey")
    }
    df["flag_rule_anomaly"] = df["providerkey"].map(lambda pk: results.get(pk, (False, ""))[0])
    df["flag_rule_anomaly_info"] = df["providerkey"].map(lambda pk: results.get(pk, (False, ""))[1])


# ---------------------------------------------------------------- pipeline

def _clean(value):
    """Convert pandas/numpy values into plain JSON-safe Python values."""
    if value is None:
        return None
    if isinstance(value, float) and np.isnan(value):
        return None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return None if np.isnan(value) else float(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (datetime, pd.Timestamp)):
        return value.strftime("%Y-%m-%d")
    return value


def build_summary(df, input_path, output_path):
    total = len(df)
    flagged = int(df["flag_any_issue"].sum())
    run_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    flagged_rows = []
    for _, r in df[df["flag_any_issue"]].iterrows():
        failed = [name for col, name in CHECKS.items() if r[col]]
        details = [r[col + "_info"] for col in CHECKS if r[col] and r[col + "_info"]]
        flagged_rows.append({
            "run_at": run_at,
            "providerkey": _clean(r["providerkey"]),
            "company": _clean(r["companynameofficial"]),
            "year": _clean(r["timevalue"]),
            "country": _clean(r["geonameen"]),
            "revenue": _clean(r["REVENUE"]),
            "currency": _clean(r["unit_REVENUE"]),
            "failed_checks": ", ".join(failed),
            "details": " | ".join(details),
        })

    return {
        "run_at": run_at,
        "input_file": os.path.basename(input_path),
        "output_file": os.path.basename(output_path),
        "total_records": total,
        "flagged_records": flagged,
        "clean_records": total - flagged,
        "quality_score_pct": round((total - flagged) / total * 100, 1) if total else None,
        "companies_checked": int(df["providerkey"].nunique()),
        "companies_affected": int(df.loc[df["flag_any_issue"], "providerkey"].nunique()),
        "issues_by_check": {name: int(df[col].sum()) for col, name in CHECKS.items()},
        "issues_found": int(sum(df[col].sum() for col in CHECKS)),
        "flagged_rows": flagged_rows,
    }


def run_checks(input_path=DEFAULT_INPUT, output_path=DEFAULT_OUTPUT):
    """Run all checks on input_path, write the flagged file to output_path, return a summary."""
    df = pd.read_excel(input_path)
    df["providerkey"] = df["providerkey"].astype(str)

    add_completeness(df)
    add_consistency(df)
    add_uniqueness(df)
    add_plausibility(df)
    add_business_rules(df)

    df["flag_any_issue"] = df[list(CHECKS)].any(axis=1)
    df[OUT_COLS].to_excel(output_path, index=False)

    return build_summary(df, input_path, output_path)
