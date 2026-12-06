-- One row per tracked repo: activity counts and a simple bus-factor proxy.
with repos as (
    select repo, package from {{ ref('stg_seed_repos') }}
),

events as (
    select
        repo,
        count(*)                                              as total_events,
        count(*) filter (where event_type = 'PullRequestEvent') as pr_events,
        count(*) filter (where event_type = 'IssuesEvent')      as issue_events,
        count(*) filter (where event_type = 'ReleaseEvent')     as release_events,
        min(created_at)                                       as first_event_at,
        max(created_at)                                       as last_event_at
    from {{ ref('stg_events') }}
    where not is_bot
    group by repo
),

per_author as (
    select repo, author_email, count(*) as n
    from {{ ref('int_commits') }}
    where not is_bot_commit
    group by repo, author_email
),

ranked as (
    select
        repo, n,
        row_number() over (partition by repo order by n desc) as rnk,
        sum(n) over (partition by repo)                       as total
    from per_author
),

bus as (
    select
        repo,
        max(total)                                   as commits_total,
        count(*)                                     as contributors,
        sum(n) filter (where rnk = 1) * 1.0 / max(total) as top1_share,
        sum(n) filter (where rnk <= 2) * 1.0 / max(total) as top2_share
    from ranked
    group by repo
)

select
    r.repo,
    r.package,
    coalesce(e.total_events, 0)   as total_events,
    coalesce(e.pr_events, 0)      as pr_events,
    coalesce(e.issue_events, 0)   as issue_events,
    coalesce(e.release_events, 0) as release_events,
    coalesce(b.commits_total, 0)  as commits_total,
    coalesce(b.contributors, 0)   as contributors,
    b.top1_share,
    b.top2_share,
    e.first_event_at,
    e.last_event_at
from repos r
left join events e using (repo)
left join bus b    using (repo)
