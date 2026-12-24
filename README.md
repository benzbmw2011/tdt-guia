# tdt-guia

Guía de programación (EPG) de canales deportivos internacionales para la app **TDT Directo**.
Es pública a propósito para que la app la lea sin claves. No contiene código de la app ni datos personales.

## Qué hace
- `canales.json`: nombre del canal en la app → id del canal en [iptv-org](https://github.com/iptv-org/database) (el id lleva el país: `ESPN.us`, `Sport1.de`…).
- `fuentes.json`: id → países cuya guía alojada en iptv-epg.org lo contiene.
- `candidatos.json`: id → webs donde está ese canal y cómo lo llama cada una, para poder compararlas.
- `apodos.json`: otros nombres con los que las listas de la app llaman a un canal de la tabla.
- `generar.py`: baja todas esas guías (XMLTV comprimido), compara lo que dice cada web del mismo canal (`cotejo.py`), se queda con las próximas 72 h de la que coincide con las demás y escribe `guia.json`.
- `calidad.json`: por canal, `[estado, web elegida, webs comparadas]`. Estado: `coincide` (otra web la confirma), `sola` (no hay con qué comparar) o `discrepan`.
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
Tienen guía unos 270 de 313 canales: de guías alojadas o de los extractores por web de
[iptv-org/epg](https://github.com/iptv-org/epg), que la acción clona y ejecuta en el servidor de GitHub
(`preparar.py` crea `channels.xml`). Algunas webs fallan a ratos, así que el número puede variar.

Sin guía porque no se ha encontrado ninguna (20/12/2026): Alkass Nine, Ten y SHOOF 1-3 (la web de Alkass solo
publica del 1 al 8), Lacrosse TV, Ovacion TV y beIN Sports Xtra 3-9 (solo existe un bloque de relleno
repetido, sin programas).

Si iptv-epg.org llama a un canal de otra forma, va en `alias.json`. `preparar.py` pide hasta tres webs por
canal para los que tienen menos de dos guías alojadas; también entran en el cotejo.

## Cotejo entre webs
Cada canal se busca en varias: iptv-epg.org, epgshare01, [dobleM](https://github.com/davidmuma/EPG_dobleM)
(España) y los extractores. Dos webs «coinciden» si dan los mismos títulos a la misma hora, o casi todas las
horas de inicio cuando están en otro idioma. Gana la que confirman más webs. Si una web va un día o una o dos
horas corrida en la mayoría de sus canales, no se usa donde nadie la confirma: mejor sin guía que con la de
otro día. Si el error es de horas y siempre el mismo (huso mal puesto, como la de beIN, 2 h tarde), se corrige. El 24/12/2026 iban con un día de retraso iptv-epg.org en Rumanía y epgshare01 en parte de España.
La programación idéntica en cuatro o más canales españoles es relleno y se descarta.

## Prompt de contexto
Repositorio público con la guía de programación de ~310 canales, sobre todo de deporte, de la app Android
TDT Directo (repositorio privado aparte). Python estándar, sin dependencias. `generar.py` baja varias webs de
guías, `cotejo.py` las compara canal a canal y se publica la que coincide con las demás en `guia.json`;
`calidad.json` dice cuánto fiarse de cada una. `partidos.py` cruza la guía con los partidos. Versión 1.7: unos
270 canales con guía, unos 180 confirmados por dos o más webs. Pendiente: segunda fuente para SuperSport
(Sudáfrica) y Alkass. Para añadir un canal: nombre e id en `canales.json` y dónde está en `candidatos.json`
(`share:XX` = epgshare01, `xx` = iptv-epg.org, `dobleM`). Pruebas: `python -m unittest discover -s tests`.

## Versiones
- 1.7 (24/12/2026): cada canal se compara entre varias webs y se publica la que coincide; se corrige el día de retraso de los canales rumanos; fuera la programación de relleno; ~140 canales más; los partidos encuentran canal aunque la guía escriba el equipo de otra forma.
- 1.6 (20/12/2026): guía (texto genérico de la emisora) para beIN Sports Xtra 3 a 9.
- 1.5 (20/12/2026): guía para Alkass Eight, beIN Sports English 1, Claro Sports, Eurovision Sport, Fox Sports News, Pickleball Now y Sky Racing 1; escudos, estadio y `sin_hora` en `partidos.json`.
- 1.4 (20/12/2026): guía de DAZN y Movistar Plus+ (iptv-epg.org, España), que entra en el cruce con los partidos.
- 1.3 (20/12/2026): más ligas y copas, Champions y Europa League visibles en el parón, y guía recuperada con otros identificadores y webs de reserva.
- 1.0 (18/12/2026): primera versión, 26 canales con guía.
- 1.2 (18/12/2026): `partidos.json` (todos los partidos de Barça y Madrid de inicio).
- 1.1 (18/12/2026): extractores por web de iptv-org/epg en la acción; 78 canales con guía.
