-- Engagement stickiness: DAU, WAU (last 7 days), MAU (last 28 days) and DAU/MAU per day.
WITH user_days AS (
    SELECT DISTINCT user_id, date(event_ts) AS d
    FROM events
),
calendar AS (
    SELECT DISTINCT d FROM user_days
),
rolling AS (
    SELECT
        c.d                                                                     AS activity_date,
        COUNT(DISTINCT CASE WHEN u.d = c.d THEN u.user_id END)                  AS dau,
        COUNT(DISTINCT CASE WHEN u.d > date(c.d, '-7 days') THEN u.user_id END) AS wau,
        COUNT(DISTINCT u.user_id)                                               AS mau
    FROM calendar c
    JOIN user_days u
      ON u.d > date(c.d, '-28 days') AND u.d <= c.d
    GROUP BY c.d
)
SELECT
    activity_date,
    dau,
    wau,
    mau,
    ROUND(1.0 * dau / mau, 4) AS dau_mau_ratio
FROM rolling
ORDER BY activity_date;
