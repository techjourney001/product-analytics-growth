# Product Analytics & Customer Growth

> **Personal project.** An end-to-end product analytics project on a simulated e-commerce product: metric definitions, conversion funnels, retention cohorts, RFM segmentation, A/B test analysis and a churn prediction model, presented in a six-page Power BI report. All data is synthetic.

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-003B57?logo=sqlite&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?logo=scikitlearn&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-F2C811?logo=powerbi&logoColor=black)

## Business Questions

1. Where do users drop out of the path to purchase, and does it differ by device or channel?
2. How well do new users stick around after day 1, day 7 and day 30?
3. Which acquisition channels bring the most valuable customers?
4. Which customers are most valuable, and which are at risk of being lost?
5. Did a product change actually work, or was the result noise?
6. Which active users are likely to churn next month?

## Architecture

```mermaid
flowchart LR
    G[Synthetic data generator<br/>10k users, 270k events] --> DB[(SQLite)]
    DB --> SQL[SQL metric layer<br/>7 queries]
    SQL --> O[output/*.csv]
    G --> CH[Churn model<br/>scikit-learn]
    EX[A/B test analysis<br/>SciPy] --> O
    CH --> O
    O --> PBI[Power BI report<br/>6 pages]
```

The whole pipeline runs with one command and finishes in about 15 seconds.

## What's Inside

| Area | Method | Code |
|---|---|---|
| **Product metrics** | 23 metrics: DAU/WAU/MAU, stickiness, conversion, revenue, AOV, repeat purchase, 60-day CLV and more ([definitions](docs/metrics.md)) | `sql/daily_metrics.sql`, `sql/stickiness.sql`, `sql/channel_performance.sql` |
| **Funnels** | 3 funnels: session purchase funnel, search funnel, 7-day new-user activation; split by device and channel | `sql/funnels.sql`, `sql/funnel_by_segment.sql` |
| **Retention** | D1/D7/D30 retention by weekly signup cohort | `sql/retention.sql` |
| **Segmentation** | RFM scoring into 4 segments: Champions, At Risk, Promising, Hibernating | `sql/rfm.sql` |
| **Experimentation** | Sample-size planning, confidence intervals, two-proportion z-test, sample ratio mismatch check | `src/experiments.py` |
| **Churn model** | Logistic regression vs gradient boosting, 5-fold CV, holdout evaluation, leakage checks | `src/churn.py` |
| **Report** | 6 Power BI pages with scheduled data refresh | `powerbi/` |

## Key Findings

All figures come from `output/summary.json` and the CSV files in `output/`.

| Question | Finding |
|---|---|
| Where do users drop out? | **View → cart** is the biggest loss: 75% of sessions that view a product never add to cart. Overall, 7.0% of sessions end in a purchase. |
| Does device matter? | Mobile sessions convert at **5.5%** vs **9.3%** on desktop, **42% lower**. The gap appears at add to cart and checkout completion. |
| Which channel is most valuable? | **Referral** (£38.93) and **email** (£38.12) users bring the most 60-day value; **social** users the least (£22.54). |
| Do new users stick? | D1 retention **22.5%**, D7 **17.2%**, D30 **7.4%**. 19.4% of new users buy within their first week. |
| Who are the customers? | Of 4,253 buyers: 1,014 Champions, 583 At Risk, 1,112 Promising, 1,544 Hibernating. |
| Can churn be predicted? | Logistic regression reaches **AUC 0.77** on holdout; the top 10% riskiest users churn at **1.6x** the average rate. |

### Purchase Funnel

<img src="images/funnel.png" alt="Purchase funnel" width="600">

### Conversion by Device

<img src="images/device_conversion.png" alt="Device conversion" width="400">

### Retention by Cohort

<img src="images/retention.png" alt="Retention" width="600">

### Value by Channel

<img src="images/channel_clv.png" alt="Channel CLV" width="500">

### Churn Drivers

<img src="images/churn_features.png" alt="Churn features" width="500">

The strongest churn signals are how many days a user was active in the last 30 days and how consistently they've been active since signing up.

### Recommendations

