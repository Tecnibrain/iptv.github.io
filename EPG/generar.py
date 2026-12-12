# -*- coding: utf-8 -*-
"""Arma la guia (XMLTV) y la deja en EPG/guia.xml.gz.

Dos fuentes, segun lo que diga el atributo site de cada canal en canales.xml:

  gatotv.com     la mayoria, raspando la tabla de la pagina del canal.
  tv.movistar.co los que gatotv no tiene (Win Sports, Win+, Discovery H&H,
                 Food Network, Love Nature, TELEVID, Adult Swim). Es una API
                 JSON con marcas de tiempo Unix, asi que no hay zona que
                 adivinar ni pagina que raspar.

Las horas se escriben en -05:00 y punto. La pagina trae un `utcOffset` en el
reloj de la cabecera y se intento usarlo, pensando que decia en que zona venia
la parrilla; fue un error. Pedida tres veces seguidas la misma pagina del mismo
canal, el offset sale unas veces -5 y otras -6 con la parrilla identica: es
ruido del servidor que responde. Al aplicarlo, HBO Xtreme y Space quedaron una
hora adelantados y el televisor no les encontraba programa.

Que la parrilla es siempre la misma se comprobo pidiendo la misma pagina desde
Colombia y desde fuera: las filas coinciden una por una. Aun asi, una vez un
ejecutor la entrego corrida tres horas, y para eso esta comprobar.py, que mira
los noticieros antes de publicar.

Uso:  python -I EPG/generar.py [dias]
Luego: gh release upload epg EPG/guia.xml.gz --clobber
"""
import re, html, gzip, json, sys, os, time, urllib.request, urllib.error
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
    for m in re.finditer(r'<channel site="([^"]*)"[^>]*xmltv_id="([^"]*)"[^>]*site_id="([^"]*)"[^>]*>([^<]*)</channel>', txt):
        out.append((m.group(1), m.group(2), m.group(3), html.unescape(m.group(4))))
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
    """Devuelve [(inicio, fin, titulo)] con fechas absolutas.

    La tabla da solo HH:MM, en hora de Colombia; el dia lo pone la URL. Un
    programa que termina antes de empezar cruza la medianoche, asi que su fin
    cae al dia siguiente.
    """
    base = datetime.strptime(dia, "%Y-%m-%d").replace(tzinfo=COL)
    out = []
    # Ojo con la clase: en unos canales es class="tbl_EPG_row" y en otros
    # class=" tbl_EPG_row " con espacios. Exigir que empiece justo dejaba sin
    # guia a TNT, Star Channel, Warner y TNT Sports, que si la tienen.
    for f in re.findall(r'<tr class="[^"]*tbl_EPG_row[^"]*">(.*?)</tr>', pagina, re.S):
        horas = re.findall(r'<time datetime="(\d\d):(\d\d)"', f)
        tit = re.findall(r'<span>([^<]+)</span>', f)
        if len(horas) < 2 or not tit:
            continue
        ini = base.replace(hour=int(horas[0][0]), minute=int(horas[0][1]))
        fin = base.replace(hour=int(horas[1][0]), minute=int(horas[1][1]))
        if fin <= ini:
            fin += timedelta(days=1)
        titulo = html.unescape(tit[0]).strip()
        if titulo and not relleno(titulo):
            out.append((ini, fin, titulo))
    return out


def relleno(titulo):
    """Los huecos que gatotv rellena con un aviso, que no son programacion.

    Hay varias formas: "Canal no disponible", "Programacion no disponible",
    "Sin informacion". Se mira por dentro y no por igualdad exacta, que es
    como se colo "Programacion no disponible" en Golf Channel.
    """
    t = titulo.lower()
    return ("no disponible" in t or "sin informacion" in t
            or "sin informaci" in t or t == "programacion")


def marca(d):
    return d.astimezone(COL).strftime("%Y%m%d%H%M%S -0500")


MOVISTAR = ("https://contentapi-co.cdn.telefonica.com/33/default/es-CO/schedules"
            "?ca_deviceTypes=null%7C401&ca_channelmaps=166%7Cnull"
            "&fields=Title,Start,End&orderBy=START_TIME%3Aa&filteravailability=false"
            "&starttime={ini}&endtime={fin}&livechannelpids={sid}&offset=0&limit=1000")


def de_movistar(sid):
    """Programacion de un canal de Movistar Colombia.

    Devuelve horas en -05:00: la API da segundos Unix, un instante exacto, asi
    que la zona la elegimos nosotros y ponemos la del pais.
    """
    desde = datetime.now(COL).replace(hour=0, minute=0, second=0, microsecond=0)
    hasta = desde + timedelta(days=DIAS)
    url = MOVISTAR.format(ini=int(desde.timestamp()), fin=int(hasta.timestamp()), sid=sid)
    ult = None
    for intento in range(3):
        try:
            r = urllib.request.urlopen(
                urllib.request.Request(url, headers={"User-Agent": AGENTE}), timeout=30)
            datos = json.loads(r.read().decode("utf-8", "replace"))
            out = []
            for it in datos.get("Content", []):
                ini, fin, tit = it.get("Start"), it.get("End"), (it.get("Title") or "").strip()
                if not (ini and fin and tit) or fin <= ini:
                    continue
                out.append((datetime.fromtimestamp(ini, COL),
                            datetime.fromtimestamp(fin, COL), tit))
            return out
        except Exception as e:
            ult = e
            time.sleep(1.5 * (intento + 1))
    print("  sin datos de movistar %s: %s" % (sid, ult))
    return []


def de_gatotv(sid):
    hoy = datetime.now(COL).date()
    progs = {}
    for i in range(DIAS):
        dia = (hoy + timedelta(days=i)).isoformat()
        p = bajar(sid, dia)
        if not p:
            continue
        for ini, fin, titulo in filas(p, dia):
            progs[(ini, fin)] = titulo          # repetidos entre dias: uno solo
    return [(i, f, t) for (i, f), t in progs.items()]


def uno(c):
    sitio, tid, sid, nombre = c
    progs = de_movistar(sid) if sitio == "tv.movistar.co" else de_gatotv(sid)
    return tid, nombre, sorted(progs)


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
