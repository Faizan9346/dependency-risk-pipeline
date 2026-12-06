import duckdb

con = duckdb.connect("data/warehouse.duckdb", read_only=True)

con.sql("""
    SELECT repo, total_events, commits_total, contributors,
           round(top1_share, 2) AS top1, round(top2_share, 2) AS top2
    FROM repo_activity
    ORDER BY commits_total DESC
    LIMIT 15
""").show()

con.sql("""
    SELECT
        count(*)                                  AS repos,
        count(*) FILTER (WHERE total_events > 0)  AS repos_with_events,
        count(*) FILTER (WHERE commits_total > 0) AS repos_with_commits
    FROM repo_activity
""").show()
