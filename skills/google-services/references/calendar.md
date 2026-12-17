# Calendar

## Read

- `gog -a <account> calendar calendars -p` lists calendar IDs, including shared team calendars.
- `gog calendar events --from <date> --to <date> -j --cal <calendarId>` lists events. `--max` defaults to 10, so a multi-day query silently stops partway through: pass `--all-pages` or a larger `--max`.
- `gog calendar raw <calendarId> <eventId>` returns the full API event (attachments, description links, attendees' responses).
- A meeting's notes doc may be an event attachment or a link in the description; check both.
- Calendar connector calls sometimes fail with `ECONNRESET`; one retry has worked.

## What an event proves

- An event shows what was scheduled, not what happened. Attendance comes from the meeting app or the user; list declined or unconfirmed events rather than counting them.
- A missing recurring event is not proof it was cancelled. Ask.
- When a title does not match what you expect (the user renamed it), match on the time slot.

## Access

- The Calendar connector sees only its own account's calendars. Read another account's calendar with gog, or have the user share it read-only to the connector's account and query it by calendar ID.
- A public calendar has an iCal feed (`https://calendar.google.com/calendar/ical/<calendarId>/public/basic.ics`) that works when the connector is down. Private calendars have no such feed.
- If no calendar path works, hold the writes that depend on it and say so at the top of the report.

## Write

Creating, editing, or responding to events notifies other people. Get the user's yes for each event, preview with `-n -j` first, and pass `--send-updates none` unless the user wants attendees notified.

An all-day event cannot be patched into a timed one (`400 invalid: Invalid start time`). Create the timed event, then delete the all-day one, both with the user's yes.
