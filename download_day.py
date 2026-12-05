import requests, pathlib, time

DAY = "2024-01-15"
HOURS = 6          # change to 24 for the full day (about 3 GB)

out_dir = pathlib.Path("data/raw")
out_dir.mkdir(parents=True, exist_ok=True)

for hour in range(HOURS):
    name = f"{DAY}-{hour}.json.gz"
    out = out_dir / name
    if out.exists():
        print("skip", name)
        continue

    url = f"https://data.gharchive.org/{name}"
    tmp = out.with_suffix(".part")

    for attempt in range(3):
        try:
            with requests.get(url, stream=True, timeout=60) as r:
                r.raise_for_status()
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
            tmp.rename(out)
            print("done", name)
            break
        except requests.RequestException as e:
            print("retry", name, attempt + 1, e)
            time.sleep(5)
    else:
        print("FAILED", name)