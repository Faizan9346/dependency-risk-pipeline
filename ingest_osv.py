import csv, json, pathlib, time, datetime
import requests

OUT = pathlib.Path("data/osv")
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://api.osv.dev/v1/query"


def fetch_package(pkg):
    """All known vulnerabilities for one PyPI package, or None if the API keeps failing."""
    vulns, token = [], None
    while True:
        body = {"package": {"name": pkg, "ecosystem": "PyPI"}}
        if token:
            body["page_token"] = token
        for attempt in range(3):
            try:
                r = requests.post(URL, json=body, timeout=60)
                r.raise_for_status()
                break
            except requests.RequestException as e:
                print(f"  retry {pkg} ({attempt + 1}/3): {e}")
                time.sleep(5)
        else:
            return None
        data = r.json()
        vulns += data.get("vulns", [])
        token = data.get("next_page_token")
        if not token:
            return vulns


with open("seed_repos.csv", newline="") as f:
    packages = [row["package"].strip().lower() for row in csv.DictReader(f)]

skipped = failed = fetched = with_vulns = total_vulns = 0
for pkg in packages:
    out = OUT / f"{pkg}.json"
    if out.exists():
        skipped += 1
        continue

    vulns = fetch_package(pkg)
    if vulns is None:
        failed += 1
        print("FAILED", pkg)
        continue

    record = {
        "package": pkg,
        "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "vulns": vulns,
    }
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(record), encoding="utf-8")
    tmp.rename(out)

    fetched += 1
    total_vulns += len(vulns)
    with_vulns += 1 if vulns else 0
    print(f"done {pkg}: {len(vulns)} vulns")
    time.sleep(0.1)

print(f"\nfinished: {fetched} fetched, {skipped} already done, {failed} failed")
print(f"{with_vulns} packages have vulnerabilities, {total_vulns} vulnerability records in total")
if failed:
    print("run the script again to retry the failed ones")
