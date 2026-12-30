import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from madar_sales.dashboard import build_dashboard

class DashboardTests(unittest.TestCase):
    def test_dashboard_escapes_untrusted_source_text_and_shows_limits(self):
        lead = {
            "title": '<script>alert(1)</script>',
            "source": "Public forum",
            "url": "https://example.com/post",
            "product_name": "Madar Product",
            "product_url": "https://payhip.com/b/rpYKf",
            "score": 8
        }
        with tempfile.TemporaryDirectory() as tmp:
            with patch("madar_sales.dashboard.OUT", Path(tmp)):
                build_dashboard({"public_items_collected": 4, "qualified_opportunities": 1, "new_crm_records": 1, "feed_error_count": 0}, [lead], [])
                page = (Path(tmp) / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertIn("not verified buyers", page)
        self.assertIn("No messages are sent automatically", page)

if __name__ == "__main__":
    unittest.main()
