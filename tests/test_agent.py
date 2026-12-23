import json
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from chairflow.agent import Agent
from chairflow.calendar import Calendar

B = json.load(open(os.path.join(os.path.dirname(__file__), "..", "business.json")))
NOW = datetime(2026, 12, 22, 9, 0)  # Tuesday


class FakeLLM:
    """Scripted model: returns queued messages."""
    def __init__(self, *msgs):
        self.q = list(msgs)
        self.seen = []

    def chat(self, messages, tools=None):
        self.seen.append(messages)
        return self.q.pop(0)


def call(i, name, **args):
    return {"role": "assistant", "content": None, "tool_calls": [{"id": f"c{i}", "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)}}]}


def test_slots_and_closed_sunday():
    cal = Calendar(B)
    assert cal.free_slots(datetime(2026, 12, 27).date(), "Haircut", NOW) == []
    s = cal.free_slots(datetime(2026, 12, 22).date(), "Haircut", NOW)
    assert s[0] == "10:00" and s[-1] == "19:30"
    assert cal.free_slots(datetime(2026, 12, 22).date(), "Haircut + beard", NOW)[-1] == "19:00"


def test_double_booking_blocked_and_overlap():
    cal = Calendar(B)
    assert cal.book("2026-12-22T11:00", "Haircut + beard", "A", "1", NOW)["ok"]
    r = cal.book("2026-12-22T11:30", "Haircut", "B", "2", NOW)
    assert not r["ok"] and r["error"] == "slot_taken" and "12:00" in r["alternatives"]
    assert cal.book("2026-12-22T12:00", "Haircut", "B", "2", NOW)["ok"]


def test_validation():
    cal = Calendar(B)
    assert cal.book("2026-12-23T08:00", "Haircut", "A", "1", NOW)["error"] == "closed"
    assert cal.book("2026-12-23T19:30", "Haircut + beard", "A", "1", NOW)["error"] == "closed"
    assert cal.book("2026-12-21T12:00", "Haircut", "A", "1", NOW)["error"] == "in_the_past"
    assert cal.book("2026-12-22T12:10", "Haircut", "A", "1", NOW)["error"] == "not_on_slot_grid"
    assert cal.book("2026-12-22T12:00", "Massage", "A", "1", NOW)["error"] == "unknown_service"
    assert cal.book("garbage", "Haircut", "A", "1", NOW)["error"] == "bad_datetime"


def test_cancel_only_own():
    cal = Calendar(B)
    bid = cal.book("2026-12-22T11:00", "Haircut", "A", "1", NOW)["id"]
    assert not cal.cancel(bid, "999")["ok"]
    assert cal.cancel(bid, "1")["ok"]
    assert cal.book("2026-12-22T11:00", "Haircut", "B", "2", NOW)["ok"]


def test_agent_full_flow_and_owner_notification():
    notes = []
    llm = FakeLLM(
        call(1, "check_availability", date="2026-12-22", service="Haircut"),
        {"role": "assistant", "content": "Haircut today 15:00, 25 EUR, Jan. Reply yes to book."},
        call(2, "book_appointment", start="2026-12-22T15:00", service="Haircut", customer_name="Jan"),
        {"role": "assistant", "content": "Booked: Tue 15:00, Haircut, 25 EUR."},
    )
    a = Agent(llm, Calendar(B), B, notify=notes.append, now_fn=lambda: NOW)
    a.reply(7, "Haircut today at 15:00, I'm Jan")
    assert notes == []
    assert "15:00" in a.reply(7, "yes")
    assert len(notes) == 1 and "Jan" in notes[0]
    tool_msgs = [m for m in a.history[7] if m["role"] == "tool"]
    assert json.loads(tool_msgs[1]["content"])["ok"] is True
    assert "2026-12-22" in llm.seen[0][0]["content"]  # system prompt carries the date


def test_agent_handles_bad_tool_args_and_loops():
    llm = FakeLLM(*[{"role": "assistant", "content": None, "tool_calls": [{"id": "x", "type": "function",
                    "function": {"name": "nope", "arguments": "{broken"}}]}] * 6)
    a = Agent(llm, Calendar(B), B, now_fn=lambda: NOW)
    assert "try again" in a.reply(1, "hi")


def test_customer_cannot_cancel_other_chat_booking_via_agent():
    cal = Calendar(B)
    bid = cal.book("2026-12-22T11:00", "Haircut", "A", "1", NOW)["id"]
    llm = FakeLLM(call(1, "cancel_appointment", booking_id=bid), {"role": "assistant", "content": "ok"})
    a = Agent(llm, cal, B, now_fn=lambda: NOW)
    a.reply(2, "cancel booking")
    assert json.loads([m for m in a.history[2] if m["role"] == "tool"][0]["content"]) == {"ok": False}


def test_booking_needs_explicit_yes():
    from chairflow.agent import is_yes
    assert is_yes("yes please") and is_yes("Ja, klopt") and not is_yes("14:00 please, my name is Tom")
    cal = Calendar(B)
    llm = FakeLLM(
        call(1, "book_appointment", start="2026-12-23T14:00", service="Haircut", customer_name="Tom"),
        {"role": "assistant", "content": "Shall I book it? Reply yes."},
    )
    ag = Agent(llm, cal, B, now_fn=lambda: NOW)
    ag.reply("c", "tomorrow 14:00 haircut, I'm Tom")
    assert cal.free_slots(datetime(2026, 12, 23).date(), "Haircut", NOW).count("14:00") == 1  # not booked
    llm.q = [call(2, "book_appointment", start="2026-12-23T14:00", service="Haircut", customer_name="Tom"),
             {"role": "assistant", "content": "Booked."}]
    ag.reply("c", "yes")
    assert "14:00" not in cal.free_slots(datetime(2026, 12, 23).date(), "Haircut", NOW)


def test_local_now_uses_business_timezone_and_llm_errors_are_handled():
    from chairflow.agent import local_now
    n = local_now({"timezone": "Pacific/Kiritimati"})  # UTC+14
    assert n.tzinfo is None
    class Boom:
        def chat(self, *a, **k):
            raise RuntimeError("down")
    assert "try again" in Agent(Boom(), Calendar(B), B, now_fn=lambda: NOW).reply(1, "hi")


class StubComposio:
    """Stands in for composio.Composio().tools: records calls, can fail."""
    def __init__(self, fail=False, result=None):
        self.calls, self.fail, self.result = [], fail, result
        self.tools = self

    def execute(self, slug, arguments, **kw):
        if self.fail:
            raise ConnectionError("down")
        self.calls.append((slug, arguments, kw))
        return self.result if self.result is not None else {"successful": True, "data": {}}


def _book_with_sink(sink, notes):
    cal = Calendar(B)
    llm = FakeLLM(
        {"role": "assistant", "content": "Haircut tomorrow 14:00 for Tom, EUR 25. Reply yes."},
        call(1, "book_appointment", start="2026-12-23T14:00", service="Haircut", customer_name="Tom"),
        {"role": "assistant", "content": "Booked."},
    )
    ag = Agent(llm, cal, B, notify=notes.append, now_fn=lambda: NOW, calendar_sink=sink)
    ag.reply("c", "haircut tomorrow 14:00, Tom")
    ag.reply("c", "yes")
    return cal


def test_confirmed_booking_is_copied_to_owner_calendar_via_composio():
    from chairflow.calendar_sync import ComposioSink
    stub, notes = StubComposio(), []
    cal = _book_with_sink(ComposioSink(client=stub, user_id="owner-1", connected_account_id="ca_1"), notes)
    assert "14:00" not in cal.free_slots(datetime(2026, 12, 23).date(), "Haircut", NOW)
    (slug, args, kw), = stub.calls
    assert slug == "GOOGLECALENDAR_CREATE_EVENT"
    assert args["start_datetime"] == "2026-12-23T14:00:00" and args["timezone"] == "Europe/Amsterdam"
    assert (args["event_duration_hour"], args["event_duration_minutes"]) == (0, 30)
    assert args["summary"] == "Haircut: Tom" and args["send_updates"] is False
    assert kw == {"user_id": "owner-1", "connected_account_id": "ca_1"}
    assert not any("not copied" in n for n in notes)


def test_calendar_sync_failure_keeps_booking_and_warns_owner():
    from chairflow.calendar_sync import ComposioSink
    notes = []
    cal = _book_with_sink(ComposioSink(client=StubComposio(fail=True), user_id="o"), notes)
    assert "14:00" not in cal.free_slots(datetime(2026, 12, 23).date(), "Haircut", NOW)
    assert any("not copied" in n and "ConnectionError" in n for n in notes)


def test_no_customer_contact_data_goes_to_calendar_and_from_env_is_optional(monkeypatch):
    from chairflow.calendar_sync import ComposioSink, event_arguments
    args = event_arguments({"id": 3, "start": "2026-12-23T14:00", "service": "Haircut + beard", "customer": "Tom", "minutes": 60}, B)
    assert (args["event_duration_hour"], args["event_duration_minutes"]) == (1, 0)
    assert "contact" not in str(args).lower() and "chat" not in str(args).lower()
    monkeypatch.delenv("COMPOSIO_API_KEY", raising=False)
    assert ComposioSink.from_env() is None
