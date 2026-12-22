"""Synthetic data only. Run with unittest discovery from the repository root."""
import io
import unittest
import review


def load(data):
    return review.read_rows(io.StringIO(",".join(review.FIELDS) + "\n" + data))


class ReviewTests(unittest.TestCase):
    def test_empty_and_missing(self):
        result = review.report(load("2026-12-22,K01,C,,未评,\n2026-12-23,K02,B,,,"))
        self.assertIn("有评分 0/30", result)
        self.assertNotIn("总分", result)

    def test_partial_not_rescaled(self):
        result = review.report(load("2026-12-22,K01,A,独立,2,definition\n"
                                    "2026-12-22,K01,B,经提示,3,calc"))
        self.assertIn("已评小计 5/6", result)
        self.assertIn("C 未评", result)
        self.assertNotIn("总分", result)

    def test_full_and_hidden_evidence(self):
        result = review.report(load("2026-12-22,K02,A,独立,2,private-note\n"
                                    "2026-12-22,K02,B,独立,4,calc\n"
                                    "2026-12-22,K02,C,经提示,3,run"))
        self.assertIn("总分 9/10", result)
        self.assertIn("C 待独立(0)", result)
        self.assertNotIn("private-note", result)

    def test_guided_does_not_count_as_failure(self):
        result = review.report(load("2026-12-22,K04,C,跟做,0,run\n"
                                    "2026-12-23,K04,C,经提示,1,run"))
        self.assertIn("优先补练 0 项", result)
        self.assertIn("C 待独立(0)", result)

    def test_threshold(self):
        self.assertEqual(review.classify([3, 3], 4, True), "已巩固")
        self.assertEqual(review.classify([1], 2, True), "待复测")
        self.assertEqual(review.classify([1, 2, 1], 2, True), "优先补练")
        self.assertEqual(review.classify([0, 1, 4], 4, True), "优先补练")

    def test_recovery_after_two_independent_successes(self):
        rows = ("2026-12-23,K05,B,独立,2,d2\n2026-12-22,K05,B,独立,1,d1\n"
                "2026-12-24,K05,B,经提示,4,d3\n")
        self.assertIn("B 优先补练(2)", review.report(load(rows)))
        rows += "2026-12-25,K05,B,独立,3,d4\n2026-12-26,K05,B,独立,4,d5"
        self.assertIn("B 已巩固(4)", review.report(load(rows)))
        self.assertIn("优先补练 0 项", review.report(load(rows)))

    def test_same_day_retries_rejected(self):
        attempt = "2026-12-22,K01,B,独立,2,calc\n"
        with self.assertRaises(ValueError):
            load(attempt + attempt)
        with self.assertRaises(ValueError):
            load(attempt + attempt.replace("K01", "K02"))

    def test_invalid(self):
        good = "2026-12-22,K01,A,独立,2,checked"
        for bad in ("2026-12-32,K01,A,独立,2,checked", good.replace("K01", "K99"),
                    good.replace(",2,", ",3,"), good.replace("checked", ""),
                    good.replace("独立", "未评"), good.replace(",A,", ",D,")):
            with self.assertRaises(ValueError):
                load(bad)

    def test_group_by_distinct_topic(self):
        rows = "".join("2026-12-{},K01,{},独立,0,calc\n".format(day, part)
                       for day in (22, 23) for part in ("A", "B"))
        self.assertIn("优先补练 2 项，涉及 1 个知识块", review.report(load(rows)))


if __name__ == "__main__":
    unittest.main()
