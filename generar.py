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


def hora(s):
    # 20261218103000 +0100
    return int(datetime.strptime(s.replace(" ", ""), "%Y%m%d%H%M%S%z").timestamp() * 1000)


def descargar(cc):
    req = urllib.request.Request(BASE.format(cc), headers={"User-Agent": "tdt-guia"})
    return urllib.request.urlopen(req, timeout=300)


def main():
    tabla = json.load(open("canales.json", encoding="utf-8"))
    por_id = {}
    for nombre, cid in tabla.items():
        por_id.setdefault(cid, []).append(nombre)
    # fuentes.json: id de iptv-org -> países cuya guía alojada lo contiene.
    fuentes = json.load(open("fuentes.json", encoding="utf-8"))
    paises = sorted({cc for cid in por_id for cc in fuentes.get(cid, [])})
    ahora = int(time.time() * 1000)
    hasta = ahora + HORAS * 3600 * 1000
    salida = {}
    for cc in paises:
        # Los ids de la guía pueden llevar "@feed" detrás ("ESPN.us@East").
        quiero = {i for i in por_id if cc in fuentes.get(i, [])}
        try:
            r = descargar(cc)
        except Exception as e:  # país sin guía: se salta
            print(cc, "sin guía:", e, file=sys.stderr)
            continue
        n = 0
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
                        for nombre in por_id[cid]:
                            salida.setdefault(nombre, []).append([ini, fin, t.strip()])
                        n += 1
                e.clear()
        print(cc, n, "programas", file=sys.stderr)
    # Resultado de los extractores por web (grab.xml), si existe: ids exactos de iptv-org.
    import os
    if os.path.exists("grab.xml"):
        n = 0
        for _, e in ET.iterparse("grab.xml"):
            if e.tag != "programme":
                continue
            cid = e.get("channel", "").split("@")[0]
            if cid in por_id:
                try:
                    ini, fin = hora(e.get("start")), hora(e.get("stop"))
                except Exception:
                    e.clear()
                    continue
                if fin > ahora and ini < hasta:
                    t = (e.findtext("title") or "").strip()
                    for nombre in por_id[cid]:
                        salida.setdefault(nombre, []).append([ini, fin, t])
                    n += 1
            e.clear()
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
