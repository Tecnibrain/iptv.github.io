# -*- coding: utf-8 -*-
"""Rechaza la guia si las horas salieron corridas.

El generador no convierte nada: lee "19:00" de la pagina y escribe "19:00
-0500". Para que se corra tendria que cambiar la pagina, no el codigo. Aun asi
se comprueba, porque una guia corrida una hora es peor que no tener guia, y
este flujo publica solo.

Se usan los informativos como referencia: son lo mas estable de la parrilla
colombiana. Si algun canal cambia de horario hay que actualizar la lista de
abajo; que falle y no publique es la intencion, no un descuido.
"""
import gzip, os, re, sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
GUIA = os.path.join(RAIZ, "guia.xml.gz")

# (tvg-id, texto del titulo, horas de inicio validas)
ANCLAS = [
    ("Nacionales3", "noticias caracol", {"05:30", "12:30", "19:00"}),
    ("Nacionales1", "noticias rcn",     {"06:00", "12:30", "19:00"}),
]
MINIMO = 1          # con que una cuadre basta: las otras pueden haber cambiado


def main():
    if not os.path.exists(GUIA):
        print("::error::No hay guia que comprobar")
        return 1
    xml = gzip.open(GUIA, "rt", encoding="utf-8").read()

    crudos = re.findall(
        r'<programme start="(\d{8})(\d{2})(\d{2})\d{2} ([+-]\d{4})"[^>]*channel="([^"]+)">\s*'
        r'<title[^>]*>([^<]*)</title>', xml)
    progs = []
    for ymd, hh, mm, desf, canal, titulo in crudos:
        signo = -1 if desf[0] == "-" else 1
        minutos = signo * (int(desf[1:3]) * 60 + int(desf[3:5]))
        t_col = (int(hh) * 60 + int(mm)) - minutos + (-5 * 60)   # a hora de Colombia
        t_col %= 24 * 60
        progs.append((ymd, "%02d" % (t_col // 60), "%02d" % (t_col % 60), canal, titulo))
    print("programas: %d" % len(progs))

    aciertos, revisados = 0, 0
    for tid, texto, horas in ANCLAS:
        suyos = [(h + ":" + m, t) for _, h, m, c, t in progs if c == tid]
        encontrados = [hm for hm, t in suyos if texto in t.lower()]
        if not encontrados:
            print("  %s: no sale '%s', no se puede comprobar" % (tid, texto))
            continue
        revisados += 1
        if set(encontrados) & horas:
            aciertos += 1
            print("  %s: '%s' a las %s, cuadra" % (tid, texto, sorted(set(encontrados))))
        else:
            print("  %s: '%s' a las %s, y deberia ser una de %s"
                  % (tid, texto, sorted(set(encontrados)), sorted(horas)))

    if revisados == 0:
        print("::error::Ninguna referencia aparece en la guia. No se publica.")
        return 1
    if aciertos < MINIMO:
        print("::error::Las horas no cuadran con ninguna referencia: la guia "
              "parece corrida. No se publica.")
        return 1
    print("%d de %d referencias cuadran" % (aciertos, revisados))
    return 0


if __name__ == "__main__":
    sys.exit(main())
