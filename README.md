# tdt-guia

Guía de programación (EPG) de canales deportivos internacionales para la app **TDT Directo**.
Es pública a propósito para que la app la lea sin claves. No contiene código de la app ni datos personales.

## Qué hace
- `canales.json`: nombre del canal en la app → id del canal en [iptv-org](https://github.com/iptv-org/database) (el id lleva el país: `ESPN.us`, `Sport1.de`…).
- `fuentes.json`: id → países cuya guía alojada en iptv-epg.org lo contiene.
- `generar.py`: descarga esas guías (XMLTV comprimido), se queda con los canales de la tabla y las próximas 48 h, y escribe `guia.json`.
- `guia.json`: `{"generado": ms, "canales": {"Nombre (País)": [[inicio_ms, fin_ms, "Título"], ...]}}`.
- Una acción de GitHub lo regenera tres veces al día.

La app descarga `https://raw.githubusercontent.com/benzbmw2011/tdt-guia/main/guia.json`.

## Cobertura
Hoy tienen guía 26 de 115 canales. Los demás no figuran en las guías alojadas de iptv-epg.org
(beIN Sports de Catar, Eurosport, Red Bull TV, etc.); para ellos haría falta ejecutar los
extractores por web de iptv-org/epg.

## Prompt de contexto
Repositorio público con la guía de programación de ~115 canales de deporte internacionales de la
app Android TDT Directo (repositorio privado aparte). `generar.py` (Python estándar, sin
dependencias) construye `guia.json` desde las guías por país de iptv-epg.org usando la tabla
`canales.json` (nombre en la app → id iptv-org) y `fuentes.json` (id → países). Estado: funciona para
26 canales; pendiente ampliar cobertura. Para añadir un canal: una línea en `canales.json` y, si su
id aparece en alguna guía de iptv-epg.org, su país en `fuentes.json`.

## Versiones
- 1.0 (18/12/2026): primera versión, 26 canales con guía.
