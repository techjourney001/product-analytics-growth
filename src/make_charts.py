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
BLUE, ORANGE = "#257de0", "#f47230"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "figure.dpi": 160, "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
    "axes.edgecolor": GRID, "xtick.color": MUTED, "ytick.color": INK, "xtick.major.size": 0, "ytick.major.size": 0,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 0.8,
})


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(OUTPUT_DIR / f"{name}.csv")


def save(fig, name: str, title: str) -> None:
    fig.suptitle(title, x=0.015, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(IMAGES_DIR / f"{name}.png")
    plt.close(fig)


def label(text: str) -> str:
    return text.replace("_", " ").capitalize()


def funnel_chart() -> None:
    f = read("funnels").query("funnel_name == 'purchase_funnel'").sort_values("step_order")
    fig, ax = plt.subplots(figsize=(7, 3.2))
    bars = ax.barh(f["step_name"].map(label), f["entities"], height=0.5, color=BLUE)
    ax.invert_yaxis()
    ax.bar_label(bars, [f"{r:.1%}" for r in f["rate_from_start"]], padding=5)
    ax.set_xlabel("Sessions, with share of all sessions")
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    ax.set_xlim(0, f["entities"].max() * 1.12)
    ax.grid(True, axis="x")
    save(fig, "funnel", "Three in four sessions that view a product never add one to the cart")


def opportunity_chart() -> None:
    o = read("opportunity_sizing").iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 2.5))
    bars = ax.barh(o["step"].map(label), o["extra_revenue"].clip(lower=0), height=0.45, color=BLUE)
    ax.bar_label(bars, ["No gap" if v <= 0 else f"£{v:,.0f}" for v in o["extra_revenue"]], padding=5)
    ax.set_xlabel("Extra revenue over the five months of data")
    ax.xaxis.set_major_formatter(lambda v, _: f"£{v / 1000:.0f}K")
    ax.set_xlim(0, o["extra_revenue"].max() * 1.15)
    ax.grid(True, axis="x")
    save(fig, "opportunity", "Revenue at stake if mobile matched desktop at one step")


def interval(ax, y, low, mid, high, colour=BLUE) -> None:
    ax.hlines(y, low, high, color=colour, linewidth=2)
    ax.plot(mid, y, "o", markersize=8, color=colour, markeredgecolor="white", markeredgewidth=1.5)


def channel_chart() -> None:
    c = read("channel_value").iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(7, 3))
    for y, r in c.iterrows():
        interval(ax, y, r["ci_low"], r["clv_60d"], r["ci_high"])
        ax.text(r["ci_high"] + 0.6, y, f"£{r['clv_60d']:.2f}", va="center")
    ax.set_yticks(range(len(c)), c["channel"].map(label))
    ax.set_ylim(-0.6, len(c) - 0.4)
    ax.set_xlabel("Revenue per user in the first 60 days, with 95% interval")
    ax.xaxis.set_major_formatter(lambda v, _: f"£{v:.0f}")
    ax.set_xlim(15, 47)
    ax.grid(True, axis="x")
    save(fig, "channel_value", "Referral and email are ahead of social, but not of each other")


def experiment_chart() -> None:
    e = read("experiment_calls").iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(7, 2.7))
    ax.axvline(0, color=MUTED, linewidth=1.2)
    for y, r in e.iterrows():
        interval(ax, y, r["ci_low"], r["abs_lift"], r["ci_high"])
        ax.text(0.0265, y, r["decision"], va="center", fontweight="bold")
    ax.set_yticks(range(len(e)), e["scenario"].map(label))
    ax.set_ylim(-0.6, len(e) - 0.4)
    ax.set_xlabel("Change in conversion, percentage points, with 95% interval")
    ax.xaxis.set_major_formatter(lambda v, _: f"{v * 100:+.1f}" if abs(v) > 1e-9 else "0")
    ax.set_xlim(-0.01, 0.034)
    ax.set_xticks([-0.01, 0, 0.01, 0.02])
    ax.grid(True, axis="x")
    save(fig, "experiments", "Two tests are significant. Only one should ship.")


def campaign_chart() -> None:
    c = read("churn_campaign")
    c = c[c["share_contacted"] <= 0.5]
    fig, ax = plt.subplots(figsize=(7, 3.3))
    for offset, (name, colour) in zip((-0.17, 0.17), [("highest churn risk", ORANGE), ("highest expected value", BLUE)]):
        g = c[c["ranked_by"] == name]
        xs = [i + offset for i in range(len(g))]
        bars = ax.bar(xs, g["net_value"], width=0.3, color=colour, label=f"Ranked by {name}")
        ax.bar_label(bars, [f"{'−' if v < 0 else '+'}£{abs(v):.0f}" for v in g["net_value"]], padding=3)
    ax.axhline(0, color=MUTED, linewidth=1.2)
    ax.set_xticks(range(3), ["Top 10%", "Top 20%", "Top 50%"])
    ax.set_ylabel("Net value of the campaign")
    ax.yaxis.set_major_formatter(lambda v, _: f"£{v:.0f}".replace("£-", "−£"))
    ax.set_ylim(-235, 70)
    ax.grid(True, axis="y")
    ax.legend(frameon=False, ncols=2, loc="lower left", bbox_to_anchor=(-0.01, 1.0), fontsize=9)
    save(fig, "campaign", "Contacting the riskiest customers loses money")


def retention_chart() -> None:
    r = read("retention")
    r = r[r["cohort_users"] >= 500]      # the last signup week holds a single day
    fig, ax = plt.subplots(figsize=(7, 3.2))
    x = pd.to_datetime(r["cohort_week"])
    for col, colour, name in [("d1_retention", BLUE, "Day 1"), ("d7_retention", ORANGE, "Day 7"),
                              ("d30_retention", "#00b894", "Day 30")]:
        ax.plot(x, r[col], color=colour, linewidth=2)
        ax.text(x.iloc[-1] + pd.Timedelta(days=2), r[col].iloc[-1], name, va="center")
    ax.set_ylabel("Share of users active on that day")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
    ax.set_ylim(0, 0.3)
    ax.grid(True, axis="y")
    save(fig, "retention", "Newer signup weeks do not stay longer than older ones")


def main() -> None:
    IMAGES_DIR.mkdir(exist_ok=True)
    for make in (funnel_chart, opportunity_chart, channel_chart, experiment_chart, campaign_chart, retention_chart):
        make()
    print(f"Charts written to {IMAGES_DIR}")


if __name__ == "__main__":
    main()
