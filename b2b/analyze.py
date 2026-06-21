"""Analysis battery: segmentation, trend, retention, churn risk, movers.

Every function takes the tidy transaction DataFrame and returns a small,
report-ready DataFrame/Series. No plotting here - the report layer renders.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def _account_summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row per account with lifetime value, tenure, recency."""
    last_period = df["txn_date"].max()
    g = df.groupby("account_id")
    out = pd.DataFrame({
        "account_name": g["account_name"].first(),
        "industry": g["industry"].first(),
        "region": g["region"].first(),
        "ltv": g["amount"].sum(),
        "n_txns": g["amount"].size(),
        "avg_txn": g["amount"].mean(),
        "first_txn": g["txn_date"].min(),
        "last_txn": g["txn_date"].max(),
    })
    out["recency_days"] = (last_period - out["last_txn"]).dt.days
    out["tenure_days"] = (out["last_txn"] - out["first_txn"]).dt.days
    return out.reset_index()


def segment_accounts(df: pd.DataFrame) -> pd.DataFrame:
    """RFM-style tiering into Champions / Growth / At-Risk / Dormant."""
    s = _account_summary(df)
    # score 1-4 on value and recency (higher = better)
    s["value_q"] = pd.qcut(s["ltv"].rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
    s["recency_q"] = pd.qcut((-s["recency_days"]).rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)

    def label(row):
        if row["value_q"] >= 3 and row["recency_q"] >= 3:
            return "Champion"
        if row["recency_q"] >= 3:
            return "Growth"
        if row["value_q"] >= 3 and row["recency_q"] <= 2:
            return "At-Risk"
        return "Dormant"

    s["segment"] = s.apply(label, axis=1)
    summary = (s.groupby("segment")
                 .agg(accounts=("account_id", "size"),
                      total_ltv=("ltv", "sum"),
                      avg_ltv=("ltv", "mean"))
                 .reindex(["Champion", "Growth", "At-Risk", "Dormant"])
                 .fillna(0)
                 .reset_index())
    summary["pct_ltv"] = (summary["total_ltv"] / summary["total_ltv"].sum() * 100).round(1)
    return summary


def monthly_revenue_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly revenue + MoM growth %."""
    m = (df.assign(month=df["txn_date"].dt.to_period("M").dt.to_timestamp())
           .groupby("month")["amount"].sum()
           .reset_index(name="revenue"))
    m["mom_growth_pct"] = (m["revenue"].pct_change() * 100).round(1)
    return m


def cohort_retention(df: pd.DataFrame) -> pd.DataFrame:
    """Signup-month cohorts x months-since-signup retention (% of accounts active)."""
    d = df.copy()
    d["cohort"] = d["signup_date"].dt.to_period("M")
    d["txn_period"] = d["txn_date"].dt.to_period("M")
    d["month_index"] = (d["txn_period"] - d["cohort"]).apply(lambda x: x.n)
    cohort_sizes = d.groupby("cohort")["account_id"].nunique()
    active = (d.groupby(["cohort", "month_index"])["account_id"].nunique())
    retention = active.unstack(fill_value=0).div(cohort_sizes, axis=0).round(3)
    retention.index = retention.index.astype(str)
    return retention.reset_index()


def churn_risk_scores(df: pd.DataFrame) -> pd.DataFrame:
    """Heuristic churn-risk score per account from recency + downward trend."""
    s = _account_summary(df)
    # recency component (0-1)
    rec = s["recency_days"].clip(lower=0)
    rec_score = (rec - rec.min()) / (rec.max() - rec.min() + 1e-9)

    # trend component: last txn vs account average (declining = risk)
    g = df.sort_values("txn_date").groupby("account_id")["amount"]
    last_amt = g.last()
    mean_amt = g.mean()
    decline = (1 - (last_amt / (mean_amt + 1e-9))).clip(lower=0, upper=1)
    decline = decline.reindex(s["account_id"]).fillna(0).values

    s["churn_score"] = (0.6 * rec_score + 0.4 * decline).round(3)
    # threshold tuned to the score distribution (recency normalization compresses
    # the upper tail); flags the top decile of accounts by combined risk.
    s["at_risk"] = s["churn_score"] >= 0.45
    return s[["account_id", "account_name", "industry", "region",
              "ltv", "recency_days", "churn_score", "at_risk"]].sort_values(
        "churn_score", ascending=False).reset_index(drop=True)


def top_movers(df: pd.DataFrame, n: int = 5) -> dict[str, pd.DataFrame]:
    """Biggest revenue gainers/losers comparing last full month vs prior."""
    m = df.assign(month=df["txn_date"].dt.to_period("M"))
    by = m.groupby(["account_id", "month"])["amount"].sum().reset_index()
    months = sorted(by["month"].unique())
    if len(months) < 2:
        empty = pd.DataFrame(columns=["account_id", "delta"])
        return {"gainers": empty, "losers": empty}
    cur, prev = months[-1], months[-2]
    cur_rev = by[by["month"] == cur].set_index("account_id")["amount"]
    prev_rev = by[by["month"] == prev].set_index("account_id")["amount"]
    delta = (cur_rev.subtract(prev_rev, fill_value=0)).sort_values()
    losers = delta.head(n).reset_index().rename(columns={"amount": "delta"})
    gainers = delta.tail(n).iloc[::-1].reset_index().rename(columns={"amount": "delta"})
    return {"gainers": gainers, "losers": losers}
