-- One row per tracked repo with a documented 0-100 risk score (higher = riskier).
--
-- Three components, each 0-100:
--   vuln_score          = min(100, pts_unfixed * vulnerabilities with no fix listed
--                                + pts_recent * vulnerabilities published in the last 365 days
--                                + pts_recent_high_critical * of those, rated HIGH or CRITICAL)
--                         Only recent and unfixed vulnerabilities count. Old, fixed ones
--                         do not keep a project's score high forever.
--   concentration_score = 100 * share of commits by the single top contributor
--                         (only if the repo has at least min_commits commits)
--   inactivity_score    = 100 * (1 - min(events per day / 2, 1))
--                         (only if the window is at least min_window_days long)
--
-- A component with too little data is NULL and left out. The score is the weighted
-- average of the components that exist; confidence is the share of total weight used.
-- Below min_confidence there is no score at all (risk_score is NULL, band says so),
-- so a vulnerability-free repo we know nothing else about is not called "low risk".
-- Weights and thresholds live in dbt_project.yml (vars) so they are easy to change.
with win as (
    select (max(created_at)::date - min(created_at)::date) + 1 as window_days
    from {{ ref('stg_events') }}
),

base as (
    select
        a.repo, a.package,
        a.total_events, a.commits_total, a.contributors, a.top1_share,
        v.osv_fetched, v.vulns_total, v.vulns_last_365d, v.vulns_high_critical,
        v.vulns_last_365d_high_critical, v.vulns_unfixed,
        v.as_of_date,
        w.window_days
    from {{ ref('repo_activity') }} a
    join {{ ref('repo_vulnerabilities') }} v using (repo)
    cross join win w
),

scores as (
    select *,
        case when osv_fetched
             then least(100, {{ var('pts_unfixed') }} * vulns_unfixed
                           + {{ var('pts_recent') }} * vulns_last_365d
                           + {{ var('pts_recent_high_critical') }} * vulns_last_365d_high_critical) end
            as vuln_score,
        case when commits_total >= {{ var('min_commits') }}
             then 100 * top1_share end
            as concentration_score,
        case when window_days >= {{ var('min_window_days') }}
             then 100 * (1 - least(total_events * 1.0 / window_days / 2.0, 1)) end
            as inactivity_score
    from base
),

weighted as (
    select *,
        (case when vuln_score          is not null then {{ var('weight_vuln') }} else 0 end
       + case when concentration_score is not null then {{ var('weight_concentration') }} else 0 end
       + case when inactivity_score    is not null then {{ var('weight_inactivity') }} else 0 end)
            as weight_used,
        (coalesce(vuln_score * {{ var('weight_vuln') }}, 0)
       + coalesce(concentration_score * {{ var('weight_concentration') }}, 0)
       + coalesce(inactivity_score * {{ var('weight_inactivity') }}, 0))
            as weighted_sum
    from scores
)

select
    repo, package, as_of_date, window_days,
    total_events, commits_total, contributors,
    vulns_last_365d, vulns_last_365d_high_critical, vulns_unfixed,
    round(vuln_score, 1)          as vuln_score,
    round(concentration_score, 1) as concentration_score,
    round(inactivity_score, 1)    as inactivity_score,
    round(weight_used / ({{ var('weight_vuln') }} + {{ var('weight_concentration') }} + {{ var('weight_inactivity') }}), 2)
                                  as confidence,
    case when weight_used / ({{ var('weight_vuln') }} + {{ var('weight_concentration') }} + {{ var('weight_inactivity') }}) >= {{ var('min_confidence') }}
         then round(weighted_sum / weight_used, 1) end as risk_score,
    case
        when weight_used / ({{ var('weight_vuln') }} + {{ var('weight_concentration') }} + {{ var('weight_inactivity') }}) < {{ var('min_confidence') }}
            then 'insufficient data'
        when weighted_sum / weight_used >= 60 then 'high'
        when weighted_sum / weight_used >= 30 then 'medium'
        else 'low'
    end as risk_band
from weighted
