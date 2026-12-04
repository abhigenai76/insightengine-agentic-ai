import urllib.request
import re

url = 'https://transtats.bts.gov/PREZIP/'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
resp = urllib.request.urlopen(req, timeout=20)
content = resp.read().decode('utf-8', errors='ignore')

links = re.findall(r'href=[\'"]([^\'"]+\.zip)[\'"]', content, re.I)
print(f"Total zip files listed: {len(links)}")

tables = {}
for l in links:
    m = re.search(r'\d+_(.+)\.zip', l)
    if m:
        tname = m.group(1)
        tables.setdefault(tname, []).append(l)

print("Unique table names:", len(tables))
for t in sorted(tables.keys()):
    if any(k in t.upper() for k in ['T100', 'F41', 'FORM41', 'P1', 'P5', 'P12', 'SCHEDULE', 'ONTIME', 'MARKET', 'SEGMENT']):
        print(f"  {t} -> {len(tables[t])} files (latest: {tables[t][-1]})")
