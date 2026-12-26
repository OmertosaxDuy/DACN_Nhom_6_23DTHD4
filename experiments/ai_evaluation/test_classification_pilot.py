import unittest
from classification_pilot import load_samples
from metrics import score

class PilotTests(unittest.TestCase):
    def test_reference_shape(self):
        rows = load_samples()
        self.assertEqual(len(rows),24)
        self.assertEqual(sum(not r["labels"] for r in rows),3)
        self.assertEqual(len({x for r in rows for x in r["labels"]}),7)

    def test_reference_self_score(self):
        rows = load_samples()
        gold = {r["id"]: set(r["labels"]) for r in rows}
        predictions = [dict(id=r["id"], labels=r["labels"], status="ok",
                            seconds=0, model_calls=0) for r in rows]
        result = score(gold,predictions)
        self.assertEqual(result["exact_accuracy"],1)
        self.assertEqual(result["micro_f1"],1)

    def test_abstention_not_correct_empty(self):
        result = score({"empty":set()},[dict(id="empty",labels=[],status="abstain",
                                             seconds=0,model_calls=0)])
        self.assertEqual(result["exact_accuracy"],0)
