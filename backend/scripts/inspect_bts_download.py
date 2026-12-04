import urllib.request
import re

for tid, name in [('FIL', 'T-100 Domestic Market'), ('FMI', 'Form 41 Schedule P-1.2')]:
    url = f'https://www.transtats.bts.gov/TableInfo.asp?gnoyr_VQ={tid}'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    resp = urllib.request.urlopen(req, timeout=15)
    content = resp.read().decode('utf-8', errors='ignore')
    print(f"=== {name} ({tid}) ===")
    print(f"Length: {len(content)}")
    
    # Check download links
    links = re.findall(r'href=[\'"]([^\'"]+)[\'"]', content)
    interesting = [l for l in links if any(k in l.lower() for k in ['download', '.zip', '.csv', 'selectfields', 'data'])]
    print("Interesting links:")
    for l in interesting[:10]:
        print("  ", l)
