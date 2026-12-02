"""Minimal OpenAI-compatible chat client (standard library only).

Works with any endpoint that speaks POST {base}/chat/completions, including the Venice API.

Environment:
  KC_BASE_URL  default https://api.venice.ai/api/v1
  KC_API_KEY   your key (never commit it)
  KC_MODEL     model id; list yours with:  curl -H "Authorization: Bearer $KC_API_KEY" $KC_BASE_URL/models
"""
import json
import os
import urllib.request


class ChatClient:
    def __init__(self, base_url=None, api_key=None, model=None, timeout=120):
        self.base_url = (base_url or os.environ.get("KC_BASE_URL") or "https://api.venice.ai/api/v1").rstrip("/")
        self.api_key = api_key or os.environ.get("KC_API_KEY", "")
        self.model = model or os.environ.get("KC_MODEL", "")
        self.timeout = timeout

    def chat(self, system: str, user: str, temperature: float = 0.2, max_tokens: int = 600) -> str:
        if not self.model:
            raise RuntimeError("Set KC_MODEL (or pass --model).")
        body = json.dumps({
            "model": self.model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }).encode()
        req = urllib.request.Request(self.base_url + "/chat/completions", data=body, method="POST", headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + self.api_key,
        })
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            data = json.load(r)
        return data["choices"][0]["message"]["content"]
