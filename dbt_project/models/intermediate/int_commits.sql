-- One row per commit, taken from the commits list inside each PushEvent payload.
-- The same commit can show up in several pushes (branches, merges), so we keep
-- only the first time we saw each (repo, sha).
with pushes as (
    select
        event_id, repo, actor, is_bot, created_at,
        from_json(payload->'$.commits', '["JSON"]') as commits
    from {{ ref('stg_events') }}
    where event_type = 'PushEvent'
),

exploded as (
    select
        event_id, repo, actor, is_bot, created_at,
        c->>'$.sha'                  as sha,
        c->>'$.author.name'          as author_name,
        lower(c->>'$.author.email')  as author_email
    from pushes, unnest(commits) as t(c)
),

deduped as (
    select *,
           row_number() over (partition by repo, sha order by created_at, event_id) as rn
    from exploded
)

select
    event_id, repo, actor, created_at, sha, author_name, author_email,
    (is_bot or coalesce(author_name like '%[bot]', false)) as is_bot_commit
from deduped
where rn = 1
