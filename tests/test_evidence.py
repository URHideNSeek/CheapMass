import unittest
from model.evidence import normalize_currency, evidence_scope, is_unit_observation

class EvidenceTests(unittest.TestCase):
    def test_usd(self):
        self.assertEqual(normalize_currency(100,"USD",{}),100)
    def test_missing_rate(self):
        self.assertIsNone(normalize_currency(100,"EUR",{}))
    def test_conversion(self):
        self.assertEqual(normalize_currency(100,"EUR",{"EUR":1.25}),125)
    def test_invalid(self):
        self.assertIsNone(normalize_currency(float("nan"),"USD",{}))
        self.assertIsNone(normalize_currency(100,"EUR",{"EUR":0}))
    def test_contract_scope(self):
        self.assertFalse(is_unit_observation(evidence_scope("public_sector_cost_context.csv",{"price_scope":"Contract total"})))
    def test_retail_scope(self):
        self.assertTrue(is_unit_observation(evidence_scope("commercial_prices.csv",{})))

if __name__ == "__main__":
    unittest.main()
