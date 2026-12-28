"""Tests for the decision layer: intervals, sizing, experiment calls and campaign value."""
import pandas as pd
import pytest

from src import decisions, experiments, generate_data


@pytest.fixture(scope="module")
def data():
    users, events, orders = generate_data.simulate(n_users=800, seed=1)
    return users, orders, decisions.session_steps(users, events)


def test_session_steps_match_the_orders(data):
    _, orders, steps = data
    assert steps["s_purchase"].sum() == len(orders)


def test_device_gap_interval_contains_the_estimate(data):
    gap = decisions.device_gap(data[2])
    assert gap["ci_low"] < gap["gap"] < gap["ci_high"]


def test_opportunity_is_zero_when_devices_behave_the_same(data):
    _, orders, steps = data
    same = pd.concat([steps.assign(device="mobile"), steps.assign(device="desktop")])
    assert (decisions.opportunity_sizing(same, orders)["extra_orders"] == 0).all()


def test_max_cost_per_user_is_margin_on_60_day_value(data):
    c = decisions.channel_value(data[0], data[1])
    assert (c["ci_low"] <= c["clv_60d"]).all() and (c["clv_60d"] <= c["ci_high"]).all()
    assert c["max_cost_per_user"].tolist() == pytest.approx((c["clv_60d"] * decisions.GROSS_MARGIN).tolist(), abs=0.01)


def call(a, n_a, b, n_b, mde=0.015):
    row = {"scenario": "x", "planned_mde": mde, **experiments.analyse(a, n_a, b, n_b)}
    return decisions.experiment_calls(pd.DataFrame([row]))["decision"].iloc[0]


@pytest.mark.parametrize("counts, expected", [
    ((650, 6700, 760, 6700), "Ship"),                # +1.6pp, as planned
    ((680, 6700, 755, 6700), "Retest"),              # significant, but smaller than planned
    ((670, 6700, 680, 6700), "Do not ship"),         # not significant
    ((760, 6700, 650, 6700), "Do not ship"),         # significant harm
    ((650, 7200, 760, 6200), "Investigate"),         # broken traffic split
])
def test_experiment_call(counts, expected):
    assert call(*counts) == expected


def test_replay_shows_the_planned_power_and_the_exaggerated_wins():
    r = decisions.replay_experiments().set_index("scenario")
    assert r.loc["checkout_redesign", "win_rate"] == pytest.approx(0.80, abs=0.02)
    assert r.loc["recommendation_widget", "win_rate"] == pytest.approx(0.025, abs=0.01)
    assert r.loc["free_shipping_banner", "exaggeration"] > 2


def test_campaign_matches_a_hand_calculation():
    # One leaver who spent £300 in 90 days: £100 a month, £35 margin, 10% saved = £3.50, less £0.50 contact cost.
    scores = pd.DataFrame({"user_id": [1, 2], "churn_probability": [0.9, 0.1], "actual_churned": [1, 0],
                           "in_holdout": [True, False]})
    orders = pd.DataFrame({"user_id": [1], "order_value": [300.0], "order_ts": ["2026-09-01 10:00:00"]})
    c = decisions.churn_campaign(scores, orders, pd.Timestamp("2026-10-01"))
    assert set(c["customers"]) == {1}
    assert c["net_value"].tolist() == pytest.approx([3.0] * len(c))


def test_campaign_ignores_orders_after_the_cutoff():
    scores = pd.DataFrame({"user_id": [1], "churn_probability": [0.9], "actual_churned": [1], "in_holdout": [True]})
    orders = pd.DataFrame({"user_id": [1], "order_value": [300.0], "order_ts": ["2026-10-05 10:00:00"]})
    assert (decisions.churn_campaign(scores, orders, pd.Timestamp("2026-10-01"))["margin_saved"] == 0).all()
