# Data Dictionary

All data is synthetic, created by `src/generate_data.py` with a fixed random seed (42), so every run produces the same dataset.

| Dataset | Rows | Period |
|---|---|---|
| `data/raw/users.csv` | 10,000 | Signups 1 Jun – 31 Aug 2026 |
| `data/raw/events.csv` | 271,088 | Activity 1 Jun – 31 Oct 2026 |
| `data/raw/orders.csv` | 6,929 | Orders 1 Jun – 31 Oct 2026 |

## users

| Column | Type | Description |
|---|---|---|
| `user_id` | integer | Unique user identifier |
| `signup_date` | date | Date the user signed up |
| `channel` | text | Acquisition channel: organic, paid_search, social, email, referral |
| `device` | text | Main device: mobile or desktop |
| `country` | text | UK, IE, FR, DE or NL |

## events

| Column | Type | Description |
|---|---|---|
| `event_id` | integer | Unique event identifier |
| `user_id` | integer | User who triggered the event |
| `session_id` | integer | Session the event belongs to |
| `event_type` | text | session_start, search, product_view, add_to_cart, checkout_start, purchase |
| `event_ts` | timestamp | When the event happened |

Within a session, events always follow the funnel order: session_start → (search) → product_view → add_to_cart → checkout_start → purchase.

## orders

| Column | Type | Description |
|---|---|---|
| `order_id` | integer | Unique order identifier |
| `user_id` | integer | Buyer |
| `session_id` | integer | Session in which the purchase happened |
| `order_value` | decimal | Order value in £ |
| `order_ts` | timestamp | When the order was placed |

## Built-in Behaviour Patterns

The generator deliberately includes these patterns, so the analysis has real signals to find:

| Pattern | How it's simulated |
|---|---|
| Activity decays over time | Each user's daily chance of being active falls at their own random rate |
| Channels differ in engagement | Referral and email users are the most engaged; social users the least |
| Mobile friction | Mobile users are less likely to add to cart (22% vs 30%) and to complete checkout (55% vs 70%) |
| Search helps discovery | Sessions with a search are more likely to view a product (90% vs 70%) |
| Order values vary | Order values follow a log-normal distribution centred around £45 |
