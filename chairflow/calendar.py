"""Appointment storage and availability. Standard library only (sqlite3)."""
import sqlite3
from datetime import datetime, timedelta, date, time


class Calendar:
    def __init__(self, business, db_path=":memory:"):
        self.b = business
        self.db = sqlite3.connect(db_path, check_same_thread=False)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS booking (id INTEGER PRIMARY KEY, start TEXT, end TEXT,"
            " service TEXT, customer TEXT, contact TEXT, status TEXT DEFAULT 'confirmed')"
        )

    def service(self, name):
        n = name.strip().lower()
        for s in self.b["services"]:
            if s["name"].lower() == n:
                return s
        for s in self.b["services"]:
            if n in s["name"].lower():
                return s
        return None

    def _hours(self, day):
        if day.weekday() not in self.b["open_days"]:
            return None
        h1, m1 = map(int, self.b["open_from"].split(":"))
        h2, m2 = map(int, self.b["open_until"].split(":"))
        return datetime.combine(day, time(h1, m1)), datetime.combine(day, time(h2, m2))

    def _busy(self, day):
        rows = self.db.execute(
            "SELECT start, end FROM booking WHERE status='confirmed' AND substr(start,1,10)=?", (day.isoformat(),)
        ).fetchall()
        return [(datetime.fromisoformat(a), datetime.fromisoformat(b)) for a, b in rows]

    def _free(self, start, end):
        return not any(start < be and end > bs for bs, be in self._busy(start.date()))

    def free_slots(self, day, service_name, now=None):
        svc = self.service(service_name)
        if not svc:
            return []
        hours = self._hours(day)
        if not hours:
            return []
        now = now or datetime.now()
        step = timedelta(minutes=self.b["slot_minutes"])
        dur = timedelta(minutes=svc["minutes"])
        t, out = hours[0], []
        while t + dur <= hours[1]:
            if t > now and self._free(t, t + dur):
                out.append(t.strftime("%H:%M"))
            t += step
        return out

    def book(self, start_iso, service_name, customer, contact="", now=None):
        svc = self.service(service_name)
        if not svc:
            return {"ok": False, "error": "unknown_service"}
        try:
            start = datetime.fromisoformat(start_iso)
        except ValueError:
            return {"ok": False, "error": "bad_datetime"}
        if start <= (now or datetime.now()):
            return {"ok": False, "error": "in_the_past"}
        end = start + timedelta(minutes=svc["minutes"])
        hours = self._hours(start.date())
        if not hours or start < hours[0] or end > hours[1]:
            return {"ok": False, "error": "closed", "hours": f"{self.b['open_from']}-{self.b['open_until']}"}
        if (start - hours[0]) % timedelta(minutes=self.b["slot_minutes"]):
            return {"ok": False, "error": "not_on_slot_grid"}
        if not self._free(start, end):
            return {"ok": False, "error": "slot_taken", "alternatives": self.free_slots(start.date(), svc["name"], now)[:5]}
        cur = self.db.execute(
            "INSERT INTO booking (start,end,service,customer,contact) VALUES (?,?,?,?,?)",
            (start.isoformat(), end.isoformat(), svc["name"], customer, contact),
        )
        self.db.commit()
        return {"ok": True, "id": cur.lastrowid, "start": start.isoformat(), "service": svc["name"], "price_eur": svc["price_eur"]}

    def cancel(self, booking_id, contact):
        cur = self.db.execute(
            "UPDATE booking SET status='cancelled' WHERE id=? AND contact=? AND status='confirmed'", (booking_id, contact)
        )
        self.db.commit()
        return {"ok": cur.rowcount == 1}
