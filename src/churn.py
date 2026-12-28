"""Churn prediction model.

Setup
  Population  users active in the 30 days before the cutoff date (1 Oct 2026)
  Features    built only from data before the cutoff
  Label       churned = no activity in the 30 days after the cutoff
  Evaluation  stratified 75/25 train/holdout split; models compared by 5-fold CV AUC
              on the training set, then the chosen model is scored once on the holdout

Leakage checks
  1. Every event used for features happened before the cutoff.
  2. The label window starts at the cutoff, so it never overlaps the feature window.
  3. No single feature predicts the label almost perfectly on its own (AUC > 0.95 is flagged).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_score, recall_score, roc_auc_score
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.config import CHURN_CUTOFF, CHURN_LABEL_DAYS, CHURN_LOOKBACK_DAYS

NUMERIC_FEATURES = [
    "tenure_days", "days_since_last_active", "active_days_7", "active_days_30",
    "sessions_30", "product_views_30", "add_to_cart_30", "purchases_30",
    "total_orders", "total_revenue", "active_day_ratio",
]


def build_dataset(users: pd.DataFrame, events: pd.DataFrame, orders: pd.DataFrame,
                  cutoff: pd.Timestamp = CHURN_CUTOFF) -> tuple[pd.DataFrame, dict]:
    events = events.assign(event_ts=pd.to_datetime(events["event_ts"]))
    orders = orders.assign(order_ts=pd.to_datetime(orders["order_ts"]))
    users = users.assign(signup_date=pd.to_datetime(users["signup_date"]))

    lookback_start = cutoff - pd.Timedelta(days=CHURN_LOOKBACK_DAYS)
    label_end = cutoff + pd.Timedelta(days=CHURN_LABEL_DAYS)

    past = events[events["event_ts"] < cutoff]
    recent = past[past["event_ts"] >= lookback_start]
    future = events[(events["event_ts"] >= cutoff) & (events["event_ts"] < label_end)]
    past_orders = orders[orders["order_ts"] < cutoff]

    population = pd.Index(recent["user_id"].unique(), name="user_id")
    df = users.set_index("user_id").loc[population, ["signup_date", "channel", "device"]].copy()

    past = past.assign(day=past["event_ts"].dt.normalize())
    recent = recent.assign(day=recent["event_ts"].dt.normalize())
    last_7 = recent[recent["event_ts"] >= cutoff - pd.Timedelta(days=7)]

    def count_type(frame: pd.DataFrame, event_type: str) -> pd.Series:
        return frame[frame["event_type"] == event_type].groupby("user_id").size()

    df["tenure_days"] = (cutoff - df["signup_date"]).dt.days
    df["days_since_last_active"] = (cutoff - past.groupby("user_id")["day"].max()).dt.days
    df["active_days_7"] = last_7.assign(day=last_7["event_ts"].dt.normalize()).groupby("user_id")["day"].nunique()
    df["active_days_30"] = recent.groupby("user_id")["day"].nunique()
    df["sessions_30"] = recent.groupby("user_id")["session_id"].nunique()
    df["product_views_30"] = count_type(recent, "product_view")
    df["add_to_cart_30"] = count_type(recent, "add_to_cart")
    df["purchases_30"] = count_type(recent, "purchase")
    df["total_orders"] = past_orders.groupby("user_id").size()
    df["total_revenue"] = past_orders.groupby("user_id")["order_value"].sum()
    df["active_day_ratio"] = past.groupby("user_id")["day"].nunique() / df["tenure_days"].clip(lower=1)
    df[NUMERIC_FEATURES] = df[NUMERIC_FEATURES].fillna(0)

    df["churned"] = (~df.index.isin(future["user_id"].unique())).astype(int)
    df = pd.get_dummies(df.drop(columns="signup_date"), columns=["channel", "device"], dtype=int)

    checks = {
        "latest_feature_event": str(past["event_ts"].max()),
        "feature_events_before_cutoff": bool(past["event_ts"].max() < cutoff),
        "label_window_starts_at_cutoff": bool(future["event_ts"].min() >= cutoff) if len(future) else True,
    }
    return df, checks


def single_feature_aucs(X: pd.DataFrame, y: pd.Series) -> pd.Series:
    """AUC of each feature on its own. Values near 1.0 (or 0.0) suggest leakage."""
    aucs = {}
    for col in X.columns:
        if X[col].nunique() > 1:
            auc = roc_auc_score(y, X[col])
            aucs[col] = max(auc, 1 - auc)
    return pd.Series(aucs).sort_values(ascending=False)


def train_and_evaluate(df: pd.DataFrame, seed: int = 42) -> dict:
    X = df.drop(columns="churned")
    y = df["churned"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, stratify=y, random_state=seed)

    feature_aucs = single_feature_aucs(X_train, y_train)
    suspicious = feature_aucs[feature_aucs > 0.95].index.tolist()

    models = {
        "logistic_regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
        "gradient_boosting": GradientBoostingClassifier(random_state=seed),
    }
    cv_auc = {name: float(cross_val_score(m, X_train, y_train, cv=5, scoring="roc_auc").mean())
              for name, m in models.items()}
    best_name = max(cv_auc, key=cv_auc.get)
    best = models[best_name].fit(X_train, y_train)

    proba = best.predict_proba(X_test)[:, 1]
    pred = (proba >= 0.5).astype(int)

    # Lift in the top 10% highest-risk users compared with the average churn rate
    top_n = max(1, int(len(proba) * 0.10))
    top_idx = np.argsort(proba)[::-1][:top_n]
    top_decile_lift = float(y_test.to_numpy()[top_idx].mean() / y_test.mean())

    if best_name == "logistic_regression":
        importance = pd.Series(np.abs(best[-1].coef_[0]), index=X.columns)
    else:
        importance = pd.Series(best.feature_importances_, index=X.columns)

    scores = pd.DataFrame({
        "user_id": X.index,
        "churn_probability": best.predict_proba(X)[:, 1].round(4),
        "actual_churned": y.to_numpy(),
        "in_holdout": X.index.isin(X_test.index),
    })
    scores["risk_band"] = pd.cut(scores["churn_probability"], [0, 0.4, 0.7, 1.0],
                                 labels=["Low", "Medium", "High"], include_lowest=True)

    return {
        "metrics": {
            "population": len(df),
            "churn_rate": round(float(y.mean()), 4),
            "cv_auc": {k: round(v, 4) for k, v in cv_auc.items()},
            "chosen_model": best_name,
            "holdout_auc": round(float(roc_auc_score(y_test, proba)), 4),
            "holdout_precision": round(float(precision_score(y_test, pred)), 4),
            "holdout_recall": round(float(recall_score(y_test, pred)), 4),
            "top_decile_lift": round(top_decile_lift, 2),
            "max_single_feature_auc": round(float(feature_aucs.iloc[0]), 4),
            "suspicious_features": suspicious,
        },
        # Equal values are put in name order, so the file is the same on every machine
        "feature_importance": (importance.round(4).sort_index().sort_values(ascending=False, kind="stable")
                               .rename("importance")),
        "scores": scores,
    }
