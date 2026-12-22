#!/usr/bin/env python3
"""Writes a calendar file (.ics) that opens on a phone. Works offline.

  reminders.py --out trip.ics --add "2027-07-13 18:00|Pay French toll at sanef.com|Plate AB-123-C, 10 July"

Format: "YYYY-MM-DD HH:MM|title|note". The alarm goes off 12 hours earlier; change with --before.
Times are local, without a time zone, so the phone shows them as typed.
"""
import argparse, hashlib, sys
from datetime import datetime, timedelta, timezone


def esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line):
    out, cur = [], ""
    for ch in line:
        if len((cur + ch).encode()) > 73:
            out.append(cur); cur = " "
        cur += ch
    return "\r\n".join(out + [cur])


def build(items, before=12):
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Samautomation//Road trip tolls//EN"]
    for when, title, note in items:
        uid = hashlib.sha256(f"{when}{title}".encode()).hexdigest()[:20]
        lines += ["BEGIN:VEVENT", f"UID:{uid}@road-trip-tolls", f"DTSTAMP:{now}", f"DTSTART:{when:%Y%m%dT%H%M%S}",
                  f"DTEND:{when + timedelta(minutes=15):%Y%m%dT%H%M%S}", "SUMMARY:" + esc(title)]
        if note:
            lines.append("DESCRIPTION:" + esc(note))
        lines += ["BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + esc(title), f"TRIGGER:-PT{before}H", "END:VALARM", "END:VEVENT"]
    return "\r\n".join(fold(x) for x in lines + ["END:VCALENDAR"]) + "\r\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--add", action="append", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--before", type=int, default=12, help="hours before the moment the alarm goes off")
    a, items = ap.parse_args(), []
    for x in a.add:
        when, _, rest = x.partition("|"); title, _, note = rest.partition("|")
        try:
            items.append((datetime.strptime(when.strip(), "%Y-%m-%d %H:%M"), title.strip() or "Reminder", note.strip()))
        except ValueError:
            sys.exit(f"Not understood: {when!r}. Use YYYY-MM-DD HH:MM|title|note.")
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        f.write(build(items, a.before))
    print(f"{a.out}: {len(items)} reminder(s)")


if __name__ == "__main__":
    main()
