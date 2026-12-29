"""External reference data adapter; no cloud writes, no network, no model."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path

FIELDS = ("target_pct", "actual_pct_tenths", "ssj_ops_s", "power_w")
REFERENCE_FIELDS = {"schema_version", "source", "test_date", "publication_date", "server", "measurements"}
SERVER_FIELDS = {"model", "cpu", "nodes", "physical_cores", "hardware_threads", "memory_reported_gb", "disk_reported_gb", "network_reported_mbit_s", "os", "benchmark", "overall_ssj_ops_per_watt"}


def read_reference(path):
    def unique(pairs):
        d = {}
        for k, v in pairs:
            if k in d:
                raise ValueError("duplicate JSON key")
            d[k] = v
        return d
    def invalid_constant(_):
        raise ValueError("non-finite JSON number")
    raw = Path(path).read_bytes()
    if len(raw) > 65536:
        raise ValueError("input byte limit exceeded")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid_constant)


def validate(reference):
    if not isinstance(reference, dict) or set(reference) != REFERENCE_FIELDS or reference.get("schema_version") != "1.0.0":
        raise ValueError("reference schema")
    server = reference["server"]
    if not isinstance(server, dict) or set(server) != SERVER_FIELDS:
        raise ValueError("server schema")
    for k in ("nodes", "physical_cores", "hardware_threads", "memory_reported_gb", "disk_reported_gb", "network_reported_mbit_s", "overall_ssj_ops_per_watt"):
        if type(server[k]) is not int or server[k] <= 0:
            raise ValueError("invalid physical reference")
    if server["nodes"] != 1 or server["hardware_threads"] < server["physical_cores"] or server["benchmark"] != "SPECpower_ssj2008":
        raise ValueError("single node SPECpower reference required")
    if any(not isinstance(server[k], str) or not server[k] for k in ("model", "cpu", "os", "benchmark")):
        raise ValueError("invalid server label")
    if any(not isinstance(reference[k], str) or not reference[k] for k in ("source", "test_date", "publication_date")):
        raise ValueError("invalid source metadata")
    rows = reference["measurements"]
    if not isinstance(rows, list) or len(rows) != 11:
        raise ValueError("exactly eleven load points required")
    for r in rows:
        if not isinstance(r, dict) or set(r) != set(FIELDS) or any(type(r[k]) is not int for k in FIELDS):
            raise ValueError("bad measurement")
        if not (0 <= r["target_pct"] <= 100 and 0 <= r["actual_pct_tenths"] <= 1000 and r["ssj_ops_s"] >= 0 and r["power_w"] > 0):
            raise ValueError("out-of-range measurement")
    rows = sorted(rows, key=lambda x: x["target_pct"])
    if [r["target_pct"] for r in rows] != list(range(0, 101, 10)) or rows[0]["ssj_ops_s"] != 0 or rows[0]["actual_pct_tenths"] != 0:
        raise ValueError("missing or duplicate load points")
    if any(a["ssj_ops_s"] >= b["ssj_ops_s"] or a["power_w"] > b["power_w"] for a,b in zip(rows, rows[1:])):
        raise ValueError("reference curve order")
    # The published aggregate is rounded; tolerate the rounding of displayed watts.
    ratio = sum(r["ssj_ops_s"] for r in rows) / sum(r["power_w"] for r in rows)
    if abs(ratio - server["overall_ssj_ops_per_watt"]) > server["overall_ssj_ops_per_watt"] * 0.005:
        raise ValueError("published aggregate inconsistent with displayed rows")
    return rows


def sql_rows(reference):
    """Actual SQLite insertion + ordered SELECT, a separate data adapter."""
    rows = validate(reference)
    with closing(sqlite3.connect(":memory:")) as con:
        con.execute("CREATE TABLE loads(target_pct INTEGER PRIMARY KEY, actual_pct_tenths INTEGER NOT NULL, ssj_ops_s INTEGER NOT NULL, power_w INTEGER NOT NULL)")
        con.executemany("INSERT INTO loads VALUES (?, ?, ?, ?)", [tuple(r[k] for k in FIELDS) for r in rows])
        fetched = [dict(zip(FIELDS, r)) for r in con.execute("SELECT target_pct, actual_pct_tenths, ssj_ops_s, power_w FROM loads ORDER BY target_pct")]
    if fetched != rows:
        raise RuntimeError("SQLite round-trip mismatch")
    return fetched
