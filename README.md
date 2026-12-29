# RunTheRepo Benchmarks

> **Don't trust the README. Run the repo.**

**RunTheRepo** independently installs, executes, and benchmarks trending GitHub repositories inside isolated, reproducible Docker sandboxes—head-to-head against established production baselines on identical hardware and identical input suites.

## Principles
- **Evidence-only**: Every published latency, throughput, memory, and install metric is backed by raw container telemetry (`cgroup v2`), raw logs, and a pinned `commit_sha`.
- **Same hardware, same baseline**: No isolated hype numbers. Every passing candidate runs side-by-side against a recognized baseline in its track.
- **Reproducible by default**: Every benchmark ships a sanitized `repro_bundle/` with pinned commit SHAs, golden synthetic inputs, and one-command Docker scripts.
- **100% editorial independence**: Zero paid project placements. Compute infrastructure sponsors are clearly labeled as neutral **Compute Sponsors** with zero influence over benchmark selection or results.

## Initial Benchmark Tracks
1. **AI Agent / MCP / Coding CLI**
2. **Open-Source Inference Tooling & LLM Gateways**
3. **Developer CLI & Document Parsing / Retrieval Tools**

## Structure
Each benchmark run lives under `benchmarks/<YYYY-MM-DD>/<owner>__<repo>/` with:
- `result.json` — structured raw & aggregated metrics (`P50`, `P95`, `memory.peak`, install time, failure class)
- `repro/` — sanitized `Dockerfile` / `run.sh` and golden dataset inputs
- `report.md` — concise findings and failure notes

---
*Compute Sponsor: Open (Launch Slot) — Interested in sponsoring benchmark compute? DM @RunTheRepo on X.*
