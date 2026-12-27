"""RMS Restricted companies: deal page and lists. Stubs only."""
import copy
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_visibility as tv  # noqa: E402

pd, lf = tv.pd, tv.lf
LIST = ("full-pipeline-cache", lf.RS_LIST_KEY)
FLAG = {lf.RS_FIELD: [lf.RS_OPTION]}


class Restricted(unittest.TestCase):
    def setUp(self):
        self.deal, self.co = copy.deepcopy(pd.DEAL), copy.deepcopy(pd.COMPANY)
        tv.reset()

    def tearDown(self):
        for src, keep in ((pd.DEAL, self.deal), (pd.COMPANY, self.co)):
            src.clear()
            src.update(keep)
        pd.FakeS3.objects.pop(LIST, None)
        tv.reset()

    def page(self, admin=False):
        qs = {"deal_id": "999"}
        if admin:
            qs["admin_key"] = pd.ADMIN
        r = lf.lambda_handler({"queryStringParameters": qs}, None)
        self.assertEqual(r["statusCode"], 200)
        return r["body"]

    def assertRestricted(self, body):
        self.assertIn("This company is restricted.", body)
        self.assertIn('<meta name="robots" content="noindex">', body)
        for leak in ("Deal ID", "Acme Sell", "secret note", "12.34", "qa-box", "bid-modal", "LOI",
                     "not currently available", "class=\"similar-pill"):
            self.assertNotIn(leak, body, leak)

    def test_nobody_sees_the_deal_at_any_stage(self):
        pd.DEAL.update(summary="secret note", custom_fields={"custom_label_3064352": "12.34"})
        for stage in ("Firm", "Obsolete", "Won"):
            pd.DEAL["deal_stage"] = {"name": stage}
            for flag in ([lf.RS_OPTION], str(lf.RS_OPTION), lf.RS_OPTION):
                pd.COMPANY["custom_fields"] = {lf.RS_FIELD: flag}
                for admin in (False, True):
                    self.assertRestricted(self.page(admin))

    def test_unflagged_unchanged(self):
        for cf in ({}, {lf.RS_FIELD: None}, {lf.RS_FIELD: []}):
            pd.COMPANY["custom_fields"] = cf
            body = self.page()
            self.assertIn("Deal ID: 999", body)
            self.assertNotIn("restricted.</h2>", body)

    def test_company_fetch_failed_uses_list(self):
        pd.FakeS3.objects[LIST] = {"companies": [{"id": 5, "name": "Acme"}]}
        with mock.patch.object(lf, "fetch_company_data", return_value=None):
            self.assertRestricted(self.page())

    def test_lists_drop_restricted(self):
        pd.FakeS3.objects[LIST] = {"companies": [{"id": 71, "name": "Hadrian"}, {"id": 72, "name": "Other"}]}
        tv.reset(deals=[{"id": 1, "company_id": 72, "custom_fields": {}}])
        ids = [d["id"] for d in lf.tr_filter_deals(copy.deepcopy(tv.ROWS))]
        self.assertEqual(ids, [2, 4, 5])          # 1 by company id, 3 by name

    def test_last_good_list_kept_when_nothing_readable(self):
        lf._RS_CACHE.update(ts=1.0, val={5: "Acme"})
        self.assertEqual(lf.restricted_companies(), {5: "Acme"})


if __name__ == "__main__":
    unittest.main()
