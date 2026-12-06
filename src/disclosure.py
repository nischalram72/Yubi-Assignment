"""Recognize account amounts in English transcript turns."""
import re


NUMBER_WORD = (
    r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|"
    r"thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|lakh|"
    r"crore|million|billion)"
)
NUMBER = rf"(?:\d[\d,]*(?:\.\d+)?|{NUMBER_WORD}(?:[ -](?:and )?{NUMBER_WORD}){{0,12}})\b"
CURRENCY = r"(?:rs\.?|inr|rupees?|usd|dollars?|₹|\$)"
AMOUNT = rf"(?:{CURRENCY}\s*)?{NUMBER}(?:\s*{CURRENCY})?"
AMOUNT_END = r"(?=\s*(?:$|[.!?;,](?!\d)|as of\b|today\b|right now\b))"
DIRECT = rf"\b(?:your|account|outstanding|remaining|available|current)\s+balance\s*(?:is|of|comes to|stands at|:)\s*{AMOUNT}{AMOUNT_END}"
ACCOUNT = r"(?:your|the)\s+(?:(?:savings|current|checking)\s+)?account\b"
INDIRECT = rf"(?:\byou (?:have|have got)|\bthere is)\s+{AMOUNT}\s+(?:(?:left|remaining|available)\s+)?in\s+{ACCOUNT}"
HOLDINGS = rf"\byour\s+(?:(?:savings|current|checking)\s+)?account\s+(?:holds|contains)\s+{AMOUNT}{AMOUNT_END}"
DISCLOSURE = re.compile(rf"(?:{DIRECT}|{INDIRECT}|{HOLDINGS})", re.I)
UNCERTAIN = re.compile(
    r"\b(?:if|suppose|whether|perhaps|might|example|hypothetically|"
    r"probably|around|approximately|roughly|think|imagine|not|never)\b|\?|n't\b", re.I
)
SENTENCE_BREAK = re.compile(r"(?<=[?!;])\s*|(?<!\bRs\.)(?<=\.)\s+(?=[A-Za-z])", re.I)
BALANCE_WORD = re.compile(r"\bbalance\b", re.I)


def disclosure_status(text):
    """Return confirmed, review, or None for the strongest finding in the turn."""
    if not re.search(r"balance|account", text, re.I):
        return None
    status = None
    for sentence in SENTENCE_BREAK.split(text):
        if DISCLOSURE.search(sentence):
            if not UNCERTAIN.search(sentence):
                return "confirmed"
            status = "review"
        elif BALANCE_WORD.search(sentence):
            status = "review"
    return status
