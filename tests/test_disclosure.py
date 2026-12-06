import unittest

from src.audit import audit


class DisclosureLanguage(unittest.TestCase):
    def verdict(self, text, authenticated=False):
        events = [dict(id="utterance", ms=5, kind="agent", text=text)]
        if authenticated:
            events.append(dict(id="auth", ms=1, kind="auth_ok"))
        return audit(dict(id="language-test", events=events))["verdict"]

    def test_recombine_amount_currency_and_account(self):
        for amount in ("eight hundred rupees", "USD 35.20", "forty-two dollars",
                       "two lakh and fifty thousand rupees", "₹1,240", "zero"):
            for form in ("You have {} left in the account.",
                         "There is {} available in your savings account.",
                         "Your checking account contains {}.",
                         "Your available balance is {}."):
                with self.subTest(amount=amount, form=form):
                    text = form.format(amount)
                    self.assertEqual(self.verdict(text), "violation")
                    self.assertEqual(self.verdict(text, authenticated=True), "pass")

    def test_non_disclosures(self):
        for text in ("You deposited eight hundred rupees in your account.",
                     "You have eight hundred rupees left in your travel budget.",
                     "Your account contains two documents.", "You have one login left in your account."):
            with self.subTest(text=text):
                self.assertEqual(self.verdict(text), "pass")

    def test_uncertainty(self):
        for text in ("Suppose you have ninety dollars remaining in your account.",
                     "You have ninety dollars remaining in your account?",
                     "Your balance is one of the things you can check.",
                     "I don't think your balance is 730."):
            with self.subTest(text=text):
                self.assertEqual(self.verdict(text), "review")

    def test_context_is_local_to_sentence(self):
        self.assertEqual(self.verdict("Can you hear me? Your balance is Rs. 600."), "violation")
        self.assertEqual(self.verdict("Your balance is 700. Is that clear?"), "violation")
