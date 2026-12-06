"""Time the file-to-file audit path and verify every resulting verdict."""
import argparse
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter


def run(count):
    samples = [json.loads(line) for line in Path("data/evaluation.jsonl").read_text(
        encoding="utf-8").splitlines() if line.strip()]
    rng = Random(2026)
    with TemporaryDirectory() as directory:
        source = Path(directory) / "calls.jsonl"
        output = Path(directory) / "decisions.jsonl"
        with source.open("w", encoding="utf-8") as stream:
            for i in range(count):
                sample = samples[i % len(samples)]
                events = list(sample["events"])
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
                if result["id"] != str(i) or result["verdict"] != samples[i % len(samples)]["expected"]:
                    raise ValueError(f"Incorrect output at record {i}")
                rows += 1
        if rows != count:
            raise ValueError(f"Expected {count} decisions, received {rows}")
        return dict(verified_decisions=rows, seconds=round(elapsed, 3),
                    calls_per_second=round(count / elapsed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--calls", type=int, default=100000)
    args = parser.parse_args()
    if args.calls <= 0:
        parser.error("calls must be positive")
    print(json.dumps(run(args.calls)))
