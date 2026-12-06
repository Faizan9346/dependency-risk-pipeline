select
    package,
    lower(repo) as repo
from read_csv_auto('../seed_repos.csv')
