# Cloud automation — single-server public-data pilot

**Status:** experimental read-only pilot; no production release, change to the original architecture, or execution on a third-party server. Existing 36 triplets / 106 task IDs are preserved. The repo's original data/automation scripts and public B delivery remain unchanged.

## Single reference server

The published [SPECpower_ssj2008 single-node result, 12 May 2026](https://spec.org/power_ssj2008/results/res2026q2/power_ssj2008-20260409-01569.html) is the only server used as a quantitative reference. Dell PowerEdge XR8720t, Intel Xeon 6776P-B, 72 physical cores, 144 hardware threads, reported memory 256 GB, SSD 960 GB, reported network speed 10,000 Mbit/s. The snapshot in `reference_server.json` contains the 11 factual measured throughput/power points (idle through the 100% target). It is a snapshot, not a live connection to the server.

SPEC `ssj_ops/s` represents SPEC's Java workload, **not** Skillpack, SQL transaction or cloud API throughput. The reference computes the observed throughput relative to the observed maximum and observed watts relative to peak measured watts independently. At idle, energy/operation is undefined. `joules_per_60s` denotes a hypothetical minute at the published average wattage; it is not the benchmark's measured duration or the pilot's power consumption. No real energy or economic cost for the local pilot is inferred from SPEC power.

Physical resource planning uses 72,000 core-ms/s, decimal 256 GB RAM, 960 GB disk capacity and one reported 10 Gbit/s network link as nominal denominators. The `cpu_core_ms_s` number measured on the local pilot is compared conditionally to the 72-core denominator (it does not imply the same speed or power on the Dell). RAM comparison uses local peak process RSS. Disk rate, actual peak network usage, external API quotas, end-to-end latency and GPU capacity are not measured here; unknown constraints block any production admission. Nominal capacity is not sustainable throughput.

## General architecture (external adapters; unchanged standard)

```text
Public data snapshot -> strict input validation -> SQLite data adapter
  -> explicit task ID + existing catalog -> pure capacity / energy / report functions
  -> independent cross-check -> result / error
                               |
                               +-> optional original B diagnostic adapter
                                   unchanged matcher -> original runner -> original validator
```

Four explicit pilot bindings: `data.05` (snapshot validation), `database.03` (read query to SQLite), `economics.03` (reference energy calculation, **not** direct hardware sampling) and `data.12` (reference report). The other 102 entries remain registered but **blocked: no executor**. No arbitrary shell-command routing, no live credentials, writes, or external cloud operations. A new live adapter must define and independently verify its single task, inputs, outputs, authorization and error handling; it must not be silently substituted for an offline Skillpack.

The underlying [Skillpack Standard v3.0.0](https://github.com/saydamonur2002-tech/skillpack-factory/blob/3cdaadf86b8c05a3a1d3616f86f7ae1c7d8c6686/SKILLPACK_STANDARDI-v3.0.0.md) remains unchanged. This is an external integration, not a fabricated RELEASE_READY function pack. The original `otomasyon_betigi.py`, mini-app and MCP regression tests are run separately. The original 6.2.1-b public runner is invoked as a real isolated subprocess against the actual measured energy data, using the original C energy package and original B validator for a one-minute scenario. The package is experimental, and its domain catalogue does not certify a production cloud energy function. Each run uses fresh temporary state, does not export private memory and does not change source files. The wrong expected result test must be rejected.

**Version distinction and gate:** the `colab-free-621-standart` branch identifies a different private `paket-621-5f5868e8.xz` with the exact SHA-256 `5f5868e84664822a3af479451580cb88b0f79cab278dae9313355a9c7515a6e8`. That archive was unavailable, so the requested private version test remains `BLOCKED_MISSING_EXACT_PACKAGE`. This external adapter does not silently substitute the public delivery for it. The public delivery archive used for diagnosis matched the repository's public ZIP Git blob `e8ed421b67f878961114280a9182935fb76356a3` (SHA-256 `cad38653bd3881e4ac0d669b8476e9633ed10b953922a2a85b6d2a8842e35b43`). Its matcher manifest expects a different `assets/arsiv.jsonl` hash than the delivered file. Default public-B execution blocks on that mismatch. Explicit `--diagnostic-archive` permits **only** an experimental run after the exact original ZIP hash and extracted source bytes match. No source, manifest or memory is fixed or modified to make the gate pass. The declared Python 3.13.18 and actual test interpreter 3.13.5 also differ; this is not formal standard acceptance.

## Reproduce

From repo root on Linux, no external Python dependency for the new pipeline:

```sh
python3 -B -m unittest -v cloud_automation.test_public_server test_eslestirici test_deterministik_ci
python3 -B -m cloud_automation.coordinator --loops 10000 --out /tmp/reference-pilot.json
```

For a diagnostic using the exact public original delivery: extract the repository's existing `zincir-dogrulayici-6_2_1-b-teslim.zip` into an isolated directory and the nested `dogrulayici/zincir-dogrulayici-6.2.1-b.zip` into its `dog/` directory; preserve original executable bits. With the original sources intact and a compatible interpreter:

```sh
python3 -B -m cloud_automation.coordinator --loops 10000 \
  --public-delivery /path/to/zincir-dogrulayici-6.2.1-b-teslim \
  --diagnostic-archive /path/to/zincir-dogrulayici-6_2_1-b-teslim.zip \
  --python python3.13 --repeats 3 --out /tmp/reference-diagnostic.json
```

The same command without `--diagnostic-archive` fails closed (exit 1) if a package manifest does not match its files. A diagnostic PASS is not a production acceptance. Benchmark throughput and timing vary with local hardware. Review `results.json` for the actual saved pilot output, including every public-data point, route, diagnostic case and exact observed mismatch.
