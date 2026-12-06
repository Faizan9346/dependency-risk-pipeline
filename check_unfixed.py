import duckdb

con = duckdb.connect("data/warehouse.duckdb", read_only=True)

con.sql("""
    WITH as_of AS (SELECT max(created_at)::date AS d FROM stg_events)
    SELECT
        s.repo,
        count(*) FILTER (WHERE v.published_at::date <= d)                              AS vulns_total,
        count(*) FILTER (WHERE v.published_at::date <= d
                           AND v.published_at::date > d - 365)                         AS last_365d,
        count(*) FILTER (WHERE v.published_at::date <= d AND NOT v.has_fix_listed)     AS no_fix_listed,
        count(*) FILTER (WHERE v.published_at::date <= d
                           AND v.severity IN ('HIGH', 'CRITICAL'))                     AS high_critical
    FROM stg_osv_vulns v
    JOIN stg_seed_repos s USING (package)
    CROSS JOIN as_of
    GROUP BY s.repo
    ORDER BY last_365d DESC
    LIMIT 15
""").show(max_width=200)

con.sql("""
    SELECT
        count(*) FILTER (WHERE NOT has_fix_listed) AS vulns_without_fix,
        count(*)                                   AS vulns_all,
        round(100.0 * count(*) FILTER (WHERE NOT has_fix_listed) / count(*), 1) AS pct_without_fix
    FROM stg_osv_vulns
""").show()

con.sql("""
    SELECT min(created_at)::date AS first_day, max(created_at)::date AS last_day,
           (max(created_at)::date - min(created_at)::date) + 1 AS window_days
    FROM stg_events
""").show()
