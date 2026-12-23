"""Tool-calling booking agent. The LLM only proposes calls; this code validates and runs them."""
import json
import re
from datetime import datetime, date, timedelta

TOOLS = [
    {"type": "function", "function": {
        "name": "list_services", "description": "List services with prices and durations.",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "check_availability", "description": "Free start times on a day for a service.",
        "parameters": {"type": "object", "properties": {
            "date": {"type": "string", "description": "YYYY-MM-DD"},
            "service": {"type": "string"}}, "required": ["date", "service"]}}},
    {"type": "function", "function": {
        "name": "book_appointment", "description": "Book a slot. Only call after the customer confirmed service, time and name.",
        "parameters": {"type": "object", "properties": {
            "start": {"type": "string", "description": "YYYY-MM-DDTHH:MM"},
            "service": {"type": "string"}, "customer_name": {"type": "string"}}, "required": ["start", "service", "customer_name"]}}},
    {"type": "function", "function": {
        "name": "cancel_appointment", "description": "Cancel one of this customer's bookings by id.",
        "parameters": {"type": "object", "properties": {"booking_id": {"type": "integer"}}, "required": ["booking_id"]}}},
]


def system_prompt(b, now):
    return (
        f"You are the booking assistant of {b['name']} ({b['address']}). "
        f"Open {b['open_from']}-{b['open_until']}, closed on days not in weekday list {b['open_days']} (0=Monday). "
        f"Today is {now:%A %Y-%m-%d}, time {now:%H:%M}. "
        "Reply in the customer's language, short and friendly. Never invent prices, times or bookings: "
        "use the tools. Offer only times returned by check_availability. Ask for the customer's name and "
        "Before booking, write one summary line (service, date, time, price, name) and ask the customer to reply yes. "
        "Call book_appointment only after that yes, never in the same turn in which you ask. After a successful booking, repeat the date, time, service and price."
    )


def local_now(business):
    """Current wall-clock time in the business's own timezone (naive), so a server in another zone still books correctly."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo(business.get("timezone", "UTC"))).replace(tzinfo=None)
    except Exception:
        return datetime.now()


YES = re.compile(r"\b(yes|yep|yeah|yup|ok|okay|sure|confirm|confirmed|correct|ja|jawel|oke|prima|klopt|bevestig|bevestigd|да|ага|подтверждаю|si|oui)\b", re.I)


def is_yes(text):
    return bool(YES.search(text or ""))


class Agent:
    def __init__(self, llm, calendar, business, notify=None, now_fn=None, max_steps=6, calendar_sink=None):
        self.llm, self.cal, self.b = llm, calendar, business
        if now_fn is None:
            now_fn = lambda: local_now(business)
        self.notify, self.now_fn, self.max_steps = notify, now_fn, max_steps
        self.sink = calendar_sink
        self.history = {}  # chat_id -> messages

    def _run_tool(self, chat_id, name, args):
        now = self.now_fn()
        if name == "list_services":
            return self.b["services"]
        if name == "check_availability":
            try:
                day = date.fromisoformat(args["date"])
            except (KeyError, ValueError):
                return {"error": "bad_date"}
            return {"date": args["date"], "free_starts": self.cal.free_slots(day, args.get("service", ""), now)}
        if name == "book_appointment":
            # Code-level guard: a booking needs an earlier bot question and a "yes" in the customer's latest message.
            msgs = self.history.get(chat_id, [])
            asked = any(m["role"] == "assistant" and not m.get("tool_calls") for m in msgs)
            last_user = next((m["content"] for m in reversed(msgs) if m["role"] == "user"), "")
            if not (asked and is_yes(last_user)):
                return {"ok": False, "error": "needs_customer_yes",
                        "hint": "Summarise service, date, time, price and name, ask the customer to reply yes, then book."}
            res = self.cal.book(args.get("start", ""), args.get("service", ""), args.get("customer_name", ""), str(chat_id), now)
            if res.get("ok") and self.notify:
                self.notify(f"New booking #{res['id']}: {args.get('customer_name')} - {res['service']} at {res['start']} (chat {chat_id})")
            if res.get("ok") and self.sink:
                svc = self.cal.service(res["service"])
                sync = self.sink.add_booking({"id": res["id"], "start": res["start"], "service": res["service"],
                                              "customer": args.get("customer_name", ""), "minutes": svc["minutes"]}, self.b)
                if not sync.get("synced") and self.notify:
                    self.notify(f"Booking #{res['id']} was saved but not copied to the owner's calendar ({sync.get('reason')}).")
            return res
        if name == "cancel_appointment":
            return self.cal.cancel(args.get("booking_id", -1), str(chat_id))
        return {"error": "unknown_tool"}

    def reply(self, chat_id, text):
        msgs = self.history.setdefault(chat_id, [])
        msgs.append({"role": "user", "content": text})
        msgs[:] = msgs[-30:]
        for _ in range(self.max_steps):
            full = [{"role": "system", "content": system_prompt(self.b, self.now_fn())}] + msgs
            try:
                m = self.llm.chat(full, TOOLS)
            except Exception:
                return "Sorry, I cannot reach the booking system right now. Please try again in a minute."
            calls = m.get("tool_calls") or []
            if not calls:
                answer = m.get("content") or ""
                msgs.append({"role": "assistant", "content": answer})
                return answer
            msgs.append({"role": "assistant", "content": m.get("content"), "tool_calls": calls})
            for c in calls:
                try:
                    args = json.loads(c["function"]["arguments"] or "{}")
                except json.JSONDecodeError:
                    args = {}
                result = self._run_tool(chat_id, c["function"]["name"], args)
                msgs.append({"role": "tool", "tool_call_id": c["id"], "name": c["function"]["name"],
                             "content": json.dumps(result, ensure_ascii=False)})
        return "Sorry, something went wrong. Please try again."
