import json
import re
import unittest

from build_tax_site import (
    calc_salary_metrics,
    build_year_end_jsonld,
    build_tier_url,
    normalize_tier_salary,
    render_detail_html,
    render_index_html,
    render_tier_cta,
    render_year_end_html,
    social_insurance_estimate,
    TIER_CASH_DEFAULT,
    TIER_CTA_CSS,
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

    def test_2026_labels_and_hints(self):
        # 2026년 귀속 TOP 3 문구·라벨·FAQ 보강(계산 로직 무변경)
        self.assertIn("도서·공연·영화·헬스장·수영장 등(문화체육)", self.html)
        self.assertIn('culture: "도서·공연·영화·헬스장·수영장 등(문화체육)"', self.html)
        self.assertIn("2026년 1~12월 결제분 전체에 적용", self.html)
        self.assertIn("강습비·입회금 제외·구분 불가 시 50%", self.html)
        self.assertIn("주말부부가 각자 공제하는 경우에도 부부 합산 연 1,000만원 한도", self.html)
        self.assertIn("배우자 총급여 8,000만원 이하", self.html)
        self.assertIn("3자녀 이상은 100㎡ 이하까지 완화", self.html)
        self.assertIn("지방소득세 포함 실질 44%", self.html)
        self.assertIn("만 9세 미만·초2 이하 예능학원·체육시설 수강료", self.html)
        self.assertIn("대학생 교육비 자녀 소득요건은 폐지", self.html)

    def test_2026_schedule_and_changes_faq(self):
        self.assertIn("2026년 귀속 연말정산 핵심 일정은?", self.html)
        self.assertIn("12/31(목) 연금저축·IRP·고향사랑·혼인신고 마감", self.html)
        self.assertIn("2027-01-15(금) 간소화 개통", self.html)
        self.assertIn("01-19(화) 일괄제공 동의 마감", self.html)
        self.assertIn("01-20~22 회사 일괄제공 순차 제공", self.html)
        self.assertIn("무주택확인서 2월 말(1/20 이후 제출 시 간소화 미표시)", self.html)
        self.assertIn("보육수당은 6세 이하 자녀 1인당 월 20만원", self.html)
        self.assertIn("혼인세액공제는 2026.12.31 혼인신고분까지 1인 50만원(계산기 미포함)", self.html)
        self.assertIn("대중교통 40% 공제는 2026년 사용분까지", self.html)
        self.assertIn("생산직 야간·연장·휴일수당 비과세 대상은 월정액 260만·직전 총급여 3,700만원 이하", self.html)
        self.assertIn("비과세 한도는 연 240만원 유지", self.html)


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


class TierCtaTest(unittest.TestCase):
    """연봉→내집컷(apt-radar) 조건 딥링크 CTA 테스트."""

    def test_tier_url_default_salary_6000(self):
        self.assertEqual(
            build_tier_url(6000),
            "https://apt-radar-5gh.pages.dev/?mode=LIVE&reg=ALL&cash=20000&goal=MAX"
            "&houses=1&hh300=1&inc=6000&utm_source=tax&utm_campaign=salary_to_tier",
        )

    def test_tier_url_boundaries(self):
        for bad in (0, -100, "", None, "abc", float("nan"), float("inf")):
            with self.subTest(value=bad):
                self.assertEqual(normalize_tier_salary(bad), 0)
                self.assertIn("inc=0&", build_tier_url(bad))
        self.assertEqual(normalize_tier_salary("6000"), 6000)
        self.assertEqual(normalize_tier_salary(6500.4), 6500)
        self.assertEqual(normalize_tier_salary(15000), 15000)
        self.assertEqual(normalize_tier_salary(99999), 99999)
        self.assertIn("inc=6000&", build_tier_url("6000"))
        self.assertIn("inc=15000&", build_tier_url(15000))
        self.assertIn("inc=99999&", build_tier_url(99999))
        self.assertNotIn("None", build_tier_url(None))

    def test_tier_url_cash(self):
        self.assertIn("cash=30000&", build_tier_url(6000, 30000))
        self.assertIn("cash=50000&", build_tier_url(6000, 50000))
        self.assertIn(f"cash={TIER_CASH_DEFAULT}&", build_tier_url(6000, -1))
        self.assertIn(f"cash={TIER_CASH_DEFAULT}&", build_tier_url(6000, "abc"))

    def test_cta_title_and_chips(self):
        html = render_tier_cta(6000)
        self.assertIn("방금 계산한 연봉 6,000만 원으로 내 집 몇 등급?", html)
        self.assertIn("타이핑 없이 10초 만에 내 조건 성적표 확인", html)
        self.assertEqual(html.count('class="tier-chip'), 3)
        self.assertIn('data-cash="20000" aria-pressed="true"', html)
        self.assertIn("inc=6000&amp;utm_source=tax&amp;utm_campaign=salary_to_tier", html)
        zero = render_tier_cta(0)
        self.assertIn("연봉을 입력하면 내 집 등급이 바로 나와요", zero)
        self.assertIn("inc=0&amp;", zero)

    def test_pages_embed_cta(self):
        detail = render_detail_html(calc_salary_metrics(5000))
        self.assertIn('id="tierCta"', detail)
        self.assertIn("방금 계산한 연봉 5,000만 원으로 내 집 몇 등급?", detail)
        self.assertIn("inc=5000&amp;utm_source=tax&amp;utm_campaign=salary_to_tier", detail)
        self.assertIn('<script src="/tier_cta.js"></script>', detail)

        idx = render_index_html([
            {"salary": s, "rate_label": "13.2%", "net_monthly": 300, "max_total_refund": 118.8}
            for s in range(3000, 15001, 100)
        ])
        self.assertIn('id="tierCta"', idx)
        self.assertIn("연봉을 입력하면 내 집 등급이 바로 나와요", idx)
        self.assertIn("TierCta.update(cta, q)", idx)
        self.assertIn('<script src="/tier_cta.js"></script>', idx)

        ye = render_year_end_html()
        self.assertIn('id="tierCta"', ye)
        self.assertIn("방금 계산한 총급여 6,000만 원으로 내 집 몇 등급?", ye)
        self.assertIn("inc=6000&amp;utm_source=tax&amp;utm_campaign=salary_to_tier", ye)
        self.assertIn("TierCta.update(cta, r.salary)", ye)
        self.assertIn('<script src="/tier_cta.js"></script>', ye)

        for name, page in {"detail": detail, "index": idx, "year-end": ye}.items():
            with self.subTest(page=name):
                self.assertIn(".tier-cta-btn", page)
                self.assertNotIn("__TIER_CTA_", page)
                self.assertIn("flex-wrap: wrap", page)

    def test_tier_cta_css_mobile_rules(self):
        self.assertIn("@media (max-width: 420px)", TIER_CTA_CSS)
        self.assertIn("flex-wrap: wrap", TIER_CTA_CSS)
        self.assertIn("min-width: 0", TIER_CTA_CSS)


if __name__ == "__main__":
    unittest.main()
