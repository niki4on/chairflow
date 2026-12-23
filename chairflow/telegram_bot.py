"""Telegram long-polling front end. Env: BOT_TOKEN, NEBIUS_API_KEY, optional OWNER_ID."""
import json
import os
import time
import urllib.request

from .agent import Agent
from .calendar_sync import ComposioSink
from .calendar import Calendar
from .llm import NebiusClient


def main(business_path="business.json", db_path="bookings.db"):
    token = os.environ["BOT_TOKEN"]
    owner = os.environ.get("OWNER_ID")
    api = f"https://api.telegram.org/bot{token}/"

    def call(method, **p):
        req = urllib.request.Request(api + method, json.dumps(p).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)

    business = json.load(open(business_path))
    agent = Agent(NebiusClient(), Calendar(business, db_path), business,
                  notify=(lambda t: call("sendMessage", chat_id=owner, text=t)) if owner else None,
                  calendar_sink=ComposioSink.from_env())
    offset = 0
    print("Bot running. Ctrl+C to stop.")
    while True:
        try:
            for u in call("getUpdates", offset=offset, timeout=30)["result"]:
                offset = u["update_id"] + 1
                m = u.get("message") or {}
                if m.get("text"):
                    call("sendChatAction", chat_id=m["chat"]["id"], action="typing")
                    call("sendMessage", chat_id=m["chat"]["id"], text=agent.reply(m["chat"]["id"], m["text"]).replace("**", ""))
        except Exception as e:
            print("error:", type(e).__name__)
            time.sleep(3)
