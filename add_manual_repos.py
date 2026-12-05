import csv

# Repos I verified by hand on GitHub (PyPI had no direct repo link)
MANUAL = {
    "protobuf": "protocolbuffers/protobuf",
    "sortedcontainers": "grantjenks/python-sortedcontainers",
    "execnet": "pytest-dev/execnet",
    "grpcio-status": "grpc/grpc",
}

with open("seed_repos.csv", newline="") as f:
    existing = {row["repo"].lower() for row in csv.DictReader(f)}

added = []
with open("seed_repos.csv", "a", newline="") as f:
    w = csv.writer(f)
    for pkg, repo in MANUAL.items():
        if repo.lower() in existing:
            print("already there:", repo)
        else:
            w.writerow([pkg, repo])
            added.append(repo)
            print("added:", repo)

print(len(existing) + len(added), "repos in seed_repos.csv")