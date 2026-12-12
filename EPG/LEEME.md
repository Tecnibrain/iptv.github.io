# Guia de programacion (EPG)

La app descarga la guia ya armada desde el adjunto `guia.xml.gz` de la release
`epg` de este repositorio, y la empareja por `tvg-id`. No hace ningun calce de
nombres en el telefono ni en el TV: eso ya viene resuelto aqui.

## Archivos

- `canales.xml` — que canal nuestro corresponde a que canal de gatotv.com.
  La clave es `xmltv_id`, que es **nuestro** `tvg-id` tal cual aparece en
  `list.m3u`. 105 de los 137 canales tienen guia; los que faltan no existen en
  la fuente (los de adultos, las radios, DIRECTV SPORTS, MYCAMTV, etc.) y en la
  app simplemente no muestran nada.
- `generar.py` — raspa gatotv.com y escribe `guia.xml.gz`.
- `canales_sin_guia.txt` — los que quedaron fuera, para no volver a buscarlos.

## Como se actualiza

```
python -I EPG/generar.py 3
gh release upload epg EPG/guia.xml.gz --clobber
```

Tarda unos minutos y pesa alrededor de 100 KB comprimido. La release se
sobrescribe a proposito: si la guia se guardara en el repositorio le sumaria
unos cien megas al año al historial.

## Por que se genera a mano y no con GitHub Actions

Dos intentos fallaron, los dos por geografia:

1. **gatotv.com entrega los horarios segun la IP de quien pide.** Desde los
   ejecutores de GitHub la guia salio corrida tres horas. Desde Colombia sale en
   hora de Colombia (-05:00) y no hay nada que adivinar. Una guia corrida una
   hora es peor que no tener guia.
2. **siba.com.co, que cubria mas canales colombianos, solo responde a IPs de
   Colombia** y termino bloqueando la nuestra por volumen. No se usa.

Si algun dia se automatiza, hay que medir el desfase en cada ejecucion en vez de
suponerlo (era la idea de `ajustar.py`, que se quito por no haber quedado fiable).
