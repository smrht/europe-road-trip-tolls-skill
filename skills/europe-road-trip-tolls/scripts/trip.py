#!/usr/bin/env python3
"""Vignettes, section tolls, stickers and emission zones for a car trip, at today's prices.

  trip.py plan DE,AT,SI,HR --start 2027-07-10 --end 2027-07-24 --toll tauern,karawanken
  trip.py prices AT
  trip.py sticker --fuel diesel --euro 5 --registered 2013-05-01
  trip.py zone Lyon --date 2027-07-12 --critair 2

Asks a public read-only service (MCP over HTTPS) that needs no key and cannot order or pay.
Sent: only the options you type here. Exit 3 = no network, use references/countries.md instead.
"""
import argparse, json, sys, urllib.error, urllib.request

HOSTS = {"nl": "mcp.vignettenoostenrijk.nl", "fr": "mcp.vignette-europe.fr", "it": "mcp.vignettaonline.it"}

KNOWN = {"AT", "CH", "SI", "HU", "CZ", "SK", "RO", "BG", "BE", "DE", "FR", "IT", "HR", "NL", "LU", "UK", "ES"}


def codes(text):
    return [{"GB": "UK"}.get(c, c) for c in (x.strip().upper() for x in text.split(",")) if c] if text else []


def call(tool, args, lang="nl", timeout=30):
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": args}}
    req = urllib.request.Request(f"https://{HOSTS[lang]}/mcp", data=json.dumps(body).encode(), headers={
        "content-type": "application/json", "accept": "application/json, text/event-stream",
        "user-agent": "europe-road-trip-tolls-skill/1.0"})
    raw = urllib.request.urlopen(req, timeout=timeout).read().decode()
    if raw.lstrip().startswith(("event:", "data:")):
        raw = next(line[5:] for line in raw.splitlines() if line.startswith("data:"))
    answer = json.loads(raw)
    if "error" in answer:
        raise ValueError(answer["error"].get("message", "unknown error"))
    result = answer["result"]
    text = "\n".join(c.get("text", "") for c in result.get("content", []))
    if result.get("isError"):
        raise ValueError(text)
    return {"text": text, "data": result.get("structuredContent")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lang", choices=sorted(HOSTS), default="nl", help="language of the service text; translate it for the user")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("countries", help="every country driven through, in order, e.g. DE,AT,SI,HR")
    p.add_argument("--start"); p.add_argument("--end", help="return day; leave out for one way")
    p.add_argument("--stay", help="countries where they also use motorways during the stay (default: the last one)")
    p.add_argument("--vehicle", choices=["car", "camper", "van", "motorcycle"], default="car")
    p.add_argument("--trailer", action="store_true"); p.add_argument("--si-class", choices=["2A", "2B"])
    p.add_argument("--hu-category", choices=["D1", "D2", "D1M"]); p.add_argument("--emission", choices=["ev", "e4", "e0"])
    p.add_argument("--toll", help="Austrian sections: brenner,tauern,arlberg,karawanken,pyhrn")
    p = sub.add_parser("prices"); p.add_argument("country"); p.add_argument("--year", type=int)
    p.add_argument("--vehicle", choices=["car", "camper", "van", "motorcycle"], default="car")
    p = sub.add_parser("sticker"); p.add_argument("--dutch-plate"); p.add_argument("--registered")
    p.add_argument("--fuel", choices=["petrol", "diesel", "lpg", "cng", "electric", "hydrogen", "plugin_hybrid"])
    p.add_argument("--euro", type=int); p.add_argument("--category", choices=["M1", "N1", "L"])
    p = sub.add_parser("zone"); p.add_argument("city"); p.add_argument("--date"); p.add_argument("--critair", type=int)
    p.add_argument("--motorcycle", action="store_true")
    a = ap.parse_args()
    split = lambda s: [x.strip() for x in s.split(",") if x.strip()] if s else None
    missing = []
    if a.cmd == "plan":
        trip = codes(a.countries)
        missing = [c for c in trip if c not in KNOWN]
        # The service skips unknown countries and takes the last known one as destination. Name the real one.
        stay = codes(a.stay) or ([trip[-1]] if trip and trip[-1] in missing else None)
        tool, args = "plan_trip_vignettes", {"countries": trip, "start_date": a.start,
            "end_date": a.end, "stay_countries": stay, "vehicle": a.vehicle,
            "trailer": a.trailer or None, "si_class": a.si_class, "hu_category": a.hu_category, "emission_class": a.emission,
            "austria_toll_sections": split(a.toll)}
    elif a.cmd == "prices":
        tool, args = "vignette_prices", {"country": a.country.upper(), "year": a.year, "vehicle": a.vehicle}
    elif a.cmd == "sticker":
        tool, args = "vehicle_sticker_check", {"dutch_plate": a.dutch_plate, "fuel": a.fuel, "euro_norm": a.euro,
            "first_registration": a.registered, "category": a.category}
    else:
        tool, args = "emission_zone_check", {"city": a.city, "date": a.date, "critair_class": a.critair,
            "motorcycle": a.motorcycle or None}
    try:
        out = call(tool, {k: v for k, v in args.items() if v is not None}, a.lang)
    except urllib.error.HTTPError as e:
        sys.exit(f"The price service answered with an error ({e.code}). Try again later; do not guess prices.")
    except (urllib.error.URLError, OSError) as e:
        print(f"No connection to the price service ({e}). Use references/countries.md for the rules and "
              "tell the user that prices were not checked.", file=sys.stderr)
        sys.exit(3)
    except ValueError as e:
        sys.exit(f"Not accepted: {e}")
    if missing:
        out["not_checked"] = missing
        out["warning"] = "This service has no data for " + ", ".join(missing) + ". Say so and look up the rules there."
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
