"""python -m chairflow cli   (terminal chat)   |   python -m chairflow telegram"""
import json
import sys

from .agent import Agent
from .calendar import Calendar
from .calendar_sync import ComposioSink
from .llm import NebiusClient


def cli(path="business.json"):
    business = json.load(open(path))
    agent = Agent(NebiusClient(), Calendar(business, "bookings.db"), business, notify=print, calendar_sink=ComposioSink.from_env())
    print("Type a message (Ctrl+C to quit).")
    while True:
        print("bot>", agent.reply("cli", input("you> ")))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "cli"
    if mode == "telegram":
        from .telegram_bot import main
        main()
    else:
        cli()
