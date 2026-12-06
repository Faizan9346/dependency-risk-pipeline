import duckdb

duckdb.sql("""
    SELECT min(created_at) AS first_event,
           max(created_at) AS last_event,
           count(*) AS events,
           count(DISTINCT repo) AS repos,
           count(DISTINCT date_trunc('hour', created_at)) AS hours_with_data
    FROM 'data/filtered/*.parquet'
""").show()
