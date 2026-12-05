import duckdb

duckdb.sql("""
    SELECT type, repo.name AS repo, actor.login AS actor, created_at
    FROM read_json_auto('data/raw/sample.json.gz', ignore_errors=true)
    WHERE type = 'PushEvent'
    LIMIT 10
""").show()