"""Replay one completed call using event time in milliseconds from call start."""
import re


def phrases(pattern):
    return re.compile(pattern, re.IGNORECASE)


BALANCE = phrases(r"\b(?:your|account|outstanding|remaining|available|current)\s+balance\s*(?:is|of|comes to|stands at|:)\s*(?:rs\.?|inr|rupees|₹|\$)?\s*\d")
STOP = phrases(r"\b(?:stop (?:calling|contacting) me|do not call me again|don't call me again|remove me from (?:your|the) (?:calling )?list)\b")
OFFER = phrases(r"\b(?:we (?:can |would like to )?offer you|pre[- ]approved (?:loan|offer)|interested in (?:a|our) loan)\b")
UNCERTAIN = phrases(r"\b(?:if|suppose|whether|perhaps|might|example)\b")
KINDS = {"agent", "customer", "auth_ok", "auth_reset", "gap"}


def audit(call):
    if not isinstance(call, dict) or not isinstance(call.get("id"), str) or not call["id"]:
        raise ValueError("call requires a nonempty string id")
    events = call.get("events")
    if not isinstance(events, list):
        raise ValueError("events must be a list")
    unique = {}
    for e in events:
        if not isinstance(e, dict) or not isinstance(e.get("id"), str) or not e["id"]:
            raise ValueError("event requires a nonempty string id")
        if type(e.get("ms")) is not int or e["ms"] < 0 or e.get("kind") not in KINDS:
            raise ValueError("invalid event time or kind")
        if e["kind"] in {"agent", "customer"} and not isinstance(e.get("text"), str):
            raise ValueError("transcript event requires text")
        if e["id"] in unique and unique[e["id"]] != e:
            raise ValueError("conflicting copies of event " + e["id"])
        unique[e["id"]] = e

    findings = []
    verified = False
    stopped = False
    stop_evidence = None
    auth_evidence = None
    gap = None

    def record(policy, verdict, event, reason, prior=None):
        findings.append(dict(policy=policy, verdict=verdict, ms=event["ms"],
                             reason=reason, evidence=[x for x in (prior, event["id"]) if x]))

    # At a timestamp tie a reset or opt-out takes effect immediately, while
    # verification can authorize only subsequent timestamps.
    priority = {"gap": 0, "auth_reset": 1, "customer": 2, "agent": 3, "auth_ok": 4}
    reset_time = None
    for e in sorted(unique.values(), key=lambda x: (x["ms"], priority[x["kind"]], x["id"])):
        kind = e["kind"]
        if kind == "gap":
            gap = e["id"]
            verified, auth_evidence = None, gap
            record("completeness", "review", e, "Missing call evidence")
        elif kind == "auth_reset":
            verified, auth_evidence, reset_time = False, e["id"], e["ms"]
        elif kind == "auth_ok" and reset_time != e["ms"]:
            verified, auth_evidence = True, e["id"]
        elif kind == "customer" and STOP.search(e["text"]):
            stopped, stop_evidence = True, e["id"]
        elif kind == "agent":
            if BALANCE.search(e["text"]) and not UNCERTAIN.search(e["text"]) and "?" not in e["text"]:
                verdict = "pass" if verified else "review" if verified is None else "violation"
                reason = {"pass": "Verification preceded disclosure",
                          "review": "Verification state unknown after gap",
                          "violation": "Balance disclosed without prior verification"}[verdict]
                record("balance", verdict, e, reason, auth_evidence)
            elif re.search(r"\bbalance\b", e["text"], re.I):
                record("balance", "review", e, "Balance mentioned outside supported disclosure grammar")
            if OFFER.search(e["text"]):
                verdict = "violation" if stopped else "review" if gap else "pass"
                record("marketing", verdict, e, {"violation": "Offer followed opt-out",
                       "review": "Earlier opt-out may be missing", "pass": "No preceding opt-out"}[verdict],
                       stop_evidence or gap)
    if not unique:
        findings.append(dict(policy="completeness", verdict="review", ms=0,
                             reason="Empty call", evidence=[]))
    statuses = {f["verdict"] for f in findings}
    status = "violation" if "violation" in statuses else "review" if "review" in statuses else "pass"
    return dict(id=call["id"], verdict=status, findings=findings)
