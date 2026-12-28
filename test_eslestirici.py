import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

import mcp_server
from eslestirici_mini_app import eslestir
from otomasyon_betigi import calistir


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
        response = mcp_server.handle_request(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
        )
        names = [tool["name"] for tool in response["result"]["tools"]]
        self.assertEqual(names, ["eslestir"])

    def test_mcp_tools_call(self):
        response = mcp_server.handle_request(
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
        response = mcp_server.handle_request(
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


if __name__ == "__main__":
    unittest.main()
