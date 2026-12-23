# ChairFlow: an AI booking agent for barbershops and salons

Small service businesses lose customers because nobody answers messages while the barber is cutting hair.
ChairFlow answers customers on Telegram in their own language, checks a real calendar, books the slot and
notifies the owner. It runs on **Nebius Token Factory** (open model with tool calling, OpenAI-compatible API).

## What it does
- Answers in the customer's language (Dutch, English, Russian and more) with prices and opening hours from `business.json`.
- Uses tools, so the model never invents times: `list_services`, `check_availability`, `book_appointment`, `cancel_appointment`.
- Prevents double bookings, bookings in the past, outside opening hours and off the slot grid. All checks are plain code, not prompts.
- A customer can cancel only their own bookings.
- Sends the owner a Telegram message for every new booking.
- Standard library only. No dependencies. SQLite storage.

## How Nebius is used
`chairflow/llm.py` calls `POST https://api.tokenfactory.eu-south1.nebius.com/v1/chat/completions` with the model's function-calling
interface. The model proposes a tool call, `chairflow/agent.py` validates and runs it against the calendar, and feeds the
result back until the model produces the final answer. Default model is `zai-org/GLM-5.4` (supports function calling); override with `NEBIUS_MODEL`. Endpoint override: `NEBIUS_BASE_URL`.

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
Tests use a scripted fake model, so they need no API key. They cover slot generation, overlap and double booking,
validation, ownership of cancellations, the full tool-calling flow and a model that returns broken tool calls.

## License
MIT
