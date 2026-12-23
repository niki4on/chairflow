"""Copy confirmed bookings into the owner's Google Calendar through Composio.

Optional. Needs `pip install composio` and these environment variables:
  COMPOSIO_API_KEY            API key from the Composio dashboard
  COMPOSIO_USER_ID            the user id the calendar was connected under
  COMPOSIO_CONNECTED_ACCOUNT  (optional) id of the connected Google Calendar account
  COMPOSIO_CALENDAR_ID        (optional) calendar id, default "primary"
The booking itself never depends on this: a failure here is returned as a result and logged by the caller.
"""
import os
from datetime import datetime

SLUG = "GOOGLECALENDAR_CREATE_EVENT"


class NullSink:
    """Used when Composio is not configured."""
    def add_booking(self, booking, business):
        return {"synced": False, "reason": "not_configured"}


def event_arguments(booking, business, calendar_id="primary"):
    """Arguments of the Composio Google Calendar create-event tool. No customer contact data is sent."""
    start = datetime.fromisoformat(booking["start"])
    minutes = int(booking["minutes"])
    return {
        "calendar_id": calendar_id,
        "summary": f"{booking['service']}: {booking['customer']}",
        "description": f"Booked via ChairFlow, booking #{booking['id']}",
        "start_datetime": start.strftime("%Y-%m-%dT%H:%M:%S"),
        "event_duration_hour": minutes // 60,
        "event_duration_minutes": minutes % 60,
        "timezone": business.get("timezone", "UTC"),
        "send_updates": False,
    }


class ComposioSink:
    def __init__(self, client=None, user_id=None, connected_account_id=None, calendar_id="primary"):
        if client is None:
            from composio import Composio  # imported here so the rest of the app stays dependency-free
            client = Composio(api_key=os.environ["COMPOSIO_API_KEY"])
        self.client = client
        self.user_id = user_id
        self.connected_account_id = connected_account_id
        self.calendar_id = calendar_id

    @classmethod
    def from_env(cls):
        if not os.environ.get("COMPOSIO_API_KEY") or not os.environ.get("COMPOSIO_USER_ID"):
            return None
        return cls(user_id=os.environ["COMPOSIO_USER_ID"],
                   connected_account_id=os.environ.get("COMPOSIO_CONNECTED_ACCOUNT"),
                   calendar_id=os.environ.get("COMPOSIO_CALENDAR_ID", "primary"))

    def add_booking(self, booking, business):
        try:
            kwargs = {"user_id": self.user_id}
            if self.connected_account_id:
                kwargs["connected_account_id"] = self.connected_account_id
            out = self.client.tools.execute(SLUG, event_arguments(booking, business, self.calendar_id), **kwargs)
        except Exception as e:  # network, auth, schema: the booking must stay valid
            return {"synced": False, "reason": f"{type(e).__name__}"}
        ok = bool(out.get("successful", True)) if isinstance(out, dict) else True
        return {"synced": ok, "reason": None if ok else (out.get("error") if isinstance(out, dict) else "failed")}
