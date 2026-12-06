-- Fails if any share is outside 0..1, or top2 is smaller than top1.
select * from {{ ref('repo_activity') }}
where top1_share < 0 or top1_share > 1
   or top2_share < 0 or top2_share > 1
   or top2_share < top1_share
