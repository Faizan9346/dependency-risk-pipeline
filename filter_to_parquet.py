import duckdb, pathlib

RAW = pathlib.Path("data/raw")
OUT = pathlib.Path("data/filtered")
OUT.mkdir(parents=True, exist_ok=True)

TYPES = ("PushEvent", "PullRequestEvent", "IssuesEvent", "ReleaseEvent")

con = duckdb.connect()
con.sql("SET TimeZone='UTC'")
con.sql("CREATE TABLE seed AS SELECT lower(repo) AS repo FROM read_csv_auto('seed_repos.csv')")
print("seed repos:", con.execute("SELECT count(*) FROM seed").fetchone()[0])

raw_mb = out_mb = total_rows = 0
for f in sorted(RAW.glob("*.json.gz")):
    out = OUT / f.name.replace(".json.gz", ".parquet")
    if out.exists():
        print("skip", out.name)
        continue
    tmp = out.with_suffix(".tmp")
    con.execute(f"""
        COPY (
            SELECT id, type, lower(repo.name) AS repo, actor.login AS actor,
                   created_at, payload
            FROM read_json('{f.as_posix()}', format='newline_delimited', ignore_errors=true,
                 columns={{'id':'VARCHAR', 'type':'VARCHAR',
                           'actor':'STRUCT(login VARCHAR)',
                           'repo':'STRUCT(name VARCHAR)',
                           'payload':'JSON', 'created_at':'TIMESTAMPTZ'}})
            WHERE type IN {TYPES}
              AND lower(repo.name) IN (SELECT repo FROM seed)
        ) TO '{tmp.as_posix()}' (FORMAT parquet, COMPRESSION zstd)
    """)
    tmp.rename(out)
    n = con.execute(f"SELECT count(*) FROM read_parquet('{out.as_posix()}')").fetchone()[0]
    raw_mb += f.stat().st_size / 1e6
    out_mb += out.stat().st_size / 1e6
    total_rows += n
    print(f"done {out.name}: {n} rows kept")

print(f"raw {raw_mb:.0f} MB -> parquet {out_mb:.1f} MB, {total_rows} rows")