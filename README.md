# RunTheRepo Benchmarks

**Don't trust the README. Run the repo.**

Public, reproducible isolated-sandbox benchmark artifacts for trending GitHub repositories vs. real production baselines.

- **X (Daily Benchmarks):** https://x.com/RunTheRepo
- **Free Weekly Newsletter:** https://runtherepo.beehiiv.com
- **Compute Sponsor Inquiries:** DM `@RunTheRepo` on X

---

## Issue #001: Top 3 Open-Source PDF-to-AI Parsers (2026-12-29)

**Headline finding:** GitHub Stars vs. real two-column reading-order accuracy completely inverted.

| Parser | GitHub Stars (2026-12-29) | Two-Column Order Score | Median Latency (12p) | Peak RAM | Notes |
|---|---:|---:|---:|---:|---|
| **MarkItDown** (`microsoft/markitdown`) | **205.3k** | **4 / 68 (6%)** | 5.28 s (`[pdf]`) | 83.6 MB | Default `pip install markitdown` crashes on PDFs (`MissingDependencyException`) |
| **MinerU Flash** (`opendatalab/MinerU`) | **89.0k** | **56 / 68 (82%)** | 19.19 s (86× slower) | 313.8 MB | Only parser resilient to interleaved two-column streams (28/34 col + 28/34 interleaved) |
| **PyMuPDF** (`pymupdf/PyMuPDF`) | **11.4k** | **34 / 68 (50%)** | **0.22 s** (86× faster) | **35.7 MB** | 34/34 on column-ordered pages, **0/34** on interleaved pages (despite 96.72% overall recall) |

### Reproduce Issue #001 locally

```bash
cd issues/001-pdf-parsers/repro
./run.sh
```

Raw machine-verified benchmark JSON: [`issues/001-pdf-parsers/result.json`](issues/001-pdf-parsers/result.json).

---

## Methodology
- Every benchmark runs inside an unprivileged, read-only, resource-capped Docker sandbox (`4 CPU`, `8 GiB RAM`, `--network=none` during measurement).
- Hardware for Issue #001: `Intel(R) Xeon(R) CPU E5-2670 v3 @ 2.30GHz | 4 CPUs / 8 GiB | Linux`.
- Metrics are collected directly from Linux cgroup v2 counters (`memory.peak`, `cpu.stat`) across `1 warmup + 5 warm runs` on identical hardware and inputs (`1,036` objective checks).
- 100% editorial independence: we never accept paid reviews or sponsored verdicts. Compute sponsors fund hardware only.
