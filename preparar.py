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


WEBS = 3
# Un mismo id tiene señales distintas según el país («beIN Sports 1» de Catar, Francia, Australia…).
SENAL = {"qa": "MENA"}


def misma_senal(guias, cid):
    """Solo las webs de una señal: la de SENAL o, si no hay, la de la primera web. Mezclarlas
    haría que dos webs de otro país se confirmaran entre sí."""
    senal = SENAL.get(cid.rsplit(".", 1)[-1])
    if senal not in [g.get("feed") for g in guias]:
        senal = guias[0].get("feed")
    return [g for g in guias if g.get("feed") == senal]


def main():
    tabla = json.load(open("canales.json", encoding="utf-8"))
    fuentes = json.load(open("fuentes.json", encoding="utf-8"))
    alias = json.load(open("alias.json", encoding="utf-8"))
    cotejo = json.load(open("candidatos.json", encoding="utf-8"))
    # Los que ya tienen dos webs que comparar no necesitan extractor; con una, sirve de testigo.
    def webs(i):
        return set(fuentes.get(i, [])) | set(alias.get(i, [])[:1]) | {w for w, _ in cotejo.get(i, [])}
    pend = sorted({i for i in tabla.values() if len(webs(i)) < 2})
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
        sitios = []
        for g in misma_senal(c, cid):
            if g["site"] not in [x["site"] for x in sitios]:
                sitios.append(g)
        # "@1", "@2"…: generar.py se queda con la primera web que haya dado programas.
        for orden, g in enumerate(sitios[:WEBS], 1):
            filas.append('  <channel site=%s site_id=%s lang=%s xmltv_id=%s>%s</channel>' % (
                quoteattr(g["site"]), quoteattr(g["site_id"]), quoteattr(g.get("lang") or "en"),
                quoteattr("%s@%d" % (cid, orden)), cid))
    open("channels.xml", "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<channels>\n' + "\n".join(filas) + "\n</channels>\n")
    print(len(filas), "extracciones;", len(sin), "sin sitio:", sin)


if __name__ == "__main__":
    main()
