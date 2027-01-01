#!/usr/bin/env python3
"""MCP stdio: görev kimliğiyle otomasyon; --legacy ayrı regresyon yolu."""

import argparse
import json
import math
import sys
from typing import Any, Dict, Optional

from otomasyon_betigi import calistir


LEGACY_TOOLS = [
    {
        "name": "eslestir",
        "description": "Deterministik Skillpack otomasyon adaylari uretir.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "cikti": {"type": "string", "description": "Istenen cikti etiketi"},
                "girdiler": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Alan adindan kaynak etiketine esleme",
                },
                "uygulama": {"type": "string", "description": "Orn. metin_araclari"},
                "kabul": {
                    "type": "string",
                    "enum": ["yayin", "gelistirme"],
                    "default": "gelistirme",
                },
                "maks_derinlik": {"type": "integer", "minimum": 0, "default": 4},
                "maks_aday": {"type": "integer", "minimum": 1, "default": 20},
            },
            "required": ["cikti", "girdiler", "uygulama"],
            "additionalProperties": False,
        },
    }
]


TOOLS = [{
    "name": "otomasyon",
    "description": "Tanımlı görev yöntemi; reference varsa çalıştırır, yoksa sadece otomasyon tanımını döndürür.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "task_ids": {"type": "array", "items": {"type": "string"}, "minItems": 1, "uniqueItems": True},
            "reference": {"type": "object"},
        },
        "required": ["task_ids"],
        "additionalProperties": False,
    },
}]


def rpc_response(request_id: Any, result: Any = None, error: Any = None) -> Dict[str, Any]:
    response: Dict[str, Any] = {"jsonrpc": "2.0", "id": request_id}
    if error is not None:
        response["error"] = error
    else:
        response["result"] = result
    return response


def handle_request(request: Dict[str, Any], legacy=False) -> Optional[Dict[str, Any]]:
    if not isinstance(request, dict):
        return rpc_response(None, error={"code": -32600, "message": "Geçersiz JSON-RPC isteği"})
    request_id = request.get("id")
    if (
        "id" in request
        and request_id is not None
        and (
            isinstance(request_id, bool)
            or not isinstance(request_id, (str, int, float))
            or (isinstance(request_id, float) and not math.isfinite(request_id))
        )
    ):
        return rpc_response(None, error={"code": -32600, "message": "Geçersiz JSON-RPC istek kimliği"})
    if request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
        return rpc_response(request_id if isinstance(request_id, (str, int, float)) else None,
                            error={"code": -32600, "message": "Geçersiz JSON-RPC isteği"})
    if "params" in request and not isinstance(request["params"], dict):
        return rpc_response(request_id, error={"code": -32602, "message": "params bir nesne olmalı"})
    method = request.get("method")
    params = request.get("params", {})

    if method == "initialize":
        return rpc_response(
            request_id,
            {
                "protocolVersion": params.get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "skillpack-eslestirici" if legacy else "skillpack-otomasyon", "version": "1.0.0"},
            },
        )
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return rpc_response(request_id, {"tools": LEGACY_TOOLS if legacy else TOOLS})
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments", {})
        if not legacy:
            if name != "otomasyon":
                return rpc_response(request_id, error={"code": -32602, "message": f"Bilinmeyen araç: {name}"})
            try:
                if not isinstance(arguments, dict) or set(arguments) - {"task_ids", "reference"}:
                    raise ValueError("MCP accepts only task_ids and reference")
                result = calistir(arguments)
            except Exception as exc:
                result = {"ok": False, "error": str(exc)}
            return rpc_response(request_id, {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False, sort_keys=True)}],
                                             "isError": not result["ok"]})
        from eslestirici_mini_app import GirdiHatasi, eslestir
        if name != "eslestir":
            return rpc_response(
                request_id,
                error={"code": -32602, "message": f"Bilinmeyen araç: {name}"},
            )
        if not isinstance(arguments, dict):
            return rpc_response(
                request_id,
                error={"code": -32602, "message": "arguments bir nesne olmalı"},
            )
        allowed = {"cikti", "girdiler", "uygulama", "kabul", "maks_derinlik", "maks_aday"}
        unknown = sorted(set(arguments) - allowed)
        if unknown:
            return rpc_response(
                request_id,
                error={"code": -32602, "message": f"Bilinmeyen parametreler: {', '.join(unknown)}"},
            )
        required = ("cikti", "girdiler", "uygulama")
        missing = [key for key in required if key not in arguments]
        if missing:
            return rpc_response(
                request_id,
                error={"code": -32602, "message": f"Eksik parametreler: {', '.join(missing)}"},
            )
        if not isinstance(arguments["cikti"], str) or not arguments["cikti"]:
            return rpc_response(
                request_id,
                error={"code": -32602, "message": "cikti metin olmalı"},
            )
        if not isinstance(arguments["uygulama"], str) or not arguments["uygulama"]:
            return rpc_response(
                request_id,
                error={"code": -32602, "message": "uygulama metin olmalı"},
            )
        if not isinstance(arguments["girdiler"], dict):
            return rpc_response(
                request_id,
                error={"code": -32602, "message": "girdiler bir nesne olmalı"},
            )
        if not all(isinstance(key, str) and isinstance(value, str)
                   for key, value in arguments["girdiler"].items()):
            return rpc_response(
                request_id,
                error={"code": -32602, "message": "girdiler alan adı ve etiket metni olmalı"},
            )
        kabul = arguments.get("kabul", "gelistirme")
        if kabul not in ("yayin", "gelistirme"):
            return rpc_response(
                request_id,
                error={"code": -32602, "message": "kabul yayin veya gelistirme olmalı"},
            )
        maks_derinlik = arguments.get("maks_derinlik", 4)
        maks_aday = arguments.get("maks_aday", 20)
        if isinstance(maks_derinlik, bool) or not isinstance(maks_derinlik, int) or maks_derinlik < 0:
            return rpc_response(
                request_id,
                error={"code": -32602, "message": "maks_derinlik sıfır veya daha büyük bir tam sayı olmalı"},
            )
        if isinstance(maks_aday, bool) or not isinstance(maks_aday, int) or maks_aday < 1:
            return rpc_response(
                request_id,
                error={"code": -32602, "message": "maks_aday en az 1 olmalı"},
            )
        try:
            result = eslestir(
                cikti=arguments["cikti"],
                girdiler=arguments["girdiler"],
                uygulama=arguments["uygulama"],
                kabul=kabul,
                maks_derinlik=maks_derinlik,
                maks_aday=maks_aday,
            )
            text = json.dumps(result, ensure_ascii=False, sort_keys=True)
            return rpc_response(
                request_id,
                {
                    "content": [{"type": "text", "text": text}],
                    "isError": not result["ok"],
                },
            )
        except (KeyError, GirdiHatasi) as exc:
            return rpc_response(
                request_id,
                error={"code": -32602, "message": str(exc)},
            )
    if method == "ping":
        return rpc_response(request_id, {})

    return rpc_response(
        request_id,
        error={"code": -32601, "message": f"Bilinmeyen metod: {method}"},
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", action="store_true")
    args = parser.parse_args()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        request = None
        try:
            request = json.loads(line)
        except Exception as exc:
            response = rpc_response(
                None,
                error={"code": -32700, "message": f"Geçersiz JSON: {exc}"},
            )
        else:
            response = handle_request(request, legacy=args.legacy)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
