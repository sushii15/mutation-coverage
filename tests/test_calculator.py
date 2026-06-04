import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import unittest
from example_calculator import add, subtract, multiply, divide, is_positive, clamp, bmi_category

class TestCalculator(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(2, 3), 5)
        self.assertEqual(add(-1, 1), 0)

    def test_subtract(self):
        self.assertEqual(subtract(5, 3), 2)
        self.assertEqual(subtract(0, 5), -5)

    def test_multiply(self):
        self.assertEqual(multiply(3, 4), 12)
        self.assertEqual(multiply(-2, 3), -6)

    def test_divide(self):
        self.assertAlmostEqual(divide(10, 2), 5.0)
        with self.assertRaises(ValueError):
            divide(1, 0)

    def test_is_positive(self):
        self.assertTrue(is_positive(1))
        self.assertFalse(is_positive(-1))
        self.assertFalse(is_positive(0))

    def test_clamp(self):
        self.assertEqual(clamp(5, 0, 10), 5)
        self.assertEqual(clamp(-5, 0, 10), 0)
        self.assertEqual(clamp(15, 0, 10), 10)

    def test_bmi(self):
        self.assertEqual(bmi_category(17.0), "underweight")
        self.assertEqual(bmi_category(22.0), "normal")
        self.assertEqual(bmi_category(27.0), "overweight")
        self.assertEqual(bmi_category(35.0), "obese")

if __name__ == '__main__':
    unittest.main()
