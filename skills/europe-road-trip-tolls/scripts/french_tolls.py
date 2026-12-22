#!/usr/bin/env python3
"""French motorways without toll booths (flux libre): which gantries, who to pay, by when. Works offline.

  french_tolls.py trip Amsterdam Caen --when "2027-07-10 14:00"
  french_tolls.py track drive.gpx            GPX, or the Timeline / Location History export of Google Maps
  french_tolls.py cities

--when is the time you pass there, in French time. "trip" follows the fastest road; ask if they took another one.
A track is read on this computer only and only the gantries are printed, never the positions.
"""
import argparse, json, re, sys, unicodedata
from datetime import datetime, timedelta, timezone
from math import cos, hypot, radians
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parent.parent / "references" / "french_gantries.json").read_text(encoding="utf-8"))
GANTRY = {g["id"]: g for g in DATA["gantries"]}


def last_sunday(year, month):
    d = datetime(year, month, 31)
    return d - timedelta((d.weekday() + 1) % 7)


def french(utc):
    """UTC to French time, without needing a time zone database."""
    naive = utc.astimezone(timezone.utc).replace(tzinfo=None)
    summer = last_sunday(naive.year, 3) + timedelta(hours=1) <= naive < last_sunday(naive.year, 10) + timedelta(hours=1)
    return naive + timedelta(hours=2 if summer else 1)


def plain(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z]", "", "".join(c for c in s if not unicodedata.combining(c)))


ALIAS = {"parijs": "Paris", "parigi": "Paris", "antwerp": "Antwerpen", "anvers": "Antwerpen", "brussels": "Brussel", "bruxelles": "Brussel",
         "brussel": "Brussel", "ghent": "Gent", "gand": "Gent", "liege": "Luik", "luxemburg": "Luxembourg", "geneva": "Genève", "geneve": "Genève",
         "rijsel": "Lille", "straatsburg": "Strasbourg", "strassburg": "Strasbourg", "marseilles": "Marseille", "lyons": "Lyon"}


def city(name):
    key = plain(name)
    for c in DATA["cities"]:
        if plain(c) == key:
            return c
    if key in ALIAS:
        return ALIAS[key]
    sys.exit(f"{name!r} is not in the list. Pick the nearest city on the same road (french_tolls.py cities), or use a track.")


def passage(gid, when, sure):
    g, o = GANTRY[gid], DATA["operators"][GANTRY[gid]["operator"]]
    out = {"road": g["road"], "gantry": g["name"], "operator": o["name"], "pay_at": o["pay"], "sure": sure}
    if when:
        out["passed_french_time"] = when.strftime("%Y-%m-%d %H:%M")
        out["pay_before_french_time"] = (when + timedelta(hours=72)).strftime("%Y-%m-%d %H:%M")
    if g["road"] == "A14":
        out["note"] = ("A14 out of Paris is free Monday to Friday except public holidays, for cars and motorcycles, "
                       "from 16 November 2026 until the end of June 2027. Into Paris you pay.")
    return out


def trip(a, b, when):
    a, b = city(a), city(b)
    ids = DATA["trips"].get(f"{a}|{b}")
    if ids is None:
        ids = list(reversed(DATA["trips"].get(f"{b}|{a}", [])))
    return [passage(i, when, "on the fastest road") for i in ids]


def stamp(s):
    if not s:
        return None
    s = re.sub(r"(\.\d{6})\d+", r"\1", str(s).strip().replace("Z", "+00:00"))
    try:
        t = datetime.fromisoformat(s)
    except ValueError:
        m = re.match(r"(.*?)\.(\d+)(.*)$", s)
        if not m:
            return None
        try:
            t = datetime.fromisoformat(f"{m[1]}.{m[2]:0<6}{m[3]}")
        except ValueError:
            return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def read_gpx(text):
    out = []
    for attrs, body in re.findall(r"<(?:trkpt|rtept|wpt)\b([^>]*)>(.*?)</(?:trkpt|rtept|wpt)>", text, re.S):
        la, lo = (re.search(rf"""\b{k}=["']([-\d.]+)""", attrs) for k in ("lat", "lon"))
        ti = re.search(r"<time>([^<]+)<", body)
        t = stamp(ti[1]) if ti else None
        if la and lo and t:
            out.append((t, float(la[1]), float(lo[1])))
    return out


