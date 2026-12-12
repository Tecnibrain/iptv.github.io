# -*- coding: utf-8 -*-
"""Diagnostico: que entrega gatotv.com a esta maquina."""
import re, html, urllib.request, sys
from datetime import datetime, timedelta, timezone
COL = timezone(timedelta(hours=-5))
dia = datetime.now(COL).date().isoformat()
url = "https://www.gatotv.com/canal/caracol_colombia/%s" % dia
r = urllib.request.urlopen(urllib.request.Request(url, headers={
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"}), timeout=30)
t = r.read().decode("utf-8", "replace")
print("dia pedido:", dia)
m = re.search(r'utcOffset: *(-?\d+)', t)
print("utcOffset declarado:", m.group(1) if m else "NO APARECE")
for etq in ("America/", "timezone", "GMT-", "UTC-"):
    for h in sorted(set(re.findall(r'[^\s"\'<>]*%s[^\s"\'<>]{0,24}' % re.escape(etq), t)))[:4]:
        print("  pista %r: %s" % (etq, h))
filas = re.findall(r'<tr class="tbl_EPG_row[^"]*">(.*?)</tr>', t, re.S)
print("filas:", len(filas))
n = 0
for f in filas:
    hs = re.findall(r'<time datetime="(\d\d:\d\d)"', f)
    ti = re.findall(r'<span>([^<]+)</span>', f)
    if len(hs) >= 2 and ti:
        print("   %s %s %s" % (hs[0], hs[1], html.unescape(ti[0])))
        n += 1
    if n >= 12:
        break
