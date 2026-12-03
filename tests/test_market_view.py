import itertools
import unittest
from pathlib import Path
from model.market_view import DOMAINS, CLASSES, REGIONS, LIFECYCLES, load_observations, build_view

class MarketViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load_observations(Path(__file__).resolve().parents[1] / "data")

    def test_every_configuration(self):
        count = populated = 0
        for domain, size, lifecycle, months in itertools.product(DOMAINS, CLASSES, LIFECYCLES, range(25)):
            with self.subTest(domain=domain, size=size, lifecycle=lifecycle, months=months):
                view = build_view(self.rows, domain, size, lifecycle, months)
                self.assertEqual(view["cards"][0]["market"], "United States")
                self.assertEqual(set(c["market"] for c in view["cards"]), set(REGIONS))
                self.assertEqual(view["wait_months"], months)
                self.assertEqual(view["first_year_unavailable"], min(months, 12)/12)
                self.assertEqual(view["lifecycle_note"], LIFECYCLES[lifecycle])
                expected = [r for r in self.rows if r["domain"] == domain and r["platform_class"] == size]
                self.assertEqual(view["observations"], len(expected))
                for card in view["cards"]:
                    prices = [r["usd"] for r in expected if r["market"] == card["market"]]
                    self.assertEqual(card["low"], min(prices) if prices else None)
                    self.assertEqual(card["high"], max(prices) if prices else None)
                numeric = [c["low"] for c in view["cards"][1:] if c["low"] is not None]
                self.assertEqual(numeric, sorted(numeric))
                self.assertEqual(sum(len(points) for points in view["series"].values()), len({(r["market"],r["country"],r["product"],r["configuration"],r["source"],r["observed"]) for r in expected if r["observed"]}))
                count += 1
                populated += bool(expected)
        self.assertEqual(count, 3125)
        print(f"Validated {count} configurations; {populated} with observations; {count-populated} explicit gaps")

    def test_usd_and_duplicate(self):
        us = [r for r in self.rows if r["market"] == "United States" and r["product"] == "DJI Mini 4 Pro"]
        self.assertEqual(len(us), 1)
        self.assertEqual(us[0]["usd"], 759)
        self.assertIsNotNone(us[0]["observed"])
        eu = next(r for r in self.rows if r["market"] == "Europe")
        self.assertAlmostEqual(eu["usd"], 679 * 1.1306)
        self.assertFalse(any(r["market"] == "Taiwan" and "/jp/" in r["source"] for r in self.rows))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            build_view(self.rows, "Airborne", "Micro", "Disposable", 25)
