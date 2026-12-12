# -*- coding: utf-8 -*-
"""Arma la guia (XMLTV) raspando gatotv.com y la deja en EPG/guia.xml.gz.

Se ejecuta desde Colombia a proposito: gatotv entrega los horarios segun la IP
de quien pide, asi que desde aqui salen en hora de Colombia (-05:00) y no hay
que adivinar ningun desfase. En los ejecutores de GitHub salia corrido tres
horas, y siba.com.co, la otra fuente, solo responde a IPs colombianas.

Uso:  python -I EPG/generar.py [dias]
Luego: gh release upload epg EPG/guia.xml.gz --clobber
"""
import re, html, gzip, sys, os, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.abspath(__file__))
CANALES = os.path.join(RAIZ, "canales.xml")
SALIDA = os.path.join(RAIZ, "guia.xml.gz")
COL = timezone(timedelta(hours=-5))          # Colombia, sin horario de verano
DIAS = int(sys.argv[1]) if len(sys.argv) > 1 else 3
HILOS = 4                                     # suave: no queremos otro bloqueo
AGENTE = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def canales():
    txt = open(CANALES, encoding="utf-8").read()
    out = []
    for m in re.finditer(r'<channel site="gatotv\.com"[^>]*xmltv_id="([^"]*)"[^>]*site_id="([^"]*)"[^>]*>([^<]*)</channel>', txt):
        out.append((m.group(1), m.group(2), html.unescape(m.group(3))))
    return out


def bajar(sid, dia):
    url = "https://www.gatotv.com/canal/%s/%s" % (sid, dia)
    ult = None
    for intento in range(3):
        try:
            r = urllib.request.urlopen(
                urllib.request.Request(url, headers={"User-Agent": AGENTE}), timeout=30)
            return r.read().decode("utf-8", "replace")
        except Exception as e:
            ult = e
            time.sleep(1.5 * (intento + 1))
    print("  sin pagina %s %s: %s" % (sid, dia, ult))
    return None


def filas(pagina, dia):
    """Devuelve [(inicio, fin, titulo)] con fechas absolutas en hora de Colombia.

    La tabla da solo HH:MM; el dia lo pone la URL. Un programa que termina antes
    de empezar cruza la medianoche, asi que su fin cae al dia siguiente.
    """
    base = datetime.strptime(dia, "%Y-%m-%d").replace(tzinfo=COL)
    out = []
    for f in re.findall(r'<tr class="tbl_EPG_row[^"]*">(.*?)</tr>', pagina, re.S):
        horas = re.findall(r'<time datetime="(\d\d):(\d\d)"', f)
        tit = re.findall(r'<span>([^<]+)</span>', f)
        if len(horas) < 2 or not tit:
            continue
        ini = base.replace(hour=int(horas[0][0]), minute=int(horas[0][1]))
        fin = base.replace(hour=int(horas[1][0]), minute=int(horas[1][1]))
        if fin <= ini:
            fin += timedelta(days=1)
        titulo = html.unescape(tit[0]).strip()
        # gatotv rellena los huecos con esto; es ruido, no programacion
        if titulo and titulo.lower() not in ("canal no disponible", "no disponible", "sin informacion"):
            out.append((ini, fin, titulo))
    return out


def marca(d):
    return d.astimezone(COL).strftime("%Y%m%d%H%M%S -0500")


def uno(c):
    tid, sid, nombre = c
    hoy = datetime.now(COL).date()
    progs = {}
    for i in range(DIAS):
        dia = (hoy + timedelta(days=i)).isoformat()
        p = bajar(sid, dia)
        if not p:
            continue
        for ini, fin, titulo in filas(p, dia):
            progs[(ini, fin)] = titulo          # repetidos entre dias: uno solo
    return tid, nombre, sorted((i, f, t) for (i, f), t in progs.items())


def main():
    lista = canales()
    print("%d canales, %d dias" % (len(lista), DIAS))
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=HILOS) as ex:
        res = list(ex.map(uno, lista))

    con_datos = [r for r in res if r[2]]
    total = sum(len(r[2]) for r in res)
    print("%d canales con programacion, %d programas en %.0fs"
          % (len(con_datos), total, time.time() - t0))

    if len(con_datos) < len(lista) * 0.7 or total < 500:
        print("::error::Solo %d de %d canales y %d programas. No se escribe nada."
              % (len(con_datos), len(lista), total))
        return 1

    partes = ['<?xml version="1.0" encoding="UTF-8"?>\n<tv>\n']
    for tid, nombre, _ in con_datos:
        partes.append('  <channel id="%s">\n    <display-name>%s</display-name>\n  </channel>\n'
                      % (html.escape(tid), html.escape(nombre)))
    for tid, _, progs in con_datos:
        for ini, fin, titulo in progs:
            partes.append('  <programme start="%s" stop="%s" channel="%s">\n    <title lang="es">%s</title>\n  </programme>\n'
                          % (marca(ini), marca(fin), html.escape(tid), html.escape(titulo)))
    partes.append('</tv>\n')
    datos = "".join(partes).encode("utf-8")
    with gzip.open(SALIDA, "wb") as f:
        f.write(datos)
    print("escrito %s (%d KB comprimido, %d KB sin comprimir)"
          % (SALIDA, os.path.getsize(SALIDA) // 1024, len(datos) // 1024))
    print("para publicar: gh release upload epg EPG/guia.xml.gz --clobber")
    return 0


if __name__ == "__main__":
    sys.exit(main())
