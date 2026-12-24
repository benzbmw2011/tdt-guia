import os
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import generar  # noqa: E402
import partidos  # noqa: E402


class Fuentes(unittest.TestCase):
    def test_calendario_pide_un_mes_cada_vez(self):
        pedidas = []

        def falso(url):
            pedidas.append(url.split("dates=")[1].split("&")[0])
            return {"events": []}

        real, partidos.descargar = partidos.descargar, falso
        try:
            dias = [datetime(2026, 12, 31, tzinfo=timezone.utc), datetime(2027, 1, 1, tzinfo=timezone.utc),
                    datetime(2027, 1, 2, tzinfo=timezone.utc)]
            partidos.calendario("uefa.champions", dias)
        finally:
            partidos.descargar = real
        self.assertEqual(["202612", "202701"], pedidas)

    def test_junta_las_webs_de_un_canal_sin_repetir(self):
        self.assertEqual([("es", "A.es"), ("dobleM", "A HD"), ("share:ES1", "A")],
                         generar.candidatos_de("A.es", {"A.es": ["es"]}, {"A.es": ["dobleM", "A HD"]},
                                               {"A.es": [["es", "A.es"], ["share:ES1", "A"]]}))

    def test_con_poco_que_comparar_vale_la_primera_web(self):
        e = generar.elegir([("grab1", [[3, 4, "b"]]), ("grab2", [[3, 4, "c"]])])
        self.assertEqual(("grab1", "sola"), (e[0], e[2]))


if __name__ == "__main__":
    unittest.main()
