-- One row per package whose OSV file we fetched (even if it has zero vulnerabilities).
-- A package missing here was never fetched, which is different from "0 vulnerabilities".
select
    package,
    fetched_at::timestamptz as fetched_at,
    vulns
from read_json(
    '../data/osv/*.json',
    format = 'auto',
    columns = {'package': 'VARCHAR', 'fetched_at': 'VARCHAR', 'vulns': 'JSON'}
)
