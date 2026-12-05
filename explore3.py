import duckdb

duckdb.sql("""
    SELECT
        payload.size AS size,
        len(payload.commits) AS commits_listed,
        payload.commits[1].author.name AS first_author
    FROM read_json_auto('data/raw/sample.json.gz', ignore_errors=true)
    WHERE type = 'PushEvent'
    LIMIT 10
""").show()