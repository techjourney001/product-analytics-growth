"""Automated tests. Run with:  pytest"""
import pandas as pd
import pytest

from src import churn, database, experiments, generate_data
from src.config import CHURN_CUTOFF, SQL_DIR


@pytest.fixture(scope="module")
def small_data(tmp_path_factory):
    """A small synthetic dataset loaded into a temporary SQLite database."""
    tmp = tmp_path_factory.mktemp("data")
    users, events, orders = generate_data.simulate(n_users=800, seed=1)
    generate_data.write(users, events, orders, tmp)
    db = tmp / "test.db"
    database.load(tmp, db)
    return {"users": users, "events": events, "orders": orders, "db": db}


def run(name, small_data):
    return database.run_sql(name, small_data["db"], SQL_DIR)


# ---------- Data generation ----------

def test_generation_is_reproducible():
    a = generate_data.simulate(n_users=100, seed=5)
    b = generate_data.simulate(n_users=100, seed=5)
    for x, y in zip(a, b):
        pd.testing.assert_frame_equal(x, y)


def test_every_order_has_a_purchase_event(small_data):
    purchases = small_data["events"].query("event_type == 'purchase'")
    assert len(purchases) == len(small_data["orders"])
    assert (small_data["orders"]["order_value"] > 0).all()


def test_no_activity_before_signup(small_data):
    merged = small_data["events"].merge(small_data["users"], on="user_id")
    assert (pd.to_datetime(merged["event_ts"]) >= pd.to_datetime(merged["signup_date"])).all()


# ---------- SQL metrics ----------

def test_funnels_never_increase(small_data):
    funnels = run("funnels", small_data)
    for _, steps in funnels.groupby("funnel_name"):
        counts = steps.sort_values("step_order")["entities"].tolist()
        assert counts == sorted(counts, reverse=True)


def test_three_funnels(small_data):
    assert run("funnels", small_data)["funnel_name"].nunique() == 3


def test_retention_rates_are_valid(small_data):
    r = run("retention", small_data)
    for col in ["d1_retention", "d7_retention", "d30_retention"]:
        assert r[col].between(0, 1).all()
    assert r["cohort_users"].sum() == len(small_data["users"])


def test_rfm_covers_every_buyer_once(small_data):
    rfm = run("rfm", small_data)
    assert rfm["user_id"].is_unique
    assert set(rfm["user_id"]) == set(small_data["orders"]["user_id"])
    assert set(rfm["segment"]) <= {"Champions", "At Risk", "Promising", "Hibernating"}


def test_channel_revenue_matches_orders(small_data):
    channels = run("channel_performance", small_data)
    assert channels["revenue"].sum() == pytest.approx(small_data["orders"]["order_value"].sum(), abs=1)
    assert channels["users"].sum() == len(small_data["users"])


def test_daily_revenue_matches_orders(small_data):
    daily = run("daily_metrics", small_data)
    assert daily["revenue"].sum() == pytest.approx(small_data["orders"]["order_value"].sum(), abs=1)


def test_stickiness_ordering(small_data):
    s = run("stickiness", small_data)
    assert (s["dau"] <= s["wau"]).all() and (s["wau"] <= s["mau"]).all()


def test_power_bi_facts_match_the_metric_layer(small_data):
    facts, sessions = run("fact_user", small_data), run("fact_session_day", small_data)
    channels = run("channel_performance", small_data).set_index("channel").sort_index()
    grouped = facts.groupby("channel")
    assert (grouped["is_buyer"].sum() == channels["buyers"]).all()
    assert (grouped["revenue_60d"].mean() - channels["clv_60d"]).abs().max() < 0.01
    assert sessions["revenue"].sum() == pytest.approx(small_data["orders"]["order_value"].sum(), abs=1)
    assert sessions["purchases"].sum() == len(small_data["orders"])


# ---------- Experiments ----------

def test_sample_size_matches_hand_calculation():
    # baseline 10%, detect +1.5pp, alpha 0.05, power 0.8
    assert experiments.required_sample_size(0.10, 0.015) == 6693


def test_no_difference_is_not_significant():
    result = experiments.analyse(500, 5000, 500, 5000)
    assert result["p_value"] == pytest.approx(1.0)
    assert not result["significant"]
    assert result["ci_low"] < 0 < result["ci_high"]


def test_large_difference_is_significant():
    assert experiments.analyse(500, 5000, 700, 5000)["significant"]


# ---------- Churn model ----------

def test_churn_features_use_only_past_data(small_data):
    _, checks = churn.build_dataset(small_data["users"], small_data["events"], small_data["orders"])
    assert checks["feature_events_before_cutoff"]
    assert checks["label_window_starts_at_cutoff"]
    assert pd.Timestamp(checks["latest_feature_event"]) < CHURN_CUTOFF


def test_churn_dataset_has_no_missing_values(small_data):
    df, _ = churn.build_dataset(small_data["users"], small_data["events"], small_data["orders"])
    assert not df.isna().any().any()
    assert set(df["churned"].unique()) <= {0, 1}
