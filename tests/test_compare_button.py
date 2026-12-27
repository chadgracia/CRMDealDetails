""""Compare Other Offers" button on deal pages. Stubs only."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_visibility as tv  # noqa: E402

lf = tv.lf
SELL, BUY, FUND, DIRECT = 5011675, 5077819, 5077906, 6250090


def deal(i, structure=FUND, stage=111800, company=5, person=1, side=SELL, **extra):
    return {"id": i, "company_id": company, "deal_stage": {"id": stage}, "person_ids": [person],
            "custom_fields": dict({"custom_label_1958": side, "custom_label_3064360": structure}, **extra)}


class Button(unittest.TestCase):
    def setUp(self):
        self.addCleanup(tv.reset)
        p = mock.patch.object(lf, "_people_slim_status_index", lambda: {})
        p.start()
        self.addCleanup(p.stop)
        lf._people_slim_cache["intermediary_ids"] = {"66"}
        self.addCleanup(lambda: lf._people_slim_cache.pop("intermediary_ids", None))

    def html(self, others, me=None):
        me = me or deal(999)
        tv.reset(deals=[me] + others)
        return lf.compare_button_html(me, 5)

    def test_shown_for_two_offers_of_either_kind(self):
        for kind in (FUND, DIRECT):
            h = self.html([deal(2, kind)])
            self.assertIn('/?view=compare&amp;company=5&amp;deal=999"', h)
            self.assertIn("Compare Other Offers", h)

    def test_not_shown(self):
        for others in ([], [deal(2, stage=2094373)], [deal(2, company=6)], [deal(2, person=66)], [deal(2, side=BUY)],
                       [deal(2, 5077903)], [deal(2, custom_label_4013323=7223458)], [deal(2, custom_label_3065662=5080987)]):
            self.assertEqual(self.html(others), "", others)
        self.assertEqual(self.html([deal(2), deal(3)], me=deal(999, side=BUY)), "")
        lf._people_slim_cache["intermediary_ids"] = None
        self.assertEqual(self.html([deal(2)]), "")
        tv.reset()
        with self.assertLogs(level="WARNING"):
            self.assertEqual(lf.compare_button_html(deal(999), 5), "")

    def test_shared_block_matches_trades(self):
        other = os.path.join(os.path.dirname(lf.__file__), "..", "trades", "lambda_function.py")
        if not os.path.exists(other):
            self.skipTest("trades not checked out beside this repo")
        cut = lambda p: open(p, encoding="utf-8").read().split("# --- Compare offers (shared")[1].split("# --- end compare offers shared")[0]
        self.assertEqual(cut(lf.__file__), cut(other))


if __name__ == "__main__":
    unittest.main()
