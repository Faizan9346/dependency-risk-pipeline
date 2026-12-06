"""Build a tiny, deterministic fixture so CI can run `dbt build` without the real data.

The real data (GH Archive + OSV) is large and not stored in git. This script writes a
small stand-in into data/filtered and data/osv, using the first repos in seed_repos.csv.
It covers the cases the models must handle: bots, a commit repeated across pushes,
enough commits for a bus-factor share, a 3-day window, an unfixed vulnerability,
a withdrawn one, a package with no vulnerabilities, and packages never fetched.
"""
import csv, json, os, pathlib, sys
import duckdb

# Safety: this writes FAKE files into data/. Run locally it would overwrite real data.
if os.environ.get("CI") != "true":
    sys.exit("Refusing to run outside CI: it writes fake data into data/ and could "
             "overwrite your real files.")

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILTERED = ROOT / "data" / "filtered"
OSV = ROOT / "data" / "osv"
FILTERED.mkdir(parents=True, exist_ok=True)
OSV.mkdir(parents=True, exist_ok=True)

with open(ROOT / "seed_repos.csv", newline="") as f:
    seed = list(csv.DictReader(f))[:4]
(pkg_a, repo_a), (pkg_b, repo_b), (pkg_c, repo_c), _ = [(r["package"].lower(), r["repo"].lower()) for r in seed]

events, n = [], 0


def add(day, hour, etype, repo, actor, payload):
    global n
    n += 1
    events.append((f"fx{n}", etype, repo, actor, f"2024-01-{day:02d}T{hour:02d}:00:00Z", json.dumps(payload)))


def commit(sha, name, email):
    return {"sha": sha, "author": {"name": name, "email": email}}


# repo A: 12 distinct commits, one author dominates, one bot, one commit repeated in two pushes
add(15, 9, "PushEvent", repo_a, "alice",
    {"commits": [commit(f"a{i}", "Alice", "alice@example.com") for i in range(8)]})
add(16, 9, "PushEvent", repo_a, "bob",
    {"commits": [commit("a7", "Alice", "alice@example.com")]
                + [commit(f"b{i}", "Bob", "bob@example.com") for i in range(3)]})
add(16, 10, "PushEvent", repo_a, "dependabot[bot]",
    {"commits": [commit("bot1", "dependabot[bot]", "bot@example.com")]})
add(17, 9, "PushEvent", repo_a, "alice", {"commits": [commit("a8", "Alice", "alice@example.com")]})
add(15, 12, "PullRequestEvent", repo_a, "bob", {"action": "opened"})
add(16, 12, "IssuesEvent", repo_a, "carol", {"action": "opened"})
add(17, 12, "ReleaseEvent", repo_a, "alice", {"action": "published"})

# repo B: few commits (below the bus-factor minimum), plus events on every day
for day in (15, 16, 17):
    add(day, 11, "PushEvent", repo_b, "dave", {"commits": [commit(f"c{day}", "Dave", "dave@example.com")]})

# repo C: a single PR event, no commits
add(16, 15, "PullRequestEvent", repo_c, "erin", {"action": "closed"})

con = duckdb.connect()
con.execute("SET TimeZone='UTC'")
con.execute("CREATE TABLE e (id VARCHAR, type VARCHAR, repo VARCHAR, actor VARCHAR, created_at TIMESTAMPTZ, payload JSON)")
con.executemany("INSERT INTO e VALUES (?, ?, ?, ?, ?, ?)", events)
out = (FILTERED / "2024-01-15-0.parquet").as_posix()
con.execute(f"COPY e TO '{out}' (FORMAT parquet)")


def vuln(vid, published, severity=None, fixed=True, withdrawn=None):
    events_ = [{"introduced": "0"}] + ([{"fixed": "2.0"}] if fixed else [])
    v = {"id": vid, "published": published, "modified": published, "summary": "fixture",
         "affected": [{"ranges": [{"type": "ECOSYSTEM", "events": events_}]}]}
    if severity:
        v["database_specific"] = {"severity": severity}
    if withdrawn:
        v["withdrawn"] = withdrawn
    return v


records = {
    pkg_a: [
        vuln("FX-1", "2023-06-01T00:00:00Z", "HIGH"),                       # recent, fixed, high
        vuln("FX-2", "2023-12-01T00:00:00Z", "CRITICAL", fixed=False),       # recent, unfixed
        vuln("FX-3", "2020-01-01T00:00:00Z"),                               # old, no severity
        vuln("FX-4", "2025-01-01T00:00:00Z", "HIGH"),                       # after the window: ignored
        vuln("FX-5", "2022-01-01T00:00:00Z", "LOW", withdrawn="2022-02-01T00:00:00Z"),  # withdrawn
    ],
    pkg_b: [],   # fetched, no vulnerabilities
}                # pkg_c: never fetched
for pkg, vulns in records.items():
    (OSV / f"{pkg}.json").write_text(
        json.dumps({"package": pkg, "fetched_at": "2026-01-01T00:00:00+00:00", "vulns": vulns}),
        encoding="utf-8")

print(f"fixture written: {len(events)} events, {len(records)} OSV files")
