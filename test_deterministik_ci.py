"""Gerçek mini-app, CLI ve MCP sınırları için dış bağımlılıksız regresyon."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from eslestirici_mini_app import eslestir
from otomasyon_betigi import DEFAULT_REQUEST

ROOT = Path(__file__).resolve().parent


def process(script, *args, data="", seed="1"):
    return subprocess.run(
        [sys.executable, str(ROOT / script), *args],
        input=data, encoding="utf-8", capture_output=True, cwd=ROOT,
        env={**os.environ, "PYTHONHASHSEED": seed, "PYTHONUTF8": "1"},
        timeout=15,
    )


def request(**changes):
    return {**DEFAULT_REQUEST, **changes}


def plans(**changes):
    output = eslestir(**request(**changes))
    if not output["ok"]:
        raise AssertionError(output)
    return output["result"]


class PlanTests(unittest.TestCase):
    def test_golden_one_step(self):
        candidates = plans(maks_derinlik=1)["adaylar"]
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0], {
            "adim_sayisi": 1,
            "plan": {"adim": {
                "paket": "metin-ayir", "surum": "1.0.0",
                "archive_sha256": "e50e9cdb61d907100ade6c9ec044c5cf3d94b79fdd8521af1fd80e7e4b592472",
                "cikti_alani": "kelimeler", "girdiler": {"metin": {"baslangic": "metin"}},
            }},
        })

    def test_two_step_chain_and_depth_limit(self):
        args = dict(cikti="sirali_kelime_listesi")
        self.assertEqual(plans(**args, maks_derinlik=1)["adaylar"], [])
        candidates = plans(**args, maks_derinlik=2)["adaylar"]
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["adim_sayisi"], 2)
        outer = candidates[0]["plan"]["adim"]
        self.assertEqual(outer["paket"], "liste-sirala")
        self.assertEqual(outer["girdiler"]["liste"]["adim"]["paket"], "metin-ayir")

    def test_alias(self):
        self.assertEqual(plans(), plans(girdiler={"metin": "metin"}))
        self.assertEqual(plans(), plans(cikti="sozcukler"))

    def test_zero_depth_and_unknown_application(self):
        self.assertEqual(plans(maks_derinlik=0), {"adaylar": [], "kesildi": False})
        self.assertEqual(plans(uygulama="yok"), {"adaylar": [], "kesildi": False})

    def test_release_and_application_isolation(self):
        self.assertEqual(plans(kabul="yayin")["adaylar"], [])
        self.assertEqual(plans(uygulama="tablo_araclari")["adaylar"], [])
        candidates = plans(uygulama="tablo_araclari", cikti="sirali_kelime_listesi",
                           girdiler={"liste": "kelime_listesi"}, maks_derinlik=1)["adaylar"]
        self.assertEqual([a["plan"]["adim"]["paket"] for a in candidates], ["liste-sirala"])

    def test_order_unique_and_truncation(self):
        full = plans(maks_derinlik=4, maks_aday=100)["adaylar"]
        self.assertGreater(len(full), 1)
        keys = [(a["adim_sayisi"], json.dumps(a["plan"], sort_keys=True, ensure_ascii=False)) for a in full]
        self.assertEqual(keys, sorted(set(keys)))
        cut = plans(maks_derinlik=4, maks_aday=1)
        self.assertEqual(cut["adaylar"], full[:1])
        self.assertIs(cut["kesildi"], True)

    def test_input_order_and_cross_process(self):
        args = request(girdiler={"a": "metin", "b": "metin"})
        reversed_args = dict(reversed(list(args.items())))
        reversed_args["girdiler"] = {"b": "metin", "a": "metin"}
        first = process("eslestirici_mini_app.py", "--stdin", data=json.dumps(args), seed="1")
        second = process("eslestirici_mini_app.py", "--stdin", data=json.dumps(reversed_args), seed="97")
        self.assertEqual((first.returncode, second.returncode), (0, 0))
        self.assertEqual(first.stdout, second.stdout)
        self.assertTrue(json.loads(first.stdout)["ok"])


class CLITests(unittest.TestCase):
    def test_cli_rejects_bad_json(self):
        r = process("eslestirici_mini_app.py", "--stdin", data="{")
        self.assertEqual(r.returncode, 1)
        self.assertFalse(json.loads(r.stdout)["ok"])

    def test_automation_file_and_stdout_agree(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "nested" / "result.json"
            r = process("otomasyon_betigi.py", "--legacy", "--stdin", "--dogrula", "--cikti-dosyasi",
                        str(target), data=json.dumps(request()))
            self.assertEqual(r.returncode, 0, r.stderr)
            result = json.loads(r.stdout)
            self.assertEqual(result, json.loads(target.read_text(encoding="utf-8")))
            self.assertTrue(result["dogrulama"]["deterministik"])
            self.assertFalse(result["dogrulama"]["kesildi"])

    def test_automation_rejects_incomplete_search(self):
        r = process("otomasyon_betigi.py", "--legacy", "--stdin", "--dogrula", data=json.dumps(request(maks_aday=1)))
        self.assertEqual(r.returncode, 1)
        result = json.loads(r.stdout)
        self.assertFalse(result["ok"])
        self.assertTrue(result["dogrulama"]["kesildi"])

    def test_automation_bad_json(self):
        r = process("otomasyon_betigi.py", "--legacy", "--stdin", data="{")
        self.assertEqual(r.returncode, 2)
        self.assertFalse(json.loads(r.stdout)["ok"])


class MCPStdioTests(unittest.TestCase):
    def test_real_stdio_session(self):
        def rpc(method, identifier, params=None):
            value = {"jsonrpc": "2.0", "id": identifier, "method": method}
            if params is not None:
                value["params"] = params
            return value
        messages = [
            rpc("initialize", 1, {"protocolVersion": "2024-11-05"}),
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            rpc("tools/list", 2),
            rpc("tools/call", 3, {"name": "eslestir", "arguments": request()}),
            rpc("tools/call", 4, {"name": "eslestir", "arguments": request(maks_aday=True)}),
            rpc("tools/call", 5, {"name": "eslestir", "arguments": request(cikti="unknown")}),
            rpc("ping", 6),
            rpc("unknown", 7),
        ]
        data = "\n".join(json.dumps(m) for m in messages) + "\n{\n"
        r = process("mcp_server.py", "--legacy", data=data)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr, "")
        responses = [json.loads(line) for line in r.stdout.splitlines()]
        self.assertEqual([x["id"] for x in responses], [1, 2, 3, 4, 5, 6, 7, None])
        self.assertEqual(responses[0]["result"]["protocolVersion"], "2024-11-05")
        self.assertEqual(responses[1]["result"]["tools"][0]["name"], "eslestir")
        payload = json.loads(responses[2]["result"]["content"][0]["text"])
        self.assertEqual(payload, eslestir(**request()))
        self.assertFalse(responses[2]["result"]["isError"])
        self.assertEqual(responses[3]["error"]["code"], -32602)
        self.assertTrue(responses[4]["result"]["isError"])
        self.assertEqual(responses[5]["result"], {})
        self.assertEqual(responses[6]["error"]["code"], -32601)
        self.assertEqual(responses[7]["error"]["code"], -32700)


if __name__ == "__main__":
    unittest.main()
