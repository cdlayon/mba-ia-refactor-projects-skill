"""Utilitário mínimo de smoke test HTTP (somente biblioteca padrão)."""
import json
import sys
import urllib.error
import urllib.request


class Smoke:
    def __init__(self, base_url):
        self.base = base_url.rstrip("/")
        self.results = []

    def call(self, name, method, path, body=None, expect=200, keys=(), headers=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        for k, v in (headers or {}).items():
            req.add_header(k, v)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                status, raw = r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            status, raw = e.code, e.read().decode()
        except Exception as e:  # servidor fora do ar etc.
            status, raw = 0, str(e)
        try:
            payload = json.loads(raw)
        except ValueError:
            payload = raw
        ok = status == expect
        if ok and keys and isinstance(payload, dict):
            ok = all(k in payload for k in keys)
        self.results.append(ok)
        mark = "OK  " if ok else "FAIL"
        snippet = raw.replace("\n", " ")[:90]
        print(f"[{mark}] {method:6} {path:38} -> {status} (esperado {expect}) {name} | {snippet}")
        return status, payload

    def finish(self):
        passed, total = sum(self.results), len(self.results)
        print(f"\nRESULTADO: {passed}/{total} verificações passaram")
        sys.exit(0 if passed == total else 1)
