-- One row per (package, vulnerability). Withdrawn records are dropped.
with exploded as (
    select
        package,
        v
    from {{ ref('stg_osv_packages') }},
         unnest(from_json(vulns, '["JSON"]')) as t(v)
)

select
    package,
    v->>'$.id'                                     as vuln_id,
    (v->>'$.published')::timestamptz               as published_at,
    v->>'$.summary'                                as summary,
    upper(v->>'$.database_specific.severity')      as severity,
    json_array_length(
        coalesce(json_extract(v, '$.affected[*].ranges[*].events[*].fixed'), '[]')
    ) > 0                                          as has_fix_listed
from exploded
where v->>'$.withdrawn' is null
qualify row_number() over (partition by package, v->>'$.id' order by v->>'$.modified' desc) = 1