def read_timeline(j):
    out = []

    def add(p, t):
        p = p.get("latLng") if isinstance(p, dict) else p
        m = re.search(r"(-?\d+\.\d+)°?,\s*(-?\d+\.\d+)", str(p or ""))
        if m and t:
            out.append((t, float(m[1]), float(m[2])))
    segments = j if isinstance(j, list) else j.get("semanticSegments", [])
    for s in segments:
        a, b = stamp(s.get("startTime")), stamp(s.get("endTime"))
        for q in s.get("timelinePath", []):
            offset = float(q.get("durationMinutesOffsetFromStartTime") or 0)
            add(q.get("point"), stamp(q.get("time")) or (a and a + timedelta(minutes=offset)))
        act = s.get("activity") or {}
        add(act.get("start"), a); add(act.get("end"), b)
    for l in ([] if isinstance(j, list) else j.get("locations", [])):
        if "latitudeE7" in l:
            t = stamp(l.get("timestamp")) or datetime.fromtimestamp(int(l["timestampMs"]) / 1000, timezone.utc)
            out.append((t, l["latitudeE7"] / 1e7, l["longitudeE7"] / 1e7))
    return out


def near(p, a, b):
    """Distance in km from gantry p to the line a-b, and how far along that line."""
    c = cos(radians(p[0]))
    ax, ay = (a[1] - p[1]) * 111.2 * c, (a[0] - p[0]) * 111.2
    dx, dy = (b[1] - p[1]) * 111.2 * c - ax, (b[0] - p[0]) * 111.2 - ay
    ll = dx * dx + dy * dy
    t = max(0, min(1, -(ax * dx + ay * dy) / ll)) if ll else 0
    return hypot(ax + t * dx, ay + t * dy), t


def track(points):
    points, found, gaps = sorted(points), [], 0
    for (t1, *a), (t2, *b) in zip(points, points[1:]):
        if not any(41 < p[0] < 51.5 and -5.5 < p[1] < 9.8 for p in (a, b)):
            continue
        length = near(a, b, b)[0]
        if length >= 25 or t2 - t1 >= timedelta(hours=1):
            gaps += length >= 25
            continue
        for g in DATA["gantries"]:
            la, lo = g["points"][0]
            if min(a[0], b[0]) - .1 > la or max(a[0], b[0]) + .1 < la or min(a[1], b[1]) - .1 > lo or max(a[1], b[1]) + .1 < lo:
                continue
            limit = .02 if g["exit_only"] else max(.12, length * .05)
            if g["exit_only"] and length >= .5:
                continue
            hits = [near(p, a, b) for p in g["points"]]
            d, along = min(hits)
            if d > limit:
                continue
            when = t1 + (t2 - t1) * along
            if any(i == g["id"] and when - t < timedelta(hours=3) for i, t, _ in found):
                continue
            # The motorway itself can run 16 m from a gantry on an exit, about the error of a phone.
            sure = "sure" if length < 3 else "very likely"
            if g["exit_only"]:
                sure = "very likely" if d <= .012 else "only if they left or joined the motorway here: ask"
            found.append((g["id"], when, sure))
    return [passage(i, french(t), s) for i, t, s in found], gaps


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("trip"); p.add_argument("start"); p.add_argument("end"); p.add_argument("--when")
    p = sub.add_parser("track"); p.add_argument("file")
    sub.add_parser("cities")
    a, extra = ap.parse_args(), []
    if a.cmd == "cities":
        print(", ".join(DATA["cities"])); return
    if a.cmd == "trip":
        try:
            when = datetime.strptime(a.when, "%Y-%m-%d %H:%M") if a.when else None
        except ValueError:
            sys.exit("--when not understood. Use YYYY-MM-DD HH:MM.")
        got = trip(a.start, a.end, when)
        extra.append("Fastest road only. The car may have taken another one: ask.")
    else:
        text = Path(a.file).read_text(encoding="utf-8", errors="replace")
        try:
            points = read_gpx(text) if "<gpx" in text[:3000].lower() else read_timeline(json.loads(text))
        except (ValueError, AttributeError, KeyError, TypeError):
            sys.exit("File not understood. Use GPX with times, or the Timeline export of Google Maps.")
        if len(points) < 2:
            sys.exit("No points with both a place and a time in this file.")
        got, gaps = track(points)
        if gaps:
            extra.append(f"{gaps} gap(s) of 25 km or more in the track. A gantry in a gap is not seen.")
        extra.append("Gantries on an exit only count when the track has a point at least every 500 m.")
    print(json.dumps({"gantries": got, "as_of": DATA["as_of"], "limits": extra}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
