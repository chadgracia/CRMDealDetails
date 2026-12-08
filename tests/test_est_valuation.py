"""Est. Valuation row on the deal page (build_est_val_row), buy and sell deals."""
import ast
import os
import unittest

SRC = os.path.join(os.path.dirname(__file__), "..", "lambda_function.py")
FUNCS = {"build_est_val_row", "format_tilde_valuation"}


def load():
    tree = ast.parse(open(SRC).read())
    body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in FUNCS]
    ns = {}
    exec(compile(ast.Module(body=body, type_ignores=[]), SRC, "exec"), ns)
    return ns["build_est_val_row"]


class EstValuation(unittest.TestCase):
    def setUp(self):
        self.f = load()

    def test_buy_target_shown(self):
        self.assertEqual(self.f("Buy Order", False, 10.0, False),
                         ("Est. Valuation", "~$10B (buyer&rsquo;s target)"))

    def test_buy_target_shown_even_with_price(self):
        self.assertEqual(self.f("Buy Order", False, 10.0, True),
                         ("Est. Valuation", "~$10B (buyer&rsquo;s target)"))

    def test_buy_zero_or_blank_hidden(self):
        self.assertIsNone(self.f("Buy Order", False, 0.0, False))
        self.assertIsNone(self.f("Buy Order", False, None, False))

    def test_sell_gp_round(self):
        self.assertEqual(self.f("Sell Order", True, 4.5, False),
                         ("Round valuation", "~$4.5B pre-money"))

    def test_sell_seller_estimate_unchanged(self):
        self.assertEqual(self.f("Sell Order", False, 0.75, False),
                         ("Est. Valuation", "~$750M (seller&rsquo;s estimate)"))
        self.assertEqual(self.f("Sell Order", False, 0.0, False),
                         ("Est. Valuation", "Not provided or unknown"))
        self.assertIsNone(self.f("Sell Order", False, 2.0, True))
        self.assertIsNone(self.f("Sell Order", False, None, False))


if __name__ == "__main__":
    unittest.main()
