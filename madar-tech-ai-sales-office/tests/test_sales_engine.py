import unittest
from madar_sales.scout import clean_html
from madar_sales.writer import tracked_url, make_content_calendar

class SalesEngineTests(unittest.TestCase):
    def test_html_cleanup_collapses_whitespace(self):
        self.assertEqual(clean_html("<p>Hello</p>   world"), "Hello world")

    def test_tracking_url_preserves_existing_query(self):
        result = tracked_url("https://example.com/item?coupon=SAVE", "p1")
        self.assertIn("coupon=SAVE", result)
        self.assertIn("utm_campaign=p1", result)

    def test_content_calendar_is_english_and_includes_products(self):
        result = make_content_calendar([{"name":"Madar Product","url":"https://example.com"}])
        self.assertIn("Day 7", result)
        self.assertIn("Madar Product", result)
        self.assertNotIn("مادار", result)

if __name__ == "__main__":
    unittest.main()
