"""Minimal Forge inference client (stdlib only).

Routes chat completions through the Forge endpoint (OpenAI-compatible
POST /v1/chat/completions), reading FORGE_BASE_URL + FORGE_API_KEY from the
environment or a local .env, and setting the metering headers so spend is
attributed to the disencloser project. Returns (text, usage) and accumulates
token counters for cost-bounding.

Prompt-caching note: Forge honours cache_control breakpoints (via /v1/messages)
only for stable prefixes above ~1024 tokens. Stage-1 prompts are far smaller
(~250 tokens), so explicit caching would not engage yet. We keep the
stable_prefix / dynamic_tail split (observation.py) so that switching to the
cached /v1/messages path is a drop-in once prefixes grow in later stages.
"""
from __future__ import annotations
import json
import os
import time
import urllib.error
import urllib.request

_RETRYABLE = {429, 500, 502, 503, 504}


def load_env(path=".env"):
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k, v.strip().strip('"').strip("'"))


class ForgeError(RuntimeError):
    pass


class ForgeClient:
    """One model, one metering identity. Instantiate per tier (crowd/probe)."""

    def __init__(self, model, base_url=None, api_key=None, *,
                 project="disencloser", session_id="stage1", agent_type="probe",
                 timeout=60):
        load_env()
        self.model = model
        self.base = (base_url or os.environ.get("FORGE_BASE_URL", "")).rstrip("/")
        self.key = api_key or os.environ.get("FORGE_API_KEY", "")
        self.project = project
        self.session_id = session_id
        self.agent_type = agent_type
        self.timeout = timeout
        self.calls = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        if not self.base or not self.key:
            raise ForgeError("FORGE_BASE_URL / FORGE_API_KEY not set (env or .env)")

    def complete(self, system, user, max_tokens=64, temperature=0.7):
        body = json.dumps({
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }).encode()
        req = urllib.request.Request(
            self.base + "/v1/chat/completions", data=body,
            headers={"Authorization": "Bearer " + self.key,
                     "Content-Type": "application/json",
                     "X-Forge-Project": self.project,
                     "X-Forge-Session-Id": self.session_id,
                     "X-Forge-Agent-Type": self.agent_type})
        d = None
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    d = json.loads(r.read())
                break
            except urllib.error.HTTPError as e:
                body = e.read()[:300]
                if e.code in _RETRYABLE and attempt < 3:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                raise ForgeError(f"Forge {e.code}: {body!r}")
            except urllib.error.URLError as e:
                if attempt < 3:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                raise ForgeError(f"Forge network error: {e.reason}")
        text = d.get("choices", [{}])[0].get("message", {}).get("content", "")
        usage = d.get("usage", {}) or {}
        self.calls += 1
        self.prompt_tokens += usage.get("prompt_tokens", 0)
        self.completion_tokens += usage.get("completion_tokens", 0)
        return text, usage

    @property
    def total_tokens(self):
        return self.prompt_tokens + self.completion_tokens

    def balance_micro(self):
        """Current account balance in micro-dollars (the live spend guard)."""
        req = urllib.request.Request(
            self.base + "/v1/me/balance",
            headers={"Authorization": "Bearer " + self.key})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read()).get("balance_micro", 0)
