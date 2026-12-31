"""The saved wagon route of Joe's family. No test uses the network."""

import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


class Saved(unittest.TestCase):
    def setUp(self):
        self.legs = json.loads((REPO / "data/geojson/joe_family_wagon_route.geojson").read_text())["features"]

    def test_the_parts_join_up_and_pass_the_places_joe_gave(self):
        ends = [(leg["geometry"]["coordinates"][0], leg["geometry"]["coordinates"][-1]) for leg in self.legs]
        for (_, end), (start, _) in zip(ends, ends[1:]):
            self.assertLess(abs(end[0] - start[0]) + abs(end[1] - start[1]), 0.004)
        places = [ends[0][0], *(end for _, end in ends)]
        for (lon, lat), near in zip(places, [(-97.294, 29.928), (-97.744, 30.263), (-97.866, 30.234), (-98.087, 30.190),
                                             (-98.412, 30.276), (-98.872, 30.275)], strict=True):
            self.assertLess(abs(lon - near[0]) + abs(lat - near[1]), 0.04)

    def test_it_says_what_it_rests_on_and_the_math_is_right(self):
        for leg in self.legs:
            known = leg["properties"]
            self.assertEqual(known["source"], "Joe, oral history with Owen Corpening")
            self.assertTrue(known["notes"].startswith("Approximate."))
            for key in ("line_source", "line_source_url", "confidence"):
                self.assertTrue(known[key])
            total = int(re.search(r"About (\d+) miles", known["trip_length"])[1])
            self.assertLessEqual(abs(sum(other["properties"]["miles"] for other in self.legs) - total), 1)
            self.assertIn(f"{total} / 20 = {total / 20:.1f} days", known["trip_length"])
            self.assertIn(f"{total} / 15 = {total / 15:.1f} days", known["trip_length"])


if __name__ == "__main__":
    unittest.main()
