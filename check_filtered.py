import duckdb

duckdb.sql("""
    SELECT type, count(*) AS n
    FROM 'data/filtered/*.parquet'
    GROUP BY 1 ORDER BY n DESC
""").show()

duckdb.sql("""
    SELECT repo, count(*) AS n
    FROM 'data/filtered/*.parquet'
    GROUP BY 1 ORDER BY n DESC LIMIT 10
""").show()

duckdb.sql("""
    SELECT count(DISTINCT repo) AS repos_with_events,
           count(*) FILTER (WHERE actor LIKE '%[bot]') AS bot_events,
           count(*) AS total
    FROM 'data/filtered/*.parquet'
""").show()