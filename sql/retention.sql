-- D1, D7 and D30 retention by weekly signup cohort (cohort week starts on Monday).
-- A user counts as retained on day N if they were active exactly N days after signing up.
WITH activity AS (
    SELECT DISTINCT
        e.user_id,
        CAST(julianday(date(e.event_ts)) - julianday(u.signup_date) AS INTEGER) AS day_n
    FROM events e
    JOIN users u USING (user_id)
),
user_flags AS (
    SELECT
        u.user_id,
        u.signup_date,
        MAX(a.day_n = 1)  AS d1,
        MAX(a.day_n = 7)  AS d7,
        MAX(a.day_n = 30) AS d30
    FROM users u
    LEFT JOIN activity a USING (user_id)
    GROUP BY u.user_id, u.signup_date
)
SELECT
    date(signup_date, '-6 days', 'weekday 1') AS cohort_week,
    COUNT(*)                                  AS cohort_users,
    ROUND(AVG(d1), 4)                         AS d1_retention,
    ROUND(AVG(d7), 4)                         AS d7_retention,
    ROUND(AVG(d30), 4)                        AS d30_retention
FROM user_flags
GROUP BY 1
ORDER BY 1;
