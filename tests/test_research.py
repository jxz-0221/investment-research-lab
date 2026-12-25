"""在仓库根目录运行 python -m unittest discover -s tests -v。"""
import unittest
from dataclasses import replace
from pathlib import Path

import evidence as e
import research as r


class EvidenceTest(unittest.TestCase):
    def test_same_origin_preserves_both_objections(self):
        result = e.review_packet(e.PACK, e.REVIEWS)
        self.assertEqual(len(result["groups"]), 2)
        self.assertEqual(result["groups"]["试用记录"], list(e.REVIEWS[:2]))
        self.assertFalse(result["pending"])

    def test_unknown_reference_stays_pending(self):
        bad = e.Review("甲", "未知编号", "需要进一步核实")
        result = e.review_packet(e.PACK, [bad])
        self.assertEqual(result["pending"], [bad])
        self.assertFalse(result["groups"])

    def test_same_text_does_not_mean_same_source(self):
        sources = {"A": e.Source("原件一", "试用"), "B": e.Source("原件二", "试用")}
        groups = e.review_packet(sources, e.REVIEWS[:2])["groups"]
        self.assertEqual(len(groups), 2)


class CompanyTest(unittest.TestCase):
    def test_change_of_question_changes_priority(self):
        self.assertEqual(r.order_by("global_score")[0].name, "设备甲")
        self.assertEqual(r.order_by("local_score")[0].name, "设备乙")

    def test_cash_flag_needs_both_conditions(self):
        item = r.SUPPLIERS[1]
        self.assertTrue(item.gap)
        self.assertFalse(replace(item, profit=0).gap)
        self.assertFalse(replace(item, cash_flow=0).gap)

    def test_invalid_dimension_rejected(self):
        with self.assertRaises(ValueError):
            r.order_by("cash_flow")


class ReplayTest(unittest.TestCase):
    def test_excess_is_difference_in_percentage_points(self):
        data = r.replay(r.SECTORS, r.INDEX, r.CUT)
        self.assertEqual([v["spread"] for v in data["ranking"]], [7, 2, None])
        self.assertEqual(data["after"], {"行业甲": -5, "行业乙": 10, "行业丙": None})
        self.assertAlmostEqual(data["baseline_after"], 3)

    def test_future_prices_cannot_change_order_or_values(self):
        before = r.replay(r.SECTORS, r.INDEX, r.CUT)
        edited = dict(r.SECTORS)
        edited["行业乙"] = (*edited["行业乙"][:r.CUT + 1], 50, 40, 30, 20)
        after = r.replay(edited, r.INDEX, r.CUT)
        self.assertEqual(before["ranking"], after["ranking"])
        self.assertNotEqual(before["after"], after["after"])

    def test_unavailable_is_not_zero(self):
        self.assertIsNone(r.change([100, None, 105]))
        self.assertIsNone(r.change([0, 100]))
        self.assertIsNone(r.change([float("nan"), 100]))
        self.assertEqual(r.change([100, 100]), 0)

    def test_no_future_data_does_not_change_historical_evidence(self):
        edited = {k: (*v[:5], None, None, None, None) for k, v in r.SECTORS.items()}
        new = r.replay(edited, r.INDEX, r.CUT)
        self.assertEqual(new["ranking"], r.replay(r.SECTORS, r.INDEX, r.CUT)["ranking"])
        self.assertIsNone(new["after"]["行业甲"])

    def test_alignment_and_invalid_cut(self):
        with self.assertRaises(ValueError):
            r.replay({"样本": (1, 2)}, (1, 2, 3), 1)
        with self.assertRaises(ValueError):
            r.replay(r.SECTORS, r.INDEX, 0)
        with self.assertRaises(ValueError):
            r.snapshot({"样本": (1, 2)}, (None, 2))

    def test_revision_uses_publication_day(self):
        revisions = tuple(reversed(r.VERSIONS))
        self.assertIsNone(r.as_of(revisions, -2))
        self.assertEqual(r.as_of(revisions, 0), 80)
        self.assertEqual(r.as_of(revisions, 2), 55)
        self.assertEqual(r.as_of([r.Disclosure(0, 0)], 0), 0)

    def test_same_day_conflicting_versions(self):
        with self.assertRaises(ValueError):
            r.as_of([r.Disclosure(0, 80), r.Disclosure(0, 55)], 0)

    def test_offline_demo_matches_source(self):
        page = (Path(r.__file__).parent / "index.html").read_text(encoding="utf-8")
        self.assertEqual(r.embed(page), page)


if __name__ == "__main__":
    unittest.main()
