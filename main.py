"""
B2B Data Analysis Pipeline - entry point.

Ingests a B2B account/transaction CSV, runs the full analysis battery
(segmentation, trend detection, cohort retention, churn-risk scoring),
and writes a self-contained HTML insights report.

Usage:
    python main.py --input data/sample_b2b.csv --out report.html
    python main.py --demo            # runs on the bundled synthetic dataset

Designed to be re-runnable on a schedule: same flags, fresh CSV -> fresh report.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from b2b.ingest import load_accounts, synth_dataset
from b2b.analyze import (
    segment_accounts,
    monthly_revenue_trend,
    cohort_retention,
    churn_risk_scores,
    top_movers,
)
from b2b.report import build_html_report


def run(input_path: str | None, out_path: str, demo: bool) -> int:
    if demo or input_path is None:
        print("[ingest] no --input given, using bundled synthetic B2B dataset")
        df = synth_dataset()
    else:
        p = Path(input_path)
        if not p.exists():
            print(f"[error] input not found: {p}", file=sys.stderr)
            return 2
        print(f"[ingest] loading {p}")
        df = load_accounts(p)

    print(f"[ingest] {len(df)} transaction rows across {df['account_id'].nunique()} accounts")

    segments = segment_accounts(df)
    trend = monthly_revenue_trend(df)
    retention = cohort_retention(df)
    churn = churn_risk_scores(df)
    movers = top_movers(df)

    print(f"[analyze] {len(segments)} segments | "
          f"{len(trend)} months | {churn['at_risk'].sum()} accounts flagged at-risk")

    build_html_report(
        out_path=out_path,
        segments=segments,
        trend=trend,
        retention=retention,
        churn=churn,
        movers=movers,
    )
    print(f"[report] written -> {out_path}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="B2B data analysis pipeline")
    ap.add_argument("--input", help="path to B2B transactions CSV")
    ap.add_argument("--out", default="report.html", help="output HTML report path")
    ap.add_argument("--demo", action="store_true", help="use bundled synthetic dataset")
    args = ap.parse_args()
    return run(args.input, args.out, args.demo)


if __name__ == "__main__":
    sys.exit(main())
