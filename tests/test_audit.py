import itertools
import unittest
from concurrent.futures import ThreadPoolExecutor

from src.audit import audit


def event(kind, ms, text=""):
    return dict(kind=kind, ms=ms, id=f"{kind}-{ms}", text=text)


def run(*events):
    return audit(dict(id="example", events=list(events)))


class Invariants(unittest.TestCase):
    v = event("auth_ok", 2)
    d = event("agent", 3, "Your balance is Rs. 790.")
    g = event("gap", 1)
    s = event("customer", 4, "Do not call me again.")
    o = event("agent", 5, "We offer you a loan.")

    def test_order_and_retransmissions(self):
        target = run(self.g, self.v, self.d, self.s, self.o)
        self.assertEqual(target["verdict"], "violation")
        for perm in itertools.permutations([self.g, self.v, self.d, self.s, self.o]):
            self.assertEqual(run(*perm, self.o), target)

    def test_auth_boundary(self):
        for ms, status in [(1, "pass"), (3, "violation"), (4, "violation")]:
            self.assertEqual(run(event("auth_ok", ms), self.d)["verdict"], status)

    def test_same_time_reset_wins(self):
        self.assertEqual(run(self.v, event("auth_reset", 2), self.d)["verdict"], "violation")

    def test_gaps(self):
        self.assertEqual(run(self.g, self.d)["findings"][-1]["verdict"], "review")
        restored = run(self.g, self.v, self.d)
        self.assertEqual(restored["findings"][-1]["verdict"], "pass")
        self.assertEqual(restored["verdict"], "review")

    def test_opt_out_at_offer_time(self):
        result = run(event("customer", 5, "Stop calling me."), self.o)
        self.assertEqual(result["verdict"], "violation")
        self.assertEqual(result["findings"][0]["evidence"], ["customer-5", "agent-5"])

    def test_hypothetical_is_not_confirmed_disclosure(self):
        self.assertEqual(run(event("agent", 0, "Suppose your balance is 900."))["verdict"], "review")

    def test_isolation(self):
        inputs = [(self.v, self.d), (self.d,)] * 20
        with ThreadPoolExecutor(4) as pool:
            self.assertEqual([r["verdict"] for r in pool.map(lambda x: run(*x), inputs)],
                             ["pass", "violation"] * 20)

    def test_invalid_events(self):
        for e in [dict(self.d, ms=-1), dict(self.d, ms=True), dict(self.d, kind="unknown"),
                  dict(self.d, text=None), dict(self.d, id="")]:
            with self.assertRaises(ValueError):
                run(e)
        with self.assertRaises(ValueError):
            run(self.d, dict(self.d, text="conflicting copy"))

    def test_empty(self):
        self.assertEqual(run()["verdict"], "review")
