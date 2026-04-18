import uuid
from datetime import datetime, date, timedelta

import caldav
from icalendar import Calendar, Event


class AppleCalendarClient:
    """
    Syncs events to Apple Calendar via iCloud CalDAV, or exports an .ics file
    for manual import (File > Import in Calendar.app).
    """

    ICLOUD_CALDAV_URL = 'https://caldav.icloud.com/'

    def __init__(self, username=None, password=None, use_ics_export=False):
        self.use_ics_export = use_ics_export or not (username and password)
        self._calendar = None

        if not self.use_ics_export:
            self._connect(username, password)

    def _connect(self, username, password):
        client = caldav.DAVClient(
            url=self.ICLOUD_CALDAV_URL,
            username=username,
            password=password,
        )
        principal = client.principal()
        calendars = principal.calendars()
        if not calendars:
            raise RuntimeError("No calendars found on iCloud account.")
        self._calendar = calendars[0]

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def push_event(self, event_data):
        """Push a single event directly to iCloud CalDAV."""
        ical_str = self._build_ical([event_data]).to_ical().decode('utf-8')
        self._calendar.add_event(ical_str)

    def export_ics(self, events, output_path='gmail_events.ics'):
        """Write all events to an .ics file for import into Calendar.app."""
        cal = self._build_ical(events)
        with open(output_path, 'wb') as f:
            f.write(cal.to_ical())
        return output_path

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_ical(self, events):
        cal = Calendar()
        cal.add('prodid', '-//MysticRiver//Gmail Calendar Sync//EN')
        cal.add('version', '2.0')
        for ev in events:
            cal.add_component(self._make_event(ev))
        return cal

    def _make_event(self, event_data):
        ev = Event()
        ev.add('uid', str(uuid.uuid4()))
        ev.add('summary', event_data.get('title', 'Untitled Event'))
        ev.add('description', event_data.get('description', ''))
        ev.add('dtstamp', datetime.utcnow())

        if event_data.get('location'):
            ev.add('location', event_data['location'])

        start = self._parse_start(event_data)
        end = self._parse_end(event_data, start)
        ev.add('dtstart', start)
        ev.add('dtend', end)
        return ev

    def _parse_start(self, event_data):
        date_str = event_data.get('date')
        time_str = event_data.get('start_time')

        if not date_str:
            return date.today() + timedelta(days=1)

        try:
            if time_str:
                return datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
            return datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            return date.today() + timedelta(days=1)

    def _parse_end(self, event_data, start):
        date_str = event_data.get('date')
        time_str = event_data.get('end_time')

        if time_str and date_str:
            try:
                return datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
            except ValueError:
                pass

        if isinstance(start, datetime):
            return start + timedelta(hours=1)
        return start + timedelta(days=1)
