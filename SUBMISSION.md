# Problem 4 – AI Voice Agent Safety & Invariant Verification

Candidate name: Vaddi Nischal Ram  
Institution and roll: Vellore Institute of Technology Chennai campus | 23BRS1048

GitHub repository: https://github.com/nischalram72/Yubi-Assignment  
Target commit hash: [View the frozen submission SHA](https://github.com/nischalram72/Yubi-Assignment/commit/yubi-submission) or run `git rev-parse yubi-submission`. In an exported Git archive: `$Format:%H$`.

## 1. Problem definition

At 100,000 calls per day, a reviewer needs to know which calls deserve attention and where to look within each call. This prototype audits completed English transcripts against two illustrative policies. A balance disclosure requires prior identity verification. Once a customer opts out of marketing, a subsequent offer in that call is a violation. The input contract assumes accurate speaker labels and authentication events from a trusted upstream service.

## 2. Solution approach and use case

1. Run `python demo.py` to compile the source, execute the tests, audit the sample calls and benchmark the verifier.
2. Compare the first two calls. Both include verification and a balance disclosure. Verification at 12 seconds permits disclosure at 18 seconds. Reversing the timestamps produces a violation at 12 seconds. Checking only for the presence of verification would miss it.
3. Inspect the third call. A missing segment leaves verification uncertain. The reviewer receives a review finding and the event IDs for both the gap and the disclosure.

## 3. Reviewer interface

The CLI accepts one completed call per JSON line from a file or standard input. Each output line contains the call ID, overall verdict and findings. Each finding includes its policy, timestamp in milliseconds, reason and evidence IDs. A reviewer can follow those IDs back to the source events. Benchmark and evaluation summaries go to standard error so downstream tools can consume the decisions directly.

## 4. System architecture and technical approach

`src/run.py` handles input, scoring and benchmarking. `src/audit.py` validates events, deduplicates them by ID and sorts them by call timestamp, tie priority and ID. The disclosure recognizer combines account context with numeric or spoken amounts. It scopes uncertainty to individual sentences. A per-call state machine then tracks verification, resets, evidence gaps and marketing opt-outs. Completing each call before replay lets late-arriving events take their correct place in the timeline. The trade-off is that the verifier cannot intervene mid-call.

## 5. Invariants, concurrency and edge conditions

A verification must strictly precede disclosure. A simultaneous reset overrides verification, and a simultaneous opt-out takes effect before an offer. Identical retransmissions leave the result unchanged. Conflicting copies fail validation. Empty calls require review. A definite violation takes precedence over a gap. Eighteen tests cover these behaviors, including all 120 orderings of five events, independent concurrent calls, signed amounts, contractions and opt-out paraphrases. A question about a past offer and a direct sales question produce different decisions.

## 6. Empirical benchmarks and performance

The original verifier missed an indirect disclosure of eight hundred rupees. After the correction, the revised verifier classified all 12 public regression calls correctly, including all five violations. A keyword baseline classified five calls correctly. Additional tests combine six amounts with four sentence forms and check each with and without authentication. Lookalike transactions, questions and hypotheticals exercise false-alarm handling.

On Windows 11, Ryzen 7 7730U, Python 3.14.3, the mixed file-to-file benchmark audited 100,000 synthetic calls containing 1,193,131 events in 21.125 seconds (4,734 calls/second). Eight labeled scenarios included marketing questions, signed amounts, authentication resets and evidence gaps. Seed 2026 varied amounts, duplicate selection, arrival order and call length. The largest call had 253 events. Every output matched its expected ID and verdict: 37,500 passes, 37,500 violations and 25,000 reviews. Timing includes process startup, JSON input and decision writes. Generation, output verification and audio transcription are outside the timer.

## 7. Trade-offs and scalability limits

The rules make each decision reproducible, but depend on supported English phrasing. Twelve public examples cannot establish accuracy on real calls. At ten times as many calls, independent workers could partition the feed by call ID. At ten times the events per call, each worker must buffer a larger call and sort more timestamps. Measure queue delay and peak memory on long calls before choosing worker counts.

## 8. AI assistance audit log

OpenAI Codex assisted with design, code, tests and documentation. Its first balance matcher interpreted “Suppose your balance is 900” as an actual disclosure because it matched the amount without examining the conditional wording. The fix routes recognized uncertainty cues to review. A regression test replays that sentence without verification and checks the review verdict.
