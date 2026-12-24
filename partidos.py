#!/usr/bin/env python3
"""Genera partidos.json: partidos de hoy y mañana de los equipos de config.json ("equipos") y los canales que los emiten.

Calendario: API pública de ESPN. Canales: se buscan los DOS equipos en los títulos de las guías
(guia.json propio + TDTChannels). Uso: python partidos.py [config.json]
"""
import json
import re
import sys
import time
import unicodedata
import urllib.request
from datetime import datetime, timedelta, timezone

ESPN = "https://site.api.espn.com/apis/site/v2/sports/soccer/{}/scoreboard?dates={}&limit=500"
TDT_EPG = "https://www.tdtchannels.com/epg/TV.json"
TDT_LISTA = "https://www.tdtchannels.com/lists/tv.json"

# Repeticiones, resúmenes y otras categorías o equipos que no son el partido en directo.
EXCLUIDAS = re.compile(
    r"\b(resumen|resumenes|resum|replay|repeticion|highlights|melhores|reportaje|documental|"
    r"basket|baloncesto|euroliga|euroleague|liga endesa|nba|balonmano|futsal|futbol sala|padel|"
    r"femenino|femenina|feminin|women|womens|frauen|kobiet|liga f|juvenil|cadete|infantil|"
    r"castilla|atletic|athletic club b|sub \d+|u ?\d\d)\b")
PRE_MIN, POST_MIN = 60, 40


def normalizar(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s)).strip()


def contiene(titulo_norm, alias):
    return any(re.search(r"(?<![a-z0-9])%s(?![a-z0-9])" % re.escape(a), titulo_norm) for a in alias)


def coincide(titulo, alias_a, alias_b):
    """true si el título nombra a los dos equipos y no es una repetición ni otra categoría."""
    t = normalizar(titulo)
    if EXCLUIDAS.search(t):
        return False
    return contiene(t, alias_a) and contiene(t, alias_b)


def solapa(ini, fin, inicio_partido):
    """El programa (ms) cubre el inicio del partido: empieza hasta PRE_MIN antes o POST_MIN después."""
    return ini <= inicio_partido + POST_MIN * 60000 and fin >= inicio_partido + 10 * 60000


PREFIJOS = {"fc", "cf", "cd", "ca", "rcd", "sd", "ud", "afc", "sc", "rc", "ssc"}


# Lo que las guías se comen del nombre: «Leeds United» sale como «Leeds».
APELLIDOS = {"united", "city", "town", "hotspur", "albion", "hove", "wanderers", "rovers", "county", "athletic"}
# Sin apellido no se sabe cuál de los dos es.
AMBIGUOS = {"manchester", "sheffield", "bristol", "dundee", "madrid", "real", "club"}


def corto(palabras):
    """El nombre sin apellidos («Brighton & Hove Albion» -> «brighton»), o None si no vale."""
    r = [p for p in palabras if p not in APELLIDOS]
    return " ".join(r) if r and len(r) < len(palabras) and not set(r) <= AMBIGUOS else None


def alias_de(nombre, extra=()):
    """Formas de escribir un equipo: las del config, su nombre de ESPN y ese nombre sin FC/CD/CA…"""
    base = normalizar(nombre)
    palabras = [p for p in base.split() if p not in PREFIJOS]
    res = {base, " ".join(palabras)} | {normalizar(x) for x in extra}
    res |= {a.replace("united", "utd") for a in res if "united" in a}  # «Manchester Utd»
    if corto(palabras):
        res.add(corto(palabras))
    # Los puestos a mano valen aunque sean cortos («PSG»).
    a_mano = {normalizar(x) for x in extra}
    return sorted(a for a in res if len(a) >= 4 or a in a_mano)


PAIS_POR_DOMINIO = {"ro": "Rumanía"}


def pais_de(nombre, ids=None):
    """País de «Canal (País)»; sin paréntesis, el del dominio de su id de iptv-org (.ro) o España."""
    m = re.search(r"\(([^)]+)\)$", nombre)
    if m:
        return m.group(1)
    cid = (ids or {}).get(nombre, "")
    return PAIS_POR_DOMINIO.get(cid.rsplit(".", 1)[-1], "España") if "." in cid else "España"


