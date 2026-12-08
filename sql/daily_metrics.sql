-- Daily product metrics: new users, active users, sessions, conversion and revenue.
WITH daily_events AS (
    SELECT
        date(event_ts)                                                          AS activity_date,
        COUNT(DISTINCT user_id)                                                 AS active_users,
        COUNT(DISTINCT CASE WHEN event_type = 'session_start' THEN session_id END) AS sessions,
        COUNT(DISTINCT CASE WHEN event_type = 'purchase' THEN session_id END)      AS converting_sessions
    FROM events
    GROUP BY 1
),
daily_orders AS (
    SELECT
        date(order_ts)          AS activity_date,
        COUNT(*)                AS orders,
        COUNT(DISTINCT user_id) AS buyers,
        SUM(order_value)        AS revenue
    FROM orders
    GROUP BY 1
),
daily_signups AS (
    SELECT signup_date AS activity_date, COUNT(*) AS new_users
    FROM users
    GROUP BY 1
)
SELECT
    e.activity_date,
    COALESCE(s.new_users, 0)                                AS new_users,
    e.active_users,
    e.sessions,
    ROUND(1.0 * e.sessions / e.active_users, 3)             AS sessions_per_active_user,
    ROUND(1.0 * e.converting_sessions / e.sessions, 4)      AS session_conversion_rate,
    COALESCE(o.orders, 0)                                   AS orders,
    COALESCE(o.buyers, 0)                                   AS buyers,
    ROUND(COALESCE(o.revenue, 0), 2)                        AS revenue,
    ROUND(o.revenue / o.orders, 2)                          AS avg_order_value
FROM daily_events e
LEFT JOIN daily_orders  o USING (activity_date)
LEFT JOIN daily_signups s USING (activity_date)
ORDER BY e.activity_date;
