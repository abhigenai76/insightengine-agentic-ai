import urllib.request
import re

url = 'https://www.transtats.bts.gov/Tables.asp?QO_VQ=EGI'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
html = urllib.request.urlopen(req, timeout=15).read().decode('utf-8', errors='ignore')

matches = re.findall(r'href=[\'"]TableInfo\.asp\?gnoyr_VQ=([^\'"]+)[\'"][^>]*>([^<]+)</a>', html)
print(f"Total tables under Financial: {len(matches)}")
for tid, title in matches:
    print(f"  ID: {tid:5s} | Title: {title.strip()}")
