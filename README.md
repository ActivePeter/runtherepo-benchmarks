# RunTheRepo Benchmarks

**Don't trust the README. Run the repo.**

Public, reproducible isolated-sandbox benchmark artifacts for trending GitHub repositories vs. real production baselines.

- **X (Daily Benchmarks):** https://x.com/RunTheRepo
- **Free Weekly Newsletter:** https://runtherepo.beehiiv.com
- **Compute Sponsor Inquiries:** DM `@RunTheRepo` on X

## Methodology
- Every benchmark runs inside an unprivileged, read-only, resource-capped Docker sandbox (`4 CPU`, `8 GiB RAM`, `--network=none` during measurement).
- Metrics are collected directly from Linux cgroup v2 counters (`memory.peak`, `cpu.stat`) across `1 warmup + N >= 5` iterations against a real baseline on identical hardware and inputs.
- 100% editorial independence: we never accept paid reviews or sponsored verdicts. Compute sponsors fund hardware only.
