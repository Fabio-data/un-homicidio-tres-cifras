import unittest

from airflow.dag_processing.dagbag import DagBag


class PruebaDag(unittest.TestCase):
    def setUp(self):
        self.dagbag = DagBag(dag_folder="dags")

    def test_carga_sin_errores(self):
        self.assertEqual(self.dagbag.import_errors, {})
        self.assertIn("un_homicidio_tres_cifras", self.dagbag.dags)

    def test_concilia_despues_de_las_tres_fotos(self):
        dag = self.dagbag.dags["un_homicidio_tres_cifras"]
        self.assertEqual(
            dag.get_task("conciliar").upstream_task_ids,
            {"foto_mindefensa", "foto_medicina_legal", "foto_fiscalia"},
        )

    def test_reintenta_la_red_pero_no_las_pruebas_de_datos(self):
        dag = self.dagbag.dags["un_homicidio_tres_cifras"]
        self.assertEqual(dag.get_task("foto_fiscalia").retries, 3)
        self.assertEqual(dag.get_task("conciliar").retries, 0)


if __name__ == "__main__":
    unittest.main()
