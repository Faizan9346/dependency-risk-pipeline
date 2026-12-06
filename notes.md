# Project notes

Notes written after Days 1 and 2. From now on I update this file as I go.

## Day 1: exploring one hour of GH Archive

- Sample file: 2024-01-15 hour 12, 123 MB compressed.
- 286,864 events, 15 event types.
- PushEvent is the largest (200,257, about 70%). Then CreateEvent (26,381),
  PullRequestEvent (15,886), IssueCommentEvent (10,144).
- Event types I need: PushEvent, PullRequestEvent (15,886), IssuesEvent (3,666),
  ReleaseEvent (1,176). Together about 77% of the hour, mostly pushes.
- Maybe later: IssueCommentEvent, PullRequestReviewEvent.
- Fields I will use: type, repo.name, actor.login, created_at.
- Most repos in a raw hour are personal or student projects, so I must filter
  to a seed list.
- Bot accounts (like github-actions[bot]) appear as actors. Exclude them from
  bus factor.
- GH Archive timestamps are UTC. My terminal showed +05:30 because DuckDB
  displays local time. Keep everything in UTC.
- payload is different for every event type, so each type is parsed on its own.
- 2024 PushEvent payload still lists commits with author name and email.
  Author identity is messy (placeholder emails like you@example.com, and one
  person can use several emails). Possible ADR: commit author email vs GitHub login.
- commits[] may be capped, so compare its length with `size`. Not yet checked.
- Not yet checked: whether newer (2025+) files still include commits.

## Problems I hit (real bugs)

- venv/ got staged by git. .gitignore had been written by PowerShell's `echo`
  in the wrong encoding. Fixed by rewriting it with `Set-Content -Encoding ascii`
  and unstaging with `git rm -r --cached .`.
- Wrong GitHub remote URL (extra "!" after my username). Fixed with
  `git remote set-url`. The repo also had not been created on GitHub yet.
- Pasted Python code straight into PowerShell. Python code goes in .py files.

## Day 2: seed repo list

- Source: top 400 PyPI packages (hugovk top-pypi-packages).
- Asked the PyPI API for each package's GitHub link.
- Result: 343 unique repos mapped, 21 unmapped, about 36 skipped as duplicates
  (several packages share one repo).
- Why unmapped: some projects are hosted outside GitHub (Heptapod: openpyxl,
  et-xmlfile; SourceForge: docutils, ruamel-yaml; GitLab: jeepney). Some list
  only a website on PyPI (protobuf, sortedcontainers, execnet, grpcio-status).
  Some list nothing (py-key-value-aio).
- Added 4 repos by hand after checking each on GitHub (add_manual_repos.py).
  The rest stay out of scope.
- Limitation: GH Archive only covers GitHub, so non-GitHub projects can't be scored.
- Script weakness: build_seed_list.py only matches github.com (misses github.io
  pages), and treats HTTP errors the same as "no link".
- Repo names from PyPI may differ in case from GH Archive. Compare in lowercase.

## Next

- Run download_day.py (24 hourly files, about 3 GB).
- Filter to seed repos and 4 event types, write Parquet, compare sizes.
## Day 2/3: filtering
- filter_to_parquet.py keeps only the 4 event types and seed repos.
- Result: 7 raw files (626 MB gzip) -> 0.2 MB Parquet, 154 rows. About 3,000x smaller.
- Rows per hour are low (12-34 in hours 0-5 UTC, 34 at hour 12), about one event
  per repo per day. Too thin for bus factor or decay trends.
- Decision: extend to 7 days, deleting each raw file after filtering so disk
  stays small. Mention the limited window in the README.
- Many tiny Parquet files (one per hour) is the "small files problem". Consider
  compacting later.
- payload kept as raw JSON text. Parsed per event type in the next layer.
## Data window (check_window.py)
- First run covered 2024-01-15 00:00 to about 15:58 UTC, about 16 hours.
- 530 events across 70 repos (about 1.5 events per repo). Too thin for
  bus factor trends.
- 66 repos in repo_activity vs 70 here: the mart drops bot-only repos.
- Decision: extend the window to at least 3 days before trusting any score.
- Note: terminal shows local time (+05:30); data is stored in UTC.