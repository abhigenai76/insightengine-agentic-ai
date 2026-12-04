import urllib.request
import re

url = 'https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FIL&QO_fu146_anzr=Nv4%20Pn44vr45'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
resp = urllib.request.urlopen(req, timeout=20)
html = resp.read().decode('utf-8', errors='ignore')

viewstate = re.search(r'name="__VIEWSTATE"\s+id="__VIEWSTATE"\s+value="([^"]+)"', html)
eventval = re.search(r'name="__EVENTVALIDATION"\s+id="__EVENTVALIDATION"\s+value="([^"]+)"', html)
action = re.search(r'<form\s+[^>]*action="([^"]+)"', html)

print('Action:', action.group(1) if action else 'None')
print('Has VIEWSTATE:', bool(viewstate))
print('Has EVENTVALIDATION:', bool(eventval))
