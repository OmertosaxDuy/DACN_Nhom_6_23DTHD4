import unittest
from metrics import score, labels


def row(id, status="ok", labels=()):
    return dict(id=id,status=status,labels=list(labels),seconds=1.0,model_calls=1)


class MetricsTests(unittest.TestCase):
    def test_exact_and_multilabel(self):
        gold={"a":{"file_discovery","system_discovery"},"b":set()}
        result=score(gold,[row("a",labels=["file_discovery"]),row("b")])
        self.assertEqual(result["exact_accuracy"],.5)
        self.assertAlmostEqual(result["micro_f1"],2/3)

    def test_failed_empty_is_not_correct(self):
        result=score({"a":set()},[row("a","timeout")])
        self.assertEqual(result["exact_accuracy"],0)
        self.assertEqual(result["coverage"],0)
        self.assertIsNone(result["micro_f1"])

    def test_abstention_counts_false_negative(self):
        result=score({"a":{"file_discovery"}},[row("a","abstain")])
        self.assertEqual(result["per_label"]["file_discovery"]["fn"],1)
        self.assertEqual(result["micro_f1"],0)

    def test_missing_prediction_fails(self):
        with self.assertRaises(ValueError):
            score({"a":set()},[])

    def test_duplicate_fails(self):
        with self.assertRaises(ValueError):
            score({"a":set()},[row("a"),row("a")])

    def test_empty_label_must_be_explicit(self):
        self.assertEqual(labels("[]"),set())
        with self.assertRaises(ValueError):
            labels("")
