"""Recalculate NUMBERS.md: computed tables from scratch, measured ones from the demos.

Run from the repo root:  python -m unittest tests.test_numbers
"""

from __future__ import annotations

import re
import sys
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "16-geohashing"))
from geohash import haversine_km  # noqa: E402

PAGE = (ROOT / "NUMBERS.md").read_text(encoding="utf-8")
DAY = 86_400
YEAR = 365 * DAY
FIBRE_KM_PER_MS = 200  # 200,000 km a second
UNITS = (("years", YEAR), ("days", DAY), ("hours", 3600), ("minutes", 60), ("seconds", 1))
CITIES = {  # latitude, longitude of each city centre
    "London": (51.5074, -0.1278), "Frankfurt": (50.1109, 8.6821), "Lagos": (6.5244, 3.3792),
    "New York": (40.7128, -74.0060), "San Francisco": (37.7749, -122.4194),
    "Singapore": (1.3521, 103.8198), "Sydney": (-33.8688, 151.2093),
}


def table(header: str) -> list[list[str]]:
    """The cells of the table whose header row starts with `header`, without that header."""
    lines = PAGE[PAGE.index(f"\n| {header} |") + 1:].split("\n\n")[0].splitlines()
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in lines[2:]]


def number(text: str) -> float:
    return float(re.search(r"\d[\d,]*\.?\d*", text).group().replace(",", ""))


def seconds(text: str) -> float:
    """'4.8 years' as seconds."""
    return number(text) * dict(UNITS)[text.split()[-1]]


class NumbersTest(unittest.TestCase):
    def assert_shown(self, shown: str, exact: float, read=number) -> None:
        """The figure on the page must be `exact`, rounded to the digits the page shows."""
        digits = re.search(r"\d[\d,]*\.?(\d*)", shown)
        half_a_digit = 0.5 * 10 ** -len(digits.group(1)) * read(shown) / number(shown)
        self.assertAlmostEqual(read(shown), exact, delta=half_a_digit * 1.000001, msg=shown)

    def assert_time(self, shown: str, exact: float) -> None:
        self.assert_shown(shown, exact, seconds)

    def test_stretched_latencies(self) -> None:
        rows = table("Operation")
        self.assertEqual(len(rows), 10)
        for _, nanoseconds, stretched in rows:
            self.assert_time(stretched, number(nanoseconds))
        times = {name: number(value) for name, value, _ in rows}
        in_order = times["Read 1 MB from disk, in order (spinning disk)"]
        seek = times["Disk seek (spinning disk)"]
        self.assertEqual(in_order / seek, 2.5)
        self.assertEqual(seek / times["Read from main memory"], 80_000)

    def test_distances_and_round_trips(self) -> None:
        rows = table("Route")
        self.assertEqual(len(rows), 6)
        for route, distance, round_trip in rows:
            start, end = route.split(" to ")
            exact = haversine_km(*CITIES[start], *CITIES[end])
            self.assert_shown(distance, exact)
            self.assert_shown(round_trip, 2 * exact / FIBRE_KM_PER_MS)

    def test_powers_of_two(self) -> None:
        names = {"thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12,
                 "quadrillion": 1e15}
        units = {"KB": 10, "MB": 20, "GB": 30, "TB": 40, "PB": 50}
        rows = table("Power")
        self.assertEqual(len(rows), 6)
        for power, value, about, size in rows:
            exact = 2 ** int(power.removeprefix("2^"))
            self.assertEqual(int(value.replace(",", "")), exact)
            self.assertEqual(round(exact / names[about.split()[1]]), number(about))
            self.assertEqual(number(size) * 2 ** units[size.split()[1]], exact)
        self.assertEqual((round(2**10 / 1e3 * 100), round(2**40 / 1e12 * 100)), (102, 110))

    def test_sizes_and_shortcuts(self) -> None:
        an_id = uuid.UUID(int=0)
        exact = [(2**63 - 1).bit_length() // 8 + 1, len(an_id.bytes), len(str(an_id)),
                 len("a".encode()), len("ẹ".encode())]
        self.assertEqual([number(size) for _, size in table("Value")], exact)
        self.assertIn(f"runs out at {2**31 - 1:,}, about {2**31 / 1e9:.1f} billion", PAGE)
        self.assertIn(f"make {62**7 / 1e12:.1f} trillion codes", PAGE)

    def test_requests_per_second(self) -> None:
        rows = table("Requests per day")
        self.assertEqual(len(rows), 4)
        for per_day, exactly, shortcut in rows:
            count = number(per_day) * {"million": 1e6, "billion": 1e9}[per_day.split()[1]]
            self.assert_shown(exactly, count / DAY)
            self.assertEqual(number(shortcut), count / 100_000)

    def test_moving_data(self) -> None:
        rows = table("Move this much")
        self.assertEqual(len(rows), 3)
        for amount, *times in rows:
            size = number(amount) * {"GB": 1e9, "TB": 1e12}[amount.split()[1]]
            for shown, gigabits in zip(times, (1, 10), strict=True):
                self.assert_time(shown, size * 8 / (gigabits * 1e9))

    def test_downtime_allowed(self) -> None:
        rows = table("Availability")
        self.assertEqual(len(rows), 6)
        for target, *times in rows:
            for shown, period in zip(times, (YEAR, 30 * DAY, DAY), strict=True):
                self.assert_time(shown, period * (1 - number(target) / 100))

    def test_services_in_a_row_and_spare_copies(self) -> None:
        needed, copies = table("Services needed"), table("Copies")
        self.assertEqual((len(needed), len(copies)), (4, 3))
        for rows, together in ((needed, lambda count: 0.999**count),
                               (copies, lambda count: 1 - 0.01**count)):
            for count, availability, downtime in rows:
                self.assert_shown(availability, 100 * together(int(count)))
                self.assert_time(downtime, YEAR * (1 - together(int(count))))

    def test_measured_numbers_are_in_the_demo_output(self) -> None:
        rows = table("What happens")
        self.assertEqual(len(rows), 6)
        for _, numbers, link in rows:
            folder = re.search(r"\((.+?)/\)", link).group(1)
            readme = (ROOT / folder / "README.md").read_text(encoding="utf-8")
            output = readme.split("<!-- demo-output:start -->")[1].split("<!-- demo-output:end")[0]
            for shown in re.findall(r"\*\*(.+?)\*\*", numbers):
                self.assertRegex(output, rf"(?<![\d.,]){re.escape(shown)}(?![\d])")


if __name__ == "__main__":
    unittest.main()
