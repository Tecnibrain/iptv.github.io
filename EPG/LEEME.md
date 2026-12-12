# Guía de programación (EPG)

`canales.xml` empareja cada canal de `list.m3u` con su canal en las guías públicas
de [iptv-org](https://github.com/iptv-org/epg).

Lo importante está en el atributo `xmltv_id`: lleva **el `tvg-id` de nuestra lista**,
no el identificador del sitio de origen. Así la guía que se genera ya viene etiquetada
con nuestros identificadores y la app no tiene que emparejar nombres de canal en el
teléfono.

- 119 de los 137 canales tienen guía.
- Los 18 restantes no están en ninguna fuente pública (CINE PREMIUM, DISCOVERY ID,
  GOLDEN PREMIERE, TELEMEDELLIN, DIRECTV SPORTS, FRANCE 24, Blu Radio, La Kalle,
  ANIMASH, MAX ANIME, MIAMI TV, TV+, LATINA y los de adultos). Para ellos la app
  simplemente no muestra guía.

El resultado **no se guarda en este repositorio**: se publica como fichero adjunto de
la release con etiqueta `epg`, que se sobrescribe en cada ejecución. Si se commiteara
a diario, el historial crecería unos 100 MB al año.

Si cambia `list.m3u` hay que revisar este fichero: un canal nuevo no tendrá guía
hasta que se le añada aquí su `site` y `site_id`.
