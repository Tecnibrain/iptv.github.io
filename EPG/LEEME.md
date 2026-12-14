# Guia de programacion

La app descarga la guia de un adjunto fijo de la release `epg`:

    https://github.com/Tecnibrain/iptv.github.io/releases/download/epg/guia.xml.gz

La URL nunca cambia; lo que cambia es el archivo. **No hay que tocar nada:** el
flujo `.github/workflows/epg.yml` la rearma dos veces al dia (02:20 y 14:20 de
Colombia) y sobrescribe el adjunto.

## Como esta armada

`canales.xml` empareja cada canal de `list.m3u` con el canal equivalente de una
fuente, usando **nuestro propio tvg-id** como `xmltv_id`. Asi la app no tiene
que adivinar por nombre: busca el tvg-id y ya.

Hay tres fuentes, segun el atributo `site`:

| fuente | canales | como |
|---|---|---|
| `gatotv.com` | 93 | raspando la tabla de la pagina del canal |
| `tv.movistar.co` | 16 | API JSON de Telefonica, marcas de tiempo Unix |
| `directv.com.ar` | 1 | POST a GetProgramming; hay que pedir antes la pagina de la guia para la cookie de sesion, si no contesta vacio sin dar error. Horas en -03:00, declaradas asi en el XMLTV |

De los 137 canales de la lista, 112 estan emparejados y unos 100 traen
programacion de verdad (los demas la fuente los tiene vacios ese dia). Los 25
que faltan y el motivo de cada uno estan en `canales_sin_guia.txt`; la busqueda
ya se hizo contra las 255 fuentes de iptv-org, no hace falta repetirla.

## La trampa de gatotv

gatotv entrega la parrilla **en la zona horaria de la IP que pide**. Desde
Colombia sale en -05:00; desde un ejecutor de GitHub que caiga en la costa oeste
sale en -08:00, con todo corrido tres horas. Paso de verdad: un ejecutor dio
Noticias Caracol a las 09:30 y a las 16:00 en vez de 12:30 y 19:00, y otro,
minutos despues, la dio bien. Por eso no sirve suponer la zona ni medirla una
sola vez.

La pagina dice en cual esta: el reloj de la cabecera lleva un `utcOffset` que el
servidor escribe por esa misma geolocalizacion. `generar.py` lo lee de cada
pagina y lo escribe tal cual en el XMLTV; la app ya sabe pasar cualquier
desfase a la hora del televisor.

`comprobar.py` es la red de seguridad: antes de publicar exige que los
noticieros de Caracol o RCN caigan en su hora. Si no cuadran, el flujo falla y
**no publica**, asi que la guia anterior sigue vigente. Una guia corrida es peor
que una guia vieja.

## A mano

    python -I EPG/generar.py 3        # 3 dias
    python -I EPG/comprobar.py
    gh release upload epg EPG/guia.xml.gz --clobber

`EPG/diag.py` imprime que le entrega gatotv a la maquina donde se ejecute: la
zona que declara y las primeras filas. Sirve para ver de un golpe si una
maquina esta recibiendo la parrilla corrida.

El `.gz` no se versiona (esta en `.gitignore`): es un producto, no una fuente.
