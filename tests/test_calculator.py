import unittest
from model.calculator import project, allocation

class CalculatorTests(unittest.TestCase):
    def test_projection(self):
        self.assertEqual(project(100, 0, 2), [100,100,100])
        self.assertAlmostEqual(project(100,-0.1,1)[1],90)
    def test_allocation(self):
        self.assertEqual(allocation(1000,20,10),120)
    def test_invalid(self):
        with self.assertRaises(ValueError):
            allocation(0,0,0)

if __name__ == "__main__":
    unittest.main()
