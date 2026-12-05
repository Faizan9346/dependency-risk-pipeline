import requests, pathlib

url = "https://data.gharchive.org/2024-01-15-12.json.gz"
out = pathlib.Path("data/raw/sample.json.gz")
out.parent.mkdir(parents=True, exist_ok=True)

r = requests.get(url, stream=True, timeout=60)
r.raise_for_status()
with open(out, "wb") as f:
    for chunk in r.iter_content(1 << 20):
        f.write(chunk)

print("Downloaded", out, out.stat().st_size / 1e6, "MB")