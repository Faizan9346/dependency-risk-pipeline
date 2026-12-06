import duckdb, pathlib, requests, time
from datetime import date, timedelta

START = date(2024, 1, 15)
DAYS = 1                      # 7 days = 168 hourly files
RAW = pathlib.Path("data/raw")
OUT = pathlib.Path("data/filtered")
TYPES = ("PushEvent", "PullRequestEvent", "IssuesEvent", "ReleaseEvent")

RAW.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

con = duckdb.connect()
con.sql("SET TimeZone='UTC'")
con.sql("CREATE TABLE seed AS SELECT lower(repo) AS repo FROM read_csv_auto('seed_repos.csv')")


def download(stem):
    """Returns (path, None) on success or (None, reason) on failure."""
    out = RAW / f"{stem}.json.gz"
    tmp = out.with_suffix(".part")
    url = f"https://data.gharchive.org/{stem}.json.gz"
    for attempt in range(3):
        try:
            with requests.get(url, stream=True, timeout=60) as r:
                if r.status_code == 404:
                    return None, "missing at source (404)"
                r.raise_for_status()
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
            tmp.rename(out)
            return out, None
        except requests.RequestException as e:
            print(f"  retry {stem} ({attempt + 1}/3): {e}")
            time.sleep(5)
    return None, "download failed after 3 tries"


def filter_hour(raw, out):
    tmp = out.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    con.execute(f"""
        COPY (
            SELECT id, type, lower(repo.name) AS repo, actor.login AS actor,
                   created_at, payload
            FROM read_json('{raw.as_posix()}', format='newline_delimited', ignore_errors=true,
                 columns={{'id':'VARCHAR', 'type':'VARCHAR',
                           'actor':'STRUCT(login VARCHAR)',
                           'repo':'STRUCT(name VARCHAR)',
                           'payload':'JSON', 'created_at':'TIMESTAMPTZ'}})
            WHERE type IN {TYPES}
              AND lower(repo.name) IN (SELECT repo FROM seed)
        ) TO '{tmp.as_posix()}' (FORMAT parquet, COMPRESSION zstd)
    """)
    tmp.rename(out)
    return con.execute(f"SELECT count(*) FROM read_parquet('{out.as_posix()}')").fetchone()[0]


problems, skipped, done_rows, done_files = {}, 0, 0, 0
for d in range(DAYS):
    day = START + timedelta(days=d)
    for hour in range(24):
        stem = f"{day.isoformat()}-{hour}"
        out = OUT / f"{stem}.parquet"
        if out.exists():
            skipped += 1
            continue

        raw = RAW / f"{stem}.json.gz"
        if not raw.exists():
            raw, reason = download(stem)
            if raw is None:
                problems[stem] = reason
                print(f"PROBLEM {stem}: {reason}")
                continue

        n = filter_hour(raw, out)
        raw.unlink()                      # raw is rebuildable, so free the disk
        done_rows += n
        done_files += 1
        print(f"done {stem}: {n} rows")

print(f"\nfinished: {done_files} new files, {skipped} already done, {done_rows} new rows")
if problems:
    print("problems:", problems)
    print("run the script again to retry these")