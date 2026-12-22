import argparse, sys, unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills/europe-road-trip-tolls/scripts"))
import check_order, french_tolls, reminders, trip


def order(**k):
    base = dict.fromkeys("registration order car_country order_country car_class order_class days valid waiting_days".split())
    return check_order.check(argparse.Namespace(**{**base, **k}), date(2027, 7, 1))


class Order(unittest.TestCase):
    full = dict(registration="AB-123-C", order="ab123c", car_country="nl", order_country="NL", car_class="2A", order_class="2a")

    def test_good(self):
        r = order(**self.full, days="2027-07-10,2027-07-24", valid=["2027-07-10:2027-07-16", "2027-07-24:2027-07-30"])
        self.assertEqual(r["verdict"], "OK", r)

    def test_look_alike(self):
        r = order(registration="AB120C", order="AB12OC")
        self.assertEqual(r["verdict"], "STOP"); self.assertIn("position 5", r["stop"][0])

    def test_swapped_and_different(self):
        self.assertIn("different order", check_order.compare("AB123C", "AB132C"))
        self.assertIn("differ", check_order.compare("AB123C", "AB124C"))

    def test_umlaut_is_kept(self):
        self.assertIsNotNone(check_order.compare("TÜ AB 12", "TU AB 12"))

    def test_day_missing_country_class(self):
        r = order(**{**self.full, "order_country": "DE", "order_class": "2B"}, days="2027-07-10:2027-07-12", valid=["2027-07-10:2027-07-11"])
        self.assertEqual(len(r["stop"]), 3); self.assertIn("2027-07-12", " ".join(r["stop"]))

    def test_waiting_period_and_wrong_year(self):
        r = order(**self.full, days="2027-07-10", valid=["2027-07-10:2027-09-09"], waiting_days=18)
        self.assertIn("2027-07-19", r["stop"][0])
        self.assertTrue(any("past" in x for x in order(days="2026-07-10")["look"]))

    def test_nothing_given_is_not_ok(self):
        self.assertEqual(order()["verdict"], "LOOK")


class France(unittest.TestCase):
    def line(self, gid, step_km, start=datetime(2027, 7, 10, 12, tzinfo=timezone.utc)):
        """A straight drive over a gantry from west to east."""
        lat, lon = next(g for g in french_tolls.DATA["gantries"] if g["id"] == gid)["points"][0]
        k = 72.0
        return [(start + timedelta(minutes=i * step_km / 2), lat, lon + (i + .5) * step_km / k) for i in range(-6, 6)]

    def test_trip_both_ways(self):
        there = french_tolls.trip("Amsterdam", "Caen", datetime(2027, 7, 10, 14))
        self.assertEqual([g["gantry"] for g in there], ["Quetteville", "Dozulé"])
        self.assertEqual(there[0]["pay_before_french_time"], "2027-07-13 14:00")
        self.assertEqual([g["gantry"] for g in french_tolls.trip("caen", "amsterdam", None)], ["Dozulé", "Quetteville"])

    def test_city_names(self):
        self.assertEqual(french_tolls.city("Parijs"), "Paris")
        with self.assertRaises(SystemExit):
            french_tolls.city("Atlantis")

    def test_track(self):
        got, gaps = french_tolls.track(self.line("a79lemontet", 2))
        self.assertEqual([(g["gantry"], g["sure"]) for g in got], [("Le Montet", "sure")]); self.assertEqual(gaps, 0)
        self.assertTrue(got[0]["passed_french_time"].startswith("2027-07-10 1"))
        self.assertEqual(french_tolls.track([(t, a + .05, o) for t, a, o in self.line("a79lemontet", 2)])[0], [])

    def test_exit_gantry_is_not_sure(self):
        line = self.line("a13troarn", .4)
        self.assertEqual(french_tolls.track(line)[0][0]["sure"], "very likely")
        beside = french_tolls.track([(t, a + .016 / 111.2, o) for t, a, o in line])[0]
        self.assertTrue(all(g["sure"].startswith("only if") for g in beside if g["gantry"] == "Troarn") and beside)

    def test_gap_is_reported(self):
        self.assertEqual(french_tolls.track(self.line("a79lemontet", 40))[1], 11)

    def test_french_time(self):
        f = lambda *a: french_tolls.french(datetime(*a, tzinfo=timezone.utc)).hour
        self.assertEqual((f(2027, 1, 5, 12), f(2027, 7, 5, 12), f(2027, 3, 28, 0, 59), f(2027, 3, 28, 1), f(2027, 10, 31, 0, 59), f(2027, 10, 31, 1)),
                         (13, 14, 1, 3, 2, 2))

    def test_files(self):
        g = french_tolls.read_gpx('<gpx><trkpt lon="3.1" lat="46.4"><ele>1</ele><time>2027-07-10T12:00:00.1234567Z</time></trkpt></gpx>')
        self.assertEqual(g[0][1:], (46.4, 3.1))
        t = french_tolls.read_timeline({"semanticSegments": [{"startTime": "2027-07-10T12:00:00.000+02:00", "endTime": "2027-07-10T13:00:00.000+02:00",
            "timelinePath": [{"point": "46.4°, 3.1°", "time": "2027-07-10T12:10:00.000+02:00"}, {"point": "geo:46.5,3.2", "durationMinutesOffsetFromStartTime": "20"}]}]})
        self.assertEqual([x[0].astimezone(timezone.utc).minute for x in t], [10, 20])


class Other(unittest.TestCase):
    def test_calendar(self):
        s = reminders.build([(datetime(2027, 7, 13, 12), "Pay; toll, now", "é" * 90)])
        self.assertIn("DTSTART:20270713T120000", s); self.assertIn("SUMMARY:Pay\\; toll\\, now", s)
        self.assertTrue(all(len(x.encode()) <= 75 for x in s.split("\r\n")))

    def test_country_codes(self):
        self.assertEqual(trip.codes("de, at,GB"), ["DE", "AT", "UK"])


if __name__ == "__main__":
    unittest.main()
