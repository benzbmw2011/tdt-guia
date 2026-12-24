import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import generar as G  # noqa: E402
import partidos as P  # noqa: E402

CFG = json.load(open(os.path.join(os.path.dirname(__file__), "..", "config.json"), encoding="utf-8"))["alias"]


def casa(titulo, a, b):
    return P.coincide(titulo, P.alias_de(a, CFG.get(a, ())), P.alias_de(b, CFG.get(b, ())))


class Nombres(unittest.TestCase):
    def test_nombres_cortos_de_las_guias(self):
        for t, a, b in (("Premier League (T26/27): Aston Villa - Leeds", "Aston Villa", "Leeds United"),
                        ("Premier League (T26/27): Tottenham - Bournemouth", "Tottenham Hotspur", "AFC Bournemouth"),
                        ("Premier League (T26/27): Fulham - Brighton", "Fulham", "Brighton & Hove Albion"),
                        ("Ipswich x Brentford", "Ipswich Town", "Brentford"),
                        ("LaLiga: At. Madrid - Betis", "Atlético Madrid", "Real Betis"),
                        ("Ligue 1: Marsella - PSG", "Marseille", "Paris Saint-Germain")):
            self.assertTrue(casa(t, a, b), t)

    def test_no_confunde_los_de_la_misma_ciudad(self):
        self.assertFalse(casa("Newcastle - Manchester City", "Newcastle United", "Manchester United"))
        self.assertFalse(casa("Real Madrid - Betis", "Atlético Madrid", "Real Betis"))

    def test_quita_el_relleno(self):
        igual = [[1, 2, "Telediario"], [2, 3, "El tiempo"]]
        r = G.de_relleno({"a": igual, "b": list(igual), "c": igual, "d": igual, "e": [[1, 2, "MotoGP"]],
                          "f": [[5, 6, "x"]], "g": [[5, 6, "x"]]})
        self.assertEqual({"a", "b", "c", "d"}, r)


if __name__ == "__main__":
    unittest.main()
