# Metric Definitions

23 product metrics, each defined once in SQL so every report uses the same logic.

## Engagement

| # | Metric | Definition | Source |
|---|---|---|---|
| 1 | New users | Users who signed up on the day | `daily_metrics.sql` |
| 2 | DAU | Distinct users with any event on the day | `daily_metrics.sql`, `stickiness.sql` |
| 3 | WAU | Distinct users active in the last 7 days | `stickiness.sql` |
| 4 | MAU | Distinct users active in the last 28 days | `stickiness.sql` |
| 5 | Stickiness | DAU ÷ MAU | `stickiness.sql` |
| 6 | Sessions | Distinct sessions started | `daily_metrics.sql` |
| 7 | Sessions per active user | Sessions ÷ DAU | `daily_metrics.sql` |
| 8 | Sessions per user | Average lifetime sessions per user, by channel | `channel_performance.sql` |

## Conversion

| # | Metric | Definition | Source |
|---|---|---|---|
| 9 | Session conversion rate | Sessions with a purchase ÷ all sessions | `daily_metrics.sql`, `funnel_by_segment.sql` |
| 10 | Product view rate | Sessions with a product view ÷ all sessions | `funnel_by_segment.sql` |
| 11 | View-to-cart rate | Sessions with add to cart ÷ sessions with a product view | `funnel_by_segment.sql` |
| 12 | Cart-to-checkout rate | Sessions with checkout ÷ sessions with add to cart | `funnel_by_segment.sql` |
| 13 | Checkout-to-purchase rate | Sessions with a purchase ÷ sessions with checkout | `funnel_by_segment.sql` |
| 14 | Buyer conversion rate | Users with at least one order ÷ all users | `channel_performance.sql` |

## Revenue and Value

| # | Metric | Definition | Source |
|---|---|---|---|
| 15 | Orders | Number of orders | `daily_metrics.sql` |
| 16 | Buyers | Distinct users who placed an order | `daily_metrics.sql` |
| 17 | Revenue | Sum of order value | `daily_metrics.sql` |
| 18 | Average order value | Revenue ÷ orders | `daily_metrics.sql` |
| 19 | Repeat purchase rate | Buyers with 2+ orders ÷ all buyers | `channel_performance.sql` |
| 20 | 60-day CLV | Revenue in each user's first 60 days ÷ users; comparable across signup dates | `channel_performance.sql` |

## Retention

| # | Metric | Definition | Source |
|---|---|---|---|
| 21 | D1 retention | Share of a signup cohort active exactly 1 day after signup | `retention.sql` |
| 22 | D7 retention | Share active exactly 7 days after signup | `retention.sql` |
| 23 | D30 retention | Share active exactly 30 days after signup | `retention.sql` |

## Design Choices

- **Fixed-day retention** (active on exactly day N) is strict but easy to compare across cohorts. A looser alternative is "active on day N or later".
- **60-day CLV** rather than total revenue, because users who signed up in June have had more time to spend than users who signed up in August.
- **28-day MAU** rather than calendar month, so it covers exactly four of each weekday.
