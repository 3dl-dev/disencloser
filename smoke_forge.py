#!/usr/bin/env python3
"""Smoke-test Forge connectivity — the Stage-1 P0 prerequisite check.

Reads FORGE_BASE_URL + FORGE_API_KEY from the environment or a local .env, then
hits /v1/whoami and /v1/me/balance. Prints only non-secret account/balance info,
never the key. Stdlib only (no openai package needed just to prove auth works).

    python3 smoke_forge.py
"""
import json
import os
import sys
import urllib.error
import urllib.request


def load_env(path=".env"):
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k, v.strip().strip('"').strip("'"))


def get(base, path, key):
    req = urllib.request.Request(
        base.rstrip("/") + path,
        headers={"Authorization": f"Bearer {key}",
                 "X-Forge-Project": "disencloser"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())


def main():
    load_env()
    base, key = os.environ.get("FORGE_BASE_URL"), os.environ.get("FORGE_API_KEY")
    if not base or not key:
        print("MISSING: set FORGE_BASE_URL and FORGE_API_KEY (env or .env)")
        return 2
    ok = True
    for path in ("/v1/whoami", "/v1/me/balance"):
        try:
            print(path, "->", json.dumps(get(base, path, key))[:400])
        except urllib.error.HTTPError as e:
            ok = False
            print(path, "HTTP", e.code, e.read()[:200])
        except Exception as e:
            ok = False
            print(path, "ERR", type(e).__name__, e)
    print("OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
