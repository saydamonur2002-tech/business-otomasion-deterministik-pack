# Pilot measurement record — 2026-12-29

| Check | Observed result |
|---|---:|
| New adapter and capacity unit tests | 10/10 |
| Existing automation, mini-app and real MCP/CLI regressions | 22/22 |
| Total unit/regression tests | 32/32 |
| End-to-end SQLite/reference data pipeline replay | 10,000/10,000 |
| Original public B experimental energy-chain positive cases | 33/33 |
| Original B negative expected-result case | 1/1 correctly rejected |
| Files in three original packages and runner unchanged after diagnostic | 37/37 |
| Genuine cloud actions or third-party server access | 0 |
| Private 6.2.1-b STANDART | BLOCKED (exact package unavailable) |
| Original public matcher manifest gate | BLOCKED (1 mismatch) |

The reproducible public B diagnostic run intentionally uses the exact published archive; it does not turn the manifest gate into a pass. Python declared by the validator: 3.13.18; actually used: Python 3.13.5. Original sources untouched. Temporary per-invocation state discarded. Existing standard acceptance not asserted.

## Local data adapter measurement

- 11 source rows per replay; 110,000 row visits by the data loop (not unique rows or production transactions).
- Wall time: 4.406 s; process CPU: 4.402 s.
- 2269.489 complete local pipeline runs/s; 0.440244 CPU ms per pipeline.
- p95 local wall time: 1.499495 ms; process peak RSS: 16515072 bytes.
- Conditional nominal capacity ratio to the single public reference: CPU 1.3889%, RAM 0.0065%. These compare resource quantities, not the throughput of the two machines; no equivalent performance or measured Dell energy is claimed.
- No local network or disk demand measured. Capacity verdict UNKNOWN; no production admission.

Original B diagnostic: mean invocation wall time 362.795 ms including the original process chain, not comparable to SPEC operations/sec. See `results.json` for per-case timing and source data. At 70% *target SPEC workload* the source measured 7,702,255 ssj_ops/s and 303 W, equivalent to 70.1214% of measured maximum throughput and 66.7401% of peak measured power. A hypothetical minute at 303 W = 18,180 J; original diagnostic independently validated this integer output. All energy calculations use the public benchmark values, not measured energy of our automation.