def descargar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "tdt-guia"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def fuentes_guia():
    """[(canal, pais, [(inicio_ms, fin_ms, titulo)])] de guia.json y de TDTChannels."""
    salida = []
    try:
        g = json.load(open("guia.json", encoding="utf-8"))["canales"]
        ids = json.load(open("canales.json", encoding="utf-8"))
        for nombre in ids:  # Los apodos de guia.json repiten canales de la tabla.
            progs = g.get(nombre)
            if progs:
                salida.append((nombre, pais_de(nombre, ids), [tuple(p) for p in progs]))
    except Exception as e:
        print("guia.json:", e, file=sys.stderr)
    try:
        epg, lista = descargar(TDT_EPG), descargar(TDT_LISTA)
        nombres = {}
        for amb in lista["countries"]:
            for a in amb["ambits"]:
                for c in a["channels"]:
                    if c.get("epg_id"):
                        nombres[c["epg_id"]] = c["name"]
        for ch in epg:
            nombre = nombres.get(ch["name"])
            if nombre:
                salida.append((nombre, "España",
                               [(e["hi"] * 1000, e["hf"] * 1000, e["t"]) for e in ch["events"]]))
    except Exception as e:
        print("TDTChannels:", e, file=sys.stderr)
    return salida


def extras(local_img, visitante_img, estadio, sin_hora):
    """Campos opcionales de un partido; los que no se saben no se escriben."""
    res = {}
    for clave, url in (("escudo_local", local_img), ("escudo_visitante", visitante_img)):
        if isinstance(url, str) and url.startswith("https://"):
            res[clave] = url
    if estadio and estadio.strip():
        res["estadio"] = estadio.strip()
    if sin_hora:
        res["sin_hora"] = True
    return res


def partido_espn(ev):
    """Un evento del marcador de ESPN convertido en partido."""
    competicion = ev["competitions"][0]
    eq = {c["homeAway"]: c["team"] for c in competicion["competitors"]}
    local, visitante = eq.get("home", {}), eq.get("away", {})
    ini = int(datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).timestamp() * 1000)
    estadio = ((competicion.get("venue") or {}).get("fullName")
               or (ev.get("venue") or {}).get("displayName"))
    sin_hora = competicion.get("timeValid", ev.get("timeValid")) is False
    return {"id": ev["id"], "local": local.get("displayName", ""), "visitante": visitante.get("displayName", ""),
            "inicio_ms": ini, **extras(local.get("logo"), visitante.get("logo"), estadio, sin_hora)}


def partido_tsdb(ev):
    """Un evento de TheSportsDB convertido en partido."""
    ini = int(datetime.fromisoformat(ev["dateEvent"] + "T" + ev["strTime"][:8] + "+00:00").timestamp() * 1000)
    # TheSportsDB pone 00:00:00 o el estado «TBD» cuando aún no hay hora.
    sin_hora = ev["strTime"].startswith("00:00") or ev.get("strStatus") in ("TBD", "Time to be defined")
    return {"id": "tsdb" + ev["idEvent"], "local": ev.get("strHomeTeam", ""), "visitante": ev.get("strAwayTeam", ""),
            "inicio_ms": ini, **extras(ev.get("strHomeTeamBadge"), ev.get("strAwayTeamBadge"),
                                       ev.get("strVenue"), sin_hora)}


def calendario(slug, dias):
    """Partidos de ESPN de la liga en las fechas UTC dadas: [{'id','local','visitante','inicio_ms'}]."""
    salida, vistos = [], set()
    # ESPN admite un día o un mes entero (un rango de fechas da 400): una petición por mes.
    for mes in sorted({d.strftime("%Y%m") for d in dias}):
        try:
            data = descargar(ESPN.format(slug, mes))
        except Exception as e:
            print(slug, mes, "ESPN:", e, file=sys.stderr)
            continue
        for ev in data.get("events", []):
            if ev["id"] in vistos:
                continue
            vistos.add(ev["id"])
            salida.append(partido_espn(ev))
    return salida


TSDB = "https://www.thesportsdb.com/api/v1/json/123/eventsday.php?d={}&l={}"


