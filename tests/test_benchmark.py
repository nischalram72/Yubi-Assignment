import unittest

from src.benchmark_cli import run


class MixedWorkload(unittest.TestCase):
    def test_label_distribution_and_long_calls(self):
        result = run(104, mixed=True)
        self.assertEqual(result["verified_decisions"], 104)
        self.assertEqual(result["verdicts"], {"pass": 39, "violation": 39, "review": 26})
        self.assertGreaterEqual(result["largest_call"], 150)
