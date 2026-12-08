-- Three conversion funnels in one long table: funnel_name, step_order, step_name, entities.
--   purchase_funnel      session level: session -> product view -> cart -> checkout -> purchase
--   search_funnel        session level, sessions that searched: search -> product view -> cart
--   new_user_activation  user level, first 7 days after signup: signup -> view -> cart -> purchase
WITH session_steps AS (
    SELECT
        session_id,
        MAX(event_type = 'session_start')  AS s_start,
        MAX(event_type = 'search')         AS s_search,
        MAX(event_type = 'product_view')   AS s_view,
        MAX(event_type = 'add_to_cart')    AS s_cart,
        MAX(event_type = 'checkout_start') AS s_checkout,
        MAX(event_type = 'purchase')       AS s_purchase
    FROM events
    GROUP BY session_id
),
first_week AS (
    SELECT
        u.user_id,
        MAX(CASE WHEN e.event_type = 'product_view' THEN 1 ELSE 0 END) AS viewed,
        MAX(CASE WHEN e.event_type = 'add_to_cart'  THEN 1 ELSE 0 END) AS carted,
        MAX(CASE WHEN e.event_type = 'purchase'     THEN 1 ELSE 0 END) AS purchased
    FROM users u
    LEFT JOIN events e
      ON e.user_id = u.user_id
     AND julianday(e.event_ts) < julianday(u.signup_date) + 7
    GROUP BY u.user_id
)
SELECT 'purchase_funnel' AS funnel_name, 1 AS step_order, 'session_start' AS step_name, SUM(s_start) AS entities FROM session_steps
UNION ALL SELECT 'purchase_funnel', 2, 'product_view',   SUM(s_view)     FROM session_steps
UNION ALL SELECT 'purchase_funnel', 3, 'add_to_cart',    SUM(s_cart)     FROM session_steps
UNION ALL SELECT 'purchase_funnel', 4, 'checkout_start', SUM(s_checkout) FROM session_steps
UNION ALL SELECT 'purchase_funnel', 5, 'purchase',       SUM(s_purchase) FROM session_steps
UNION ALL SELECT 'search_funnel',   1, 'search',         SUM(s_search)            FROM session_steps
UNION ALL SELECT 'search_funnel',   2, 'product_view',   SUM(s_search * s_view)   FROM session_steps
UNION ALL SELECT 'search_funnel',   3, 'add_to_cart',    SUM(s_search * s_cart)   FROM session_steps
UNION ALL SELECT 'new_user_activation', 1, 'signed_up',          COUNT(*)       FROM first_week
UNION ALL SELECT 'new_user_activation', 2, 'viewed_product_7d',  SUM(viewed)    FROM first_week
UNION ALL SELECT 'new_user_activation', 3, 'added_to_cart_7d',   SUM(carted)    FROM first_week
UNION ALL SELECT 'new_user_activation', 4, 'purchased_7d',       SUM(purchased) FROM first_week;
