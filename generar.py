#!/usr/bin/env python3
"""Genera guia.json: programación de los canales de canales.json (nombre -> id de iptv-org).

Descarga las guías por país de iptv-epg.org (XMLTV comprimido), se queda solo con los canales
pedidos y con las próximas HORAS horas, y escribe un JSON pequeño:
  {"generado": <epoch ms>, "canales": {"Nombre": [[inicio_ms, fin_ms, "Título"], ...]}}
"""
import gzip
import json
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

HORAS = 72
BASE = "https://iptv-epg.org/files/epg-{}.xml.gz"
# En alias.json, «share:XX» en vez de país toma la guía XX de epgshare01.
BASE_SHARE = "https://epgshare01.online/epgshare01/epg_ripper_{}.xml.gz"


def hora(s):
    # 20261218103000 +0100
    return int(datetime.strptime(s.replace(" ", ""), "%Y%m%d%H%M%S%z").timestamp() * 1000)


def url_guia(cc):
    return BASE_SHARE.format(cc[6:]) if cc.startswith("share:") else BASE.format(cc)


def descargar(cc):
    req = urllib.request.Request(url_guia(cc), headers={"User-Agent": "tdt-guia"})
    return urllib.request.urlopen(req, timeout=300)


def elegir(por_orden):
    """De las webs que han dado guía para un canal, la primera por orden de preferencia."""
    return list(por_orden[min(por_orden)]) if por_orden else []


def main():
    tabla = json.load(open("canales.json", encoding="utf-8"))
    por_id = {}
    for nombre, cid in tabla.items():
        por_id.setdefault(cid, []).append(nombre)
    # fuentes.json: id de iptv-org -> países cuya guía alojada lo contiene.
    fuentes = json.load(open("fuentes.json", encoding="utf-8"))
    # alias.json: id propio -> [país, id en la guía] cuando iptv-epg.org lo llama de otra forma.
    alias = json.load(open("alias.json", encoding="utf-8"))
    buscar = {}  # país -> {id en la guía: id propio}
    for cid in por_id:
        for cc in fuentes.get(cid, []):
            buscar.setdefault(cc, {})[cid] = cid
        if cid in alias:
            cc, otro = alias[cid]
            buscar.setdefault(cc, {})[otro] = cid
    paises = sorted(buscar)
    ahora = int(time.time() * 1000)
    hasta = ahora + HORAS * 3600 * 1000
    salida = {}
    for cc in paises:
        # Los ids de la guía pueden llevar "@feed" detrás ("ESPN.us@East").
        quiero = buscar[cc]
        try:
            r = descargar(cc)
        except Exception as e:  # país sin guía: se salta
            print(cc, "sin guía:", e, file=sys.stderr)
            continue
        n = 0
        try:
            with gzip.GzipFile(fileobj=r) as f:
                for _, e in ET.iterparse(f):
                    if e.tag != "programme":
                        if e.tag == "channel":
                            e.clear()
                        continue
                    cid = e.get("channel", "").split("@")[0]
                    if cid in quiero:
                        try:
                            ini, fin = hora(e.get("start")), hora(e.get("stop"))
                        except Exception:
                            e.clear()
                            continue
                        if fin > ahora and ini < hasta:
                            t = e.findtext("title") or ""
                            for nombre in por_id[quiero[cid]]:
                                salida.setdefault(nombre, []).append([ini, fin, t.strip()])
                            n += 1
                    e.clear()
        except Exception as e:  # guía cortada o mal formada: se queda con lo leído
            print(cc, "incompleta:", e, file=sys.stderr)
        print(cc, n, "programas", file=sys.stderr)
    # Resultado de los extractores por web (grab.xml), si existe: ids exactos de iptv-org.
    import os
    if os.path.exists("grab.xml"):
        webs = {}  # id propio -> {orden de la web: [(ini, fin, título)]}
        for _, e in ET.iterparse("grab.xml"):
            if e.tag != "programme":
                continue
            cid, _, orden = e.get("channel", "").partition("@")
            if cid in por_id:
                try:
                    ini, fin = hora(e.get("start")), hora(e.get("stop"))
                except Exception:
                    e.clear()
                    continue
                if fin > ahora and ini < hasta:
                    t = (e.findtext("title") or "").strip()
                    webs.setdefault(cid, {}).setdefault(orden, []).append([ini, fin, t])
            e.clear()
        n = 0
        for cid, por_orden in webs.items():
            progs = elegir(por_orden)
            n += len(progs)
            for nombre in por_id[cid]:
                salida.setdefault(nombre, []).extend(progs)
        print("grab.xml", n, "programas", file=sys.stderr)
    for v in salida.values():
        v.sort()
        # quita duplicados exactos (varios feeds del mismo canal)
        v[:] = [p for i, p in enumerate(v) if i == 0 or p[:2] != v[i - 1][:2]]
    json.dump({"generado": ahora, "canales": salida}, open("guia.json", "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    print(len(salida), "de", len(tabla), "canales con guía", file=sys.stderr)


if __name__ == "__main__":
    main()
