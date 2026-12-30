import unittest
from madar_sales.writer import make_draft, make_report
ITEM={"title":"Need an MT5 Expert Advisor","score":8,"signal_quality":"strong public signal","url":"https://example.org/post","product_name":"Madar MT5","product_url":"https://example.com"}
class WriterTests(unittest.TestCase):
 def test_draft_contains_product_link_and_disclaimer(self):
  d=make_draft(ITEM); self.assertIn("https://example.com",d); self.assertIn("not a verified buyer",d)
 def test_report_handles_empty_results(self):
  self.assertIn("No relevant public signals",make_report([],[]))
if __name__=="__main__": unittest.main()
