import unittest
import json
from datetime import date
from brazen_hub.integration import parse_csv, merchant_catalog, queue, export_approved, production_pack, landing_draft

class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.today = date(2026, 12, 9)
        self.url = "https://www.awin1.com/awclick.php?mid=123&id=1"
        self.catalog = merchant_catalog(json.dumps({"123":{"name":"Example","approved_url":self.url}}))
        self.row = {"Date":"2026-12-10","Headline_Hook":"Travel example","Merchant_Name":"Example","Awin_MID":"123","Affiliate_Tracking_URL":self.url,"Compliance_Disclosure":"AD","Content_Approved":"yes","Merchant_Terms_Approved":"yes","Offer_Verified_Date":"2026-12-09","Caption_EN":"Example","Caption_PTBR":"Exemplo"}

    def item(self, **changes):
        return queue([dict(self.row, **changes)], self.catalog, self.today)[0]

    def test_valid_handoff(self):
        item = self.item()
        self.assertEqual(item["issues"], [])
        pack = production_pack(item)
        self.assertEqual(pack["status"], "manual_production_only")
        self.assertFalse(pack["shopify_draft"]["isPublished"])
        self.assertIn('rel="sponsored nofollow noopener"', pack["shopify_draft"]["body"])

    def test_bad_id_and_url(self):
        self.assertTrue(self.item(Awin_MID="115008")["issues"])
        self.assertTrue(self.item(Affiliate_Tracking_URL="https://example.com/")["issues"])

    def test_stale_and_unapproved(self):
        self.assertTrue(self.item(Offer_Verified_Date="2026-12-08")["issues"])
        self.assertTrue(self.item(Merchant_Terms_Approved="no")["issues"])
        self.assertTrue(self.item(Content_Approved="no")["issues"])

    def test_unsupported_network(self):
        item = self.item(Awin_MID="", Merchant_Name="", Affiliate_Tracking_URL="", Affiliate_Network="Impact")
        self.assertTrue(item["issues"])

    def test_export_excludes_blocked(self):
        result = export_approved([self.item(), self.item(Headline_Hook="Blocked", Awin_MID="999")])
        self.assertEqual(len(parse_csv(result)), 1)
        self.assertNotIn("Blocked", result.decode())

    def test_escape(self):
        item = self.item(Headline_Hook="<script>alert(1)</script>")
        self.assertIn("&lt;script&gt;", landing_draft(item)["body"])
        self.assertNotIn("<script>", landing_draft(item)["body"])

    def test_reject_malformed_csv(self):
        with self.assertRaises(ValueError):
            parse_csv(b"Headline_Hook,Headline_Hook\nA,B\n")
        with self.assertRaises(ValueError):
            parse_csv(b"Headline_Hook\nA,B\n")

    def test_blocked_landing(self):
        with self.assertRaises(ValueError):
            landing_draft(self.item(Content_Approved="no"))

    def test_csv_formula_neutralized(self):
        result = export_approved([self.item(Headline_Hook="=1+1")]).decode("utf-8-sig")
        self.assertIn("'=1+1", result)
