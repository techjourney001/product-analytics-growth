"""Create the README charts in images/ from the CSV files in output/.

    python -m src.make_charts
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.config import OUTPUT_DIR, ROOT

IMAGES_DIR = ROOT / "images"
BLUE, ORANGE, GREY = "#2E6FBF", "#E07B39", "#9AA5B1"

plt.rcParams.update({
    "figure.dpi": 150,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "bold",
    "axes.titlesize": 12,
    "font.size": 10,
})


def funnel_chart() -> None:
    f = pd.read_csv(OUTPUT_DIR / "funnels.csv").query("funnel_name == 'purchase_funnel'").sort_values("step_order")
    fig, ax = plt.subplots(figsize=(7, 3.6))
    colours = [ORANGE if s == "add_to_cart" else BLUE for s in f["step_name"]]
    bars = ax.barh(f["step_name"], f["entities"], color=colours)
    ax.invert_yaxis()
    for bar, rate in zip(bars, f["rate_from_start"]):
        ax.text(bar.get_width(), bar.get_y() + bar.get_height() / 2, f"  {rate:.1%}", va="center")
    ax.set_title("Purchase funnel: the biggest loss is between product view and cart")
    ax.set_xlabel("Sessions")
    ax.set_xlim(0, f["entities"].max() * 1.15)
    fig.tight_layout()
    fig.savefig(IMAGES_DIR / "funnel.png")
    plt.close(fig)


def device_chart() -> None:
    s = pd.read_csv(OUTPUT_DIR / "funnel_by_segment.csv")
    by_device = s.groupby("device").apply(
        lambda g: (g["session_conversion_rate"] * g["sessions"]).sum() / g["sessions"].sum(),
        include_groups=False,
    )
    fig, ax = plt.subplots(figsize=(5, 3.2))
    bars = ax.bar(by_device.index, by_device.values, color=[BLUE, ORANGE])
    for bar, v in zip(bars, by_device.values):
        ax.text(bar.get_x() + bar.get_width() / 2, v, f"{v:.1%}", ha="center", va="bottom")
    ax.set_title("Session conversion rate by device")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    fig.tight_layout()
    fig.savefig(IMAGES_DIR / "device_conversion.png")
    plt.close(fig)


def retention_chart() -> None:
    r = pd.read_csv(OUTPUT_DIR / "retention.csv")
    fig, ax = plt.subplots(figsize=(7, 3.6))
    for col, colour, label in [("d1_retention", BLUE, "D1"), ("d7_retention", ORANGE, "D7"), ("d30_retention", GREY, "D30")]:
        ax.plot(pd.to_datetime(r["cohort_week"]), r[col], marker="o", color=colour, label=label)
    ax.set_title("Retention by weekly signup cohort")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.set_ylim(0, None)
    ax.legend(frameon=False)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(IMAGES_DIR / "retention.png")
    plt.close(fig)


def channel_chart() -> None:
    c = pd.read_csv(OUTPUT_DIR / "channel_performance.csv").sort_values("clv_60d")
    fig, ax = plt.subplots(figsize=(6, 3.2))
    bars = ax.barh(c["channel"], c["clv_60d"], color=BLUE)
    for bar, v in zip(bars, c["clv_60d"]):
        ax.text(bar.get_width(), bar.get_y() + bar.get_height() / 2, f"  £{v:.2f}", va="center")
    ax.set_title("60-day customer value by acquisition channel")
    ax.set_xlabel("Revenue per user in first 60 days (£)")
    ax.set_xlim(0, c["clv_60d"].max() * 1.2)
    fig.tight_layout()
    fig.savefig(IMAGES_DIR / "channel_clv.png")
    plt.close(fig)


def churn_chart() -> None:
    imp = pd.read_csv(OUTPUT_DIR / "churn_feature_importance.csv").head(8).iloc[::-1]
    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.barh(imp["feature"], imp["importance"], color=BLUE)
    ax.set_title("Churn model: most important features")
    ax.set_xlabel("Importance")
    fig.tight_layout()
    fig.savefig(IMAGES_DIR / "churn_features.png")
    plt.close(fig)


def main() -> None:
    IMAGES_DIR.mkdir(exist_ok=True)
    for make in (funnel_chart, device_chart, retention_chart, channel_chart, churn_chart):
        make()
    print(f"Charts written to {IMAGES_DIR}")


if __name__ == "__main__":
    main()
