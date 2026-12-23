## Inspiration
Barbers and salon owners miss bookings because they cannot answer messages mid-haircut.
## What it does
ChairFlow is an AI booking agent on Telegram. It answers in the customer's language, checks a real calendar, books the slot, prevents double bookings and notifies the owner.
## How we built it
Python standard library only. The Nebius Token Factory model (function calling) proposes tool calls (list_services, check_availability, book_appointment, cancel_appointment); our code validates every call against opening hours, the slot grid, the past and existing bookings, then returns the result to the model. SQLite storage. One business.json configures a new shop.
## Challenges
Making the model never invent times: all availability and validation lives in code, the model only phrases answers.
## What's next
Reminders, WhatsApp, Google Calendar sync, multiple staff members.
## Nebius products used
Nebius Token Factory (chat completions with tool calling).
