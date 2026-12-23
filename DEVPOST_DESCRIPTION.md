## Inspiration
Barbers and salon owners miss bookings because they cannot answer messages mid-haircut.
## What it does
ChairFlow is an AI booking agent on Telegram. It answers in the customer's language, checks a real calendar, books the slot, prevents double bookings and notifies the owner.
## How we built it
Python standard library only. The Nebius Token Factory model (function calling) proposes tool calls (list_services, check_availability, book_appointment, cancel_appointment); our code validates every call against opening hours, the slot grid, the past and existing bookings, then returns the result to the model. SQLite storage. One business.json configures a new shop.
## Verified on the live model
Checked on Nebius Token Factory with zai-org/GLM-5.4: a full English booking, a Dutch booking where the requested time was taken and alternatives were offered, owner notification on each booking. The whole demo used about 10 thousand tokens. Transcript: docs/LIVE_RUN.md, raw chat: docs/live_chat.json.
## Challenges
Making the model never invent times and never book by itself: availability, validation and the rule "book only after the customer says yes" live in code, the model only phrases answers. The live test showed the model booking without a yes, so the rule is enforced in code and covered by a test.
## What's next
Reminders, WhatsApp, Google Calendar sync, multiple staff members.
## Nebius products used
Nebius Token Factory (chat completions with tool calling).
