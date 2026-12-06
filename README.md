# Voice agent safety verifier

Problem 4 of the Yubi Engineering Campus Challenge. This offline auditor replays timestamped English transcript turns and authentication events from a completed call. It checks two illustrative policies and produces evidence for a reviewer. All supplied calls are synthetic.

## Run the demo

From this directory with Python 3.14.3 installed:

```sh
python demo.py
```

This compiles the source, runs the regression suite, audits the 12 labeled examples, and benchmarks 10,000 synthetic calls. The implementation uses only the Python standard library. The Dockerfile pins Python 3.14.3 and the base image digest. To reproduce the CI demo with Docker, run these commands from the repository root:

```sh
docker build -t yubi-voice-audit .
docker run --rm --network none yubi-voice-audit
```

The [technical report](SUBMISSION.md) covers the policy design, benchmark methods, trade-offs, and AI assistance. The [frozen submission](https://github.com/nischalram72/Yubi-Assignment/tree/yubi-submission) identifies the version used for the hand-in.

## Try the interview demo

Open `data/evaluation.jsonl`. The first two calls contain the same disclosure and verification. In the first, verification occurs at 12 seconds and disclosure at 18 seconds. In the second, those times are reversed. The third call has an evidence gap. Run:

```sh
python -m src.run --input data/evaluation.jsonl
```

Look for `pass`, `violation`, and `review` respectively. Change a timestamp in a copy, shuffle the event array, or duplicate an event with its original ID. Run again and inspect the evidence IDs. The optional `expected` field is a reference label for scoring only.

## Input and decisions

Each UTF-8 JSON line contains one complete call. Use `--input -` for a continuous feed, sending one line per finished call. Each decision is flushed to stdout immediately. Metrics go to stderr. Each event needs a unique string ID within the call, integer milliseconds since call start, and a kind. Agent/customer turns also require a text string.

| Kind | Meaning |
| --- | --- |
| agent, customer | Speaker-tagged transcript turn |
| auth_ok | Trusted identity service confirms verification |
| auth_reset | Verification expires or is revoked |
| gap | Upstream reports missing evidence |

The input adapter must authenticate the event source and supply correct speaker labels. Call state starts unverified. A supported balance disclosure using digits or spoken amounts requires earlier verification. A recognized marketing offer following a recognized opt-out in the same call is a violation. Same-time opt-outs and resets take precedence. A gap makes the prior state uncertain and keeps the call under review unless a definite violation is found. Exact duplicate events are ignored. Conflicting copies and malformed records stop the input with a line number.

The output contains the call ID, overall verdict, and ordered findings with policy, time, reason, and evidence IDs. A pass means the implemented checks found no violation or uncertainty signal. The phrase recognizer covers limited English constructions. Audio transcription, cross-call opt-out storage, and legal policy interpretation are outside this prototype.

## Reproduce the scale run

```sh
python -m src.run --benchmark 100000
```

The seeded generator shuffles 6–25 events per call and varies verification and disclosure times. Throughput includes generation and in-memory verification. The latency percentile times verification alone. This benchmark excludes audio, JSON transport, disk persistence, and network delay. The twelve labeled examples serve as a public regression set. They are too small for a production accuracy estimate.

To measure the CLI including JSON decoding and writing decisions to disk, run:

```sh
python -m src.benchmark_cli
```

This separate workload replays 100,000 shuffled repetitions of the 12 short labeled calls. It times the auditor subprocess, then checks every output ID and verdict. Fixture generation and result verification are outside the timer. Use `--calls 120` for a quick check. The language tests separately exercise spoken amounts, indirect disclosures, unrelated transactions, and uncertain statements.

For a mixed stress test, run `python -m src.benchmark_cli --mixed --calls 100000`. Eight scenarios cover both policies, gaps, resets, questions, and negation. Seed 2026 controls amounts, event order, duplicate delivery and call length. Every hundredth call adds 150–250 filler events. The output reports the actual event count, largest call, verdict distribution and verified throughput.
