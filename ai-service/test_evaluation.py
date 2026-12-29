import unittest
from tempfile import TemporaryDirectory

from app.pipeline import extract
from evaluation.corpus import build, questions
from evaluation.run import rank, scores, threshold


class EvaluationTests(unittest.TestCase):
    def test_evidence_is_on_expected_page(self):
        with TemporaryDirectory() as folder:
            text = {}
            for path in build(folder):
                for page, chunk in extract(path):
                    text[path.stem, page] = text.get((path.stem, page), "") + " " + chunk
        self.assertEqual({page for _, page in text}, {1, 2, 3, 4})
        for q in questions():
            if q["document"]:
                with self.subTest(question=q["question"]):
                    self.assertIn(q["evidence"], text[q["document"], q["page"]])

    def test_questions(self):
        items = questions()
        self.assertEqual(len({q["question"] for q in items}), len(items))
        self.assertTrue(any(q["document"] is None for q in items))

    def test_metrics(self):
        result = [{"title": "a.pdf", "page": 1, "score": .6}, {"title": "a.pdf", "page": 2, "score": .3}]
        question = {"document": "a", "page": 2}
        self.assertEqual(rank(question, result), 2)
        self.assertIsNone(rank({"document": "b", "page": 1}, result))
        s = scores([{"rank": 1}, {"rank": 2}, {"rank": None}, {"rank": None}])
        self.assertEqual((s["recall@1"], s["recall@3"], s["mrr"]), (.25, .5, .375))
        rows = [{**question, "rank": 2, "results": result}, {"document": None, "rank": None, "results": result}]
        self.assertEqual(threshold(rows, .3), (1, 1, 0, 1))
        self.assertEqual(threshold(rows, .4), (0, 1, 0, 1))
        self.assertEqual(threshold(rows, .7), (0, 1, 1, 1))
