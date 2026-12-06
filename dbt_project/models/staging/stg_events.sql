select
    id                       as event_id,
    type                     as event_type,
    repo,
    actor,
    coalesce(actor like '%[bot]', false) as is_bot,
    created_at,
    payload
from read_parquet('../data/filtered/*.parquet')