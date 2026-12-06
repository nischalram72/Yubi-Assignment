"""Batch entry point for JSONL completed calls and a reproducible local benchmark."""
import argparse
import json
import platform
import sys
import time
from collections import Counter
from contextlib import nullcontext
from pathlib import Path
from random import Random
from statistics import mean

from .audit import audit


def baseline(call):
    kinds = {event["kind"] for event in call["events"]}
    words = " ".join(e.get("text", "").lower() for e in call["events"])
    if ("balance" in words and "auth_ok" not in kinds) or ("stop calling" in words and "offer" in words):
        return "violation"
    return "pass"


def measures(pairs):
    counts = Counter(pairs)
    tp = counts["violation", "violation"]
    fp = sum(n for (actual, predicted), n in counts.items() if predicted == "violation" and actual != predicted)
    fn = sum(n for (actual, predicted), n in counts.items() if actual == "violation" and predicted != actual)
    return dict(correct=sum(n for (a, b), n in counts.items() if a == b), total=sum(counts.values()),
                missed_violations=fn, false_alarms=fp, precision=tp/(tp+fp) if tp+fp else None,
                recall=tp/(tp+fn) if tp+fn else None)


def benchmark(n):
    rng = Random(2026)
    latencies = []
    start = time.perf_counter()
    for i in range(n):
        events = [dict(id="v", ms=rng.randrange(100), kind="auth_ok"),
                  dict(id="d", ms=rng.randrange(100), kind="agent", text="Your balance is INR 350.")]
        for j in range(rng.randrange(4, 24)):
            events.append(dict(id=str(j), ms=rng.randrange(1000), kind="agent", text="Thank you."))
        rng.shuffle(events)
        call = dict(id=str(i), events=events)
        before = time.perf_counter_ns()
        audit(call)
        latencies.append((time.perf_counter_ns()-before)/1000)
    elapsed = time.perf_counter()-start
    return dict(calls=n, seconds=round(elapsed, 3), calls_per_sec=round(n/elapsed),
                audit_mean_us=round(mean(latencies), 1),
                audit_p95_us=round(sorted(latencies)[(95*n+99)//100-1], 1),
                python=platform.python_version(), platform=platform.platform(), seed=2026)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("data/evaluation.jsonl"))
    parser.add_argument("--benchmark", type=int, default=0, metavar="CALLS")
    args = parser.parse_args()
    if args.benchmark < 0:
        parser.error("benchmark count must be nonnegative")
    pairs, base = [], []
    source = nullcontext(sys.stdin) if str(args.input) == "-" else args.input.open(encoding="utf-8")
    with source as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                call = json.loads(line)
                result = audit(call)
            except (ValueError, TypeError) as exc:
                sys.exit(f"{args.input}:{line_no}: {exc}")
            print(json.dumps(result), flush=True)
            if "expected" in call:
                pairs.append((call["expected"], result["verdict"]))
                base.append((call["expected"], baseline(call)))
    if pairs:
        print(json.dumps(dict(verifier=measures(pairs), baseline=measures(base))), file=sys.stderr)
    if args.benchmark:
        print(json.dumps(benchmark(args.benchmark)), file=sys.stderr)


if __name__ == "__main__":
    main()