def calendario_tsdb(liga_id, dias):
    """Igual que calendario() pero con TheSportsDB (para ligas que ESPN no actualiza, como la rumana)."""
    salida, vistos = [], set()
    for d in dias:
        try:
            data = descargar(TSDB.format(d.strftime("%Y-%m-%d"), liga_id))
        except Exception as e:
            print(liga_id, d, "TheSportsDB:", e, file=sys.stderr)
            continue
        for ev in data.get("events") or []:
            if ev["idEvent"] in vistos or not ev.get("strTime") or not ev.get("dateEvent"):
                continue
            vistos.add(ev["idEvent"])
            salida.append(partido_tsdb(ev))
    return salida


DIRECTO = re.compile(r"\b(live|direct|en vivo|en directo)\b", re.I)
TOLERANCIA_DIRECTO_H = 30


def en_directo_cerca(ini, inicio_partido, titulo):
    """Programa marcado «LIVE» que la guía coloca a otra hora (algunas guías extranjeras desplazan
    el día): se acepta hasta 30 h de diferencia y la app muestra su fecha y hora."""
    return bool(DIRECTO.search(titulo)) and abs(ini - inicio_partido) <= TOLERANCIA_DIRECTO_H * 3600000


DIA_MS = 24 * 3600000


def canales_de(partido, alias, fuentes):
    """Canales que emiten el partido."""
    a, b = alias[partido["local"]], alias[partido["visitante"]]
    ini_p = partido["inicio_ms"]
    mejores = {}
    for canal, pais, progs in fuentes:
        for ini, fin, t in progs:
            if not coincide(t, a, b):
                continue
            # primero coincidencia estricta; si no, un «LIVE» cercano
            if solapa(ini, fin, ini_p) or en_directo_cerca(ini, ini_p, t):
                dist = abs(ini - ini_p)
                if canal not in mejores or dist < mejores[canal][0]:
                    mejores[canal] = (dist, {"canal": canal, "pais": pais, "inicio_ms": ini, "titulo": t})
    res = [v[1] for v in mejores.values()]
    res.sort(key=lambda c: (c["pais"] != "España", c["pais"], c["canal"]))
    return res


def ventana(ahora_ms, zona):
    """[desde, hasta) en ms: desde hace 2 h hasta el final de mañana (hora de España)."""
    ahora = datetime.fromtimestamp(ahora_ms / 1000, zona)
    fin = (ahora + timedelta(days=2)).replace(hour=0, minute=0, second=0, microsecond=0)
    return ahora_ms - 2 * 3600000, int(fin.timestamp() * 1000)


def equipos_liga(liga, ahora_ms):
    """Nombres de todos los equipos de la liga (para elegir favoritos aunque no jueguen hoy ni mañana)."""
    nombres = set()
    try:
        if liga.get("tsdb"):
            ano = datetime.fromtimestamp(ahora_ms / 1000, timezone.utc)
            ini = ano.year if ano.month >= 7 else ano.year - 1
            data = descargar("https://www.thesportsdb.com/api/v1/json/123/eventsround.php?id=%s&r=1&s=%d-%d"
                             % (liga["tsdb"], ini, ini + 1))
            for ev in data.get("events") or []:
                nombres.update(n for n in (ev.get("strHomeTeam"), ev.get("strAwayTeam")) if n)
        else:
            data = descargar("https://site.api.espn.com/apis/site/v2/sports/soccer/%s/teams?limit=100" % liga["slug"])
            for t in data["sports"][0]["leagues"][0]["teams"]:
                nombres.add(t["team"]["displayName"])
    except Exception as e:
        print(liga["slug"], "equipos:", e, file=sys.stderr)
    return nombres


def primera_jornada(partidos, desde_ms):
    """Partidos del primer día con partidos desde desde_ms: los que empiezan hasta 24 h después del primero."""
    futuros = sorted((p for p in partidos if p["inicio_ms"] >= desde_ms), key=lambda p: p["inicio_ms"])
    if not futuros:
        return []
    return [p for p in futuros if p["inicio_ms"] < futuros[0]["inicio_ms"] + 24 * 3600000]


