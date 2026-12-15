# AI Court Local

**Evidence-bound review by a council of 15 independent model requests.**

An experimental, local-first developer tool for examining design decisions, proposals, and project risks. The aim is not to manufacture agreement: it is to make uncertainty, disagreement and missing evidence explicit.

**Status: v0.2.0 prototype.** Text orchestration completed one public synthetic case with 32 valid real model responses ([run](https://github.com/joaolucascontato2025-eng/ai-court-local/actions/runs/49380171461)). This is not a benchmark of general reasoning quality. No adoption metric or security certification is claimed. No paid API, Python runtime dependencies, or telemetry in this code. Ollama and a locally available compatible model are required for actual inference; model licenses and compute costs are separate.

## Quick start

Requires Python 3.11+ and a running [Ollama](https://ollama.com/) instance on your own machine with an installed local chat model. Choose a model that reliably returns JSON. Avoid cloud-backed models when privacy matters. The engine makes no model downloads and does not control the Ollama server's own network access.

```sh
python -m aicourt run examples/decision.json --model YOUR_LOCAL_MODEL --out review.json
python -m aicourt verify review.json
python -m unittest discover -s tests -v
```

Replace `YOUR_LOCAL_MODEL` with a model listed by `ollama list`. Run from the repository root. Example evidence is explicitly synthetic. Exit code 2 means blocked or invalid; 0 means eligible for **human review**, not objectively correct. Reports contain full prompts, evidence and responses. Do not commit confidential reports. The CLI refuses to overwrite a report.

## Architecture

```mermaid
flowchart TD
    E[Evidence dossier] --> I[15 fresh model requests]
    I --> B[Shuffle aliases]
    B --> R[15 fresh cross-review requests]
    R --> A[Auditor request]
    A --> J[Judge request]
    J --> G{All votes approve and no unknowns?}
    G -->|Yes| H[Human review required]
    G -->|No| X[Blocked: preserve dissent]
    I --> L[Local hash-chain ledger]
    R --> L
    A --> L
    J --> L
```

A successful round uses 32 separate stateless requests. The first 15 cannot see other responses through the supplied prompt. The review phase sends two other opinions per reviewer under randomly assigned aliases; opinion text may disclose a specialty. The auditor and judge receive the full record. The engine requires unanimity in all phases, does not average away objections, and blocks on failures. An invalid approval can trigger one restricted non-approval correction; original responses remain recorded and the release gate stays blocked. No self-modification. A shared model can still have correlated biases.

## Evidence and output

A case is a JSON object containing `question` and `evidence` (an array of objects with unique `id` and `text`). The engine checks returned references against supplied IDs; it cannot establish whether the evidence is true or relevant. Every approval must cite evidence and have no blockers or unknowns. No online research, repository access or automatic release approval.

The ledger records locally created request IDs, full model messages, raw output, parsed opinions, errors and the result. IDs identify local application calls, not externally authenticated model runs. Hash chaining detects accidental or unsynchronized edits. Anyone able to rewrite the entire file can recompute the chain. Save the head independently and use `verify --expected-head HEAD` to detect changes relative to that anchor. No digital signatures or inference attestation.

## Video evidence intake

Optional FFmpeg and FFprobe are required. Select a trusted local MP4:

```sh
python -m aicourt media clip.mp4 --question 'Review this advertisement' --out media-case.json
python -m aicourt run media-case.json --model YOUR_LOCAL_MODEL --out media-review.json
```

Intake measures the file digest, codec, resolution, average FPS, reported decoded frame count, duration and strict decode status. Average FPS is not proof of motion quality. The text-only council **cannot approve a case marked `required_visual_review`**, even if all opinions vote approve. No artistic scores or visual inference are performed. No private media is bundled.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) and [ROADMAP.md](ROADMAP.md). Reproducible failures, licensed review cases, and real benchmarks are welcome. Do not manufacture adoption metrics.

Inspired by the review pattern of [LLM Council](https://github.com/karpathy/llm-council), with an independently written standard-library engine. No affiliation with OpenAI, Anthropic or Ollama. MIT licensed.

## Experimental combined video review

Requires FFmpeg 6.1 or newer (including FFprobe), a local Ollama server, and installed compatible text and vision models. For example, with these models installed:

```sh
python -m aicourt.review_video clip.mp4 --question "Review this advertisement" --text-model qwen2.5:1.5b --visual-model qwen2.5vl:3b --out video-report.json
```

This command collects exact decoded-frame hashes and presentation-time gaps, runs 15 sampled-image reviews, then submits textual evidence excerpts to the council. Reports contain local private evidence; do not upload them to public repositories. The output is always BLOCKED for release. Exact frame changes and sparse images do not establish motion quality, audio quality or commercial effectiveness. The combined command is experimental pending end-to-end validation.
