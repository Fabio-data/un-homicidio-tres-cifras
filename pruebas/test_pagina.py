import csv
import re
import unittest
from pathlib import Path

import duckdb

HTML = Path("sitio/index.html").read_text(encoding="utf-8")


class Pagina(unittest.TestCase):
    def setUp(self):
        self.con = duckdb.connect("homicidios.duckdb", read_only=True)

    def test_la_portada_muestra_los_totales_de_la_base(self):
        portada = HTML[HTML.index('class="cifras"') : HTML.index("</section>")]
        mostradas = [
            int(n.replace(".", "")) for n in re.findall(r"<b>([\d.]+)</b>", portada)
        ]
        [reales] = self.con.sql("""
            select sum(victimas) filter (fuente = 'mindefensa'),
                sum(victimas) filter (fuente = 'medicina_legal'),
                sum(victimas) filter (fuente = 'fiscalia')
            from stg_homicidios
            where anio = (
                select max(anio) from conciliacion_nacional
                where fuente_a = 'medicina_legal' and fuente_b = 'fiscalia'
            )
        """).fetchall()
        self.assertEqual(mostradas, list(reales))

    def test_la_matriz_y_el_csv_traen_todas_las_filas(self):
        [(filas,)] = self.con.sql(
            "select count(*) from conciliacion_departamento"
        ).fetchall()
        with open("sitio/conciliacion.csv", encoding="utf-8") as f:
            self.assertEqual(len(list(csv.DictReader(f))), filas)
        self.assertEqual(HTML.count("data-v="), filas)


if __name__ == "__main__":
    unittest.main()
