"""One-time setup: connect the salon's Google Calendar to Composio with events-only scope.

  export COMPOSIO_API_KEY=...
  python3 tools/composio_connect.py owner-1      # owner-1 = any user id you choose
Open the printed link, sign in with the calendar's Google account and approve.
Then set COMPOSIO_USER_ID=owner-1 (and COMPOSIO_CONNECTED_ACCOUNT=<printed id>).
Requires `pip install composio`. The API key is read from the environment and never printed.
"""
import os
import sys

from composio import Composio

SCOPE = "https://www.googleapis.com/auth/calendar.events"


def main(user_id):
    c = Composio(api_key=os.environ["COMPOSIO_API_KEY"])
    cfg = c.auth_configs.create("googlecalendar", {
        "type": "use_composio_managed_auth", "name": "chairflow-events-only",
        "credentials": {"scopes": SCOPE}})
    req = c.connected_accounts.link(user_id, cfg.id, allow_multiple=True)
    print("Open this link to connect the calendar:", req.redirect_url)
    acc = req.wait_for_connection(timeout=300)
    print("Connected account id:", acc.id)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "owner-1")
