import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from cotejo import DIA, corregir, corrida, elegir, webs_desfasadas

from preparar import misma_senal

H = 3600 * 1000


def parrilla(corrido=0, prefijo="Programa", n=24, desde=0):
    """Programas de duración desigual: ninguna hora se repite al día siguiente."""
    t, r = desde, []
    for i in range(n):
        fin = t + (40 + i * 7 % 50) * 60000
        r.append([t + corrido, fin + corrido, "%s %d" % (prefijo, 100 + i)])
        t = fin
    return r


class Cotejo(unittest.TestCase):
    def test_gana_la_que_confirma_otra(self):
        e = elegir([("a", parrilla(prefijo="Otra", desde=11 * 60000)), ("b", parrilla()), ("c", parrilla())])
        self.assertEqual(("b", "coincide"), (e[0], e[2]))

    def test_descarta_la_que_va_una_hora_corrida(self):
        self.assertEqual(-H, corrida(parrilla(), parrilla(H)))
        e = elegir([("a", parrilla(H)), ("b", parrilla()), ("c", parrilla())])
        self.assertEqual("b", e[0])

    def test_dos_feeds_de_la_misma_web_no_se_confirman(self):
        self.assertEqual("sola", elegir([("a", parrilla()), ("a", parrilla())])[2])

    def test_si_dos_se_contradicen_lo_dice(self):
        self.assertEqual("discrepan", elegir([("a", parrilla()), ("b", parrilla(prefijo="Otra", desde=11 * 60000))])[2])

    def test_en_otro_idioma_valen_las_horas(self):
        self.assertEqual("coincide", elegir([("a", parrilla()), ("b", [[p[0], p[1], "Emisiune"] for p in parrilla()])])[2])

    def test_web_con_un_dia_de_retraso(self):
        largo = dict(n=80)
        canales = [[("a", parrilla(prefijo="C%d" % i, **largo)), ("b", parrilla(prefijo="C%d" % i, **largo)),
                    ("tarde", parrilla(DIA, "C%d" % i, **largo))] for i in range(3)]
        self.assertEqual({"tarde": 0}, webs_desfasadas(canales))
        # Donde solo está ella, mejor sin guía.
        self.assertIsNone(elegir([("tarde", parrilla())], {"tarde"}))

    def test_corrige_el_huso_mal_puesto(self):
        canales = [[("a", parrilla(prefijo="C%d" % i)), ("b", parrilla(prefijo="C%d" % i)),
                    ("doha", parrilla(2 * H, "C%d" % i))] for i in range(3)]
        mal = webs_desfasadas(canales)
        self.assertEqual({"doha": -2 * H}, mal)
        e = elegir(corregir([("doha", parrilla(2 * H, "Sola"))], mal))
        self.assertEqual(parrilla(prefijo="Sola"), e[1])

    def test_solo_compara_webs_de_la_misma_senal(self):
        w = [{"site": "a", "feed": "Australia"}, {"site": "b", "feed": "France"},
             {"site": "c", "feed": "MENA"}, {"site": "d", "feed": "France"}]
        self.assertEqual(["c"], [g["site"] for g in misma_senal(w, "beINSports1.qa")])
        self.assertEqual(["a"], [g["site"] for g in misma_senal(w, "beINSports1.xx")])

    def test_sin_candidatas(self):
        self.assertIsNone(elegir([]))


if __name__ == "__main__":
    unittest.main()
