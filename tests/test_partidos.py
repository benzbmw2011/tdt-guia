import os
import sys
import unittest
from datetime import timezone, timedelta, datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import partidos as P

BAR = ["barcelona", "barca", "fc barcelona"]
MAD = ["real madrid", "r madrid"]


class Coincidencias(unittest.TestCase):
    def test_dos_equipos_si(self):
        self.assertTrue(P.coincide("LALIGA EA SPORTS: FC Barcelona - Real Madrid", BAR, MAD))
        self.assertTrue(P.coincide("Real Madrid x Barça", BAR, MAD))

    def test_un_solo_equipo_no(self):
        self.assertFalse(P.coincide("LALIGA: Real Madrid - CA Osasuna", BAR, MAD))

    def test_resumenes_y_repeticiones_no(self):
        self.assertFalse(P.coincide("Resúmenes LALIGA: FC Barcelona - Real Madrid", BAR, MAD))
        self.assertFalse(P.coincide("Replay: Barcelona vs Real Madrid", BAR, MAD))

    def test_united_abreviado(self):
        united = P.alias_de("Manchester United")
        self.assertTrue(P.coincide("Premier League: Arsenal - Manchester Utd", ["arsenal"], united))

    def test_otro_deporte_no(self):
        val = ["valencia"]
        self.assertFalse(P.coincide("Euroliga de baloncesto: Real Madrid - Valencia Basket", MAD, val))
        self.assertTrue(P.coincide("LALIGA EA SPORTS: Valencia CF - Real Madrid", MAD, val))

    def test_filiales_y_femenino_no(self):
        self.assertFalse(P.coincide("Barcelona Atlètic - Real Madrid", BAR, MAD))
        self.assertFalse(P.coincide("Liga F: Real Madrid - Barcelona", BAR, MAD))

    def test_acentos_y_palabra_entera(self):
        self.assertFalse(P.coincide("Barcelonés - Real Madrid", BAR, MAD))


class Alias(unittest.TestCase):
    def test_quita_prefijos_y_usa_extra(self):
        a = P.alias_de("RCD Espanyol", ["Espanyol de Barcelona"])
        self.assertIn("espanyol", a)
        self.assertIn("espanyol de barcelona", a)

    def test_rival_cualquiera_coincide(self):
        self.assertTrue(P.coincide("LALIGA: Real Madrid - CA Osasuna", MAD, P.alias_de("Osasuna")))
        self.assertFalse(P.coincide("LALIGA: Real Madrid - Getafe", MAD, P.alias_de("Osasuna")))


class Ventanas(unittest.TestCase):
    def test_solapa(self):
        k = 1_000_000_000_000
        self.assertTrue(P.solapa(k - 30 * 60000, k + 120 * 60000, k))   # previa que cubre el inicio
        self.assertFalse(P.solapa(k - 300 * 60000, k - 200 * 60000, k))  # acabó mucho antes
        self.assertFalse(P.solapa(k + 90 * 60000, k + 200 * 60000, k))   # empieza mucho después

    def test_ventana_hasta_fin_de_manana(self):
        z = timezone(timedelta(hours=1))
        ahora = int(datetime(2026, 12, 18, 23, 30, tzinfo=z).timestamp() * 1000)
        desde, hasta = P.ventana(ahora, z)
        self.assertEqual(hasta, int(datetime(2026, 12, 20, 0, 0, tzinfo=z).timestamp() * 1000))
        self.assertEqual(desde, ahora - 2 * 3600000)

    def test_pais(self):
        self.assertEqual(P.pais_de("Eurosport 1 (Francia)"), "Francia")
        self.assertEqual(P.pais_de("Real Madrid TV"), "España")
        self.assertEqual(P.pais_de("Digi Sport 1", {"Digi Sport 1": "DigiSport1.ro"}), "Rumanía")


class TestDirectoDesplazado(unittest.TestCase):
    def test_live_un_dia_despues_se_acepta_y_repeticion_no(self):
        alias = {"Barcelona": P.alias_de("Barcelona", ["barca"]), "Real Sociedad": P.alias_de("Real Sociedad")}
        k = 1_000_000_000_000
        h = 3600000
        fuentes = [("Digi Sport 1", "Rumanía", [(k + 24 * h, k + 26 * h, "LIVE La Liga: Barcelona-Real Sociedad Etapa 17")]),
                   ("Digi Sport 2", "Rumanía", [(k + 29 * h, k + 31 * h, "La Liga: Barcelona-Real Sociedad Etapa 17")]),
                   ("Prima Sport 1", "Rumanía", [(k + 24 * h, k + 26 * h, "Barcelona – Real Sociedad")]),
                   ("Movistar", "España", [(k + 24 * h, k + 26 * h, "Barcelona - Real Sociedad")])]
        partido = {"local": "Barcelona", "visitante": "Real Sociedad", "inicio_ms": k}
        r = P.canales_de(partido, alias, fuentes)
        # Rumanía: la guía desplaza un día (se corrige la hora); una repetición a otra hora no vale;
        # fuera de Rumanía un programa un día después no es el partido.
        self.assertEqual([c["canal"] for c in r], ["Digi Sport 1", "Prima Sport 1"])
        self.assertEqual(r[1]["inicio_ms"], k)


class TestProximos(unittest.TestCase):
    def test_primera_jornada(self):
        h = 3600000
        ps = [{"inicio_ms": 100 * h}, {"inicio_ms": 110 * h}, {"inicio_ms": 130 * h}, {"inicio_ms": 10 * h}]
        r = P.primera_jornada(ps, 50 * h)
        self.assertEqual([p["inicio_ms"] for p in r], [100 * h, 110 * h])
        self.assertEqual(P.primera_jornada(ps, 200 * h), [])


if __name__ == "__main__":
    unittest.main()
