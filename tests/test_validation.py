import unittest

from app.utils.validation import parse_decimal


class DecimalValidationTests(unittest.TestCase):
    def test_valid_decimal(self):
        self.assertEqual(parse_decimal("  0065\n"), 65)
        self.assertEqual(parse_decimal("0"), 0)

    def test_invalid_decimal_formats(self):
        for text in ("", " ", "-1", "+1", "1.0", "1e3", "1_000", "0x41", "1 2", "６５", "٦٥"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_decimal(text)

    def test_length_guard_precedes_integer_conversion(self):
        with self.assertRaisesRegex(ValueError, "13"):
            parse_decimal("9" * 10_000)

    def test_error_names_field(self):
        with self.assertRaisesRegex(ValueError, "p"):
            parse_decimal("abc", label="p")
