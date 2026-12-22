#!/usr/bin/env python3
"""Checks a vignette before you pay, or a confirmation you already have. Works offline.

  check_order.py --registration AB123C --order AB123O --days 2027-07-10,2027-07-24 \\
      --valid 2027-07-10:2027-07-10 --valid 2027-07-24:2027-07-24

--registration  plate copied from the registration document or a photo of the car
--order         plate as typed in the order or printed on the confirmation
--days          every day the car is on roads that need this vignette
--valid         first and last valid day of each vignette, both included (repeat for more)
"""
import argparse, json, re, sys
from datetime import date, timedelta

LOOKALIKE = str.maketrans("OQDILZSGB", "000112568")


def clean(plate):
    return re.sub(r"[^0-9A-ZÀ-Ý]", "", plate.upper())


def compare(car, order):
    a, b = clean(car), clean(order)
    if a == b:
        return None
    if a.translate(LOOKALIKE) == b.translate(LOOKALIKE):
        spots = [f"position {i + 1}: {x} on the car, {y} on the order" for i, (x, y) in enumerate(zip(a, b)) if x != y]
        return "Look-alike characters are mixed up. " + "; ".join(spots) + "."
    if sorted(a) == sorted(b):
        return f"Same characters in a different order: {a} on the car, {b} on the order."
    return f"The plates differ: {a} on the car, {b} on the order."


def days_of(text):
    out = set()
    for part in filter(None, (p.strip() for p in text.split(","))):
        first, _, last = part.partition(":")
        d, end = date.fromisoformat(first), date.fromisoformat(last or first)
        if end < d:
            raise ValueError(f"{part} ends before it starts")
        while d <= end:
            out.add(d); d += timedelta(1)
    return out


def check(a, today=None):
    today, stop, look, ok = today or date.today(), [], [], []
    if a.registration and a.order:
        wrong = compare(a.registration, a.order)
        (stop if wrong else ok).append(wrong or f"Plate {clean(a.order)} is the same on both.")
        if not wrong and re.search(r"[0OI]", clean(a.order)):
            look.append("The plate has a 0, O or I in it. Read that character on the registration document once more.")
    else:
        look.append("Plate not compared: give both --registration and --order.")
    if a.car_country and a.order_country:
        same = a.car_country.upper() == a.order_country.upper()
        (ok if same else stop).append(f"Country of the plate: {a.order_country.upper()}." if same else
            f"Country of the plate is wrong: the car is registered in {a.car_country.upper()}, the order says {a.order_country.upper()}.")
    else:
        look.append("Country of registration not compared. A right number with the wrong country is still invalid.")
    if a.car_class and a.order_class:
        same = a.car_class.upper() == a.order_class.upper()
        (ok if same else stop).append(f"Vehicle class: {a.order_class}." if same else
            f"Vehicle class is wrong: needed {a.car_class}, ordered {a.order_class}.")
    drive = days_of(a.days) if a.days else set()
    spans = [days_of(v) for v in a.valid or []]
    covered = set().union(*spans) if spans else set()
    if drive and spans:
        missing = sorted(drive - covered)
        if missing:
            stop.append("Not covered: " + ", ".join(map(str, missing)) + ".")
        else:
            ok.append(f"All {len(drive)} driving days are covered.")
        for v, s in zip(a.valid, spans):
            if not s & drive:
                look.append(f"{v} covers no driving day at all.")
        if sum(len(s) for s in spans) > len(covered):
            look.append("Two vignettes overlap. Maybe one of them is not needed.")
        if max(drive) == max(covered) and len(drive) > 1:
            look.append(f"The cover ends on the last driving day, {max(covered)}. A breakdown or delay puts you past it.")
    elif a.days or a.valid:
        look.append("Dates not checked: give both --days and --valid.")
    else:
        look.append("Dates not checked.")
    if drive and max(drive) < today:
        look.append("All driving days are in the past. Check the year.")
    if a.waiting_days and drive and spans:
        first = today + timedelta(a.waiting_days)
        early = sorted(d for d in drive if d < first)
        if early:
            stop.append(f"This seller applies a waiting period of {a.waiting_days} days. Bought today it is valid from {first}, after {early[0]}.")
    return {"verdict": "STOP" if stop else "LOOK" if look else "OK", "stop": stop, "look": look, "ok": ok}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("registration", "order", "car-country", "order-country", "car-class", "order-class", "days"):
        ap.add_argument("--" + f)
    ap.add_argument("--valid", action="append", metavar="FIRST:LAST")
    ap.add_argument("--waiting-days", type=int, help="days between buying and first use, if this seller has a waiting period")
    try:
        out = check(ap.parse_args())
    except ValueError as e:
        sys.exit(f"Date not understood: {e}. Use YYYY-MM-DD.")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(2 if out["verdict"] == "STOP" else 0)


if __name__ == "__main__":
    main()
