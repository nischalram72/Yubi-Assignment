# Problem 4 – AI Voice Agent Safety & Invariant Verification

Candidate name: Vaddi Nischal Ram  
Institution and roll: Vellore Institute of Technology | 23BRS1048  
GitHub repository: https://github.com/nischalram72/Yubi-Assignment  
Target commit: The coordinator submission identifies the frozen revision. Run `git rev-parse HEAD` on that checkout to reproduce its full SHA.

## 1. Problem definition

An operations reviewer needs to identify unsafe behavior among 100,000 daily voice calls and inspect the evidence behind an alert. The prototype audits English transcripts and trusted authentication events at call completion. Its sample policies cover balance disclosure and marketing after an opt-out.

## 2. Approach and use case

Send a completed call to the verifier. Read the verdict and locate each cited event in the transcript. A balance disclosed at 12 seconds followed by verification at 18 seconds is a violation. Swapping the times changes the outcome. Missing evidence can trigger manual review. Waiting for call completion lets the verifier reconstruct order when delivery lags.

## 3. Interface

The CLI reads JSON Lines from a file or standard input and emits one decision per call. Each finding names the policy, timestamp, reason and supporting event IDs.

## 4. Architecture

A per-call dictionary deduplicates events. Sorting by event time, tie priority and ID gives deterministic replay. A phrase recognizer extracts supported actions. A state machine tracks verification and opt-out. Only a trusted authentication event can establish identity. Replay costs O(n log n + L) time and O(n) auxiliary event references for n events and L transcript characters.

## 5. Invariants, concurrency and edges

A later verification cannot authorize an earlier disclosure. A same-time opt-out blocks an offer. Verification resets override simultaneous success. Conflicting copies fail validation. Tests cover missing evidence, permutations, retransmissions and concurrent evaluation of independent calls. A definite violation takes precedence over incomplete evidence at call level.

## 6. Measurements

On Windows 11, Ryzen 7 7730U, Python 3.14.3, one process handled 100,000 seeded synthetic calls in 9.435 seconds (10,599 calls/s). Verifier p95 was 130.8 microseconds. Throughput includes generating 6–25 events per call and replaying them in memory. Audio, transport and storage are excluded.

Across 12 hand-labeled examples the verifier classified 11 correctly. It caught four of five violations with zero false alarms. A keyword baseline ignoring chronology classified five correctly, missing three violations and raising three false alarms. The verifier missed an indirect disclosure phrased as money left in the account. The small public set measures regression behavior only.

## 7. Trade-offs and 10× scale

Deterministic rules support replay and evidence inspection. New paraphrases, transcription errors and speaker mistakes limit coverage. At 10× call volume, workers can partition by call ID. At 10× events per call, sorting and retained evidence grow. A production benchmark should include long transcripts, persistence and queue delay before choosing worker counts. Audio recognition would need a separate accuracy and capacity evaluation.

## 8. AI assistance audit

OpenAI Codex assisted with design, implementation, tests and documentation. The first generated balance matcher treated “Suppose your balance is 900” as a confirmed disclosure. Inspection showed the matcher recognized the numeric phrase without its conditional context. An uncertainty check now routes that example to review, and a regression test exercises it.
