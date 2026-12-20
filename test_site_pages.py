import json
import re
import unittest

from build_tax_site import (
    calc_salary_metrics,
    build_year_end_jsonld,
    render_detail_html,
    render_index_html,
    render_year_end_html,
    social_insurance_estimate,
)


class YearEndPageTest(unittest.TestCase):
    def setUp(self):
        self.html = render_year_end_html()

    def test_head_meta_and_og(self):
        self.assertIn('<link rel="canonical" href="https://jikno20-tax.pages.dev/year-end">', self.html)
        self.assertIn('property="og:title"', self.html)
        self.assertIn('property="og:description"', self.html)
        self.assertIn('property="og:image" content="https://jikno20-tax.pages.dev/og-image.png"', self.html)
        self.assertIn('name="twitter:card" content="summary_large_image"', self.html)
        self.assertIn('property="og:url" content="https://jikno20-tax.pages.dev/year-end"', self.html)

    def test_jsonld_is_valid_and_has_faq(self):
        m = re.search(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', self.html, re.S)
        self.assertIsNotNone(m)
        data = json.loads(m.group(1))
        types = [node.get("@type") for node in data["@graph"]]
        self.assertIn("WebApplication", types)
        self.assertIn("FAQPage", types)
        faq = next(node for node in data["@graph"] if node.get("@type") == "FAQPage")
        self.assertGreaterEqual(len(faq["mainEntity"]), 5)
        for q in faq["mainEntity"]:
            self.assertIn(q["name"], self.html)

    def test_new_deduction_inputs_present(self):
        for field_id in ["seniorCount", "disabledCount", "familyCredit", "birthCredit",
                         "isa", "hometownDonation"]:
            self.assertIn(f'id="{field_id}"', self.html)

    def test_no_negative_zero_issue_in_formatter(self):
        # fmt가 -0을 0으로 정규화해야 "-0만원"이 표시되지 않는다
        self.assertIn("Object.is(n, -0) ? 0 : n", self.html)

    def test_pension_cap_note_matches_law(self):
        self.assertIn("1~6월 637만원, 7~12월 659만원", self.html)
        self.assertIn("2027년 지급분부터", self.html)

    def test_links_to_other_channels(self):
        self.assertIn("apt-radar-5gh.pages.dev/?utm_source=tax", self.html)
        self.assertIn("https://m.blog.naver.com/pois85", self.html)
        self.assertIn("https://t.me/jikno20_radar", self.html)


class DetailPageTest(unittest.TestCase):
    def test_isa_transfer_credit_is_tax_credit_not_eligible_base(self):
        # 3,000만원 전환 → 추가 공제 대상 300만원 × 16.5% = 49.5만원 (5,500만원 이하)
        m5 = calc_salary_metrics(5000)
        self.assertEqual(m5["isa_bonus_refund"], 49.5)
        m6 = calc_salary_metrics(6000)
        self.assertEqual(m6["isa_bonus_refund"], 39.6)
        html = render_detail_html(m5)
        self.assertIn("+49.5만원", html)
        self.assertIn("const isaExtra = Math.min(300, isa * 0.10);", html)
        self.assertIn("const refund = eligible * RATE;", html)
        self.assertNotIn("const isaCredit = Math.min(300, isa * 0.10);", html)

    def test_detail_meta_and_links(self):
        html = render_detail_html(calc_salary_metrics(5000))
        self.assertIn('<link rel="canonical" href="https://jikno20-tax.pages.dev/salary/5000">', html)
        self.assertIn('property="og:title"', html)
        self.assertIn('href="/salary/5100"', html)
        self.assertNotIn('href="/salary/5100.html"', html)
        self.assertIn('href="/year-end"', html)

    def test_net_monthly_uses_2026_rates(self):
        # 2026년 국민연금 상한: 1~6월 637만원, 7~12월 659만원
        self.assertAlmostEqual(social_insurance_estimate(10000)["pension"], 369.36, places=2)
        m5 = calc_salary_metrics(5000)
        # 4대보험 월 약 40만원, 소득세·지방세 월 약 24만원 차감 후 약 352만원
        self.assertEqual(m5["net_monthly"], 352)
        self.assertEqual(m5["social_monthly"], 40)
        self.assertEqual(m5["tax_monthly"], 24)
        # 고소득일수록 실수령액이 늘어난다
        self.assertLess(calc_salary_metrics(5000)["net_monthly"], calc_salary_metrics(6000)["net_monthly"])
        self.assertLess(calc_salary_metrics(6000)["net_monthly"], calc_salary_metrics(10000)["net_monthly"])

    def test_jsonld_builder(self):
        data = json.loads(build_year_end_jsonld())
        self.assertEqual(data["@context"], "https://schema.org")


class MobileLayoutTest(unittest.TestCase):
    """모바일(360~412px) 좌우 잘림·숫자+단위 중간 꺾임 방지용 공통 CSS 회귀 테스트."""

    def pages(self):
        idx = render_index_html([
            {"salary": s, "rate_label": "13.2%", "net_monthly": 300, "max_total_refund": 118.8}
            for s in range(3000, 15001, 100)
        ])
        return {
            "index": idx,
            "year-end": render_year_end_html(),
            "detail": render_detail_html(calc_salary_metrics(5000)),
        }

    def test_text_size_adjust_and_keep_all(self):
        for name, html in self.pages().items():
            with self.subTest(page=name):
                self.assertIn("-webkit-text-size-adjust: 100%", html)
                self.assertIn("text-size-adjust: 100%", html)
                # 한글 단어(숫자+만원/%) 중간에서 줄바꿈되지 않도록 keep-all
                self.assertIn("word-break: keep-all", html)

    def test_two_column_grids_use_minmax_zero(self):
        for name, html in self.pages().items():
            with self.subTest(page=name):
                self.assertIn("minmax(0, 1fr)", html)
                self.assertNotRegex(html, r"repeat\(2,\s*1fr\)")

    def test_index_refund_amount_never_wraps(self):
        html = self.pages()["index"]
        self.assertRegex(html, r"\.c-sub strong \{[^}]*white-space: nowrap")

    def test_mobile_slack_padding(self):
        pages = self.pages()
        self.assertIn("@media (max-width: 480px)", pages["index"])
        self.assertIn(".wrap { padding: 0 12px 48px; }", pages["index"])
        self.assertIn(".wrap { padding: 0 12px 48px; }", pages["detail"])
        self.assertIn("@media (max-width: 420px)", pages["year-end"])
        for name, page in pages.items():
            with self.subTest(page=name):
                self.assertIn("min-width: 0", page)


if __name__ == "__main__":
    unittest.main()
