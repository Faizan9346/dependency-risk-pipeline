-- Fails if a score is outside 0..100 or confidence is outside 0..1.
select * from {{ ref('repo_risk') }}
where risk_score < 0 or risk_score > 100
   or confidence < 0 or confidence > 1
