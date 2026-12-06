import csv, re, time, requests

LIST_URL = "https://hugovk.dev/top-pypi-packages/top-pypi-packages.min.json"
TOP_N = 400
GITHUB = re.compile(r"github\.com/([^/\s]+)/([^/\s#?]+)", re.I)


def find_repo(pkg):
    r = requests.get(f"https://pypi.org/pypi/{pkg}/json", timeout=30)
    if r.status_code != 200:
        return None
    info = r.json()["info"]
    urls = list((info.get("project_urls") or {}).values())
    urls.append(info.get("home_page") or "")
    for u in urls:
        m = GITHUB.search(u or "")
        if m and m.group(1).lower() != "sponsors":
            return f"{m.group(1)}/{m.group(2).removesuffix('.git')}"
    return None


data = requests.get(LIST_URL, timeout=60).json()
print("keys in file:", list(data.keys()))
packages = [row["project"] for row in data["rows"][:TOP_N]]

seen, mapped, unmapped = set(), [], []
for pkg in packages:
    repo = find_repo(pkg)
    if repo is None:
        unmapped.append(pkg)
    elif repo.lower() not in seen:
        seen.add(repo.lower())
        mapped.append((pkg, repo))
    time.sleep(0.1)

with open("seed_repos.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["package", "repo"])
    w.writerows(mapped)

with open("unmapped.txt", "w") as f:
    f.write("\n".join(unmapped))

print(len(mapped), "mapped,", len(unmapped), "unmapped")