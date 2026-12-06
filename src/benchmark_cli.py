"""Time the file-to-file audit path and verify every resulting verdict."""
import argparse
from collections import Counter
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter


def mixed_call(i, rng):
    """Build a labeled timeline before shuffling its delivery order."""
    amount = rng.randrange(1, 10000)
    balance = f"Your balance's minus {amount} rupees at the moment."
    scenarios = (
        ("pass", [("auth_ok", ""), ("agent", balance)]),
        ("violation", [("agent", balance), ("auth_ok", "")]),
        ("review", [("gap", ""), ("agent", balance)]),
        ("violation", [("auth_ok", ""), ("auth_reset", ""), ("agent", balance)]),
        ("violation", [("customer", "Take my number off your marketing list."), ("agent", "Would you like a loan?")]),
        ("pass", [("customer", "No more sales calls."), ("agent", "Did you receive a pre-approved offer?")]),
        ("pass", [("customer", "Stop contacting me."), ("agent", "We do not have a pre-approved loan.")]),
        ("review", [("agent", "Suppose your balance is negative fifty.")]),
    )
    expected, turns = scenarios[i % len(scenarios)]
    events = [dict(id=str(j), ms=j + 1, kind=k, text=t) for j, (k, t) in enumerate(turns)]
    padding = rng.randrange(150, 251) if i % 100 == 0 else rng.randrange(2, 13)
    for j in range(padding):
        events.append(dict(id=f"f{j}", ms=rng.randrange(1000), kind="agent", text="Thank you."))
    events.append(rng.choice(events))
    return events, expected


def run(count, mixed=False):
    samples = [json.loads(line) for line in Path("data/evaluation.jsonl").read_text(
        encoding="utf-8").splitlines() if line.strip()]
    rng = Random(2026)
    labels = []
    event_count = 0
    largest_call = 0
    with TemporaryDirectory() as directory:
        source = Path(directory) / "calls.jsonl"
        output = Path(directory) / "decisions.jsonl"
        with source.open("w", encoding="utf-8") as stream:
            for i in range(count):
                if mixed:
                    events, expected = mixed_call(i, rng)
                else:
                    sample = samples[i % len(samples)]
                    events, expected = list(sample["events"]), sample["expected"]
                labels.append(expected)
                event_count += len(events)
                largest_call = max(largest_call, len(events))
                rng.shuffle(events)
                print(json.dumps(dict(id=str(i), events=events)), file=stream)

        start = perf_counter()
        with output.open("wb") as stream:
            subprocess.run([sys.executable, "-m", "src.run", "--input", str(source)],
                           stdout=stream, check=True)
        elapsed = perf_counter() - start
        rows = 0
        with output.open(encoding="utf-8") as stream:
            for i, line in enumerate(stream):
                result = json.loads(line)
                if i >= count or result["id"] != str(i) or result["verdict"] != labels[i]:
                    raise ValueError(f"Incorrect output at record {i}")
                rows += 1
        if rows != count:
            raise ValueError(f"Expected {count} decisions, received {rows}")
        return dict(verified_decisions=rows, seconds=round(elapsed, 3),
                    calls_per_second=round(count / elapsed), events=event_count,
                    largest_call=largest_call, verdicts=dict(Counter(labels)), seed=2026)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--calls", type=int, default=100000)
    parser.add_argument("--mixed", action="store_true", help="Generate varied policy cases and long calls")
    args = parser.parse_args()
    if args.calls <= 0:
        parser.error("calls must be positive")
    print(json.dumps(run(args.calls, args.mixed)))
