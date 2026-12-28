"""Turn the metrics into decisions: how sure are we, what is it worth, and what should we do?

  device_gap          mobile against desktop, with an interval that respects repeat sessions
  opportunity_sizing  revenue at stake if mobile matched desktop at one funnel step
  channel_value       60-day value per user with intervals, and the most a new user may cost
  experiment_calls    ship, stop or retest, for each A/B test
  replay_experiments  how often each test design gives a misleading answer
  churn_campaign      is it worth contacting the customers most likely to leave?

Every business assumption is a named constant below, so it can be challenged and changed.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from src.experiments import SCENARIOS, required_sample_size

GROSS_MARGIN = 0.35        # share of revenue left after the cost of goods
CONTACT_COST = 0.50        # £ to contact one customer
SAVE_RATE = 0.10           # share of would-be leavers who stay because of the contact
BOOTSTRAPS = 1_000
STEPS = [("view_to_cart", "s_view", "s_cart"),
         ("cart_to_checkout", "s_cart", "s_checkout"),
         ("checkout_to_purchase", "s_checkout", "s_purchase")]


def session_steps(users: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """One row per user with the number of sessions that reached each step."""
    names = {"session_start": "sessions", "product_view": "s_view", "add_to_cart": "s_cart",
             "checkout_start": "s_checkout", "purchase": "s_purchase"}
    counts = (events[events["event_type"].isin(names)]
              .groupby(["user_id", "event_type"])["session_id"].nunique()
              .unstack(fill_value=0).rename(columns=names)
              .reindex(columns=list(names.values()), fill_value=0))
    return users.set_index("user_id")[["device", "channel"]].join(counts).fillna(
        {c: 0 for c in names.values()}).reset_index()


def device_gap(steps: pd.DataFrame, seed: int = 11) -> dict:
    """Conversion gap between desktop and mobile.

    One user has many sessions, so sessions are not independent. Users are resampled, not sessions.
    """
    rng = np.random.default_rng(seed)
    draws, rate = {}, {}
    for device, g in steps.groupby("device"):
        buys, sessions = g["s_purchase"].to_numpy(float), g["sessions"].to_numpy(float)
        rate[device] = buys.sum() / sessions.sum()
        picks = rng.integers(0, len(g), size=(BOOTSTRAPS, len(g)))
        draws[device] = buys[picks].sum(axis=1) / sessions[picks].sum(axis=1)
    low, high = np.percentile(draws["desktop"] - draws["mobile"], [2.5, 97.5])
    return {"desktop": round(float(rate["desktop"]), 4), "mobile": round(float(rate["mobile"]), 4),
            "gap": round(float(rate["desktop"] - rate["mobile"]), 4),
            "ci_low": round(float(low), 4), "ci_high": round(float(high), 4)}


def opportunity_sizing(steps: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
    """Extra mobile orders if one step matched desktop and every other step stayed the same."""
    totals = steps.groupby("device")[["sessions", "s_view", "s_cart", "s_checkout", "s_purchase"]].sum()
    mobile, desktop = totals.loc["mobile"], totals.loc["desktop"]
    aov = orders["order_value"].mean()
    rows = []
    for name, start, end in STEPS:
        now, target = mobile[end] / mobile[start], desktop[end] / desktop[start]
        extra = mobile["s_purchase"] * (target / now - 1)
        rows.append({"step": name, "mobile_rate": round(now, 4), "desktop_rate": round(target, 4),
                     "extra_orders": round(extra), "extra_revenue": round(extra * aov),
                     "extra_margin": round(extra * aov * GROSS_MARGIN)})
    return pd.DataFrame(rows).sort_values("extra_revenue", ascending=False, ignore_index=True)


def channel_value(users: pd.DataFrame, orders: pd.DataFrame, seed: int = 12) -> pd.DataFrame:
    """60-day value per user with a 95% bootstrap interval. Order values are skewed, so no normal formula."""
    rng = np.random.default_rng(seed)
    o = orders.merge(users[["user_id", "signup_date"]], on="user_id")
    days = (pd.to_datetime(o["order_ts"]).dt.normalize() - pd.to_datetime(o["signup_date"])).dt.days
    value = o[days < 60].groupby("user_id")["order_value"].sum()
    per_user = users.assign(value=users["user_id"].map(value).fillna(0.0))
    rows = []
    for channel, g in per_user.groupby("channel"):
        v = g["value"].to_numpy()
        means = v[rng.integers(0, len(v), size=(BOOTSTRAPS, len(v)))].mean(axis=1)
        low, high = np.percentile(means, [2.5, 97.5])
        rows.append({"channel": channel, "users": len(v), "clv_60d": round(v.mean(), 2),
                     "ci_low": round(low, 2), "ci_high": round(high, 2),
                     "max_cost_per_user": round(v.mean() * GROSS_MARGIN, 2)})
    return pd.DataFrame(rows).sort_values("clv_60d", ascending=False, ignore_index=True)


def experiment_calls(experiments: pd.DataFrame, srm_alpha: float = 0.01) -> pd.DataFrame:
    """Ship only when the test is valid, significant and its size fits the plan.

    A significant result smaller than the planned effect comes from a test that was not built to
    measure it. Such results tend to be too large, so the call is to retest.
    """
    def call(row) -> tuple[str, str]:
        if row["srm_p_value"] < srm_alpha:
            return "Investigate", "Traffic was not split as planned, so the result cannot be trusted"
        if not row["significant"]:
            return "Do not ship", "No effect of the planned size was found"
        if row["ci_low"] <= 0:
            return "Do not ship", "The interval includes zero"
        if row["abs_lift"] < 0.9 * row["planned_mde"]:
            return "Retest", "Lift is below the planned effect, so the test is too small to size it"
        return "Ship", "Significant, and in line with the effect the test was sized for"

    out = experiments[["scenario", "abs_lift", "ci_low", "ci_high", "p_value", "srm_p_value"]].copy()
    out[["decision", "reason"]] = [call(r) for _, r in experiments.iterrows()]
    return out


def replay_experiments(runs: int = 20_000, seed: int = 13) -> pd.DataFrame:
    """Repeat each test many times to see how far a single result can be trusted."""
    rng = np.random.default_rng(seed)
    z_crit = stats.norm.ppf(0.975)
    rows = []
    for s in SCENARIOS:
        n = required_sample_size(s.baseline_rate, s.planned_mde)
        a, b = rng.binomial(n, s.baseline_rate, runs) / n, rng.binomial(n, s.true_treatment_rate, runs) / n
        pooled = (a + b) / 2
        wins = (b - a) / np.sqrt(2 * pooled * (1 - pooled) / n) > z_crit
        truth = s.true_treatment_rate - s.baseline_rate
        lift = float((b - a)[wins].mean())
        rows.append({"scenario": s.name, "true_effect": round(truth, 4), "win_rate": round(float(wins.mean()), 4),
                     "avg_lift_when_winning": round(lift, 4),
                     "exaggeration": round(lift / truth, 2) if truth else np.nan})
    return pd.DataFrame(rows)


def churn_campaign(scores: pd.DataFrame, orders: pd.DataFrame, cutoff: pd.Timestamp) -> pd.DataFrame:
    """Expected result of contacting the riskiest customers. Holdout customers only: the model never saw them.

    A saved customer is worth their average margin per 30 days before the cutoff. That is a cautious value
    for one month; a longer horizon would raise it.
    """
    past = orders[pd.to_datetime(orders["order_ts"]) < cutoff]
    window = past[pd.to_datetime(past["order_ts"]) >= cutoff - pd.Timedelta(days=90)]
    monthly = window.groupby("user_id")["order_value"].sum() / 3 * GROSS_MARGIN
    h = scores[scores["in_holdout"]].copy()
    h["monthly_margin"] = h["user_id"].map(monthly).fillna(0.0)
    h["expected_value"] = h["churn_probability"] * SAVE_RATE * h["monthly_margin"] - CONTACT_COST
    rows = []
    for name, order in [("highest churn risk", "churn_probability"), ("highest expected value", "expected_value")]:
        ranked = h.sort_values([order, "user_id"], ascending=[False, True])
        for share in (0.10, 0.20, 0.50, 1.0):
            top = ranked.head(max(1, int(len(ranked) * share)))
            saved = top["actual_churned"] * SAVE_RATE * top["monthly_margin"]
            cost = len(top) * CONTACT_COST
            rows.append({"ranked_by": name, "share_contacted": share, "customers": len(top),
                         "churn_rate": round(top["actual_churned"].mean(), 4),
                         "margin_saved": round(saved.sum(), 2), "contact_cost": round(cost, 2),
                         "net_value": round(saved.sum() - cost, 2)})
    return pd.DataFrame(rows)
