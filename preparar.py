#!/usr/bin/env python3
"""Crea channels.xml para los extractores de iptv-org/epg con los canales de canales.json que
no tienen guía alojada (fuentes.json). Elige un sitio web por canal según PREFERIDOS."""
import json
import urllib.request
from xml.sax.saxutils import quoteattr

PREFERIDOS = ["beinsports.com", "bein.com", "tvtv.us", "gatotv.com", "programme-tv.net",
              "canalplus.com", "m.tv.sms.cz", "mujtvprogram.cz", "programtv.onet.pl",
              "horizon.tv", "pickx.be", "tv.blue.ch", "tv.post.lu", "tvcesoir.fr",
              "tv-programme.telecablesat.fr", "nowplayer.now.com", "xumo.tv", "plex.tv",
              "i.mjh.nz"]


def main():
    tabla = json.load(open("canales.json", encoding="utf-8"))
    fuentes = json.load(open("fuentes.json", encoding="utf-8"))
    pend = sorted({i for i in tabla.values() if i not in fuentes})
    req = urllib.request.Request("https://iptv-org.github.io/api/guides.json",
                                 headers={"User-Agent": "tdt-guia"})
    guias = json.load(urllib.request.urlopen(req, timeout=120))
    por = {}
    for g in guias:
        if g.get("channel") in pend:
            por.setdefault(g["channel"], []).append(g)
    filas, sin = [], []
    for cid in pend:
        c = por.get(cid)
        if not c:
            sin.append(cid)
            continue
        c.sort(key=lambda g: PREFERIDOS.index(g["site"]) if g["site"] in PREFERIDOS else 99)
        g = c[0]
        filas.append('  <channel site=%s site_id=%s lang=%s xmltv_id=%s>%s</channel>' % (
            quoteattr(g["site"]), quoteattr(g["site_id"]), quoteattr(g.get("lang") or "en"),
            quoteattr(cid), cid))
    open("channels.xml", "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<channels>\n' + "\n".join(filas) + "\n</channels>\n")
    print(len(filas), "canales para extraer;", len(sin), "sin sitio:", sin)


if __name__ == "__main__":
    main()
