# ChairFlow: an AI booking agent for barbershops and salons

Small service businesses lose customers because nobody answers messages while the barber is cutting hair.
ChairFlow answers customers on Telegram in their own language, checks a real calendar, books the slot and
notifies the owner. It runs on **Nebius Token Factory** (open model with tool calling, OpenAI-compatible API).

## Try it in the browser
Simplified demo, no AI model: https://niki4on.github.io/portfolio/chairflow-demo/ (source: `demo/index.html`). Fixed rules walk a visitor through service, day, time, name, confirmation, a taken slot and cancellation. It is a JavaScript port of the booking rules in `chairflow/calendar.py`; its free-slot lists and validation results matched the Python code on 210 test cases. The real bot uses GLM-5.4 for free-form conversation.

## What it does
- Answers in the customer's language (Dutch, English, Russian and more) with prices and opening hours from `business.json`.
- Uses tools, so the model never invents times: `list_services`, `check_availability`, `book_appointment`, `cancel_appointment`.
- Prevents double bookings, bookings in the past, outside opening hours and off the slot grid. All checks are plain code, not prompts.
- A customer can cancel only their own bookings.
- Sends the owner a Telegram message for every new booking.
- Standard library only, Python 3.9 or newer. No required dependencies (`pytest` for the tests, `composio` only if you enable the calendar copy). SQLite storage.

## How Nebius is used
`chairflow/llm.py` calls `POST https://api.tokenfactory.eu-south1.nebius.com/v1/chat/completions` with the model's function-calling
interface. The model proposes a tool call, `chairflow/agent.py` validates and runs it against the calendar, and feeds the
result back until the model produces the final answer. Default model is `zai-org/GLM-5.4` (supports function calling); override with `NEBIUS_MODEL`. Endpoint override: `NEBIUS_BASE_URL`.

## Verified on the live model
Run on Nebius Token Factory with `zai-org/GLM-5.4` (English and Dutch bookings, a taken slot with alternatives, owner notification, about 10 thousand tokens in total): see [docs/LIVE_RUN.md](docs/LIVE_RUN.md) and the raw chat in `docs/live_chat.json`. The model sometimes books straight after the name and time, so code allows a booking only after an explicit customer "yes" (covered by a test). Not tested yet: the Telegram front end against the real Telegram API (it is a thin loop around the same agent).

## Owner calendar through Composio (optional)
After a confirmed booking, `chairflow/calendar_sync.py` creates an event in the owner's Google Calendar by calling the Composio tool `GOOGLECALENDAR_CREATE_EVENT` (`composio.tools.execute`). Only service, customer name, time and duration are sent; no contact data, no attendees, no e-mails to anyone. If the call fails, the booking stays valid and the owner gets a Telegram note.
```
pip install composio
export COMPOSIO_API_KEY=...  COMPOSIO_USER_ID=...  # user id the Google Calendar was connected under
export COMPOSIO_CONNECTED_ACCOUNT=...                # optional, id of the connected account
```
Status: unit-tested with a stub of the Composio client (3 tests). Not yet run against a live Composio account and a real calendar.

## Run
```
export NEBIUS_API_KEY=...            # from Nebius Token Factory
python3 -m chairflow cli             # chat in the terminal
export BOT_TOKEN=... OWNER_ID=...    # from @BotFather and @userinfobot
python3 -m chairflow telegram        # run the Telegram bot
```
Edit `business.json` for another business: name, address, hours, services, prices.

## Test
```
python3 -m pytest -q tests
```
Tests use a scripted fake model (9 tests), so they need no API key. They cover slot generation, overlap and double booking,
validation, ownership of cancellations, the full tool-calling flow and a model that returns broken tool calls.

## License
MIT
