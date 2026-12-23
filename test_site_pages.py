import json
import re
import unittest

from build_tax_site import (
    calc_salary_metrics,
    build_year_end_jsonld,
    build_tier_url,
    build_salary_apt_url,
    normalize_tier_salary,
    render_detail_html,
    render_index_html,
    render_salary_html,
    render_tier_cta,
    render_year_end_html,
    social_insurance_estimate,
    SALARY_AGES,
    SALARY_NOTICE,
    SALARY_PRESETS,
    SALARY_STATS,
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
            "salary": render_salary_html(),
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


class SalaryReportPageTest(unittest.TestCase):
    """월급 성적표(/salary.html) — 2입력·금액 숨김 기본·공식 통계 고지·UTM 링크."""

    def setUp(self):
        self.html = render_salary_html()

    def test_head_meta_and_og(self):
        self.assertIn('<link rel="canonical" href="https://jikno20-tax.pages.dev/salary">', self.html)
        self.assertIn('property="og:title"', self.html)
        self.assertIn('property="og:url" content="https://jikno20-tax.pages.dev/salary"', self.html)
        self.assertIn('property="og:image" content="https://jikno20-tax.pages.dev/og-image.png"', self.html)
        self.assertIn('name="twitter:card" content="summary_large_image"', self.html)
        self.assertIn('<meta name="theme-color" content="#F5F3EE">', self.html)

    def test_light_paper_editorial_theme(self):
        # 라이트 페이퍼 에디토리얼: 오프화이트 종이 + 화이트 카드 + 잉크 프레임 + 포레스트 그린 포인트
        self.assertIn("background: #F5F3EE", self.html)
        self.assertIn("color: #111318", self.html)
        self.assertIn("border: 1.5px solid #14171A", self.html)
        self.assertIn("#0D6B52", self.html)
        self.assertIn("#E6F2EE", self.html)
        # 내집컷 다크 네이비·골드 계열과 완전히 분리됐는지(예전 금색·네이비 토큰 없음)
        for old in ("#0D111A", "#F5CE4E", "#E8CFA0", "#F8E8BC", "linear-gradient(135deg, #F8E8BC"):
            self.assertNotIn(old, self.html)
        js = open("salary_report.js", encoding="utf-8").read()
        self.assertIn('paper: "#F5F3EE"', js)
        self.assertIn('green: "#0D6B52"', js)
        self.assertIn('frame: "#14171A"', js)
        self.assertNotIn("metalGradient", js)
        self.assertNotIn("#F5CE4E", js)

    def test_only_two_inputs_and_presets(self):
        # 입력은 연봉 하나 + 나이대(선택) 하나뿐
        self.assertEqual(self.html.count('<input'), 1)
        self.assertIn('id="salaryInput"', self.html)
        self.assertEqual(self.html.count('data-salary="'), len(SALARY_PRESETS))
        for s, label in SALARY_PRESETS:
            self.assertIn(f'data-salary="{s}"', self.html)
            self.assertIn(f'>{label}</button>', self.html)
        self.assertEqual(self.html.count('data-age="'), 5)
        for key, label in SALARY_AGES:
            self.assertIn(f'data-age="{key}"', self.html)
            self.assertIn(f'>{label}</button>', self.html)
        # 나이대 선택은 '전체'가 기본 선택
        self.assertIn('class="chip age-chip active" data-age="all" aria-pressed="true"', self.html)

    def test_amounts_hidden_by_default(self):
        # 금액 숨김 기본값: 결과 영역·금액 박스 hidden, 토글 aria-pressed=false
        self.assertIn('id="reportSection" hidden', self.html)
        self.assertIn('id="amountsBox" hidden', self.html)
        self.assertIn('data-amounts="off"', self.html)
        self.assertIn('id="amountsToggle" aria-pressed="false"', self.html)
        self.assertIn('>금액 보기</button>', self.html)
        self.assertIn('id="netMonthly"', self.html)
        self.assertIn('id="deductMonthly"', self.html)
        self.assertIn('id="deductBreakdown"', self.html)
        self.assertIn('id="deductRate"', self.html)

    def test_grade_badge_spectrum_and_notice(self):
        for g in ("S", "A", "B", "C", "D"):
            self.assertIn(f'data-g="{g}"', self.html)
        self.assertIn('id="spectrumPin"', self.html)
        self.assertIn('class="spectrum-track"', self.html)
        self.assertIn('id="gradeTitle"', self.html)
        self.assertIn('id="gradeLetterSvg"', self.html)
        self.assertIn(SALARY_NOTICE, self.html)
        self.assertIn(
            "공개 통계(출처·연도 명시) 기반 구간 추정이며 개인·업종별 실제 순위와 다를 수 있습니다",
            self.html,
        )

    def test_salary_cta_and_utm_links(self):
        self.assertEqual(
            build_salary_apt_url(5000),
            "https://apt-radar-5gh.pages.dev/?utm_source=salary&utm_campaign=salary_report&inc=5000",
        )
        for bad in (0, -100, "", None, "abc", float("nan"), float("inf")):
            with self.subTest(value=bad):
                self.assertTrue(build_salary_apt_url(bad).endswith("&inc=0"))
        self.assertEqual(build_salary_apt_url("6000"),
                         "https://apt-radar-5gh.pages.dev/?utm_source=salary&utm_campaign=salary_report&inc=6000")
        self.assertIn("https://apt-radar-5gh.pages.dev/?utm_source=salary&amp;utm_campaign=salary_report&amp;inc=0", self.html)
        self.assertIn('href="./?utm_source=salary&amp;utm_campaign=salary_report"', self.html)
        self.assertIn("이 월급으로 갈 수 있는 집 →", self.html)
        self.assertIn("연말정산 환급액 확인 →", self.html)

    def test_actual_official_stats_are_embedded(self):
        # 실제 검증된 공식 통계 출처·연도가 화면 하단·스크립트에 명시된다
        self.assertIn("2024년 귀속", self.html)
        self.assertIn("2024년 12월", self.html)
        self.assertIn("국세청", self.html)
        self.assertIn("국가데이터처", self.html)
        self.assertIn("2026.2.23", self.html)
        self.assertIn("50대+", self.html)
        # 국세청 4-2-4(2024년 귀속) 총급여 구간 경계 비율 + 국가데이터처 2024년 12월 연령대 분포
        for v in (86.40, 30.03, 22.60, 7.33, 56.55, 40.75):
            self.assertIn(str(v), self.html)
        overall = {tuple(p) for p in SALARY_STATS["overall"]["points"]}
        self.assertIn((5000, 30.03), overall)
        self.assertIn((6000, 22.60), overall)
        self.assertIn((10000, 7.33), overall)
        self.assertEqual(SALARY_STATS["ages"]["20"]["avgMonthly"], 271)
        self.assertEqual(SALARY_STATS["ages"]["30"]["avgMonthly"], 397)
        self.assertEqual(SALARY_STATS["ages"]["40"]["avgMonthly"], 469)
        self.assertEqual(SALARY_STATS["ages"]["50"]["avgMonthly"], 445)
        for key in ("20", "30", "40", "50"):
            self.assertAlmostEqual(sum(b[1] for b in SALARY_STATS["ages"][key]["brackets"]), 99.9, delta=0.3)

    def test_positioning_copy_without_competitor_name(self):
        # 포지셔닝: '내 연봉 몇 등'을 넘어 '내 월급으로 뭘 할 수 있는지' — 인증 없이 10초 · 집·절세 연결
        self.assertIn("인증 없이 10초", self.html)
        self.assertIn("내 월급으로 갈 수 있는 집과 절세까지", self.html)
        self.assertIn('class="report-hook"', self.html)
        self.assertNotIn("잡브레인", self.html)
        js = open("salary_report.js", encoding="utf-8").read()
        self.assertIn('HOOK = "인증 없이 10초 · 내 월급으로 갈 수 있는 집과 절세까지"', js)
        self.assertNotIn("잡브레인", js)

    def test_scripts_and_watermark(self):
        self.assertIn('<script src="/tax_calc.js"></script>', self.html)
        self.assertIn('<script src="/salary_report.js"></script>', self.html)
        self.assertIn("window.SALARY_STATS =", self.html)
        js = open("salary_report.js", encoding="utf-8").read()
        self.assertIn('SITE_LABEL = "jikno20-tax.pages.dev/salary.html"', js)
        self.assertIn("CANVAS_W = 1080", js)
        self.assertIn("CANVAS_H = 1350", js)
        self.assertIn("utm_source=salary&utm_campaign=salary_report", js)
        self.assertIn("./?utm_source=salary&utm_campaign=salary_report", js)
        self.assertIn("taxCalc.calculate({ salary: salaryMan })", js)

    def test_spectrum_ticks_are_placed_at_true_percent_coordinates(self):
        # 10/30/50/70% 라벨은 트랙의 같은 퍼센트 지점(왼쪽 10%·30%·50%·70%)에 놓여야 한다.
        # (flex space-between 이면 핀 46%가 40% 자리처럼 어긋나 보인다)
        css = self.html[self.html.index(".spectrum-ticks {"):]
        css = css[: css.index("}") + 1]
        self.assertIn("position: relative", css)
        self.assertNotIn("justify-content", css)
        self.assertNotIn("space-between", css)
        self.assertIn(".spectrum-ticks span { position: absolute;", self.html)
        self.assertIn("transform: translateX(-50%)", self.html)
        for pct in (10, 30, 50, 70):
            self.assertIn(f"left: {pct}%;", self.html)
        self.assertIn(
            '<div class="spectrum-ticks"><span>10%</span><span>30%</span><span>50%</span><span>70%</span></div>',
            self.html,
        )
        js = open("salary_report.js", encoding="utf-8").read()
        self.assertIn("SPECTRUM_TICKS = [10, 30, 50, 70]", js)
        self.assertIn("spectrumTickX(SPECTRUM_TICKS[ti], PAD, GW)", js)

    def test_inapp_image_modal_markup(self):
        # 인앱 WebView: PNG Data URL을 띄워 길게 눌러 저장 + 링크 복사 + (Android) Chrome으로 열기
        for el_id in ("imgModal", "imgModalImg", "imgModalNote", "imgModalCopy", "imgModalChrome", "imgModalClose"):
            self.assertIn(f'id="{el_id}"', self.html)
        self.assertIn('role="dialog"', self.html)
        self.assertIn("이미지를 길게 눌러 저장하세요", self.html)
        self.assertIn(">링크 복사</button>", self.html)
        self.assertIn(">Chrome으로 열기</a>", self.html)
        self.assertIn("id=\"imgModal\"", self.html)
        self.assertRegex(self.html, r'<div class="img-modal" id="imgModal"[^>]*hidden>')
        self.assertRegex(self.html, r'<a class="img-modal-chrome" id="imgModalChrome"[^>]*hidden>')

    def test_inapp_save_share_logic(self):
        js = open("salary_report.js", encoding="utf-8").read()
        # 인앱 WebView 감지 정규식
        self.assertIn("Barcelona|Threads|Instagram|KAKAOTALK|FB_IAB|FBAN|FBAV|Line|NAVER|; wv\\)", js)
        self.assertIn("function isInAppBrowser", js)
        self.assertIn("function buildChromeIntentUrl", js)
        self.assertIn('"intent://" + u + "#Intent;scheme=https;package=com.android.chrome;end"', js)
        # 거짓 성공 문구 제거 — 일반 브라우저는 '다운로드를 시작했어요.'
        self.assertNotIn("이미지를 저장했어요", js)
        self.assertNotIn("이미지를 저장했어요", self.html)
        self.assertIn("다운로드를 시작했어요.", js)
        self.assertIn("이 브라우저에선 바로 공유가 막혀 있어 링크를 복사했어요. 이미지를 길게 눌러 저장해 주세요.", js)
        # 공유 3단계 폴백: 파일 → 텍스트+링크 → 자동 복사 + 길게 누르기 모달, AbortError는 조용히 무시
        self.assertIn("nav.canShare({ files: [file] })", js)
        self.assertIn('nav.share({ title: "월급 성적표", text: text, url: SITE_URL })', js)
        self.assertIn("function copyText", js)
        self.assertIn('doc.execCommand("copy")', js)
        self.assertIn('err.name === "AbortError"', js)
        self.assertIn('if (mode === "aborted") return;', js)
        # 모달 닫기: 닫기 버튼·배경 탭·ESC
        self.assertIn('ev.key === "Escape"', js)
        self.assertIn("ev.target === imgModal", js)

    def test_preset_chips_only_fill_input_without_auto_submit(self):
        # 프리셋 칩을 누르면 연봉 입력칸 값과 활성 표시만 바꾼다 — 결과는 제출 버튼/Enter로만.
        for s in (3000, 4000, 5000, 6000, 8000, 10000, 15000):
            self.assertIn(f'data-salary="{s}" aria-pressed="false"', self.html)
        js = open("salary_report.js", encoding="utf-8").read()
        start = js.index('var presets = doc.querySelectorAll(".chips [data-salary]");')
        block = js[start : js.index("if (input) {", start)]
        self.assertIn("input.value = String(s);", block)
        self.assertIn('classList.toggle("active"', block)
        self.assertIn('setAttribute("aria-pressed"', block)
        self.assertNotIn("submitSalary()", block)
        self.assertNotIn("renderReport(", block)
        # 제출은 form submit(버튼 클릭·Enter)에서만 일어난다
        self.assertEqual(js.count("submitSalary();"), 1)
        self.assertIn('form.addEventListener("submit"', js)


class SalaryBuildTest(unittest.TestCase):
    """build_tax_site.main()이 dist/salary.html·salary_report.js·sitemap·index 링크를 만든다."""

    def test_main_writes_salary_page_and_sitemap(self):
        import os
        import shutil
        import tempfile
        import build_tax_site

        repo = os.path.dirname(os.path.abspath(__file__))
        tmp = tempfile.mkdtemp()
        try:
            for name in (
                "build_tax_site.py", "tax_calc.js", "tier_cta.js", "salary_report.js",
                "salary_stats.json", "pdf_parse.js", "result_card.js", "og-image.png",
            ):
                shutil.copy(os.path.join(repo, name), tmp)
            old = os.getcwd()
            os.chdir(tmp)
            try:
                build_tax_site.main()
            finally:
                os.chdir(old)
            dist = os.path.join(tmp, "dist")
            with open(os.path.join(dist, "salary.html"), encoding="utf-8") as f:
                salary_html = f.read()
            self.assertIn('id="salaryForm"', salary_html)
            self.assertTrue(os.path.exists(os.path.join(dist, "salary_report.js")))
            with open(os.path.join(dist, "sitemap.xml"), encoding="utf-8") as f:
                sitemap = f.read()
            self.assertIn("<loc>https://jikno20-tax.pages.dev/salary</loc>", sitemap)
            with open(os.path.join(dist, "index.html"), encoding="utf-8") as f:
                index = f.read()
            self.assertIn('href="/salary.html"', index)
            self.assertIn("내 월급 성적표 보기 →", index)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
