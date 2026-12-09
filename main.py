

import argparse

from quality_checks import DEFAULT_INPUT, DEFAULT_OUTPUT, run_checks


def main():
    parser = argparse.ArgumentParser(description="Run data quality checks on revenue data.")
    parser.add_argument("--input", default=DEFAULT_INPUT, help="input Excel file")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="output Excel file")
    args = parser.parse_args()

    summary = run_checks(args.input, args.output)

    print(f"QUALITY CHECK SUMMARY  |  Total rows: {summary['total_records']}")
    print("=" * 55)
    for name, count in summary["issues_by_check"].items():
        print(f"  {name:<45}: {count:>4} rows")
    print(f"  {'ANY ISSUE':<45}: {summary['flagged_records']:>4} rows")
    print(f"\nData quality score: {summary['quality_score_pct']}%  |  Output: {summary['output_file']}")


if __name__ == "__main__":
    main()
