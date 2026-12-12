#!/usr/bin/env python3
"""
Corrige el desfase horario de los canales que vienen de gatotv.com.

El problema: gatotv sirve las horas de la parrilla segun desde donde se le pida
(por la IP del visitante), mientras que el lector de iptv-org las interpreta
siempre como 'EST'. Como el runner de GitHub no cae siempre en la misma region,
el desfase no es un numero fijo que se pueda dejar escrito: medido una vez eran
3 horas, pero manana pueden ser otras.

La solucion: medirlo en cada ejecucion. En canales.xml hay dos "sondas": el mismo
canal real (AMC) pedido a la vez a siba y a gatotv. siba entrega marcas de tiempo
absolutas, asi que es la referencia buena. Se busca el desplazamiento que mejor
alinea los horarios de la sonda de gatotv con los de la sonda de siba y se aplica
a todos los canales de gatotv.

Si la medida no sale limpia, el script falla a proposito: es mejor quedarse con la
guia anterior que publicar una que miente sobre la hora.
"""

import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

# Parejas (referencia fiable, posible desfase). Se usa la primera con datos en
# ambos lados: si un canal deja de publicar, quedan las otras.
PAREJAS = [("sonda_ref_a", "sonda_med_a"),
           ("sonda_ref_b", "sonda_med_b"),
           ("sonda_ref_c", "sonda_med_c")]
SONDAS = {n for par in PAREJAS for n in par}
TOLERANCIA = 180              # segundos para dar dos horarios por iguales
PASO = 900                    # se prueban desplazamientos de 15 en 15 minutos
LIMITE = 12 * 3600            # hasta 12 horas en cualquier sentido
MIN_ACIERTOS = 5


def leer_fecha(txt):
    base = datetime.strptime(txt[:14], "%Y%m%d%H%M%S")
    resto = txt[14:].strip()
    if resto:
        signo = 1 if resto[0] == "+" else -1
        base -= signo * timedelta(hours=int(resto[1:3]), minutes=int(resto[3:5]))
    return base.replace(tzinfo=timezone.utc)


def escribir_fecha(dt):
    return dt.astimezone(timezone.utc).strftime("%Y%m%d%H%M%S +0000")


def canales_de(ruta, sitio):
    arbol = ET.parse(ruta)
    return {c.get("xmltv_id") for c in arbol.getroot().iter("channel")
            if c.get("site") == sitio and c.get("xmltv_id")}


def inicios(raiz, canal):
    return sorted(leer_fecha(p.get("start")).timestamp()
                  for p in raiz.iter("programme") if p.get("channel") == canal)


def medir(ref, med):
    """Desplazamiento que mas horarios de `med` hace coincidir con `ref`."""
    if not ref or not med:
        return None, 0, 0
    mejor, aciertos = 0, -1
    d = -LIMITE
    while d <= LIMITE:
        n = sum(1 for m in med if any(abs(m + d - r) <= TOLERANCIA for r in ref))
        if n > aciertos:
            mejor, aciertos = d, n
        d += PASO
    return mejor, aciertos, len(med)


def main(ruta_guia, ruta_canales):
    arbol = ET.parse(ruta_guia)
    raiz = arbol.getroot()

    desfase = aciertos = total = None
    for nref, nmed in PAREJAS:
        ref, med = inicios(raiz, nref), inicios(raiz, nmed)
        print(f"{nref}: {len(ref)} programas | {nmed}: {len(med)}")
        if ref and med:
            desfase, aciertos, total = medir(ref, med)
            if aciertos >= MIN_ACIERTOS and aciertos >= total * 0.5:
                break
    if desfase is None:
        print("::error::Ninguna pareja de sondas trajo datos por los dos lados.")
        return 1
    if desfase is None or aciertos < MIN_ACIERTOS or aciertos < total * 0.5:
        print(f"::error::No se pudo medir el desfase con seguridad "
              f"(coinciden {aciertos} de {total}). No se publica.")
        return 1
    print(f"desfase medido: {desfase/3600:+.2f} h  ({aciertos} de {total} horarios cuadran)")

    de_gatotv = canales_de(ruta_canales, "gatotv.com") - SONDAS
    if desfase != 0:
        tocados = 0
        for p in raiz.iter("programme"):
            if p.get("channel") in de_gatotv:
                for campo in ("start", "stop"):
                    if p.get(campo):
                        p.set(campo, escribir_fecha(
                            leer_fecha(p.get(campo)) + timedelta(seconds=desfase)))
                tocados += 1
        print(f"corregidos {tocados} programas de {len(de_gatotv)} canales de gatotv")
    else:
        print("sin desfase: no se toca nada")

    # Las sondas son andamiaje: fuera de la guia que ve la app.
    for etiqueta in ("channel", "programme"):
        clave = "id" if etiqueta == "channel" else "channel"
        for nodo in [n for n in raiz.findall(etiqueta)
                     if n.get(clave) in SONDAS]:
            raiz.remove(nodo)

    arbol.write(ruta_guia, encoding="UTF-8", xml_declaration=True)
    print("guia ajustada")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
