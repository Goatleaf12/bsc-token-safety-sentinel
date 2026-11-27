import unittest

from sentinel import verdict
from sentinel.config import Config

CFG = Config()


def base_findings(**over):
    f = {
        "pair": "0x" + "dd" * 20,
        "liquidity_wbnb": 50.0,
        "is_honeypot": False,
        "sell_sim_ok": True,
        "buy_tax_pct": 0.0,
        "sell_tax_pct": 0.0,
        "top_holder_pct": 5.0,
        "verified": True,
        "is_mintable": False,
        "owner_renounced": True,
        "pair_age_hours": 5000.0,
        "security_api_missing": False,
        "is_open_source": True,
    }
    f.update(over)
    return f


class TestVerdict(unittest.TestCase):
    def test_safe(self):
        v, _ = verdict.decide(base_findings(), CFG)
        self.assertEqual(v, verdict.SAFE)

    def test_invalid(self):
        v, _ = verdict.decide({"invalid_reason": "rpc down"}, CFG)
        self.assertEqual(v, verdict.INVALID)

    def test_honeypot_danger(self):
        v, _ = verdict.decide(base_findings(is_honeypot=True), CFG)
        self.assertEqual(v, verdict.DANGER)

    def test_sell_revert_danger(self):
        v, _ = verdict.decide(base_findings(sell_sim_ok=False), CFG)
        self.assertEqual(v, verdict.DANGER)

    def test_high_tax_danger(self):
        v, _ = verdict.decide(base_findings(sell_tax_pct=25.0), CFG)
        self.assertEqual(v, verdict.DANGER)

    def test_no_pair_danger(self):
        v, _ = verdict.decide(base_findings(pair="0x" + "0" * 40), CFG)
        self.assertEqual(v, verdict.DANGER)

    def test_low_liquidity_danger(self):
        v, _ = verdict.decide(base_findings(liquidity_wbnb=0.1), CFG)
        self.assertEqual(v, verdict.DANGER)

    def test_thin_liquidity_caution(self):
        v, _ = verdict.decide(base_findings(liquidity_wbnb=3.0), CFG)
        self.assertEqual(v, verdict.CAUTION)

    def test_missing_security_api_cannot_be_safe(self):
        v, _ = verdict.decide(
            base_findings(security_api_missing=True), CFG)
        self.assertEqual(v, verdict.CAUTION)

    def test_holder_concentration_caution(self):
        v, _ = verdict.decide(base_findings(top_holder_pct=80.0), CFG)
        self.assertEqual(v, verdict.CAUTION)


if __name__ == "__main__":
    unittest.main()
