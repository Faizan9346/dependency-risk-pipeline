import duckdb

duckdb.sql("""
    SELECT type, count(*) AS n
    FROM read_json_auto('data/raw/sample.json.gz', ignore_errors=true)
    GROUP BY 1
    ORDER BY n DESC
""").show()