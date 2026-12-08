import duckdb

output = duckdb.sql("""
COPY(   
        SELECT 
        DISTINCT * ,

        SPLIT_PART(browser_os, '|', 1) AS browser,
        SPLIT_PART(browser_os, '|', 2) AS os,
        
        TRIM(device_type) AS device_clean,
   
        CONCAT(browser_os, ' ', device_type) AS device_os,
        
        store_id,
        COALESCE(session_purchase_made, '0') AS purchase,
        FROM 'bronze.parquet',
    )
TO 'silver.parquet'(FORMAT PARQUET);
""")

import duckdb

duckdb.sql("""
    COPY (
        SELECT
            session_id,
            session_date,
            strftime(session_date, '%Y-%m') AS month,
            dayname(session_date)           AS weekday,
            customer_id,
            store_id,
            device_clean                    AS device,
            browser,
            os,
            browser || ' / ' || os          AS browser_os_label,
            purchase,
            CAST(purchase AS INTEGER)       AS purchase_flag,
            session_duration_minutes        AS duration_min,
            session_pages_visited           AS pages_visited,
            session_quality_score           AS quality_score,
            CASE
                WHEN session_duration_minutes < 20 THEN '1) <20 min'
                WHEN session_duration_minutes < 40 THEN '2) 20-39 min'
                WHEN session_duration_minutes < 60 THEN '3) 40-59 min'
                ELSE '4) 60+ min'
            END AS duration_bucket
        FROM 'silver.parquet'
    ) TO 'gold_sessions.parquet' (FORMAT PARQUET);
""")

duckdb.sql("""
    COPY (
        SELECT
            session_date,
            COUNT(*)                                   AS sessions,
            SUM(CAST(purchase AS INTEGER))             AS purchases,
            ROUND(100.0 * AVG(CAST(purchase AS INTEGER)), 2) AS conversion_rate_pct,
            ROUND(AVG(session_duration_minutes), 2)    AS avg_duration_min,
            ROUND(AVG(session_pages_visited), 2)       AS avg_pages,
            ROUND(AVG(session_quality_score), 3)       AS avg_quality
        FROM 'silver.parquet'
        GROUP BY session_date
        ORDER BY session_date
    ) TO 'gold_daily_kpis.parquet' (FORMAT PARQUET);
""")

duckdb.sql("""
    COPY (
        SELECT
            customer_id,
            COUNT(*)                                   AS sessions,
            SUM(CAST(purchase AS INTEGER))             AS purchases,
            ROUND(100.0 * AVG(CAST(purchase AS INTEGER)), 2) AS conversion_rate_pct,
            ROUND(SUM(session_duration_minutes), 0)    AS total_minutes,
            ROUND(AVG(session_quality_score), 3)       AS avg_quality,
            MIN(session_date)                          AS first_session,
            MAX(session_date)                          AS last_session
        FROM 'silver.parquet'
        GROUP BY customer_id
    ) TO 'gold_customer_summary.parquet' (FORMAT PARQUET);
""")
print("gold layer built")
