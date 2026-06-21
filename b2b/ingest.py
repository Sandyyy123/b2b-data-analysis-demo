"""Data ingestion + synthetic B2B dataset generator.

The synthetic generator is deterministic (fixed seed) so the demo report is
reproducible. Real runs use load_accounts() on a client CSV with the columns:
    account_id, account_name, industry, region, signup_date, txn_date, amount
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = [
    "account_id", "account_name", "industry",
    "region", "signup_date", "txn_date", "amount",
]


def load_accounts(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"CSV missing required columns: {missing}")
    df["signup_date"] = pd.to_datetime(df["signup_date"])
    df["txn_date"] = pd.to_datetime(df["txn_date"])
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)
    return df


def synth_dataset(n_accounts: int = 180, seed: int = 7) -> pd.DataFrame:
    """Generate a realistic synthetic B2B SaaS transaction table."""
    rng = np.random.default_rng(seed)
    industries = ["FinTech", "Healthcare", "Logistics", "Retail", "Manufacturing", "SaaS"]
    regions = ["NA", "EMEA", "APAC", "LATAM"]

    rows = []
    start = pd.Timestamp("2024-01-01")
    for aid in range(1, n_accounts + 1):
        industry = rng.choice(industries, p=[0.22, 0.18, 0.15, 0.15, 0.15, 0.15])
        region = rng.choice(regions, p=[0.45, 0.30, 0.18, 0.07])
        signup = start + pd.Timedelta(days=int(rng.integers(0, 540)))
        # base monthly spend driven by industry tier
        tier = {"FinTech": 4200, "Healthcare": 3800, "SaaS": 3500,
                "Manufacturing": 2600, "Logistics": 2200, "Retail": 1500}[industry]
        base = max(300, rng.normal(tier, tier * 0.35))
        # account lifetime in months, some churn early
        churned_early = rng.random() < 0.25
        lifetime = int(rng.integers(2, 7)) if churned_early else int(rng.integers(6, 18))
        growth = rng.normal(1.0, 0.06)  # MoM multiplier
        spend = base
        for m in range(lifetime):
            txn_date = signup + pd.DateOffset(months=m)
            if txn_date > pd.Timestamp("2025-06-30"):
                break
            noise = rng.normal(1.0, 0.12)
            amount = round(max(0.0, spend * noise), 2)
            rows.append({
                "account_id": aid,
                "account_name": f"Acct-{aid:04d}",
                "industry": industry,
                "region": region,
                "signup_date": signup.date().isoformat(),
                "txn_date": txn_date.date().isoformat(),
                "amount": amount,
            })
            spend *= growth

    df = pd.DataFrame(rows)
    df["signup_date"] = pd.to_datetime(df["signup_date"])
    df["txn_date"] = pd.to_datetime(df["txn_date"])
    return df
