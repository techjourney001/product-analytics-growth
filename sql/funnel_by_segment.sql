-- Purchase funnel step rates split by device and acquisition channel (session level).
WITH session_steps AS (
    SELECT
        session_id,
        user_id,
        MAX(event_type = 'product_view')   AS s_view,
        MAX(event_type = 'add_to_cart')    AS s_cart,
        MAX(event_type = 'checkout_start') AS s_checkout,
        MAX(event_type = 'purchase')       AS s_purchase
    FROM events
    GROUP BY session_id, user_id
)
SELECT
    u.device,
    u.channel,
    COUNT(*)                                            AS sessions,
    ROUND(AVG(s.s_view), 4)                             AS view_rate,
    ROUND(1.0 * SUM(s.s_cart) / SUM(s.s_view), 4)       AS view_to_cart_rate,
    ROUND(1.0 * SUM(s.s_checkout) / SUM(s.s_cart), 4)   AS cart_to_checkout_rate,
    ROUND(1.0 * SUM(s.s_purchase) / SUM(s.s_checkout), 4) AS checkout_to_purchase_rate,
    ROUND(AVG(s.s_purchase), 4)                         AS session_conversion_rate
FROM session_steps s
JOIN users u USING (user_id)
GROUP BY u.device, u.channel
ORDER BY u.device, u.channel;
