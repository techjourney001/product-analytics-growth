-- RFM segmentation of every buyer, as of the analysis date 2026-11-01 (the day after the data ends).
--   Recency score:   quartile of days since last order (4 = most recent)
--   Frequency score: fixed buckets of order count (1 order = 1, 2 = 2, 3-4 = 3, 5+ = 4)
--   Monetary score:  quartile of total spend (4 = highest)
-- Segments combine recency with value (frequency + monetary):
--   Champions   recent and high value
--   At Risk     high value but not recent
--   Promising   recent but low value so far
--   Hibernating neither recent nor high value
WITH buyer AS (
    SELECT
        user_id,
        CAST(julianday('2026-11-01') - julianday(MAX(date(order_ts))) AS INTEGER) AS recency_days,
        COUNT(*)                     AS frequency,
        ROUND(SUM(order_value), 2)   AS monetary
    FROM orders
    GROUP BY user_id
),
scored AS (
    SELECT
        *,
        NTILE(4) OVER (ORDER BY recency_days DESC, user_id) AS r_score,
        CASE WHEN frequency >= 5 THEN 4
             WHEN frequency >= 3 THEN 3
             WHEN frequency = 2  THEN 2
             ELSE 1 END                                     AS f_score,
        NTILE(4) OVER (ORDER BY monetary, user_id)          AS m_score
    FROM buyer
)
SELECT
    *,
    CASE
        WHEN r_score >= 3 AND f_score + m_score >= 5 THEN 'Champions'
        WHEN r_score <= 2 AND f_score + m_score >= 5 THEN 'At Risk'
        WHEN r_score >= 3                            THEN 'Promising'
        ELSE 'Hibernating'
    END AS segment
FROM scored
ORDER BY user_id;
