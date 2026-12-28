import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from math import sqrt

import data
from engine import (Recommender, cosine, clusters, sparse, restore, confidence,
                    user_based, item_based)
from evaluate import evaluate


class CalculationTests(unittest.TestCase):
    def test_cosine(self):
        x, y = [5, 4, 5, 3, 5], [5, 5, 5, 3, 5]
        self.assertAlmostEqual(cosine(x, y), 104 / sqrt(100 * 109))
        self.assertEqual(cosine(x, [0]*5), 0)

    def test_single_link(self):
        sim = [[0, .95, .90, .85, .80], [.95, 0, .75, .70, .65],
               [.90, .75, 0, .60, .80], [.85, .70, .60, 0, .70],
               [.80, .65, .80, .70, 0]]
        self.assertEqual(clusters(sim, .85), [[0, 1, 2, 3], [4]])

    def test_sparse(self):
        rows = [[4, 0, 1], [0, 0, 0], [0, 5, 0]]
        formats = sparse(rows)
        self.assertEqual(formats["CSR"]["RowIndex"], [0, 2, 2, 3])
        self.assertEqual(formats["COO"]["Col"], [0, 2, 1])
        for result in restore(formats, 3, 3).values():
            self.assertEqual(result, rows)

    def test_filter(self):
        a = Recommender([[5, 2, 0], [3, 4, 0], [0, 0, 0]]).analysis(minimum=4)
        self.assertEqual(a["filtered"], [[5], [3]])
        self.assertTrue(a["checked"])

    def test_user_based(self):
        estimate = user_based([5, 5, 5, 5, 0], [5, 5, 3],
                              [(1, .9, 5), (2, .7, 1)])
        self.assertAlmostEqual(estimate, 4.125)

    def test_item_based(self):
        self.assertAlmostEqual(item_based([(2, .95, 5)]), 5)
        self.assertAlmostEqual(item_based([(1, .9, 4), (2, .6, 2)]), 3.2)
        self.assertIsNone(item_based([]))

    def test_confidence(self):
        c = confidence((.75, .25), (.85, .50))
        self.assertAlmostEqual(c["md"], .9625)
        self.assertAlmostEqual(c["mnd"], .625)
        self.assertAlmostEqual(c["ku"], .3375)

    def test_cold_start_and_missing_item(self):
        m = Recommender([[0, 0, 0], [3, 5, 0], [5, 4, 0]])
        self.assertEqual([(r["index"], r["score"]) for r in m.rank(0)], [(1, 4.5), (0, 4)])
        self.assertEqual(m.rank(1), [])

    def test_holdout(self):
        self.assertEqual(evaluate([[5, 0], [0, 2]])["average"], (0, 0, None))
        self.assertEqual(evaluate([[5], [1]])["user"], (2, 2, 4.0))

    def test_storage(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "test.db"
            data.initialize(path)
            u = data.create("Тест", path)
            data.rate(u, 0, 4, path)
            data.initialize(path)
            self.assertEqual(data.read(path)[1][u][0], 4)
            data.rate(u, 0, 0, path)
            self.assertEqual(data.read(path)[1][u][0], 0)


if __name__ == "__main__":
    unittest.main()
