import unittest
import json
from unittest.mock import patch, MagicMock
from madar_sales.scout import clean_html, fetch_hn_search
from madar_sales.writer import tracked_url, make_content_calendar

class SalesEngineTests(unittest.TestCase):
    def test_html_cleanup_collapses_whitespace(self):
        self.assertEqual(clean_html("<p>Hello</p>   world"), "Hello world")

    def test_hn_public_comment_is_converted_to_source_linked_signal(self):
        payload = {"hits": [{
            "comment_text": "I am looking for an AI prompt library for my freelance workflow.",
            "objectID": "12345", "story_title": "Freelancer tools", "author": "publicuser",
            "created_at": "2026-12-30T10:00:00Z"
        }]}
        response = MagicMock()
        response.read.return_value = json.dumps(payload).encode("utf-8")
        response.__enter__.return_value = response
        with patch("madar_sales.scout.urllib.request.urlopen", return_value=response):
            items = fetch_hn_search({"name": "HN test", "query": "looking for AI prompts"})
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["url"], "https://news.ycombinator.com/item?id=12345")
        self.assertIn("looking for", items[0]["title"].lower())

    def test_news_articles_are_not_counted_as_buyer_leads(self):
        from madar_sales.scoring import score_item
        product = {"id":"p","name":"Madar","url":"https://example.com","keywords":["automation"]}
        self.assertIsNone(score_item({"title":"Looking for automation","summary":"need a tool","source_type":"news"}, [product]))

    def test_generic_automation_article_is_not_a_buyer_lead(self):
        from madar_sales.scoring import score_item
        product = {"id":"p","name":"Madar","url":"https://example.com","keywords":["automation"]}
        self.assertIsNone(score_item({"title":"Anthropic expands automation tools","summary":"A report about automation","source_type":"community"}, [product]))

    def test_tracking_url_preserves_existing_query(self):
        result = tracked_url("https://example.com/item?coupon=SAVE", "p1")
        self.assertIn("coupon=SAVE", result)
        self.assertIn("utm_campaign=p1", result)

    def test_content_calendar_is_english_and_includes_products(self):
        result = make_content_calendar([{"name":"Madar Product","url":"https://example.com"}])
        self.assertIn("Day 7", result)
        self.assertIn("Madar Product", result)
        self.assertNotIn("مادار", result)

    def test_mql5_job_parser_keeps_public_listing_url(self):
        from madar_sales.scout import _Mql5PageParser
        parser = _Mql5PageParser()
        parser.feed('<a href="/en/job/253490">Seeking an existing MT5 EA</a>')
        self.assertIn("253490", parser.links)
        self.assertEqual(parser.links["253490"][0], "/en/job/253490")

    def test_existing_ea_request_matches_mql5_product(self):
        from madar_sales.scoring import score_item
        product = {
            "id": "mql5-product-223046", "name": "Madar MT5 product",
            "url": "https://example.com/ea",
            "keywords": ["MT5", "Expert Advisor", "trading robot"]
        }
        item = {
            "title": "Seeking an existing XAUUSD scalping EA for MT5",
            "summary": "I am looking to purchase an existing fully developed Expert Advisor.",
            "url": "https://www.mql5.com/en/job/123",
            "source_type": "marketplace_request"
        }
        result = score_item(item, [product])
        self.assertIsNotNone(result)
        self.assertEqual(result["product_id"], "mql5-product-223046")

    def test_custom_ea_development_request_is_not_existing_product_lead(self):
        from madar_sales.scoring import score_item
        product = {
            "id": "mql5-product-223046", "name": "Madar MT5 product",
            "url": "https://example.com/ea",
            "keywords": ["MT5", "Expert Advisor", "trading robot"]
        }
        item = {
            "title": "Need a developer to build a custom Expert Advisor for MT5",
            "summary": "I want a developer to code a new custom trading robot.",
            "url": "https://www.mql5.com/en/job/124",
            "source_type": "marketplace_request"
        }
        self.assertIsNone(score_item(item, [product]))

    def test_marketplace_draft_uses_platform_channel_and_avoids_unverified_claims(self):
        from madar_sales.writer import make_draft
        draft = make_draft({
            "source_type": "marketplace_request",
            "title": "Looking to purchase an existing MT5 EA",
            "url": "https://www.mql5.com/en/job/253490",
            "published": "2027-01-02",
            "contact_channel": "MQL5 platform only",
            "product_name": "Madar MT5 product",
            "product_url": "https://example.com/ea"
        })
        self.assertIn("MQL5 platform only", draft)
        self.assertIn("not a verified buyer", draft)
        self.assertIn("compare the instrument", draft)
        self.assertNotIn("guaranteed", draft.lower())

    def test_mql5_description_excludes_scripts_and_page_chrome(self):
        from madar_sales.scout import _Mql5PageParser, extract_mql5_description
        parser = _Mql5PageParser()
        parser.feed('<script>Specification fake script text</script><h1>EA request</h1><div>Specification</div><p>I want to purchase an existing MT5 EA.</p><div>Responded</div><p>Navigation footer</p>')
        description = extract_mql5_description(parser.text)
        self.assertIn("purchase an existing MT5 EA", description)
        self.assertNotIn("fake script text", description)
        self.assertNotIn("Navigation footer", description)

    def test_mql5_seller_post_is_not_a_buyer_lead(self):
        from madar_sales.scoring import score_item
        product = {"id":"mql5-product-223046","name":"EA","url":"https://example.com","keywords":["MT5","Expert Advisor","trading robot"]}
        item = {
            "title": "Looking for a Developer & Sales Partner to Commercialize a Proprietary XAUUSD Trading EA for MT5",
            "summary": "I have developed my own strategy and am interested in purchasing my existing trading strategy.",
            "source_type": "marketplace_request"
        }
        self.assertIsNone(score_item(item, [product]))

    def test_mql5_full_source_code_requirement_is_not_matched(self):
        from madar_sales.scoring import score_item
        product = {"id":"mql5-product-223046","name":"EA","url":"https://example.com","keywords":["MT5","Expert Advisor","trading robot"]}
        item = {
            "title": "Looking to purchase an existing MT5 EA with complete MQ5 source code",
            "summary": "I want to purchase an existing Expert Advisor with full MQ5 source code.",
            "source_type": "marketplace_request"
        }
        self.assertIsNone(score_item(item, [product]))

    def test_custom_upgrade_of_existing_ea_is_not_product_purchase_intent(self):
        from madar_sales.scoring import score_item
        product = {"id":"mql5-product-223046","name":"EA","url":"https://example.com","keywords":["MT5","Expert Advisor","trading robot"]}
        item = {
            "title": "Upgrade of existing MT5 multi-asset trend EA",
            "summary": "I want to upgrade my existing MT5 Expert Advisor.",
            "source_type": "marketplace_request"
        }
        self.assertIsNone(score_item(item, [product]))

    def test_ready_made_purchase_signal_is_kept_as_unverified_fit(self):
        from madar_sales.scoring import score_item
        product = {"id":"mql5-product-223046","name":"EA","url":"https://example.com","keywords":["MT5","Expert Advisor","trading robot"]}
        item = {
            "title": "Gold order-flow MT5 Expert Advisor — custom build or ready-made welcome",
            "summary": "If you already have a working EA, I am open to buying or licensing it.",
            "source_type": "marketplace_request"
        }
        result = score_item(item, [product])
        self.assertIsNotNone(result)
        self.assertEqual(result["product_fit_status"], "needs_manual_verification")

if __name__ == "__main__":
    unittest.main()
