> **⚠️ Proprietary — All Rights Reserved.** © 2026 Sandeep Grover. This repository is licensed to Sandeep Grover and may **not** be used, run, copied, modified, distributed, or used to train models without prior written permission. Public visibility does not grant a license. See [LICENSE](LICENSE).

---

# B2B Data Analysis Pipeline

A re-runnable analysis pipeline for B2B account/transaction data. Ingests a CSV,
runs the full analysis battery, and writes a self-contained HTML insights report
you can open offline or email as a single file.

## What it computes

| Module | Output |
|--------|--------|
| **Segmentation** (`segment_accounts`) | RFM-style tiering: Champion / Growth / At-Risk / Dormant, with % of revenue per tier |
| **Trend** (`monthly_revenue_trend`) | Monthly revenue + month-over-month growth % |
| **Retention** (`cohort_retention`) | Signup-month cohort x months-since-signup retention matrix |
| **Churn risk** (`churn_risk_scores`) | Per-account risk score from recency + spend decline, with an at-risk watchlist |
| **Top movers** (`top_movers`) | Biggest revenue gainers/losers, last month vs prior |

## Architecture

```
main.py            CLI entry point (argparse, re-runnable on a schedule)
  └─ b2b/
       ingest.py   load_accounts() + deterministic synthetic dataset generator
       analyze.py  the 5 analysis functions (pure: DataFrame in -> DataFrame out)
       report.py   inline-CSS HTML report writer (no external JS/CSS libs)
```

The analysis functions are pure and side-effect free, so each is unit-testable
in isolation and the report layer is swappable (HTML today, Sheets/Slides later).

## Run it

```bash
pip install -r requirements.txt

# bundled synthetic dataset (deterministic, seed=7)
python main.py --demo --out report.html

# real data
python main.py --input data/your_b2b.csv --out report.html
```

### Expected CSV columns
```
account_id, account_name, industry, region, signup_date, txn_date, amount
```

## Sample output

Running `--demo` produces a dark-theme HTML report with: 4 segment tiers, an
18-month revenue trend with MoM growth bars, a churn-risk watchlist, and
top-movers tables. ~180 synthetic accounts / ~1,180 transactions.

---

Built by **Dr. Sandeep Grover** as a working sample for a B2B Data Analysis engagement.
