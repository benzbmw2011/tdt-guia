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

    def test_elige_la_primera_web_que_da_programas(self):
        self.assertEqual([[3, 4, "b"]], generar.elegir({"3": [[5, 6, "c"]], "2": [[3, 4, "b"]]}))
        self.assertEqual([], generar.elegir({}))


if __name__ == "__main__":
    unittest.main()
