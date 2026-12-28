-- One row per user, for the Power BI model. Rates are calculated in DAX from these counts,
-- so totals and filtered views are always right.
SELECT
    u.user_id, u.signup_date, u.channel, u.device, u.country,
    CASE WHEN COUNT(o.order_id) >= 1 THEN 1 ELSE 0 END AS is_buyer,
    CASE WHEN COUNT(o.order_id) >= 2 THEN 1 ELSE 0 END AS is_repeat_buyer,
    ROUND(COALESCE(SUM(CASE WHEN julianday(date(o.order_ts)) - julianday(u.signup_date) < 60
                            THEN o.order_value END), 0), 2) AS revenue_60d
FROM users u
LEFT JOIN orders o USING (user_id)
GROUP BY u.user_id
ORDER BY u.user_id;
