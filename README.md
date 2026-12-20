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

## Partidos destacados
`partidos.py` (con `config.json`) busca en ESPN los partidos de hoy y mañana de los equipos
de las ligas de `ligas` (LaLiga, Premier, Ligue 1, Bundesliga y Liga 1 de Rumanía, esta con TheSportsDB porque ESPN no la actualiza; copas de España solo con `favoritos`; Champions y Europa League completas; si una liga no tiene partidos en la ventana (pausa de invierno), se publica su próxima jornada (hasta 21 días) con `"prox": true`, que se marcan con `"fav": true`) y los canales que los emiten (los dos equipos en el título de la guía, dentro de la hora
del partido, sin repeticiones). Escribe `partidos.json`. Además de esas, desde la 1.3 están Serie A, Conference League y, solo para hoy y mañana (`"corta": true`),
Portugal, Países Bajos, Bélgica, Turquía, Segunda, Arabia Saudí, MLS, México, Brasil, Argentina, las copas
nacionales, Libertadores, Sudamericana, Nations League y Mundiales. La próxima jornada de las ligas grandes
se busca hasta 60 días (la Champions para de diciembre a enero).

Para añadir partidos: un nombre en `equipos`
y, si hace falta, los alias del equipo. `habituales` son emisoras de cada competición sin guía (Movistar, DAZN).

## Campos opcionales de `partidos.json`
Solo aparecen cuando se conocen: `escudo_local` y `escudo_visitante` (imagen https), `estadio` (texto) y
`sin_hora` (`true` si la hora de inicio aún no está confirmada).

## Cobertura
Tienen guía unos 150 de 164 canales: la mayoría desde las guías alojadas de iptv-epg.org, algunos desde
[epgshare01](https://epgshare01.online) (en `alias.json` como `share:XX`) y el resto con los extractores por
web de [iptv-org/epg](https://github.com/iptv-org/epg), que la acción clona y ejecuta en el servidor de GitHub
(`preparar.py` crea `channels.xml`, un sitio por canal). Algunas webs fallan a ratos (404, 429, SSL), así que
el número puede variar entre ejecuciones.

Sin guía porque no se ha encontrado ninguna (20/12/2026): Alkass Nine, Ten y SHOOF 1-3 (la web de Alkass solo
publica del 1 al 8), Lacrosse TV, Ovacion TV y beIN Sports Xtra 3-9 (solo existe un bloque de relleno
repetido, sin programas).

Si iptv-epg.org llama a un canal de otra forma, va en `alias.json`. Para el resto, `preparar.py` pide
hasta tres webs por canal y `generar.py` se queda con la primera que dé programas.

## Prompt de contexto
Repositorio público con la guía de programación de ~160 canales de deporte internacionales de la
app Android TDT Directo (repositorio privado aparte). `generar.py` (Python estándar, sin
dependencias) construye `guia.json` desde las guías por país de iptv-epg.org usando la tabla
`canales.json` (nombre en la app → id iptv-org) y `fuentes.json` (id → países). Estado: unos 150
canales de 164 con guía; `partidos.json` con canales, escudos, estadio y aviso de hora sin confirmar. `preparar.py` + iptv-org/epg (en la acción) completan lo que no está en iptv-epg.org. Para añadir un canal: una línea en `canales.json` y, si su
id aparece en alguna guía de iptv-epg.org, su país en `fuentes.json`.

## Versiones
- 1.6 (20/12/2026): guía (texto genérico de la emisora) para beIN Sports Xtra 3 a 9.
- 1.5 (20/12/2026): guía para Alkass Eight, beIN Sports English 1, Claro Sports, Eurovision Sport, Fox Sports News, Pickleball Now y Sky Racing 1; escudos, estadio y `sin_hora` en `partidos.json`.
- 1.4 (20/12/2026): guía de DAZN y Movistar Plus+ (iptv-epg.org, España), que entra en el cruce con los partidos.
- 1.3 (20/12/2026): más ligas y copas, Champions y Europa League visibles en el parón, y guía recuperada con otros identificadores y webs de reserva.
- 1.0 (18/12/2026): primera versión, 26 canales con guía.
- 1.2 (18/12/2026): `partidos.json` (todos los partidos de Barça y Madrid de inicio).
- 1.1 (18/12/2026): extractores por web de iptv-org/epg en la acción; 78 canales con guía.
