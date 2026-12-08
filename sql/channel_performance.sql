-- Acquisition channel performance: conversion, repeat purchase, revenue and 60-day customer value.
-- 60-day CLV only counts revenue in each user's first 60 days, so users who signed up
-- on different dates are compared fairly (every user has at least 60 days of data).
WITH user_orders AS (
    SELECT
        o.user_id,
        COUNT(*)            AS orders,
        SUM(o.order_value)  AS revenue,
        SUM(CASE WHEN julianday(date(o.order_ts)) - julianday(u.signup_date) < 60
                 THEN o.order_value ELSE 0 END) AS revenue_60d
    FROM orders o
    JOIN users u USING (user_id)
    GROUP BY o.user_id
),
user_sessions AS (
    SELECT user_id, COUNT(DISTINCT session_id) AS sessions
    FROM events
    GROUP BY user_id
)
SELECT
    u.channel,
    COUNT(*)                                                            AS users,
    SUM(CASE WHEN o.orders > 0 THEN 1 ELSE 0 END)                       AS buyers,
    ROUND(AVG(CASE WHEN o.orders > 0 THEN 1.0 ELSE 0 END), 4)           AS buyer_conversion_rate,
    ROUND(1.0 * SUM(CASE WHEN o.orders >= 2 THEN 1 ELSE 0 END)
              / SUM(CASE WHEN o.orders > 0 THEN 1 ELSE 0 END), 4)       AS repeat_purchase_rate,
    ROUND(AVG(s.sessions), 2)                                           AS sessions_per_user,
    ROUND(SUM(COALESCE(o.revenue, 0)), 2)                               AS revenue,
    ROUND(SUM(o.revenue) / SUM(o.orders), 2)                            AS avg_order_value,
    ROUND(SUM(COALESCE(o.revenue_60d, 0)) / COUNT(*), 2)                AS clv_60d
FROM users u
LEFT JOIN user_orders   o USING (user_id)
LEFT JOIN user_sessions s USING (user_id)
GROUP BY u.channel
ORDER BY clv_60d DESC;
