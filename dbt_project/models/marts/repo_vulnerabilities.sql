-- One row per tracked repo with vulnerability counts AS OF the end of our activity window.
-- Point-in-time rule: only count vulnerabilities published on or before that date,
-- so a 2024 activity snapshot is not scored with vulnerabilities found later.
-- "Unfixed" (no fix listed anywhere in OSV) is safe to use as of that date: if no fix
-- exists even today, none existed then either.
with as_of as (
    select max(created_at)::date as as_of_date from {{ ref('stg_events') }}
),

repos as (
    select repo, package from {{ ref('stg_seed_repos') }}
),

fetched as (
    select package from {{ ref('stg_osv_packages') }}
),

vulns as (
    select v.*
    from {{ ref('stg_osv_vulns') }} v, as_of
    where v.published_at::date <= as_of.as_of_date
)

select
    r.repo,
    r.package,
    (select as_of_date from as_of)                                   as as_of_date,
    (f.package is not null)                                          as osv_fetched,
    case when f.package is null then null
         else count(v.vuln_id) end                                   as vulns_total,
    case when f.package is null then null
         else count(v.vuln_id) filter (
              where v.published_at::date > (select as_of_date from as_of) - 365) end as vulns_last_365d,
    case when f.package is null then null
         else count(v.vuln_id) filter (where v.severity in ('HIGH', 'CRITICAL')) end as vulns_high_critical,
    case when f.package is null then null
         else count(v.vuln_id) filter (
              where v.severity in ('HIGH', 'CRITICAL')
                and v.published_at::date > (select as_of_date from as_of) - 365) end as vulns_last_365d_high_critical,
    case when f.package is null then null
         else count(v.vuln_id) filter (where not v.has_fix_listed) end as vulns_unfixed,
    case when f.package is null then null
         else count(v.vuln_id) filter (where v.severity is null) end as vulns_no_severity
from repos r
left join fetched f on f.package = r.package
left join vulns   v on v.package = r.package
group by r.repo, r.package, f.package
