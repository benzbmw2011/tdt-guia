import json
import os
import sys
import unittest

RAIZ = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, RAIZ)
import generar as G
import partidos as P


def espn(**comp):
    base = {"competitors": [
        {"homeAway": "home", "team": {"displayName": "Rayo Vallecano", "logo": "https://x/101.png"}},
        {"homeAway": "away", "team": {"displayName": "Getafe", "logo": "https://x/2922.png"}}]}
    base.update(comp)
    return {"id": "1", "date": "2027-01-02T13:00Z", "competitions": [base]}


class Extras(unittest.TestCase):
    def test_espn_con_todo(self):
        p = P.partido_espn(espn(venue={"fullName": "Estadio de Vallecas"}, timeValid=True))
        self.assertEqual(p["escudo_local"], "https://x/101.png")
        self.assertEqual(p["escudo_visitante"], "https://x/2922.png")
        self.assertEqual(p["estadio"], "Estadio de Vallecas")
        self.assertNotIn("sin_hora", p)
        self.assertEqual((p["local"], p["visitante"]), ("Rayo Vallecano", "Getafe"))

    def test_espn_sin_hora_ni_estadio(self):
        ev = espn(timeValid=False)
        for c in ev["competitions"][0]["competitors"]:
            del c["team"]["logo"]
        p = P.partido_espn(ev)
        self.assertTrue(p["sin_hora"])
        for clave in ("escudo_local", "escudo_visitante", "estadio"):
            self.assertNotIn(clave, p)

    def test_tsdb(self):
        ev = {"idEvent": "7", "dateEvent": "2026-12-20", "strTime": "18:00:00", "strHomeTeam": "A",
              "strAwayTeam": "B", "strHomeTeamBadge": "https://x/a.png", "strAwayTeamBadge": None,
              "strVenue": "Arcul de Triumf"}
        p = P.partido_tsdb(ev)
        self.assertEqual(p["id"], "tsdb7")
        self.assertEqual(p["escudo_local"], "https://x/a.png")
        self.assertEqual(p["estadio"], "Arcul de Triumf")
        self.assertNotIn("escudo_visitante", p)
        self.assertNotIn("sin_hora", p)
        self.assertTrue(P.partido_tsdb(dict(ev, strTime="00:00:00"))["sin_hora"])

    def test_solo_https(self):
        self.assertEqual(P.extras("http://x/a.png", "", " ", False), {})


class Fuentes(unittest.TestCase):
    def test_direccion_de_cada_guia(self):
        self.assertIn("iptv-epg.org/files/epg-uy.", G.url_guia("uy"))
        self.assertIn("epg_ripper_BEIN1.", G.url_guia("share:BEIN1"))

    def test_alias_apunta_a_canales_de_la_tabla(self):
        with open(os.path.join(RAIZ, "alias.json"), encoding="utf-8") as f:
            alias = json.load(f)
        with open(os.path.join(RAIZ, "canales.json"), encoding="utf-8") as f:
            ids = set(json.load(f).values())
        self.assertEqual(set(alias) - ids, set())


if __name__ == "__main__":
    unittest.main()
