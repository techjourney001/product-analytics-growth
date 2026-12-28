-- Sessions and funnel steps per day, channel and device, for the Power BI model.
WITH session_steps AS (
    SELECT session_id, user_id, MIN(date(event_ts)) AS date,
           MAX(event_type = 'product_view')   AS viewed,
           MAX(event_type = 'add_to_cart')    AS carted,
           MAX(event_type = 'checkout_start') AS checked_out,
           MAX(event_type = 'purchase')       AS purchased
    FROM events GROUP BY session_id, user_id
)
SELECT s.date, u.channel, u.device, COUNT(*) AS sessions, SUM(s.viewed) AS views, SUM(s.carted) AS carts,
       SUM(s.checked_out) AS checkouts, SUM(s.purchased) AS purchases, ROUND(COALESCE(SUM(o.order_value), 0), 2) AS revenue
FROM session_steps s
JOIN users u USING (user_id)
LEFT JOIN orders o USING (session_id)
GROUP BY s.date, u.channel, u.device
ORDER BY s.date, u.channel, u.device;
