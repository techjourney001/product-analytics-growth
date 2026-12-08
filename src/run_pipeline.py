"""Run the full analysis end to end and write Power BI-ready CSV files to output/.

    python -m src.run_pipeline              generate data, then run everything
    python -m src.run_pipeline --skip-generate   reuse existing data/raw files
"""
from __future__ import annotations

import argparse
import json
import time

import pandas as pd

from src import churn, database, experiments, generate_data, make_charts
from src.config import OUTPUT_DIR, RAW_DIR

SQL_OUTPUTS = ["daily_metrics", "stickiness", "channel_performance", "funnels",
               "funnel_by_segment", "retention", "rfm"]


def add_funnel_rates(funnels: pd.DataFrame) -> pd.DataFrame:
    funnels = funnels.sort_values(["funnel_name", "step_order"]).copy()
    first = funnels.groupby("funnel_name")["entities"].transform("first")
    previous = funnels.groupby("funnel_name")["entities"].shift(1)
    funnels["rate_from_start"] = (funnels["entities"] / first).round(4)
    funnels["rate_from_previous"] = (funnels["entities"] / previous).round(4)
    funnels["drop_off_from_previous"] = (1 - funnels["rate_from_previous"]).round(4)
    return funnels


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-generate", action="store_true")
    parser.add_argument("--users", type=int, default=10_000)
    args = parser.parse_args()
    start = time.perf_counter()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if not args.skip_generate:
        print("1/6 Generating synthetic data ...")
        generate_data.write(*generate_data.simulate(args.users))
    print("2/6 Loading data into SQLite ...")
    database.load()

    print("3/6 Running SQL metrics ...")
    results = {name: database.run_sql(name) for name in SQL_OUTPUTS}
    results["funnels"] = add_funnel_rates(results["funnels"])
    for name, df in results.items():
        df.to_csv(OUTPUT_DIR / f"{name}.csv", index=False)

    print("4/6 Analysing A/B tests ...")
    exp = experiments.run()
    exp.to_csv(OUTPUT_DIR / "experiments.csv", index=False)

    print("5/6 Training churn model ...")
    users = pd.read_csv(RAW_DIR / "users.csv")
    events = pd.read_csv(RAW_DIR / "events.csv")
    orders = pd.read_csv(RAW_DIR / "orders.csv")
    dataset, checks = churn.build_dataset(users, events, orders)
    model = churn.train_and_evaluate(dataset)
    model["scores"].to_csv(OUTPUT_DIR / "churn_scores.csv", index=False)
    model["feature_importance"].to_csv(OUTPUT_DIR / "churn_feature_importance.csv", index_label="feature")
    headline = {k: v for k, v in model["metrics"].items() if not isinstance(v, (dict, list))}
    pd.DataFrame([headline]).to_csv(OUTPUT_DIR / "churn_model_metrics.csv", index=False)
    users.to_csv(OUTPUT_DIR / "users.csv", index=False)

    print("6/6 Creating charts ...")
    make_charts.main()

    # Headline numbers for the README and CV
    funnels = results["funnels"]
    purchase = funnels[funnels["funnel_name"] == "purchase_funnel"]
    worst = purchase.loc[purchase["drop_off_from_previous"].idxmax()]
    retention = results["retention"]
    rfm = results["rfm"]["segment"].value_counts()
    summary = {
        "data": {"users": len(users), "events": len(events), "orders": len(orders)},
        "purchase_funnel_conversion": float(purchase["rate_from_start"].iloc[-1]),
        "largest_purchase_funnel_drop_off": {"step": worst["step_name"],
                                             "drop_off": float(worst["drop_off_from_previous"])},
        "avg_retention": {
            "d1": round(float((retention["d1_retention"] * retention["cohort_users"]).sum() / retention["cohort_users"].sum()), 4),
            "d7": round(float((retention["d7_retention"] * retention["cohort_users"]).sum() / retention["cohort_users"].sum()), 4),
            "d30": round(float((retention["d30_retention"] * retention["cohort_users"]).sum() / retention["cohort_users"].sum()), 4),
        },
        "rfm_segments": {k: int(v) for k, v in rfm.items()},
        "experiments": exp[["scenario", "abs_lift", "p_value", "significant"]].to_dict(orient="records"),
        "churn_model": model["metrics"],
        "leakage_checks": checks,
        "runtime_seconds": round(time.perf_counter() - start, 1),
    }
    (OUTPUT_DIR / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(f"\nDone. Results written to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
