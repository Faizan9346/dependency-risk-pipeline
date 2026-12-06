-- Fails if the same vulnerability appears twice for one package.
select package, vuln_id, count(*) as n
from {{ ref('stg_osv_vulns') }}
group by package, vuln_id
having count(*) > 1