1. **Fix the view-to-cart step first, especially on mobile.** It's the largest drop-off, and mobile is worst. Test clearer add-to-cart buttons and simpler product pages on mobile.
2. **Shift acquisition spend towards referral and email.** They bring users worth about 70% more in their first 60 days than social.
3. **Target "At Risk" customers with win-back campaigns.** They have spent well before but haven't ordered recently.
4. **Use the churn score to prioritise retention outreach** to the top-risk decile, where churn is 1.6x the average.

## Churn Model

- **Population:** users active in the 30 days before the cutoff date (1 Oct 2026).
- **Label:** churned = no activity in the following 30 days.
- **Features:** recency, activity frequency, engagement depth, purchase history, tenure, channel and device, all built only from data before the cutoff.
- **Model selection:** logistic regression and gradient boosting compared by 5-fold cross-validated AUC on the training set; the better model is scored once on a 25% holdout.
- **Leakage checks:**
  1. All feature events happen before the cutoff (tested automatically).
  2. The label window starts at the cutoff and never overlaps the features.
  3. Any single feature with AUC above 0.95 on its own is flagged.

## A/B Testing

Three simulated scenarios with known true effects show how the analysis behaves:

| Scenario | True effect | What it shows |
|---|---|---|
| `checkout_redesign` | +1.5pp | A correctly sized test detects a real effect |
| `recommendation_widget` | none | No effect, correctly not significant |
| `free_shipping_banner` | +0.5pp | The test was sized for 1.5pp, so it is underpowered; even when it comes out significant, the measured lift overstates the true effect |

Because the data is simulated, these results show the method, not real product findings.

## Power BI Report

Six pages: Overview, Funnels, Retention, Segments & Channels, Experiments and Churn. The report file is in `powerbi/`.

### Overview
![Overview](images/01_overview.png)

### Funnels
![Funnels](images/02_funnels.png)

### Retention
![Retention](images/03_retention.png)

### Segments & Channels
![Segments and channels](images/04_segments_channels.png)

### Experiments
![Experiments](images/05_experiments.png)

### Churn
![Churn](images/06_churn.png)

## Project Structure

```
.
├── data/raw/              # Synthetic users, events and orders (CSV)
├── docs/
│   ├── data_dictionary.md # Tables, columns and built-in behaviour patterns
│   └── metrics.md         # Definitions of all 23 metrics
├── src/
│   ├── generate_data.py   # Synthetic data generator
│   ├── database.py        # Loads CSVs into SQLite, runs SQL files
│   ├── experiments.py     # A/B test analysis
│   ├── churn.py           # Churn features, model and leakage checks
│   ├── make_charts.py     # README charts
│   └── run_pipeline.py    # Runs everything, writes output/
├── sql/                   # Metric layer (7 queries)
├── tests/                 # 15 automated tests
├── output/                # Power BI-ready CSV files and summary.json
├── images/                # Charts and dashboard screenshots
├── powerbi/               # Power BI report (.pbix)
└── refresh.bat            # Scheduled refresh entry point (Windows)
```

## How to Run

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt

pytest                          # run tests
python -m src.run_pipeline      # generate data and run the full analysis
```

Then open `powerbi/product_analytics.pbix` and click **Refresh**.

## Troubleshooting (Windows)

| Problem | Fix |
|---|---|
| `python` is not recognised | Use `py` instead, e.g. `py -m venv .venv` |
| `.venv\Scripts\activate` fails with "running scripts is disabled" | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again |
| Tests are slow | Normal on some machines; the full suite can take 1–2 minutes |

## Limitations

- The data is synthetic, generated with known behaviour patterns, so findings show the analysis approach rather than real customer behaviour.
- SQL runs on SQLite for easy local setup; the queries use standard SQL and window functions and would port to a cloud warehouse with minor date-function changes.
- Scheduled refresh reruns the pipeline locally on a timer; it doesn't use a production data source.

## What I Learned

- **Summing rates gives nonsense.** My first retention cards showed over 300%, because Power BI summed daily retention rates across 14 cohorts. Rates need a weighted average, so I wrote DAX measures that weight each cohort by its size.
- **Conditional formatting depends on the aggregation.** Changing a column from Sum to "Don't summarize" silently removed its colour rules, so I learned to set the aggregation first and format second.
- **An underpowered test can still look like a win.** The free shipping test came out significant, but its measured lift (1.2pp) was more than double the true effect (0.5pp). A "win" from an underpowered test should be retested, not shipped straight away.