DIAS_PROXIMO = 60  # la Champions para del 10 de diciembre al 19 de enero
DIAS_PROXIMO_TSDB = 21  # TheSportsDB va día a día: menos, para no pasarse de peticiones


def proximos(liga, hasta_ms, favoritos):
    """Liga sin partidos en la ventana (pausa de invierno, parón): su próxima jornada, hasta DIAS_PROXIMO días."""
    inicio = datetime.fromtimestamp(hasta_ms / 1000, timezone.utc)
    if liga.get("tsdb"):
        tandas = [[inicio + timedelta(days=i)] for i in range(DIAS_PROXIMO_TSDB)]
    else:
        tandas = [[inicio + timedelta(days=i) for i in range(DIAS_PROXIMO)]]
    limite = hasta_ms + DIAS_PROXIMO * DIA_MS
    for dias in tandas:
        origen = calendario_tsdb(liga["tsdb"], dias) if liga.get("tsdb") else calendario(liga["slug"], dias)
        if liga.get("solo_favoritos"):
            origen = [p for p in origen if p["local"] in favoritos or p["visitante"] in favoritos]
        jornada = primera_jornada([p for p in origen if p["inicio_ms"] < limite], hasta_ms)
        if jornada:
            return jornada
    return []


def main():
    cfg = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "config.json", encoding="utf-8"))
    try:
        from zoneinfo import ZoneInfo
        zona = ZoneInfo("Europe/Madrid")
    except Exception:
        zona = timezone(timedelta(hours=1))
    ahora = int(time.time() * 1000)
    desde, hasta = ventana(ahora, zona)
    hasta_ext = hasta + 5 * DIA_MS  # una semana: así cada equipo favorito enseña su próximo partido
    dias = [datetime.fromtimestamp(desde / 1000, timezone.utc) + timedelta(days=i) for i in range(-1, 8)]
    favoritos = set(cfg["favoritos"])
    fuentes = fuentes_guia()
    partidos = []
    for liga in cfg["ligas"]:
        origen = calendario_tsdb(liga["tsdb"], dias) if liga.get("tsdb") else calendario(liga["slug"], dias)
        # Ligas secundarias ("corta"): solo hoy y mañana, para que la lista no se haga eterna.
        fin_liga = hasta if liga.get("corta") else hasta_ext
        origen = [p for p in origen if desde <= p["inicio_ms"] < fin_liga]
        if liga.get("solo_favoritos"):
            origen = [p for p in origen if p["local"] in favoritos or p["visitante"] in favoritos]
        # Sin partidos hoy ni mañana (pausa de invierno, parón): su próxima jornada, marcada «prox».
        marcados = set()
        if not liga.get("corta") and not any(p["inicio_ms"] < hasta for p in origen):
            jornada = primera_jornada(origen, hasta) or proximos(liga, hasta_ext, favoritos)
            marcados = {p["id"] for p in jornada}
            origen = origen + [p for p in jornada if p["id"] not in {q["id"] for q in origen}]
        for p in origen:
            fav = p["local"] in favoritos or p["visitante"] in favoritos
            if liga.get("solo_favoritos") and not fav:
                continue
            alias = {n: alias_de(n, cfg["alias"].get(n, ())) for n in (p["local"], p["visitante"])}
            if not liga.get("tsdb"):
                p["slug"] = liga["slug"]
            if p["id"] in marcados:
                p["prox"] = True
            p.update({"liga": liga["nombre"], "fav": fav, "canales": canales_de(p, alias, fuentes),
                      "habituales": liga.get("habituales", [])})
            partidos.append(p)
    partidos.sort(key=lambda p: p["inicio_ms"])
    equipos = set()
    for liga in cfg["ligas"]:
        if liga.get("corta") or not (liga.get("tsdb") or re.search(r"\.[12]$", liga["slug"])):
            continue  # copas y torneos: sus equipos ya salen en las ligas
        equipos |= equipos_liga(liga, ahora)
    json.dump({"generado": ahora, "equipos": sorted(equipos, key=str.lower), "partidos": partidos},
              open("partidos.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(len(partidos), "partidos;", sum(len(p["canales"]) for p in partidos), "canales", file=sys.stderr)


if __name__ == "__main__":
    main()
