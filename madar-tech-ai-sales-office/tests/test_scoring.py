import unittest
from madar_sales.scoring import score_item
PRODUCTS = [{"id":"p1","name":"AI Prompt Library","url":"https://example.com","keywords":["AI prompts","prompt library","freelancer"]}]
class ScoringTests(unittest.TestCase):
 def test_relevant_buying_signal_scores(self):
  r=score_item({"title":"Looking for an AI prompt library for my freelance business","summary":"Need recommendations","url":"https://example.org/post"}, PRODUCTS)
  self.assertIsNotNone(r); self.assertGreaterEqual(r["score"],7); self.assertEqual(r["product_id"],"p1")
 def test_irrelevant_item_is_ignored(self):
  self.assertIsNone(score_item({"title":"Weather today","summary":"Sunny skies","url":"https://example.org"}, PRODUCTS))
 def test_scores_are_bounded(self):
  r=score_item({"title":"Need AI prompts, prompt library, freelancer, buy, price, looking for","summary":"recommend best tool","url":"https://example.org"}, PRODUCTS)
  self.assertGreaterEqual(r["score"],0); self.assertLessEqual(r["score"],10)
if __name__=="__main__": unittest.main()
