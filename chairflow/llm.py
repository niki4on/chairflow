"""Minimal OpenAI-compatible chat client for Nebius Token Factory (standard library only)."""
import json
import os
import urllib.request

BASE_URL = os.environ.get("NEBIUS_BASE_URL", "https://api.tokenfactory.eu-south1.nebius.com/v1/")
DEFAULT_MODEL = os.environ.get("NEBIUS_MODEL", "zai-org/GLM-5.4")


class NebiusClient:
    def __init__(self, api_key=None, model=DEFAULT_MODEL, base_url=BASE_URL):
        self.api_key = api_key or os.environ["NEBIUS_API_KEY"]
        self.model = model
        self.url = base_url.rstrip("/") + "/chat/completions"

    def chat(self, messages, tools=None):
        body = {"model": self.model, "messages": messages, "temperature": 0.2}
        if tools:
            body.update(tools=tools, tool_choice="auto")
        req = urllib.request.Request(
            self.url,
            json.dumps(body).encode(),
            {"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"},
        )
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.load(r)["choices"][0]["message"]
