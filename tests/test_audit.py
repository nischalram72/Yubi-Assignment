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

    def test_marketing_scope(self):
        for text, expected in [
            ("There is no pre-approved loan.", "pass"),
            ("Your pre-approved offer is not available.", "pass"),
            ("Did you receive a pre-approved offer?", "pass"),
            ("Did we offer you a loan yesterday", "pass"),
            ("Are you interested in a loan?", "violation"),
            ("We offer you a loan with no fees.", "violation"),
            ("We cannot offer you credit, but would you like a loan?", "violation"),
        ]:
            with self.subTest(text=text):
                self.assertEqual(run(self.s, event("agent", 6, text))["verdict"], expected)

    def test_opt_out_variations(self):
        for text in ("No more promotional calls.", "Take my number off your marketing list.",
                     "Please don't contact me.", "I don’t want any more calls.",
                     "Add me to your do-not-call list."):
            with self.subTest(text=text):
                self.assertEqual(run(event("customer", 1, text), self.o)["verdict"], "violation")
        self.assertEqual(run(event("customer", 1, "Don't stop calling me."), self.o)["verdict"], "pass")
