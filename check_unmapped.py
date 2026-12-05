import requests

for pkg in open("unmapped.txt").read().split():
    r = requests.get(f"https://pypi.org/pypi/{pkg}/json", timeout=30)
    if r.status_code != 200:
        print(pkg, "-> HTTP", r.status_code)
        continue
    info = r.json()["info"]
    urls = dict(info.get("project_urls") or {})
    urls["home_page"] = info.get("home_page")
    print(pkg, urls)
    print()