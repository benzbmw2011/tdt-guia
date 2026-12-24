#!/usr/bin/env python3
"""Genera guia.json: programación de los canales de canales.json (nombre -> id).

Baja las guías de varias webs (XMLTV comprimido), se queda con los canales pedidos y las próximas
HORAS horas, compara lo que dice cada web del mismo canal (cotejo.py) y publica la que coincide
con las demás:
  {"generado": <epoch ms>, "canales": {"Nombre": [[inicio_ms, fin_ms, "Título"], ...]}}
En calidad.json queda, por canal, la web elegida y si otra la confirma.
"""
import gzip
import json
import os
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from cotejo import corregir, elegir, webs_desfasadas

HORAS = 72
BASE = "https://iptv-epg.org/files/epg-{}.xml.gz"
# En alias.json, «share:XX» en vez de país toma la guía XX de epgshare01.
BASE_SHARE = "https://epgshare01.online/epgshare01/epg_ripper_{}.xml.gz"


DOBLEM = "https://raw.githubusercontent.com/davidmuma/EPG_dobleM/master/guiatv.xml.gz"


def hora(s):
    # 20261218103000 +0100
    return int(datetime.strptime(s.replace(" ", ""), "%Y%m%d%H%M%S%z").timestamp() * 1000)


def url_guia(cc):
    if cc == "dobleM":
        return DOBLEM
    return BASE_SHARE.format(cc[6:]) if cc.startswith("share:") else BASE.format(cc)


def descargar(cc):
    req = urllib.request.Request(url_guia(cc), headers={"User-Agent": "tdt-guia"})
    return urllib.request.urlopen(req, timeout=300)


# iptv-epg.org pone a los canales españoles que no conoce una misma programación de relleno.
CON_RELLENO = {"es"}


def de_relleno(por_canal):
    """Canales cuya programación es exactamente la misma que la de otros tres o más."""
    veces = {}
    for cid, progs in por_canal.items():
        veces.setdefault(tuple((p[0], p[2]) for p in progs), []).append(cid)
    return {c for cids in veces.values() if len(cids) >= 4 for c in cids}


def leer(f, quiero, ahora, hasta, todos=False):
    """{id: [[inicio, fin, título]]} de un XMLTV. Los ids pueden llevar «@feed» detrás."""
    salida = {}
    for _, e in ET.iterparse(f):
        if e.tag not in ("programme", "channel"):
            continue
        cid = e.get("channel", "")
        if cid not in quiero:
            cid = cid.split("@")[0]
        if e.tag == "programme" and (todos or cid in quiero):
            try:
                ini, fin = hora(e.get("start")), hora(e.get("stop"))
            except Exception:
                e.clear()
                continue
            if fin > ahora and ini < hasta:
                salida.setdefault(cid, []).append([ini, fin, (e.findtext("title") or "").strip()])
        e.clear()
    return salida


def bajar(web, quiero, ahora, hasta):
    """Los programas de «quiero» en una web; vacío si falla."""
    try:
        with descargar(web) as r, gzip.GzipFile(fileobj=r) as f:
            todo = leer(f, quiero, ahora, hasta, web in CON_RELLENO)
    except Exception as e:
        print(web, "sin guía:", e, file=sys.stderr)
        return {}
    relleno = de_relleno(todo) if web in CON_RELLENO else ()
    return {c: p for c, p in todo.items() if c in quiero and c not in relleno}


def ordenar(progs):
    """Por hora y sin repetidos (varios feeds del mismo canal)."""
    progs = sorted(progs)
    return [p for i, p in enumerate(progs) if i == 0 or p[:2] != progs[i - 1][:2]]


def candidatos_de(cid, fuentes, alias, cotejo):
    """[(web, id en ella)] de un canal, sin repetir: fuentes.json, alias.json y candidatos.json."""
    pares = [(cc, cid) for cc in fuentes.get(cid, [])]
    if cid in alias:
        pares.append(tuple(alias[cid]))
    return list(dict.fromkeys(pares + [tuple(p) for p in cotejo.get(cid, [])]))


def main():
    def cargar(f):
        return json.load(open(f, encoding="utf-8"))
    tabla, cotejo = cargar("canales.json"), cargar("candidatos.json")
    fuentes, alias = cargar("fuentes.json"), cargar("alias.json")
    pares = {cid: candidatos_de(cid, fuentes, alias, cotejo) for cid in tabla.values()}
    buscar = {}  # web -> ids que se le piden
    for lista in pares.values():
        for web, otro in lista:
            buscar.setdefault(web, set()).add(otro)
    ahora = int(time.time() * 1000)
    hasta = ahora + HORAS * 3600 * 1000
    with ThreadPoolExecutor(4) as hilos:
        bajadas = dict(zip(buscar, hilos.map(lambda w: bajar(w, buscar[w], ahora, hasta), buscar)))
    # Los extractores por web (grab.xml): «id@orden», una web por orden.
    grab = {}
    if os.path.exists("grab.xml"):
        quiero = {"%s@%d" % (c, n) for c in pares for n in range(1, 10)}
        try:
            grab = leer("grab.xml", quiero, ahora, hasta)
        except Exception as e:
            print("grab.xml incompleta:", e, file=sys.stderr)
    canales = {}
    for cid, lista in pares.items():
        c = [(web, ordenar(bajadas[web][otro])) for web, otro in lista if bajadas[web].get(otro)]
        c += [("grab%d" % n, ordenar(grab["%s@%d" % (cid, n)])) for n in range(1, 10)
              if grab.get("%s@%d" % (cid, n))]
        if c:
            canales[cid] = c
    desfasadas = webs_desfasadas(canales.values())
    print("webs con la hora o el día cambiados:",
          {w: "%+d h" % (d / 3600000) if d else "sin arreglo" for w, d in desfasadas.items()}, file=sys.stderr)
    sin_arreglo = {w for w, d in desfasadas.items() if not d}
    elegidas = {cid: elegir(corregir(c, desfasadas), sin_arreglo) for cid, c in canales.items()}
    salida, calidad = {}, {}
    for nombre, cid in tabla.items():
        e = elegidas.get(cid)
        if e:
            salida[nombre] = e[1]
            calidad[nombre] = [e[2], e[0], len({w for w, _ in canales[cid]})]
    # apodos.json: cómo llaman SportzX y AK47Sports a un canal de la tabla. Solo lo usan las
    # versiones de la app anteriores a la 5.05, así que con lo más cercano basta.
    for apodo, nombre in cargar("apodos.json").items():
        if nombre in salida:
            salida[apodo] = [p for p in salida[nombre] if p[0] < ahora + 24 * 3600 * 1000]
    with open("guia.json", "w", encoding="utf-8") as f:
        json.dump({"generado": ahora, "canales": salida}, f, ensure_ascii=False, separators=(",", ":"))
    with open("calidad.json", "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join(" %s: %s" % (json.dumps(k, ensure_ascii=False), json.dumps(v))
                                  for k, v in sorted(calidad.items())) + "\n}\n")
    estados = [v[0] for v in calidad.values()]
    print(len(calidad), "de", len(tabla), "canales con guía;",
          {e: estados.count(e) for e in sorted(set(estados))}, file=sys.stderr)


if __name__ == "__main__":
    main()
