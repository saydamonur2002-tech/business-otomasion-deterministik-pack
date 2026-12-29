import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import mcp_server
import otomasyon_betigi
from eslestirici_mini_app import eslestir
from otomasyon_betigi import calistir_legacy as calistir


def legacy_rpc(request):
    return mcp_server.handle_request(request, legacy=True)


class EslestiriciTestleri(unittest.TestCase):
    def test_kelime_listesi_eşleşir(self):
        sonuc = eslestir(
            cikti="kelime_listesi",
            girdiler={"metin": "ifade"},
            uygulama="metin_araclari",
            maks_derinlik=2,
        )
        self.assertTrue(sonuc["ok"])
        self.assertGreater(len(sonuc["result"]["adaylar"]), 0)

    def test_bilinmeyen_etiket_hatasi(self):
        sonuc = eslestir(
            cikti="bilinmeyen",
            girdiler={"metin": "ifade"},
            uygulama="metin_araclari",
        )
        self.assertFalse(sonuc["ok"])

    def test_otomasyon_deterministik_tir(self):
        request = {
            "cikti": "kelime_listesi",
            "girdiler": {"metin": "ifade"},
            "uygulama": "metin_araclari",
            "kabul": "gelistirme",
            "maks_derinlik": 2,
        }
        birinci = calistir(request)
        ikinci = calistir(request)
        self.assertEqual(birinci, ikinci)

    def test_mcp_tools_list(self):
        response = legacy_rpc(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
        )
        names = [tool["name"] for tool in response["result"]["tools"]]
        self.assertEqual(names, ["eslestir"])

    def test_mcp_tools_call(self):
        response = legacy_rpc(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "eslestir",
                    "arguments": {
                        "cikti": "kelime_listesi",
                        "girdiler": {"metin": "ifade"},
                        "uygulama": "metin_araclari",
                        "maks_derinlik": 2,
                    },
                },
            }
        )
        payload = json.loads(response["result"]["content"][0]["text"])
        self.assertTrue(payload["ok"])

    def test_mcp_gecersiz_numerik_parametreleri_reddeder(self):
        response = legacy_rpc(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "eslestir",
                    "arguments": {
                        "cikti": "kelime_listesi",
                        "girdiler": {"metin": "ifade"},
                        "uygulama": "metin_araclari",
                        "maks_derinlik": -1,
                    },
                },
            }
        )
        self.assertEqual(response["error"]["code"], -32602)

    def test_mcp_gecersiz_id_ve_params_reddedilir(self):
        bad_id = legacy_rpc(
            {"jsonrpc": "2.0", "id": [], "method": "tools/list"}
        )
        bad_params = legacy_rpc(
            {"jsonrpc": "2.0", "id": 5, "method": "tools/list", "params": None}
        )
        self.assertEqual(bad_id["error"]["code"], -32600)
        self.assertIsNone(bad_id["id"])
        self.assertEqual(bad_params["error"]["code"], -32602)

    def test_mcp_bilinmeyen_arac_parametresini_reddeder(self):
        response = legacy_rpc(
            {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {
                    "name": "eslestir",
                    "arguments": {
                        "cikti": "kelime_listesi",
                        "girdiler": {"metin": "ifade"},
                        "uygulama": "metin_araclari",
                        "ek": True,
                    },
                },
            }
        )
        self.assertEqual(response["error"]["code"], -32602)

    def test_otomasyon_gecersiz_utf8_dosyayi_yapilandirilmis_hatayla_dondurur(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / "input.json"
            input_path.write_bytes(b"\xff")
            output = io.StringIO()
            with patch("sys.argv", ["otomasyon_betigi.py", "--girdi", str(input_path)]):
                with redirect_stdout(output):
                    exit_code = otomasyon_betigi.main()
        self.assertEqual(exit_code, 2)
        self.assertFalse(json.loads(output.getvalue())["ok"])

    def test_otomasyon_dogrulama_tekrari_hatayi_yapilandirir(self):
        report = {"ok": True, "result": {"adaylar": [], "kesildi": False}}
        output = io.StringIO()
        with patch("sys.argv", ["otomasyon_betigi.py", "--legacy", "--dogrula"]):
            with patch.object(otomasyon_betigi, "calistir_legacy", side_effect=[report, RuntimeError("tekrar hatası")]):
                with redirect_stdout(output):
                    exit_code = otomasyon_betigi.main()
        self.assertEqual(exit_code, 2)
        self.assertFalse(json.loads(output.getvalue())["ok"])


if __name__ == "__main__":
    unittest.main()
