import duckdb

con = duckdb.connect("data/warehouse.duckdb", read_only=True)

con.sql("""
    SELECT repo, risk_score, risk_band, confidence,
           vuln_score AS v, concentration_score AS c, inactivity_score AS i
    FROM repo_risk
    WHERE risk_score IS NOT NULL
    ORDER BY risk_score DESC
    LIMIT 15
""").show(max_width=200)

con.sql("""
    SELECT risk_band, count(*) AS repos
    FROM repo_risk
    GROUP BY 1 ORDER BY repos DESC
""").show()

con.sql("""
    SELECT max(as_of_date) AS as_of_date, max(window_days) AS window_days
    FROM repo_risk
""").show()
