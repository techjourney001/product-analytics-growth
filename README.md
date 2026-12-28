# Product Analytics & Customer Growth

**Where does an online shop lose sales, and which changes are worth making?**
From raw events to one set of metrics, and from metrics to decisions with a value and a level of certainty.

[![CI](https://github.com/techjourney001/product-analytics-growth/actions/workflows/ci.yml/badge.svg)](https://github.com/techjourney001/product-analytics-growth/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

![SQL](https://img.shields.io/badge/SQL-4479A1?style=for-the-badge&logo=sqlite&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)
![Power BI](https://img.shields.io/badge/Power_BI-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)
![pytest](https://img.shields.io/badge/pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)

> Inspired by my professional experience with large e-commerce companies.
> **All data is synthetic**: 10,000 users, 271,000 events and 6,900 orders, created by the code in this repository.

## The answer in one minute

| Decision | Recommendation | Evidence |
|---|---|---|
| Where to improve the shop | **Mobile product page first, mobile payment second** | Mobile converts at 5.5% against 9.3% on desktop. Matching desktop at one step is worth £60K or £43K over five months |
| Which test to ship | **The checkout redesign, and nothing else yet** | +1.5 points, in line with the plan. The free-shipping test is significant too, but it was too small to trust: repeat it |
| Which channel to grow | **Referral or email, up to about £13 per new user** | £39 and £38 of value in 60 days, against £23 for social. Referral and email cannot be told apart |
| Whom to contact before they leave | **Rank by expected value, not by risk** | Contacting the 10% with the highest risk loses £47. Ranking by value earns £34 from the same number of contacts |

## The business problem

A growing shop has plenty of charts and few decisions. Teams quote different numbers for the same metric, ship every test that
turns out "significant", and send offers to customers who were never going to buy. This project gives one definition for
each metric, then takes each finding one step further: how sure are we, and what is it worth?

## How it works

```mermaid
flowchart LR
    G[Events, users, orders] --> DB[(SQLite)]
    DB --> SQL[Metric layer<br/>SQL]
    SQL --> D[Decision layer<br/>value and certainty]
    DB --> CH[Churn model<br/>scikit-learn]
    EX[A/B tests<br/>SciPy] --> D
    CH --> D
    SQL --> PBI[Power BI report]
    D --> PBI
```

### 1. Where sales are lost

![Purchase funnel](images/funnel.png)

The largest drop is not always the best place to start. Mobile and desktop move from cart to checkout at the same rate, so
work on that step would not close the gap. The other two steps would:

![Revenue at stake by funnel step](images/opportunity.png)

The mobile gap is 3.9 points, with a 95% interval of 3.5 to 4.2. The interval is based on users, not sessions, because one
person's sessions are alike and counting them as independent would make the result look more certain than it is.

### 2. Which tests to believe

![A/B test decisions](images/experiments.png)

Each test was planned to detect a change of 1.5 points. The free-shipping result is significant at +1.2, but repeating that
test 20,000 times shows the problem: with its true effect of +0.5 it wins only 16% of the time, and when it wins, it shows
**2.6 times** the real effect. The rule is written in [code](src/decisions.py): ship only when the traffic split is sound,
the result is significant and its size fits the plan.

### 3. What a new customer is worth

![60-day value by channel](images/channel_value.png)

At a 35% margin, a referral user may cost up to £13.63 and a social user up to £7.89 before the first 60 days lose money. Whether to
move budget depends on the real cost per user, which this data does not hold.

### 4. Whom to contact

![Campaign value by ranking](images/campaign.png)

The churn model finds leavers well: AUC 0.77, and the riskiest 10% leave 1.6 times as often as average. But those
customers hardly spend, so saving them earns less than the contact costs. The same model earns money when risk is combined with
spending. The result needs a save rate above about 6%, so test the offer on a small group first.

### Retention

![Retention by signup week](images/retention.png)

Day 1, 7 and 30 retention are 22%, 17% and 7%, and they are not improving from one signup week to the next.

## Can the numbers be trusted?

- **One definition per metric.** 23 metrics are [defined](docs/metrics.md) and calculated once, in SQL.
- **28 automated tests** compare SQL results with the source orders, check the statistics against hand calculations and make sure
  the churn model never sees the future.
- **Same results every time.** CI runs the whole analysis again and compares it with the [published files](output).
- **The churn campaign is measured on customers the model never saw.**

## Power BI report

![Overview page](images/report_overview.png)

![Funnel and channels page](images/report_funnel.png)

![Decisions page](images/report_decisions.png)

The report sits on a star schema (two fact tables, three dimensions). Every rate is a DAX measure calculated from counts, so
totals and filtered views are right: a rate is never added up or averaged. It is saved as a [Power BI project](powerbi), so the model
and DAX are text files that can be reviewed in a pull request.

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS and Linux: source .venv/bin/activate
pip install -r requirements.txt

python -m src.run_pipeline      # data, metrics, model, decisions and charts
pytest
```

To open the report, run the pipeline, open `powerbi/product_analytics.pbip` in Power BI Desktop, set the `DataFolder` parameter to
your `output\` folder (with a final `\`) and select **Refresh**. `refresh.bat` runs the pipeline from Windows Task Scheduler.

## Design choices and limits

| Choice | Why | Limit |
|---|---|---|
| Decision layer apart from metrics | Metrics are facts, decisions need assumptions. Each assumption is a named constant in [one file](src/decisions.py) | 35% margin, £0.50 per contact and a 10% save rate are assumptions. Replace them with real figures |
| Retention on an exact day | Strict and easy to compare between signup weeks | Lower than "active on day 7 or later" |
| 60-day customer value | Every user has at least 60 days of data, so early and late signups are compared fairly | Leaves out later purchases |
| SQLite | No server to set up | Date functions need small changes on a cloud warehouse |
| Synthetic data | Can be shared, and the true effects are known | Figures show the method, not a real shop |

## Project structure

```
sql/        metric layer and Power BI facts
src/        data generator, A/B tests, churn model, decision layer, charts
powerbi/    report and semantic model as text files
docs/       metric definitions and data dictionary
output/     results used in this page
tests/      28 tests
```
