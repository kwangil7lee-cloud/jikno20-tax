import os
import json
import math
import shutil
from datetime import datetime, timezone, timedelta
from html import escape

KST = timezone(timedelta(hours=9))
NOW_STR = datetime.now(KST).strftime("%Y.%m.%d")
ISO_DATE = datetime.now(KST).strftime("%Y-%m-%d")

# Cloudflare Pages 배포 후 실제 도메인으로 동기화할 기본 URL
SITE_BASE_URL = "https://jikno20-tax.pages.dev"
TELEGRAM_URL = "https://t.me/jikno20_radar"
KAKAO_URL = "https://open.kakao.com/o/s86f7dZi"
BLOG_URL = "https://m.blog.naver.com/pois85"
APT_RADAR_BASE_URL = "https://apt-radar-5gh.pages.dev/"
# 기존 jikno20-tax 유입 링크와 같은 utm_source=tax를 유지한다. (내집컷 /api/event가 source=tax로 집계)
APT_RADAR_URL = f"{APT_RADAR_BASE_URL}?utm_source=tax"
OG_IMAGE_URL = f"{SITE_BASE_URL}/og-image.png"

# 내집컷(apt-radar) 연봉 연동 CTA — apt-radar build_site.py restoreFilterState가 읽는 파라미터와 일치
# inc/cash는 만원 단위, hh300=1·houses=1·goal=MAX·mode=LIVE·reg=ALL은 내집컷 기본 조건이다.
TIER_UTM_SOURCE = "tax"
TIER_UTM_CAMPAIGN = "salary_to_tier"
TIER_CASH_DEFAULT = 20000
TIER_CASH_CHIPS = ((20000, "현금 2억"), (30000, "현금 3억"), (50000, "현금 5억"))
TIER_TITLE_DETAIL = "방금 계산한 연봉 {n}만 원으로 내 집 몇 등급?"
TIER_TITLE_TYPED = "방금 입력한 연봉 {n}만 원으로 내 집 몇 등급?"
TIER_TITLE_YEAREND = "방금 계산한 총급여 {n}만 원으로 내 집 몇 등급?"
TIER_EMPTY_TITLE = "연봉을 입력하면 내 집 등급이 바로 나와요"
TIER_EMPTY_TITLE_YEAREND = "총급여를 입력하면 내 집 등급이 바로 나와요"

TIER_CTA_CSS = """
  /* 내집컷 연봉 연동 CTA: 다크 네이비 + 샴페인 골드 */
  .tier-cta { position: relative; min-width: 0; background: linear-gradient(135deg, #0B1B33 0%, #10264A 55%, #0B1B33 100%); border: 1px solid rgba(214,196,146,0.52); border-radius: 18px; padding: 20px; margin-bottom: 18px; color: #F8FAFC; box-shadow: 0 8px 22px rgba(11,27,51,0.16); }
  .tier-cta-badge { display: inline-block; max-width: 100%; font-size: 11px; font-weight: 800; letter-spacing: 0.4px; color: #E8CFA0; background: rgba(228,201,144,0.11); border: 1px solid rgba(214,196,146,0.42); border-radius: 999px; padding: 4px 10px; margin-bottom: 10px; }
  .tier-cta-title { font-size: 19px; font-weight: 900; line-height: 1.35; letter-spacing: -0.3px; color: #FFFFFF; margin: 0 0 6px; }
  .tier-cta-sub { font-size: 13.5px; color: #C7D2E2; line-height: 1.5; margin: 0 0 14px; }
  .tier-cta-chips { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
  .tier-chip { flex: 0 0 auto; min-height: 36px; padding: 0 12px; border-radius: 999px; border: 1px solid rgba(214,196,146,0.38); background: rgba(255,255,255,0.04); color: #E2E8F0; font-family: inherit; font-size: 13px; font-weight: 800; cursor: pointer; white-space: nowrap; }
  .tier-chip.active { border-color: rgba(255,240,205,0.90); background: linear-gradient(135deg, #F8E8BC 0%, #E8CA7C 48%, #D0A651 100%); color: #16130A; }
  .tier-cta-btn { display: block; min-width: 0; text-align: center; background: linear-gradient(135deg, #F8E8BC 0%, #E8CA7C 48%, #D0A651 100%); color: #16130A; font-size: 15.5px; font-weight: 900; text-decoration: none; padding: 14px 16px; border-radius: 12px; box-shadow: 0 4px 14px rgba(212,175,55,0.22); }
  .tier-cta-btn:hover { filter: brightness(1.03); }
  .tier-cta-foot { margin: 10px 0 0; font-size: 11.5px; color: #93A4BC; text-align: center; }
  @media (max-width: 420px) {
    .tier-cta { padding: 16px 14px; border-radius: 16px; }
    .tier-cta-title { font-size: 17.5px; }
    .tier-cta-sub { font-size: 13px; }
    .tier-chip { min-height: 40px; padding: 0 12px; font-size: 12.5px; }
    .tier-cta-btn { font-size: 15px; padding: 13px 12px; }
  }
"""


def normalize_tier_salary(value):
    """만원 단위 연봉을 내집컷 inc 파라미터 값으로 정규화한다. 0 이하·비숫자는 0(내집컷 소득 기준 없음)."""
    try:
        n = float(value)
    except (TypeError, ValueError):
        return 0
    if not math.isfinite(n) or n <= 0:
        return 0
    return int(round(n))


def build_tier_url(salary_man, cash=TIER_CASH_DEFAULT):
    """내집컷 조건 딥링크. apt-radar restoreFilterState가 mode·reg·cash·goal·houses·hh300·inc를 읽는다."""
    sal = normalize_tier_salary(salary_man)
    try:
        c = int(round(float(cash)))
    except (TypeError, ValueError):
        c = TIER_CASH_DEFAULT
    if c < 0:
        c = TIER_CASH_DEFAULT
    return (
        f"{APT_RADAR_BASE_URL}?mode=LIVE&reg=ALL&cash={c}&goal=MAX"
        f"&houses=1&hh300=1&inc={sal}"
        f"&utm_source={TIER_UTM_SOURCE}&utm_campaign={TIER_UTM_CAMPAIGN}"
    )


def render_tier_cta(salary_man, title_template=TIER_TITLE_DETAIL, empty_title=TIER_EMPTY_TITLE, cash=TIER_CASH_DEFAULT):
    """연봉이 그대로 inc 파라미터에 실린 내집컷 원클릭 CTA 카드."""
    sal = normalize_tier_salary(salary_man)
    url = build_tier_url(sal, cash)
    title = title_template.replace("{n}", f"{sal:,}") if sal > 0 else empty_title
    chips = "".join(
        f'<button type="button" class="tier-chip{" active" if c == cash else ""}" data-cash="{c}" aria-pressed="{"true" if c == cash else "false"}">{label}</button>'
        for c, label in TIER_CASH_CHIPS
    )
    return f"""  <section class="tier-cta" id="tierCta" data-salary="{sal}" data-cash="{cash}" data-title-template="{escape(title_template, quote=True)}" data-empty-title="{escape(empty_title, quote=True)}" aria-label="내집컷 연봉 연동">
    <span class="tier-cta-badge">내집컷 · 내 집 등급 성적표</span>
    <h3 class="tier-cta-title">{escape(title)}</h3>
    <p class="tier-cta-sub">타이핑 없이 10초 만에 내 조건 성적표 확인</p>
    <div class="tier-cta-chips" role="group" aria-label="현금 선택">{chips}</div>
    <a class="tier-cta-btn" id="tierCtaLink" href="{escape(url, quote=True)}" target="_blank" rel="noopener">내 조건 성적표 보기 →</a>
    <p class="tier-cta-foot">내집컷 무료·무로그인 · 매일 08:30 업데이트</p>
  </section>"""


def earned_income_deduction(salary):
    """근로소득공제 (소득세법 제47조, 2026년 귀속)"""
    if salary <= 500:
        d = salary * 0.7
    elif salary <= 1500:
        d = 350 + (salary - 500) * 0.4
    elif salary <= 4500:
        d = 750 + (salary - 1500) * 0.15
    elif salary <= 10000:
        d = 1200 + (salary - 4500) * 0.05
    else:
        d = 1475 + (salary - 10000) * 0.02
    return min(2000, d)


def income_tax(tax_base):
    """종합소득 산출세액 (소득세법 제55조)"""
    brackets = [
        (1400, 0.06, 0), (5000, 0.15, 126), (8800, 0.24, 576),
        (15000, 0.35, 1544), (30000, 0.38, 1994), (50000, 0.40, 2594),
        (100000, 0.42, 3594), (float("inf"), 0.45, 6594),
    ]
    for limit, rate, deduct in brackets:
        if tax_base <= limit:
            return max(0, tax_base * rate - deduct)
    return 0


def earned_tax_credit(salary, tax):
    """근로소득세액공제 (소득세법 제59조)"""
    if salary <= 3300:
        limit = 74
    elif salary <= 7000:
        limit = max(66, 74 - (salary - 3300) * 0.008)
    elif salary <= 12000:
        limit = max(50, 66 - (salary - 7000) * 0.5)
    else:
        limit = max(20, 50 - (salary - 12000) * 0.5)
    raw = tax * 0.55 if tax <= 130 else 71.5 + (tax - 130) * 0.3
    return min(raw, limit)


def social_insurance_estimate(salary):
    """2026년 4대보험 근로자 부담 추정 (만원)

    국민연금 4.75%: 기준소득월액 상한이 2026년 1~6월 637만원, 7~12월 659만원으로 바뀐다.
    건강보험 3.595%, 장기요양 건강보험료의 13.14%, 고용보험 0.9%.
    """
    monthly = salary / 12
    pension = (min(monthly, 637) + min(monthly, 659)) * 6 * 0.0475
    health = salary * 0.03595
    care = health * 0.1314
    employment = salary * 0.009
    total = pension + health + care + employment
    return {"pension": pension, "health": health, "care": care, "employment": employment, "total": total}


def calc_salary_metrics(salary_man):
    """총급여(만원) 기준 실수령액 추정 및 연금저축/IRP/ISA 세액공제 계산

    실수령액은 본인 1인(부양가족 없음) 기준으로 4대보험과 연말정산 산출세액에서
    근로소득세액공제·표준세액공제만 반영한 추정치다. 비과세 식대 등은 총급여에 포함하지 않는다.
    """
    # 세액공제율: 총급여 5,500만원 이하 16.5%, 초과 13.2% (지방소득세 포함)
    credit_rate = 0.165 if salary_man <= 5500 else 0.132
    rate_label = "16.5%" if salary_man <= 5500 else "13.2%"

    # 연금저축 최대 600만원, IRP 합산 최대 900만원 한도 기준 최대 환급액
    max_pension_refund = round(600 * credit_rate, 1)
    max_total_refund = round(900 * credit_rate, 1)
    # ISA 만기 후 60일 내 연금계좌 전환: 전환금액의 10%(최대 300만원)가 공제 대상에 추가된다.
    # 3,000만원을 전환하면 추가 공제 대상 300만원 × 세액공제율(지방세 포함)만큼 더 돌려받는다.
    isa_bonus_refund = round(min(300, 3000 * 0.10) * credit_rate, 1)

    social = social_insurance_estimate(salary_man)
    earned = earned_income_deduction(salary_man)
    personal = 150  # 본인 기본공제
    tax_base = max(0, salary_man - earned - personal - social["total"])
    calculated = income_tax(tax_base)
    final_tax = max(0, calculated - earned_tax_credit(salary_man, calculated) - 13)  # 표준세액공제 13만원
    local_tax = final_tax * 0.1
    net_annual = salary_man - social["total"] - final_tax - local_tax
    net_monthly = round(net_annual / 12)

    return {
        "salary": salary_man,
        "credit_rate": credit_rate,
        "rate_label": rate_label,
        "max_pension_refund": max_pension_refund,
        "max_total_refund": max_total_refund,
        "isa_bonus_refund": isa_bonus_refund,
        "net_monthly": net_monthly,
        "social_monthly": round(social["total"] / 12),
        "tax_monthly": round((final_tax + local_tax) / 12),
    }

def render_detail_html(m):
    s = m["salary"]
    title = f"연봉 {s:,}만원 실수령액 · 연말정산 연금저축·IRP·ISA 절세 계산기 ({ISO_DATE[:4]} 최신)"
    desc = (
        f"연봉 {s:,}만원 직장인 예상 월 실수령액 약 {m['net_monthly']:,}만원(본인 1인 기준). "
        f"세액공제율 {m['rate_label']} 적용 시 연금저축·IRP 최대 환급금 {m['max_total_refund']}만원, "
        f"ISA 만기 연금전환 추가 환급 최대 {m['isa_bonus_refund']}만원."
    )
    page_url = f"{SITE_BASE_URL}/salary/{s}"

    # 주변 연봉 구간 내부 링크 (100만원 단위 ±300만원 중 6개)
    peers = [x for x in range(max(3000, s - 300), min(15000, s + 300) + 1, 100) if x != s][:6]
    peer_links = "".join(
        f'<a href="/salary/{p}" class="peer-card">연봉 {p:,}만원<br><span>최대 환급 {round(900 * (0.165 if p <= 5500 else 0.132), 1)}만원</span></a>'
        for p in peers
    )

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{page_url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="직노20퍼센트 절세 레이더">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{page_url}">
<meta property="og:image" content="{OG_IMAGE_URL}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{OG_IMAGE_URL}">
<meta name="theme-color" content="#0F172A">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html {{ -webkit-text-size-adjust: 100%; text-size-adjust: 100%; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Pretendard", "Malgun Gothic", sans-serif; background: #F1F5F9; color: #0F172A; line-height: 1.5; word-break: keep-all; overflow-wrap: anywhere; }}
  .topbar {{ background: #0F172A; color: #F8FAFC; padding: 14px 20px; display: flex; justify-content: space-between; align-items: center; gap: 10px; }}
  .topbar a {{ color: #F8FAFC; text-decoration: none; font-weight: 800; font-size: 16px; }}
  .topbar .brand {{ font-weight: 900; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .topbar .btn-top {{ background: #0284C7; padding: 6px 12px; border-radius: 8px; font-size: 13px; white-space: nowrap; flex-shrink: 0; }}
  .wrap {{ max-width: 820px; margin: 24px auto; padding: 0 16px 60px; }}
  .breadcrumb {{ font-size: 13px; color: #64748B; margin-bottom: 12px; }}
  .breadcrumb a {{ color: #475569; text-decoration: none; }}
  .hero {{ background: #FFFFFF; border-radius: 16px; padding: 24px; box-shadow: 0 2px 10px rgba(15,23,42,0.05); margin-bottom: 18px; }}
  .badge {{ display: inline-block; background: #ECFDF5; color: #047857; font-weight: 800; font-size: 12px; padding: 4px 10px; border-radius: 6px; margin-bottom: 8px; }}
  h1 {{ font-size: 25px; font-weight: 900; letter-spacing: -0.5px; margin-bottom: 6px; }}
  .meta {{ font-size: 14px; color: #64748B; }}
  .meta-note {{ font-size: 12.5px; color: #94A3B8; margin-top: 4px; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin-top: 20px; }}
  @media (min-width: 640px) {{ .kpi-grid {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }} }}
  .kpi {{ min-width: 0; background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 12px; padding: 14px; }}
  .kpi-lbl {{ font-size: 12px; color: #64748B; font-weight: 700; }}
  .kpi-val {{ font-size: 20px; font-weight: 900; color: #0F172A; margin-top: 4px; }}
  .kpi-sub {{ font-size: 12px; color: #475569; margin-top: 2px; }}
  .accent {{ color: #E11D48; }}
  .blue {{ color: #0284C7; }}
  .box {{ background: #FFFFFF; border-radius: 16px; padding: 24px; box-shadow: 0 2px 10px rgba(15,23,42,0.05); margin-bottom: 18px; }}
  h2 {{ font-size: 18px; font-weight: 800; margin-bottom: 14px; }}
  .calc-grid {{ display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; }}
  @media (min-width: 640px) {{ .calc-grid {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }} }}
  .field {{ min-width: 0; }}
  .field label {{ display: block; font-size: 12px; font-weight: 700; color: #475569; margin-bottom: 4px; }}
  .field input {{ width: 100%; min-width: 0; padding: 10px 12px; border: 1px solid #CBD5E1; border-radius: 8px; font-size: 15px; font-weight: 700; }}
  .calc-res {{ background: #0F172A; color: #F8FAFC; border-radius: 12px; padding: 16px; margin-top: 14px; display: flex; flex-wrap: wrap; justify-content: space-around; gap: 12px; text-align: center; }}
  .calc-res div {{ flex: 1 1 92px; min-width: 0; }}
  .calc-res div span {{ display: block; font-size: 12px; color: #94A3B8; word-break: keep-all; }}
  .calc-res div strong {{ font-size: 20px; color: #38BDF8; white-space: nowrap; }}
  .table-wrap {{ overflow-x: auto; -webkit-overflow-scrolling: touch; }}
  .table-wrap table {{ min-width: 560px; }}
  @media (min-width: 640px) {{ .table-wrap table {{ min-width: 0; }} }}
  @media (max-width: 480px) {{
    .wrap {{ padding: 0 12px 48px; }}
    .hero {{ padding: 18px 14px; }}
    .box {{ padding: 18px 14px; }}
    h1 {{ font-size: 22px; }}
    .kpi-grid {{ gap: 8px; }}
    .kpi {{ padding: 12px 10px; }}
    .kpi-val {{ font-size: 19px; }}
    .calc-res {{ padding: 14px 10px; gap: 10px; }}
    .calc-res div span {{ font-size: 11px; }}
    .calc-res div strong {{ font-size: 18px; }}
    .topbar {{ padding: 12px 14px; }}
    .topbar a {{ font-size: 15px; }}
    .cta-banner {{ padding: 20px 14px; }}
  }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
  th {{ background: #F8FAFC; text-align: left; padding: 10px; border-bottom: 2px solid #E2E8F0; color: #475569; }}
  td {{ padding: 10px; border-bottom: 1px solid #F1F5F9; }}
  .cta-banner {{ background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%); color: #FFFFFF; border-radius: 16px; padding: 24px; text-align: center; margin-bottom: 18px; }}
  .cta-banner h3 {{ font-size: 19px; font-weight: 800; margin-bottom: 8px; }}
  .cta-banner p {{ font-size: 14px; color: #CBD5E1; margin-bottom: 16px; }}
  .cta-btns {{ display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; }}
  .cta-btn {{ display: inline-block; background: #0284C7; color: #FFFFFF; font-weight: 800; font-size: 14px; padding: 11px 20px; border-radius: 10px; text-decoration: none; }}
  .cta-btn.gold {{ background: #FACC15; color: #0F172A; }}
  .peer-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }}
  @media (min-width: 640px) {{ .peer-grid {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }} }}
  .peer-card {{ display: block; min-width: 0; background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 12px; text-decoration: none; color: inherit; font-weight: 800; font-size: 14px; }}
  .peer-card:hover {{ border-color: #0284C7; }}
  .peer-card span {{ font-size: 12px; color: #0284C7; font-weight: 700; }}
{TIER_CTA_CSS}</style>
</head>
<body>
<div class="topbar">
  <a href="/" class="brand">직노20퍼센트 절세 레이더</a>
  <a href="{TELEGRAM_URL}" target="_blank" class="btn-top">무료 리포트</a>
</div>
<div class="wrap">
  <div class="breadcrumb"><a href="/">홈</a> &gt; 연봉별 절세 시뮬레이션 &gt; 연봉 {s:,}만원</div>

  <div class="hero">
    <span class="badge">총급여 {s:,}만원 구간 · 세액공제율 {m['rate_label']} 적용</span>
    <h1>연봉 {s:,}만원 연말정산 · ISA·연금·IRP 절세 리포트</h1>
    <div class="meta">적용 기준: 총급여 5,500만원 {'이하(16.5% 우대 공제)' if s <= 5500 else '초과(13.2% 기본 공제)'} · {NOW_STR} 세법 기준</div>
    <div class="meta-note">월 실수령액은 본인 1인·부양가족 없음(표준세액공제 반영) 기준 추정이며, 비과세 식대 등은 총급여에 포함하지 않습니다.</div>

    <div class="kpi-grid">
      <div class="kpi">
        <div class="kpi-lbl">예상 월 실수령액</div>
        <div class="kpi-val">약 {m['net_monthly']:,}만</div>
        <div class="kpi-sub">4대보험 월 {m['social_monthly']:,}만·소득세 월 {m['tax_monthly']:,}만 차감 후</div>
      </div>
      <div class="kpi">
        <div class="kpi-lbl">연금저축+IRP 최대 환급</div>
        <div class="kpi-val accent">{m['max_total_refund']}만원</div>
        <div class="kpi-sub">연 900만원 납입 시</div>
      </div>
      <div class="kpi">
        <div class="kpi-lbl">연금저축 단독 최대 환급</div>
        <div class="kpi-val blue">{m['max_pension_refund']}만원</div>
        <div class="kpi-sub">연 600만원 납입 시</div>
      </div>
      <div class="kpi">
        <div class="kpi-lbl">ISA 만기전환 추가 환급</div>
        <div class="kpi-val">+{m['isa_bonus_refund']}만원</div>
        <div class="kpi-sub">3,000만원 전환 시 · 공제대상 300만원의 {m['rate_label']}</div>
      </div>
    </div>
  </div>

{render_tier_cta(s, TIER_TITLE_DETAIL)}

  <div class="box">
    <h2>🧮 내 납입액 기준 실시간 연말정산 환급액 시뮬레이터</h2>
    <div class="calc-grid">
      <div class="field">
        <label>연금저축 연간 납입액 (최대 600만)</label>
        <input type="number" id="inPen" value="600" min="0" max="600" oninput="calcTax()">
      </div>
      <div class="field">
        <label>IRP 연간 납입액 (합산 최대 900만)</label>
        <input type="number" id="inIrp" value="300" min="0" max="900" oninput="calcTax()">
      </div>
      <div class="field">
        <label>ISA 만기 연금계좌 전환액 (만원)</label>
        <input type="number" id="inIsa" value="0" min="0" max="10000" oninput="calcTax()">
      </div>
    </div>
    <p class="kpi-sub" style="margin-top:10px">ISA 전환금액은 연금계좌 납입액에 포함되고, 전환액의 10%(최대 300만원)가 기본 900만원 한도에 추가됩니다. IRP로 옮기거나 연금저축 600만원·IRP 300만원으로 나누면 추가 한도까지 1,200만원이 인정됩니다.</p>
    <div class="calc-res">
      <div><span>세액공제 인정 합계</span><strong id="outBase">-</strong></div>
      <div><span>올해 돌려받는 환급금</span><strong id="outRefund">-</strong></div>
      <div><span>확정 절세 수익률</span><strong id="outYield">-</strong></div>
    </div>
  </div>

  <div class="box">
    <h2>📊 연봉 {s:,}만원 직장인 최적 절세 계좌 배분 가이드</h2>
    <div class="table-wrap">
    <table>
      <thead>
        <tr><th>우선순위</th><th>계좌 종류</th><th>권장 납입 한도</th><th>절세 혜택 요약</th></tr>
      </thead>
      <tbody>
        <tr><td><strong>1순위</strong></td><td>연금저축펀드</td><td>연 600만원 (월 50만)</td><td>세액공제 {m['rate_label']} ({m['max_pension_refund']}만원 환급) + 과세이연</td></tr>
        <tr><td><strong>2순위</strong></td><td>개인형 퇴직연금(IRP)</td><td>연 300만원 (월 25만)</td><td>연금저축 합산 900만원 한도 채울 시 추가 {round(300 * m['credit_rate'], 1)}만원 환급</td></tr>
        <tr><td><strong>3순위</strong></td><td>중개형 ISA 계좌</td><td>연 2,000만원 한도</td><td>배당·매매차익 200~400만원 비과세 + 9.9% 분리과세</td></tr>
      </tbody>
    </table>
    </div>
  </div>

  <div class="cta-banner">
    <h3>🚀 퇴근 후 야근 없이 월 3만 원 무인 자동화 &amp; 재테크 파이프라인</h3>
    <p>대기업 17년차 실무자의 AI 자동화 바이블(코드·템플릿 팩)과 매일 아침 증시·부동산 자동 브리핑을 받아보세요.</p>
    <div class="cta-btns">
      <a href="/year-end" class="cta-btn gold">2026년 귀속 연말정산 환급 계산기 →</a>
      <a href="{TELEGRAM_URL}" target="_blank" class="cta-btn">📲 매일 아침 무료 리포트 (텔레그램)</a>
      <a href="{KAKAO_URL}" target="_blank" class="cta-btn">📘 AI 자동화 바이블·코드팩 문의</a>
    </div>
  </div>

  <div class="box">
    <h2>🔍 인접 연봉 구간 환급금 비교</h2>
    <div class="peer-grid">{peer_links}</div>
  </div>
</div>

<script src="/tier_cta.js"></script>
<script>
const RATE = {m['credit_rate']};
function calcTax() {{
  const pen = Math.min(600, Math.max(0, parseFloat(document.getElementById("inPen").value) || 0));
  const irp = Math.max(0, parseFloat(document.getElementById("inIrp").value) || 0);
  const isa = Math.max(0, parseFloat(document.getElementById("inIsa").value) || 0);
  const base = Math.min(900, pen + irp + isa);
  const isaExtra = Math.min(300, isa * 0.10);
  const eligible = base + isaExtra;
  const refund = eligible * RATE;
  const totalIn = pen + irp + isa;
  const yld = totalIn > 0 ? ((refund / totalIn) * 100).toFixed(1) : "0.0";
  document.getElementById("outBase").innerText = eligible.toLocaleString() + "만원";
  document.getElementById("outRefund").innerText = refund.toFixed(1) + "만원";
  document.getElementById("outYield").innerText = "+" + yld + "%";
}}
calcTax();
</script>
</body>
</html>"""

YEAR_END_FAQ = [
    ("2026년 귀속 연말정산은 언제 하나요?",
     "2026년에 낸 급여·카드·의료비·연금저축 등을 정산해 2027년 1~2월에 회사에 공제신고서를 내고, 보통 2월 급여에 환급·추징이 반영됩니다."),
    ("환급금은 언제 들어오나요?",
     "회사가 국세청에서 근로소득 지급명세서를 제출하고 정산을 마친 뒤 급여일에 맞춰 지급합니다. 회사에서 반영되지 않았거나 놓친 공제가 있으면 5년 이내 경정청구로 돌려받을 수 있습니다."),
    ("계산기 결과가 실제 환급액과 다른 이유는?",
     "4대보험료와 기납부세액은 요율과 입력값으로 추정하고, 주택자금·장기주택저당차입금 이자, 중소기업 취업자 감면, 혼인 세액공제, 난임·미숙아 의료비 특례 등은 반영하지 않았기 때문입니다. 최종 금액은 국세청 간소화 자료와 회사 정산 결과로 확인하세요."),
    ("2026년 귀속 연말정산에서 달라진 점은?",
     "신용카드 등 소득공제 기본한도가 자녀 수에 따라 늘었습니다(총급여 7,000만원 이하 1명 350만·2명 이상 400만원, 초과 1명 275만·2명 이상 300만원). 자녀세액공제는 9세 이상 자녀가 대상이며 2017년생은 제외됩니다. 고향사랑기부금은 10만원 초과 20만원 이하 구간 공제율이 40%(지방소득세 포함 실질 44%)로 올랐고, 월세 세액공제 한도는 2026년 지급분까지 1,000만원입니다(2027년 지급분부터 1,400만원). 보육수당은 6세 이하 자녀 1인당 월 20만원까지 비과세이고, 대중교통 40% 공제는 2026년 사용분까지 적용됩니다. 혼인세액공제는 2026.12.31 혼인신고분까지 1인 50만원(계산기 미포함)이며, 생산직 야간·연장·휴일수당 비과세 대상은 월정액 260만·직전 총급여 3,700만원 이하로 확대됐습니다(비과세 한도는 연 240만원 유지)."),
    ("2026년 귀속 연말정산 핵심 일정은?",
     "12/31(목) 연금저축·IRP·고향사랑·혼인신고 마감 → 2027-01-15(금) 간소화 개통 → 01-19(화) 일괄제공 동의 마감 → 01-20~22 회사 일괄제공 순차 제공 → 무주택확인서 2월 말(1/20 이후 제출 시 간소화 미표시)"),
    ("연금저축·IRP는 얼마까지 넣는 게 좋나요?",
     "총급여 5,500만원 이하면 세액공제율 15%(지방소득세 포함 16.5%)를 받을 수 있어 연금저축 600만원과 IRP 300만원을 합쳐 900만원까지 채우는 것이 유리합니다. ISA 만기자금을 60일 안에 연금계좌로 옮기면 전환금액의 10%(최대 300만원)가 공제 대상에 추가됩니다."),
    ("소득공제 문턱은 어떻게 되나요?",
     "신용카드·체크카드·현금영수증 사용액은 총급여의 25%를 넘는 금액부터, 의료비는 총급여의 3%를 넘는 금액부터 공제됩니다. 카드 사용액이 문턱을 넘었다면 체크카드·현금영수증(30%)과 전통시장·대중교통(40%)을 쓰는 편이 유리합니다. 대중교통 40%는 2026년 사용분까지입니다."),
]


def build_year_end_jsonld():
    data = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebApplication",
                "name": "2026년 귀속 연말정산 환급 계산기",
                "url": f"{SITE_BASE_URL}/year-end",
                "applicationCategory": "FinanceApplication",
                "operatingSystem": "Web",
                "inLanguage": "ko-KR",
                "description": "총급여와 카드·의료비·연금저축·IRP·월세·기부금을 넣으면 2026년 귀속 연말정산 예상 환급액과 항목별 공제, 남은 한도를 계산합니다.",
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
                "publisher": {"@type": "Organization", "name": "직노20퍼센트 절세 레이더", "url": SITE_BASE_URL},
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in YEAR_END_FAQ
                ],
            },
        ],
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def render_year_end_html():
    faq_html = "".join(
        f"<dt>{q}</dt><dd>{a}</dd>" for q, a in YEAR_END_FAQ
    )
    jsonld = build_year_end_jsonld()
    html = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>2026년 귀속 연말정산 환급 계산기 | 직노20퍼센트 절세 레이더</title>
<meta name="description" content="총급여와 카드·의료비·연금저축·IRP·월세·기부금을 넣으면 2026년 귀속 연말정산 예상 환급액과 항목별 공제, 남은 한도를 바로 계산합니다.">
<link rel="canonical" href="https://jikno20-tax.pages.dev/year-end">
<meta property="og:type" content="website">
<meta property="og:site_name" content="직노20퍼센트 절세 레이더">
<meta property="og:title" content="2026년 귀속 연말정산 환급 계산기 | 직노20퍼센트">
<meta property="og:description" content="총급여와 카드·의료비·연금저축·IRP·월세·기부금을 넣으면 2026년 귀속 예상 환급액과 항목별 공제, 남은 한도를 바로 계산합니다.">
<meta property="og:url" content="https://jikno20-tax.pages.dev/year-end">
<meta property="og:image" content="https://jikno20-tax.pages.dev/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="2026년 귀속 연말정산 환급 계산기 | 직노20퍼센트">
<meta name="twitter:description" content="총급여와 카드·의료비·연금저축·IRP·월세·기부금을 넣으면 2026년 귀속 예상 환급액과 항목별 공제, 남은 한도를 바로 계산합니다.">
<meta name="twitter:image" content="https://jikno20-tax.pages.dev/og-image.png">
<meta name="theme-color" content="#0B1220">
<script type="application/ld+json">
__JSONLD__
</script>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html { -webkit-text-size-adjust: 100%; text-size-adjust: 100%; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Pretendard", "Malgun Gothic", sans-serif; background: #0B1220; color: #F8FAFC; line-height: 1.5; word-break: keep-all; overflow-wrap: anywhere; }
  .topbar { background: #0F172A; border-bottom: 1px solid #1E293B; padding: 14px 20px; display: flex; justify-content: space-between; align-items: center; position: sticky; top: 0; z-index: 10; }
  .brand { color: #F8FAFC; text-decoration: none; font-weight: 900; font-size: 16px; }
  .brand em { color: #FACC15; font-style: normal; }
  .btn-top { background: #0284C7; color: #fff; padding: 7px 12px; border-radius: 999px; font-size: 13px; font-weight: 800; text-decoration: none; white-space: nowrap; }
  .wrap { max-width: 860px; margin: 0 auto; padding: 22px 16px 64px; }
  .pill { display: inline-block; background: rgba(250,204,21,.14); color: #FACC15; border: 1px solid rgba(250,204,21,.4); font-weight: 800; font-size: 12px; padding: 5px 11px; border-radius: 999px; margin-bottom: 12px; }
  h1 { font-size: 27px; font-weight: 900; letter-spacing: -.5px; line-height: 1.25; }
  h1 .gold { color: #FACC15; }
  .sub { color: #94A3B8; font-size: 14px; margin: 8px 0 20px; }
  .card { background: #111C30; border: 1px solid #1E3A5F; border-radius: 18px; padding: 20px; margin-bottom: 16px; }
  .card h2 { font-size: 17px; font-weight: 900; margin-bottom: 6px; }
  .card h2 .num { color: #38BDF8; }
  .hint { color: #94A3B8; font-size: 13px; margin-bottom: 14px; line-height: 1.65; }
  .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
  @media (min-width: 640px) { .grid { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
  .field { min-width: 0; display: flex; flex-direction: column; justify-content: space-between; }
  .field label { display: block; font-size: 12px; font-weight: 700; color: #CBD5E1; margin-bottom: 5px; min-height: 32px; }
  .field input, .field select { width: 100%; min-width: 0; max-width: 100%; padding: 12px; border: 1px solid #334155; border-radius: 12px; background: #0B1220; color: #F8FAFC; font-size: 16px; font-weight: 800; }
  .field input:focus, .field select:focus { outline: 2px solid #38BDF8; border-color: #38BDF8; }
  .group-title { grid-column: 1 / -1; color: #38BDF8; font-size: 12.5px; font-weight: 800; margin-top: 4px; }
  .result { background: linear-gradient(135deg, #0F172A, #12325B); border: 1px solid #2563EB; border-radius: 18px; padding: 22px; margin-bottom: 16px; text-align: center; }
  .result .lbl { color: #93C5FD; font-size: 13px; font-weight: 800; }
  .result .big { font-size: 36px; font-weight: 900; color: #FACC15; margin: 6px 0; white-space: nowrap; }
  .result .row { display: flex; justify-content: space-around; gap: 10px; margin-top: 14px; flex-wrap: wrap; }
  .result .row div span { display: block; color: #94A3B8; font-size: 12px; }
  .result .row div strong { font-size: 17px; }
  .summary-line { color: #93C5FD; font-size: 12.5px; margin-top: 12px; line-height: 1.6; }
  table { width: 100%; border-collapse: collapse; font-size: 14px; }
  td { padding: 10px 4px; border-bottom: 1px solid #1E293B; color: #E2E8F0; }
  td:last-child { text-align: right; font-weight: 800; white-space: nowrap; }
  td .note { display: block; color: #64748B; font-size: 12px; font-weight: 400; }
  .action { background: rgba(250,204,21,.08); border: 1px solid rgba(250,204,21,.35); border-radius: 14px; padding: 14px 16px; margin-bottom: 10px; }
  .action strong { color: #FACC15; }
  .action p { color: #CBD5E1; font-size: 13px; margin-top: 3px; }
  .disclaimer { color: #64748B; font-size: 12.5px; line-height: 1.7; }
  .disclaimer a { color: #38BDF8; }
  .links { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 16px; }
  .links a { flex: 1; min-width: 200px; text-align: center; background: #0284C7; color: #fff; font-weight: 800; padding: 13px; border-radius: 12px; text-decoration: none; }
  .links a.gold { background: #FACC15; color: #0F172A; }
  .upload { border: 1.5px dashed #38BDF8; border-radius: 18px; padding: 20px; margin-bottom: 16px; background: rgba(56,189,248,.06); text-align: center; }
  .upload label { display: inline-block; background: #0284C7; color: #fff; font-weight: 900; padding: 13px 22px; border-radius: 12px; cursor: pointer; font-size: 15px; }
  .upload input { display: none; }
  .upload .privacy { color: #FACC15; font-weight: 800; font-size: 13px; margin-top: 12px; }
  .upload .desc { color: #94A3B8; font-size: 13px; margin-top: 6px; }
  #pdfStatus { color: #E2E8F0; font-size: 13.5px; margin-top: 12px; text-align: left; line-height: 1.7; }
  .ref-note { background: rgba(250,204,21,.12); border: 1px solid rgba(250,204,21,.55); color: #FDE68A; font-weight: 800; font-size: 13.5px; border-radius: 12px; padding: 12px 14px; margin-top: 16px; text-align: left; line-height: 1.6; }
  .share-row { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 14px; }
  .share-row button { flex: 1 1 120px; border: none; border-radius: 12px; padding: 13px 10px; font-weight: 900; font-size: 14px; cursor: pointer; }
  .share-row .btn-share { background: #FACC15; color: #0F172A; }
  .share-row .btn-download { background: #0284C7; color: #fff; }
  .share-row .btn-copy { background: #1E3A5F; color: #E2E8F0; }
  #shareStatus { color: #CBD5E1; font-size: 13px; margin-top: 10px; min-height: 20px; }
__TIER_CTA_CSS__
  .faq dt { font-weight: 800; font-size: 14.5px; color: #F8FAFC; margin-top: 16px; }
  .faq dt:first-child { margin-top: 0; }
  .faq dd { color: #94A3B8; font-size: 13.5px; line-height: 1.75; margin-top: 4px; }
  @media (max-width: 420px) {
    .wrap { padding: 18px 12px 56px; }
    h1 { font-size: 24px; }
    .card { padding: 16px 14px; border-radius: 16px; }
    .grid { gap: 8px; }
    .result { padding: 18px 14px; }
    .result .big { font-size: 30px; }
    .field input, .field select { padding: 11px 10px; font-size: 16px; }
    .upload { padding: 16px 12px; }
    .upload label { font-size: 14px; padding: 12px 16px; }
    .share-row button { font-size: 13.5px; padding: 12px 8px; }
    .links a { min-width: 0; flex: 1 1 100%; }
  }
</style>
</head>
<body>
<div class="topbar">
  <a class="brand" href="/">직노<em>20퍼센트</em> 절세 레이더</a>
  <a class="btn-top" href="https://t.me/jikno20_radar" target="_blank">무료 리포트</a>
</div>
<div class="wrap">
  <span class="pill">2026년 귀속 · 2027년 초 정산 기준</span>
  <h1>연말정산, <span class="gold">얼마 돌려받을까?</span></h1>
  <p class="sub">내 조건을 넣으면 예상 환급·추징과 항목별 공제, 남은 한도까지 바로 보여드립니다. 금액 단위는 만원입니다.</p>

  <div class="upload">
    <label for="pdfFile">연말정산간소화 PDF 올려서 자동 채우기</label>
    <input type="file" id="pdfFile" accept="application/pdf,.pdf">
    <p class="privacy">PDF는 서버로 전송되지 않고 이 브라우저 안에서만 읽습니다. 개인정보가 밖으로 나가지 않습니다.</p>
    <p class="desc">카드 사용액·의료비·보험료·연금저축/IRP 등 읽을 수 있는 항목만 채웁니다. 못 읽은 항목은 직접 입력해 주시고, 채워진 값도 한 번 확인해 주세요.</p>
    <div id="pdfStatus"></div>
  </div>

  <div class="result">
    <div class="lbl" id="refundLabel">예상 환급액 (지방소득세 포함)</div>
    <div class="big" id="refundBig">-</div>
    <div class="row">
      <div><span>예상 결정세액</span><strong id="finalTax">-</strong></div>
      <div><span>기납부세액 (추정)</span><strong id="prepaid">-</strong></div>
      <div><span>과세표준</span><strong id="taxBase">-</strong></div>
      <div><span>한계세율</span><strong id="marginal">-</strong></div>
    </div>
    <p class="summary-line" id="summaryLine"></p>
    <p class="ref-note">참고용 추정 결과입니다. 100% 정확한 금액이 아니니 실제 연말정산 결과와 다를 수 있습니다. 최종 금액은 국세청 간소화 자료와 회사 정산 결과로 확인하세요.</p>
    <div class="share-row">
      <button type="button" class="btn-share" id="shareCardBtn">결과 카드 공유</button>
      <button type="button" class="btn-download" id="downloadCardBtn">이미지 다운로드</button>
      <button type="button" class="btn-copy" id="copySummaryBtn">요약 복사</button>
    </div>
    <p id="shareStatus"></p>
  </div>

__TIER_CTA_HTML__

  <div class="card">
    <h2><span class="num">1.</span> 기본 조건</h2>
    <p class="hint">총급여는 비과세(식대 등)를 뺀 연간 급여입니다. 부양가족은 본인을 뺀 기본공제 대상자 수이고, 경로우대·장애인도 이 안에 포함해 주세요.</p>
    <div class="grid">
      <div class="field"><label>총급여 (만원)</label><input type="number" id="salary" value="6000" min="0" inputmode="numeric"></div>
      <div class="field"><label>부양가족 수 (본인 제외)</label><input type="number" id="dependents" value="1" min="0" max="10" inputmode="numeric"></div>
      <div class="field"><label>기본공제 대상 자녀 수</label><input type="number" id="children" value="1" min="0" max="10" inputmode="numeric"></div>
      <div class="field"><label>그중 9세 이상 자녀 수 (2017년생 제외)</label><input type="number" id="children9" value="0" min="0" max="10" inputmode="numeric"></div>
      <div class="field"><label>기납부 소득세 (만원, 비우면 추정)</label><input type="number" id="prepaidInput" placeholder="자동 추정" min="0" inputmode="numeric"></div>
      <div class="field"><label>경로우대 인원 (70세 이상, 1명당 100만)</label><input type="number" id="seniorCount" value="0" min="0" max="10" inputmode="numeric"></div>
      <div class="field"><label>장애인 인원 (1명당 200만)</label><input type="number" id="disabledCount" value="0" min="0" max="10" inputmode="numeric"></div>
      <div class="field"><label>본인 추가공제</label>
        <select id="familyCredit">
          <option value="">해당 없음</option>
          <option value="singleParent">한부모 (100만원)</option>
          <option value="femaleHead">부녀자 (50만원, 종합소득 3천만 이하)</option>
        </select>
      </div>
      <div class="field"><label>올해 출산·입양</label>
        <select id="birthCredit">
          <option value="0">해당 없음</option>
          <option value="30">첫째 (30만원)</option>
          <option value="50">둘째 (50만원)</option>
          <option value="70">셋째 이상 (70만원)</option>
        </select>
      </div>
    </div>
  </div>

  <div class="card">
    <h2><span class="num">2.</span> 카드 사용액 (연간, 중복 없이 나눠 입력)</h2>
    <p class="hint">총급여 25%를 넘는 금액부터 공제됩니다. 신용카드 15%, 체크카드·현금영수증 30%, 전통시장·대중교통 40%, 도서·공연·헬스장·수영장 등(문화체육)은 총급여 7,000만원 이하만 30%이며, 2026년 1~12월 결제분 전체에 적용됩니다(문화비 등록 사업자만, 강습비·입회금 제외·구분 불가 시 50%). 기본한도는 총급여 7,000만원 이하 300만원(자녀 1명 350만·2명 이상 400만원), 초과 250만원(1명 275만·2명 이상 300만원)이고, 전통시장·대중교통·문화체육은 별도 추가한도(300만원·200만원)가 있습니다.</p>
    <div class="grid">
      <div class="field"><label>신용카드</label><input type="number" id="creditCard" value="1800" min="0" inputmode="numeric"></div>
      <div class="field"><label>체크카드·현금영수증</label><input type="number" id="debitCash" value="600" min="0" inputmode="numeric"></div>
      <div class="field"><label>전통시장·대중교통</label><input type="number" id="marketTransit" value="150" min="0" inputmode="numeric"></div>
      <div class="field"><label>도서·공연·영화·헬스장·수영장 등(문화체육)</label><input type="number" id="culture" value="50" min="0" inputmode="numeric"></div>
    </div>
  </div>

  <div class="card">
    <h2><span class="num">3.</span> 세액공제 항목</h2>
    <p class="hint">연금저축 600만·IRP 합산 900만원 한도이고, ISA 만기전환은 전환액의 10%(최대 300만원)가 공제 대상에 추가됩니다. 교육비는 한도 내 인정액(취학전·초중고 1명당 300만원, 대학생 900만원)이고, 2026년부터 만 9세 미만·초2 이하 예능학원·체육시설 수강료가 포함되며 대학생 교육비 자녀 소득요건은 폐지됐습니다. 월세는 무주택 세대주 등 요건을 갖춘 경우만 입력하세요. 주말부부가 각자 공제하는 경우에도 부부 합산 연 1,000만원 한도(주소지가 다른 시·군·구, 배우자 총급여 8,000만원 이하, 세대주가 주택 관련 공제 미적용 시)이고, 3자녀 이상은 100㎡ 이하까지 완화됩니다. 의료비는 총급여 3%를 넘는 금액의 15%이며, 이 계산기는 일반 부양가족 기준 연 700만원 한도로 단순화했습니다(본인·65세 이상·장애인은 한도 없음).</p>
    <div class="grid">
      <div class="field"><label>연금저축 납입액 (연 600만 한도)</label><input type="number" id="pension" value="600" min="0" inputmode="numeric"></div>
      <div class="field"><label>IRP 납입액 (합산 900만 한도)</label><input type="number" id="irp" value="0" min="0" inputmode="numeric"></div>
      <div class="field"><label>ISA 만기 연금전환액 (전환액의 10%, 최대 300만 추가)</label><input type="number" id="isa" value="0" min="0" inputmode="numeric"></div>
      <div class="field"><label>의료비 (실손 보전 제외, 일반 부양가족 700만 한도)</label><input type="number" id="medical" value="250" min="0" inputmode="numeric"></div>
      <div class="field"><label>교육비 인정액</label><input type="number" id="education" value="0" min="0" inputmode="numeric"></div>
      <div class="field"><label>보장성보험료 (연 100만 한도)</label><input type="number" id="insurance" value="100" min="0" inputmode="numeric"></div>
      <div class="field"><label>월세 연간 지급액 (연 1,000만 한도·주말부부 합산)</label><input type="number" id="rent" value="0" min="0" inputmode="numeric"></div>
      <div class="field"><label>일반기부금 인정액 (1천만원 초과분 30%)</label><input type="number" id="donation" value="50" min="0" inputmode="numeric"></div>
      <div class="field"><label>고향사랑기부금 (10만원 이하 전액, 10~20만원 40%·지방소득세 포함 실질 44%, 이후 15%)</label><input type="number" id="hometownDonation" value="0" min="0" inputmode="numeric"></div>
      <div class="field"><label>주택청약 납입액 (연 300만 한도)</label><input type="number" id="cheongyak" value="240" min="0" inputmode="numeric"></div>
    </div>
  </div>

  <div class="card">
    <h2>항목별 공제 내역</h2>
    <table id="breakdown"></table>
  </div>

  <div class="card">
    <h2>남은 한도 · 지금 하면 얼마 절세?</h2>
    <div id="actions"></div>
  </div>

  <div class="card">
    <h2>자주 묻는 질문</h2>
    <dl class="faq">
__FAQ_HTML__
    </dl>
  </div>

  <p class="disclaimer">
    이 계산기는 2026년 귀속 기준 추정 계산이며, 참고용으로만 활용해 주세요. 100% 정확한 금액이 아닙니다. 4대보험 본인부담과 기납부세액은 요율로 추정한 값이라 실제 급여명세서·원천징수영수증과 다를 수 있고,
    주택자금·장기주택저당차입금, 중소기업 취업자 감면, 혼인 세액공제, 난임·미숙아 의료비 특례 등은 포함하지 않았습니다. 세액공제가 산출세액보다 크면 초과분은 환급되지 않습니다. 실제 공제는 국세청 연말정산간소화 자료와 회사 정산 결과를 기준으로 확인하세요.<br>
    근거: 소득세법 제47조·제50조·제51조·제55조·제59조·제59조의2·제59조의3·제59조의4, 조세특례제한법 제58조·제87조·제95조의2·제126조의2,
    <a href="https://www.nts.go.kr" target="_blank">국세청 연말정산 안내</a>. 국민연금 기준소득월액 상한은 2026년 1~6월 637만원, 7~12월 659만원을 적용했습니다. 월세 한도는 2026년 지급분 연 1,000만원이며 1,400만원은 2027년 지급분부터입니다.
    입력값은 브라우저 안에서만 계산되고 저장·전송되지 않습니다.
  </p>
  <div class="links">
    <a href="/">연봉별 실수령액 표 보기</a>
    <a href="https://apt-radar-5gh.pages.dev/?utm_source=tax" target="_blank" rel="noopener">아파트 레이더에서 내 돈 최대치 집 보기</a>
    <a href="https://m.blog.naver.com/pois85" target="_blank" rel="noopener">직노20퍼센트 블로그</a>
    <a class="gold" href="https://t.me/jikno20_radar" target="_blank">매일 무료 재테크 리포트</a>
  </div>
</div>
<script src="/tier_cta.js"></script>
<script src="/tax_calc.js"></script>
<script src="/pdf_parse.js"></script>
<script src="/result_card.js"></script>
<script>
const ids = ["salary","dependents","children","children9","seniorCount","disabledCount","birthCredit","creditCard","debitCash","marketTransit","culture","pension","irp","isa","medical","education","insurance","rent","donation","hometownDonation","cheongyak"];
const fmt = (v) => { const n = Math.round(Number(v) * 10) / 10; return (Object.is(n, -0) ? 0 : n).toLocaleString("ko-KR") + "만원"; };
function readInput() {
  const o = {};
  for (const id of ids) o[id] = parseFloat(document.getElementById(id).value) || 0;
  o.familyCredit = document.getElementById("familyCredit").value;
  const pre = document.getElementById("prepaidInput").value;
  o.prepaid = pre === "" ? null : parseFloat(pre) || 0;
  return o;
}
function render() {
  const r = TaxCalc.calculate(readInput());
  let refund = Math.round(r.refund * 10) / 10;
  if (Math.abs(refund) < 0.05) refund = 0;
  document.getElementById("refundLabel").textContent = refund >= 0 ? "예상 환급액 (지방소득세 포함)" : "예상 추가 납부액 (지방소득세 포함)";
  document.getElementById("refundBig").textContent = fmt(Math.abs(refund));
  document.getElementById("finalTax").textContent = fmt(r.finalTax + r.localTax);
  document.getElementById("prepaid").textContent = fmt(r.prepaid * 1.1);
  document.getElementById("taxBase").textContent = fmt(r.taxBase);
  document.getElementById("marginal").textContent = Math.round(r.marginalRate * 100) + "%";
  let summary = "세액공제 합계 " + fmt(r.totalCredit) + " (근로소득세액공제 " + fmt(r.earnedCredit) + " · 자녀·출산 " + fmt(r.childCredit + r.birthCredit) + " · 연금계좌 " + fmt(r.pensionCredit) + " · 특별/표준 " + fmt(r.specialOrStandard) + " · 월세 " + fmt(r.rentCredit) + ")";
  if (r.totalCredit > r.calculatedTax + 0.05) summary += " · 산출세액을 넘는 " + fmt(r.totalCredit - r.calculatedTax) + "은 환급되지 않음";
  document.getElementById("summaryLine").textContent = summary;
  const rows = [
    ["근로소득공제", r.earnedDeduction, "총급여 구간별 자동 공제"],
    ["인적공제 (기본+추가)", r.personalDeduction, "기본 1명당 150만원" + (r.additionalPersonal > 0 ? " · 추가공제 " + fmt(r.additionalPersonal) : "")],
    ["4대보험 본인부담 (추정)", r.social.total, "국민연금·건강·장기요양·고용 (2026년 요율)"],
    ["신용카드 등 소득공제", r.card.deduction, "기본한도 " + fmt(r.card.basicLimit) + " 중 " + fmt(r.card.basic) + " · 추가한도 " + fmt(r.card.additionalLimit) + " 중 " + fmt(r.card.additional)],
    ["주택청약 소득공제", r.cheongyakDeduction, "납입액 300만원 한도의 40% (총급여 7,000만원 이하)"],
    ["산출세액", r.calculatedTax, "과세표준 " + fmt(r.taxBase)],
    ["근로소득세액공제", -r.earnedCredit, ""],
    ["자녀세액공제", -r.childCredit, "9세 이상 자녀 기준 (2017년생 제외)"],
    ["출산·입양 세액공제", -r.birthCredit, r.birthCredit > 0 ? "2026년 출산·입양 자녀" : "해당 시 첫째 30·둘째 50·셋째 이상 70만원"],
    ["연금계좌 세액공제", -r.pensionCredit, "인정액 " + fmt(r.pensionEligible) + " × " + Math.round(r.pensionRate * 100) + "%" + (r.isaExtraBase > 0 ? " (ISA 전환 추가 " + fmt(r.isaExtraBase) + " 포함)" : "") + ", 남은 한도 " + fmt(r.pensionRemaining)],
    ["특별세액공제/표준세액공제", -r.specialOrStandard, "보험 " + fmt(r.insuranceCredit) + " · 의료 " + fmt(r.medicalCredit) + " · 교육 " + fmt(r.educationCredit) + " · 기부 " + fmt(r.donationCredit) + " · 고향사랑 " + fmt(r.hometownCredit)],
    ["월세 세액공제", -r.rentCredit, r.rentEligible ? "공제율 " + Math.round(r.rentRate * 100) + "%, 한도 1,000만원" : "총급여 8,000만원 초과는 대상 아님"],
    ["결정세액 (소득세)", r.finalTax, "지방소득세 " + fmt(r.localTax) + " 별도"],
  ];
  document.getElementById("breakdown").innerHTML = rows.map(([name, value, note]) =>
    "<tr><td>" + name + (note ? "<span class='note'>" + note + "</span>" : "") + "</td><td>" + fmt(value) + "</td></tr>"
  ).join("");
  document.getElementById("actions").innerHTML = r.actions.length
    ? r.actions.map(a => "<div class='action'><strong>" + a.label + (a.saving > 0 ? " → 약 " + fmt(a.saving) + " 절세" : "") + "</strong><p>" + a.note + "</p></div>").join("")
    : "<p class='hint'>주요 한도를 모두 채웠습니다.</p>";
  if (window.TierCta) {
    const cta = document.getElementById("tierCta");
    if (cta) TierCta.update(cta, r.salary);
  }
}
for (const id of [...ids, "familyCredit", "prepaidInput"]) document.getElementById(id).addEventListener("input", render);
document.getElementById("familyCredit").addEventListener("change", render);
const FIELD_LABELS = { salary: "총급여", creditCard: "신용카드", debitCash: "체크카드·현금영수증", marketTransit: "전통시장·대중교통", culture: "도서·공연·영화·헬스장·수영장 등(문화체육)", medical: "의료비", insurance: "보장성보험료", pension: "연금저축", irp: "IRP", education: "교육비", donation: "일반기부금", hometownDonation: "고향사랑기부금", rent: "월세", cheongyak: "주택청약" };
function loadPdfJs() {
  return new Promise((resolve, reject) => {
    if (window.pdfjsLib) return resolve(window.pdfjsLib);
    const script = document.createElement("script");
    script.src = "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js";
    script.onload = () => {
      window.pdfjsLib.GlobalWorkerOptions.workerSrc = "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";
      resolve(window.pdfjsLib);
    };
    script.onerror = reject;
    document.head.appendChild(script);
  });
}
document.getElementById("pdfFile").addEventListener("change", async (event) => {
  const file = event.target.files[0];
  const status = document.getElementById("pdfStatus");
  if (!file) return;
  status.textContent = "PDF를 브라우저 안에서 읽는 중입니다...";
  try {
    const pdfjsLib = await loadPdfJs();
    const buffer = await file.arrayBuffer();
    const pdf = await pdfjsLib.getDocument({ data: buffer }).promise;
    let text = "";
    for (let i = 1; i <= pdf.numPages; i++) {
      const page = await pdf.getPage(i);
      const content = await page.getTextContent();
      text += content.items.map(item => item.str).join(" ") + " ";
    }
    const { values, matched } = PdfParse.parseSimplificationText(text);
    for (const field of matched) {
      const el = document.getElementById(field);
      if (el) el.value = values[field];
    }
    render();
    const all = Object.keys(FIELD_LABELS);
    const missing = all.filter(f => !matched.includes(f)).map(f => FIELD_LABELS[f]);
    status.innerHTML = matched.length
      ? "읽은 항목: " + matched.map(f => FIELD_LABELS[f] + " " + fmt(values[f])).join(", ")
        + (missing.length ? "<br>못 읽은 항목은 직접 입력해 주세요: " + missing.join(", ") : "")
        + "<br>채워진 값이 실제 간소화 자료와 같은지 한 번 확인해 주세요."
      : "읽을 수 있는 항목을 찾지 못했습니다. 아래 칸에 직접 입력해 주세요.";
  } catch (e) {
    status.textContent = "PDF를 읽지 못했습니다. 암호가 걸린 파일이거나 이미지 PDF일 수 있습니다. 아래 칸에 직접 입력해 주세요.";
  }
});

function makeResultCanvas() {
  const input = readInput();
  const summary = ResultCard.buildCardSummary(input, TaxCalc.calculate(input));
  const canvas = document.createElement("canvas");
  ResultCard.drawCard(canvas, summary);
  return { canvas, summary };
}
document.getElementById("shareCardBtn").addEventListener("click", async () => {
  const status = document.getElementById("shareStatus");
  try {
    const { canvas, summary } = makeResultCanvas();
    const mode = await ResultCard.shareOrDownload(canvas, summary);
    status.textContent = mode === "downloaded" ? "결과 카드 이미지를 다운로드했습니다." : "공유를 열었습니다.";
  } catch (e) {
    if (e && e.name === "AbortError") { status.textContent = ""; return; }
    status.textContent = "공유를 열지 못했습니다. 이미지 다운로드를 이용해 주세요.";
  }
});
document.getElementById("downloadCardBtn").addEventListener("click", async () => {
  const status = document.getElementById("shareStatus");
  try {
    const { canvas, summary } = makeResultCanvas();
    await ResultCard.downloadCard(canvas, summary);
    status.textContent = "결과 카드 이미지를 다운로드했습니다.";
  } catch (e) {
    status.textContent = "이미지를 만들지 못했습니다. 잠시 후 다시 시도해 주세요.";
  }
});
function buildSummaryText() {
  const input = readInput();
  const r = TaxCalc.calculate(input);
  let refund = Math.round(r.refund * 10) / 10;
  if (Math.abs(refund) < 0.05) refund = 0;
  const head = refund >= 0 ? "예상 환급액" : "예상 추가 납부액";
  return "2026년 귀속 연말정산 " + head + " " + fmt(Math.abs(refund)) + " (지방소득세 포함)"
    + " / 결정세액 " + fmt(r.finalTax + r.localTax) + " · 기납부세액(추정) " + fmt(r.prepaid * 1.1)
    + " / 총급여 " + fmt(r.salary) + " · 과세표준 " + fmt(r.taxBase)
    + " / 세액공제 연금계좌 " + fmt(r.pensionCredit) + " · 특별/표준 " + fmt(r.specialOrStandard) + " · 월세 " + fmt(r.rentCredit)
    + " (참고용 추정) https://jikno20-tax.pages.dev/year-end";
}
document.getElementById("copySummaryBtn").addEventListener("click", async () => {
  const status = document.getElementById("shareStatus");
  try {
    await navigator.clipboard.writeText(buildSummaryText());
    status.textContent = "결과 요약을 복사했습니다.";
  } catch (e) {
    status.textContent = "복사 권한이 없으면 이미지 다운로드를 이용해 주세요.";
  }
});

render();
</script>
</body>
</html>"""
    return (html
            .replace("__FAQ_HTML__", faq_html)
            .replace("__JSONLD__", jsonld.replace("</", "<\\/"))
            .replace("__TIER_CTA_CSS__", TIER_CTA_CSS)
            .replace("__TIER_CTA_HTML__", render_tier_cta(6000, TIER_TITLE_YEAREND, TIER_EMPTY_TITLE_YEAREND)))


# ── 월급 성적표 (/salary.html) ───────────────────────────────────────────────
# 공개 통계는 salary_stats.json의 실측값만 사용한다.
# · 전체: 국세청 「근로소득 연말정산 신고 현황Ⅳ」 2024년 귀속 총급여 구간 경계 비율(약 2,108만 명)
# · 연령대: 국가데이터처 「2024년 임금근로일자리 소득(보수) 결과」(2026.2.23 발표, 2024년 12월)
_SALARY_STATS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salary_stats.json")
with open(_SALARY_STATS_PATH, encoding="utf-8") as _salary_stats_file:
    SALARY_STATS = json.load(_salary_stats_file)

SALARY_PAGE_PATH = "/salary.html"
# Cloudflare Pages는 /salary.html → /salary 로 308 리다이렉트한다(기존 /year-end와 같은 방식).
# 파일 경로·진입 링크·카드 표기는 /salary.html을 유지하고, canonical·og:url·sitemap만 실제 서빙 URL을 쓴다.
SALARY_CANONICAL_URL = f"{SITE_BASE_URL}/salary"
SALARY_PAGE_URL = SALARY_CANONICAL_URL
SALARY_APT_URL_BASE = f"{APT_RADAR_BASE_URL}?utm_source=salary&utm_campaign=salary_report"
SALARY_YEAREND_URL = "./?utm_source=salary&utm_campaign=salary_report"
SALARY_NOTICE = SALARY_STATS["notice"]
SALARY_PRESETS = ((3000, "3천"), (4000, "4천"), (5000, "5천"), (6000, "6천"), (8000, "8천"), (10000, "1억"), (15000, "1.5억"))
SALARY_AGES = (("all", "전체"), ("20", "20대"), ("30", "30대"), ("40", "40대"), ("50", "50대+"))


def build_salary_apt_url(salary_man):
    """월급 성적표 → 내집컷(apt-radar) 주 버튼 링크. 연봉(만원)을 inc 파라미터로 전달한다."""
    try:
        v = float(salary_man)
        sal = int(round(v)) if math.isfinite(v) else 0
    except (TypeError, ValueError, OverflowError):
        sal = 0
    if sal < 0:
        sal = 0
    return f"{SALARY_APT_URL_BASE}&inc={sal}"


def render_salary_html():
    presets_html = "".join(
        f'<button type="button" class="chip" data-salary="{s}">{label}</button>'
        for s, label in SALARY_PRESETS
    )
    age_html = "".join(
        f'<button type="button" class="chip age-chip{" active" if key == "all" else ""}" data-age="{key}" aria-pressed="{"true" if key == "all" else "false"}">{label}</button>'
        for key, label in SALARY_AGES
    )
    stats_json = json.dumps(SALARY_STATS, ensure_ascii=False).replace("</", "<\\/")
    html = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>월급 성적표 — 내 연봉 또래 상위 몇 %, S~D 등급까지 | 직노20퍼센트 절세 레이더</title>
<meta name="description" content="인증 없이 10초. 연봉과 나이대만 고르면 2024년 공개 통계 기준 또래 상위 %와 S~D 등급, 월 실수령액이 나오고 이 월급으로 갈 수 있는 집과 절세까지 이어집니다. 금액 숨김이 기본입니다.">
<link rel="canonical" href="__SALARY_PAGE_URL__">
<meta property="og:type" content="website">
<meta property="og:site_name" content="직노20퍼센트 절세 레이더">
<meta property="og:title" content="월급 성적표 — 내 연봉 또래 상위 몇 %? | 직노20퍼센트">
<meta property="og:description" content="인증 없이 10초. 연봉과 나이대만 고르면 2024년 공개 통계 기준 또래 상위 %와 S~D 등급이 나오고, 이 월급으로 갈 수 있는 집과 절세까지 이어집니다.">
<meta property="og:url" content="__SALARY_PAGE_URL__">
<meta property="og:image" content="__OG_IMAGE_URL__">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="월급 성적표 — 내 연봉 또래 상위 몇 %? | 직노20퍼센트">
<meta name="twitter:description" content="인증 없이 10초. 연봉과 나이대만 고르면 또래 상위 %와 S~D 등급, 이 월급으로 갈 수 있는 집과 절세까지.">
<meta name="twitter:image" content="__OG_IMAGE_URL__">
<meta name="theme-color" content="#0D111A">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html { -webkit-text-size-adjust: 100%; text-size-adjust: 100%; }
  [hidden] { display: none !important; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Pretendard", "Malgun Gothic", sans-serif; background: #0D111A; color: #F8FAFC; line-height: 1.5; word-break: keep-all; overflow-wrap: anywhere; }
  .topbar { background: #090D15; border-bottom: 1px solid rgba(214,196,146,0.20); padding: 12px 16px; display: flex; justify-content: space-between; align-items: center; gap: 10px; position: sticky; top: 0; z-index: 10; }
  .brand { color: #F8FAFC; text-decoration: none; font-weight: 900; font-size: 15px; white-space: nowrap; }
  .brand em { color: #E8CFA0; font-style: normal; }
  .btn-top { background: rgba(56,189,248,0.10); border: 1px solid rgba(56,189,248,0.38); color: #7DD3FC; padding: 6px 11px; border-radius: 999px; font-size: 12px; font-weight: 800; text-decoration: none; white-space: nowrap; }
  .wrap { max-width: 560px; margin: 0 auto; padding: 16px 14px 56px; }
  .hero { background: linear-gradient(160deg, #121A2B 0%, #0E1626 60%, #0B111D 100%); border: 1px solid rgba(214,196,146,0.34); border-radius: 20px; padding: 20px 16px 18px; box-shadow: 0 14px 30px rgba(0,0,0,0.35); }
  .eyebrow { display: inline-block; max-width: 100%; font-size: 10.5px; font-weight: 800; letter-spacing: 0.5px; color: #E8CFA0; border: 1px solid rgba(214,196,146,0.42); background: rgba(228,201,144,0.08); border-radius: 999px; padding: 4px 10px; margin-bottom: 10px; }
  h1 { font-size: 30px; font-weight: 900; letter-spacing: -0.6px; line-height: 1.2; }
  h1 .gold { color: #F5CE4E; }
  .lead { color: #94A3B8; font-size: 13.5px; line-height: 1.6; margin: 8px 0 16px; }
  .field-lbl { display: block; font-size: 12.5px; font-weight: 800; color: #CBD5E1; margin-bottom: 6px; }
  .field-lbl .opt { color: #64748B; font-weight: 700; }
  .field-lbl.second { margin-top: 16px; }
  .input-wrap { position: relative; }
  .input-wrap input { width: 100%; height: 54px; padding: 0 46px 0 14px; border-radius: 14px; border: 1.5px solid #334155; background: #0A101B; color: #F8FAFC; font-size: 20px; font-weight: 900; font-family: inherit; letter-spacing: -0.2px; }
  .input-wrap input::placeholder { color: #5B6B80; font-weight: 600; font-size: 14px; letter-spacing: 0; }
  .input-wrap input:focus { outline: none; border-color: #E8CFA0; box-shadow: 0 0 0 3px rgba(232,207,160,0.16); }
  .input-wrap .unit { position: absolute; right: 14px; top: 50%; transform: translateY(-50%); color: #94A3B8; font-size: 13px; font-weight: 800; pointer-events: none; }
  .hint { color: #64748B; font-size: 11.5px; margin-top: 6px; line-height: 1.5; }
  .chips { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 10px; }
  .chips.presets { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); }
  .chips.presets .chip { width: 100%; min-width: 0; padding: 0 4px; }
  .chip { min-height: 38px; padding: 0 13px; border-radius: 999px; border: 1px solid #334155; background: rgba(255,255,255,0.03); color: #CBD5E1; font-family: inherit; font-size: 13px; font-weight: 800; cursor: pointer; white-space: nowrap; }
  .chip.active { border-color: rgba(255,240,205,0.90); background: linear-gradient(135deg, #F8E8BC 0%, #E8CA7C 48%, #D0A651 100%); color: #16130A; }
  .btn-primary { display: block; width: 100%; margin-top: 18px; border: none; border-radius: 14px; padding: 15px 12px; font-family: inherit; font-size: 16px; font-weight: 900; color: #16130A; background: linear-gradient(135deg, #F8E8BC 0%, #E8CA7C 48%, #D0A651 100%); box-shadow: 0 6px 18px rgba(212,175,55,0.22); cursor: pointer; }
  .form-error { margin-top: 10px; color: #FCA5A5; font-size: 12.5px; font-weight: 700; }
  .hero-foot { margin-top: 14px; padding-top: 12px; border-top: 1px solid rgba(148,163,184,0.16); color: #64748B; font-size: 11px; line-height: 1.6; }
  .report { margin-top: 16px; scroll-margin-top: 66px; }
  .report-card { position: relative; overflow: hidden; --hi: #FFFFFF; --mid: #DCE5F2; --lo: #8FA2BE; --line: rgba(190,206,230,0.50); --line-soft: rgba(190,206,230,0.22); --sub: #8E9FBC; --text2: #D6DFEF; --pill-bg: rgba(206,218,238,0.10); --pill-text: #EFF4FB; --pill-line: rgba(206,218,238,0.40); --track: rgba(206,218,238,0.16); --ink: #0D1526; --bg1: #12295C; --bg2: #0C1B40; --bg3: #060D22; background: linear-gradient(160deg, var(--bg1) 0%, var(--bg2) 55%, var(--bg3) 100%); border: 1px solid var(--line); border-radius: 22px; padding: 18px 16px 16px; box-shadow: 0 18px 40px rgba(0,0,0,0.45); }
  .report-card[data-grade="S"] { --hi:#FFF7D1; --mid:#F5CE4E; --lo:#B8861B; --line:rgba(245,205,90,0.62); --line-soft:rgba(245,205,90,0.26); --sub:#AB9E80; --text2:#E8DDC2; --pill-bg:rgba(245,205,90,0.13); --pill-text:#FCF0CC; --pill-line:rgba(245,205,90,0.50); --track:rgba(245,205,90,0.16); --ink:#16130A; --bg1:#1A150A; --bg2:#0C0A06; --bg3:#020203; }
  .report-card[data-grade="A"] { --hi:#FBF1D6; --mid:#E4C990; --lo:#A98A4E; --line:rgba(214,196,146,0.52); --line-soft:rgba(214,196,146,0.22); --sub:#8DA3AB; --text2:#D3DEE2; --pill-bg:rgba(228,201,144,0.11); --pill-text:#F5EBD3; --pill-line:rgba(228,201,144,0.42); --track:rgba(228,201,144,0.16); --ink:#16130A; --bg1:#0D2A33; --bg2:#0A1B2E; --bg3:#050E18; }
  .report-card[data-grade="B"] { --hi:#FFFFFF; --mid:#DCE5F2; --lo:#8FA2BE; --line:rgba(190,206,230,0.50); --line-soft:rgba(190,206,230,0.22); --sub:#8E9FBC; --text2:#D6DFEF; --pill-bg:rgba(206,218,238,0.10); --pill-text:#EFF4FB; --pill-line:rgba(206,218,238,0.40); --track:rgba(206,218,238,0.16); --ink:#0D1526; --bg1:#12295C; --bg2:#0C1B40; --bg3:#060D22; }
  .report-card[data-grade="C"] { --hi:#FFE6D6; --mid:#E0A488; --lo:#9E604A; --line:rgba(220,155,128,0.50); --line-soft:rgba(220,155,128,0.22); --sub:#A89489; --text2:#E6D8D0; --pill-bg:rgba(224,164,136,0.12); --pill-text:#FBEAE0; --pill-line:rgba(224,164,136,0.42); --track:rgba(224,164,136,0.16); --ink:#1F110B; --bg1:#2E2522; --bg2:#1D1716; --bg3:#0C0A0A; }
  .report-card[data-grade="D"] { --hi:#F7FAFF; --mid:#C6D0DC; --lo:#7F8C9E; --line:rgba(175,190,206,0.45); --line-soft:rgba(175,190,206,0.20); --sub:#929BAA; --text2:#D9DFE7; --pill-bg:rgba(198,208,220,0.10); --pill-text:#EEF2F7; --pill-line:rgba(198,208,220,0.38); --track:rgba(198,208,220,0.15); --ink:#0B1018; --bg1:#232A35; --bg2:#161B23; --bg3:#0A0D12; }
  .rc-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }
  .rc-brand { padding-top: 4px; min-width: 0; font-size: 10.5px; font-weight: 800; letter-spacing: 0.7px; color: var(--sub); }
  .rc-seal { flex: 0 0 auto; width: 56px; height: 64px; }
  .rc-seal svg { display: block; width: 100%; height: 100%; }
  .seal-top { font-size: 9px; font-weight: 900; fill: var(--mid); letter-spacing: 1.2px; }
  .seal-letter { font-size: 35px; font-weight: 900; fill: var(--mid); }
  .rc-title { margin-top: 2px; font-size: 28px; font-weight: 900; letter-spacing: -0.5px; line-height: 1.25; color: var(--hi); }
  @supports ((-webkit-background-clip: text) or (background-clip: text)) {
    .rc-title { background: linear-gradient(90deg, var(--hi) 0%, var(--mid) 52%, var(--lo) 100%); -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; color: transparent; }
  }
  .rc-basis { margin-top: 6px; color: var(--sub); font-size: 12px; line-height: 1.5; }
  .rc-main { margin-top: 14px; display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 10px; }
  .rc-main-lbl { font-size: 13px; font-weight: 700; color: var(--text2); }
  .rc-main-num { font-size: 30px; font-weight: 900; letter-spacing: -0.5px; color: var(--hi); line-height: 1.15; }
  .rc-main-note { display: inline-block; font-size: 10.5px; font-weight: 800; color: var(--pill-text); background: var(--pill-bg); border: 1px solid var(--pill-line); border-radius: 999px; padding: 2px 8px; }
  .spectrum { margin-top: 14px; }
  .spectrum-head { display: flex; justify-content: space-between; color: var(--sub); font-size: 10.5px; font-weight: 700; }
  .spectrum-track { position: relative; height: 10px; margin-top: 6px; border-radius: 999px; background: var(--track); }
  .spectrum-track::before { content: ""; position: absolute; left: 0; top: 0; height: 100%; width: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--mid) 0%, rgba(125,167,217,0.55) 55%, rgba(100,116,139,0.25) 100%); opacity: 0.45; }
  .spectrum-pin { position: absolute; top: 50%; width: 18px; height: 18px; border-radius: 50%; background: #FFFFFF; border: 4px solid var(--bg2); transform: translate(-50%, -50%); box-shadow: 0 2px 8px rgba(0,0,0,0.5); left: 30%; }
  .spectrum-ticks { display: flex; justify-content: space-between; padding: 0 9%; margin-top: 6px; color: var(--sub); font-size: 10px; font-weight: 700; }
  .grade-scale { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 6px; margin-top: 14px; }
  .grade-scale span { display: flex; align-items: center; justify-content: center; height: 34px; border-radius: 10px; border: 1px solid var(--line-soft); color: var(--sub); font-size: 14px; font-weight: 800; }
  .grade-scale span.on { border-color: transparent; background: linear-gradient(135deg, var(--hi) 0%, var(--mid) 48%, var(--lo) 100%); color: var(--ink); }
  .rc-amounts { margin-top: 12px; padding: 12px 14px; border-radius: 14px; border: 1px solid rgba(56,189,248,0.26); background: rgba(56,189,248,0.06); }
  .amt-main { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
  .amt-main span { color: #93C5FD; font-size: 12px; font-weight: 800; }
  .amt-main strong { font-size: 24px; font-weight: 900; color: #F8FAFC; letter-spacing: -0.3px; white-space: nowrap; }
  .amt-row { display: flex; justify-content: space-between; gap: 8px; margin-top: 6px; font-size: 12.5px; }
  .amt-row span { color: #94A3B8; }
  .amt-row strong { color: #E2E8F0; font-weight: 800; text-align: right; }
  .amt-note { margin-top: 8px; color: #64748B; font-size: 10.5px; line-height: 1.5; }
  .toggle-amounts { display: block; width: 100%; margin-top: 12px; min-height: 42px; border-radius: 12px; border: 1px solid var(--line); background: rgba(255,255,255,0.04); color: var(--text2); font-family: inherit; font-size: 13px; font-weight: 800; cursor: pointer; }
  .rc-notice { margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--line-soft); color: var(--sub); font-size: 10.5px; line-height: 1.55; }
  .report-hook { margin-top: 10px; text-align: center; color: #E8CFA0; font-size: 12px; font-weight: 800; letter-spacing: -0.2px; }
  .share-row { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
  .share-row button { flex: 1 1 130px; min-height: 46px; border: none; border-radius: 12px; padding: 0 10px; font-family: inherit; font-weight: 900; font-size: 14px; cursor: pointer; }
  .btn-save { background: linear-gradient(135deg, #F8E8BC 0%, #E8CA7C 48%, #D0A651 100%); color: #16130A; }
  .btn-share { background: #1E3A5F; color: #E2E8F0; }
  .share-status { min-height: 18px; margin-top: 6px; color: #94A3B8; font-size: 12px; text-align: center; }
  .cta-net { display: grid; grid-template-columns: minmax(0, 1fr); gap: 8px; margin-top: 10px; }
  .cta-home { display: block; text-align: center; background: linear-gradient(135deg, #F8E8BC 0%, #E8CA7C 48%, #D0A651 100%); color: #16130A; font-size: 15.5px; font-weight: 900; text-decoration: none; padding: 15px 12px; border-radius: 14px; box-shadow: 0 6px 18px rgba(212,175,55,0.22); }
  .cta-yearend { display: block; text-align: center; border: 1px solid rgba(56,189,248,0.45); background: rgba(56,189,248,0.08); color: #7DD3FC; font-size: 14px; font-weight: 800; text-decoration: none; padding: 12px; border-radius: 14px; }
  .srcline { margin-top: 14px; color: #4F5E73; font-size: 10.5px; line-height: 1.65; }
  @media (max-width: 380px) {
    h1 { font-size: 27px; }
    .rc-title { font-size: 25px; }
    .rc-main-num { font-size: 27px; }
  }
</style>
</head>
<body>
<header class="topbar">
  <a class="brand" href="/">직노20퍼센트 <em>절세 레이더</em></a>
  <a class="btn-top" href="/year-end">연말정산 환급액 계산기</a>
</header>
<main class="wrap">
  <section class="hero">
    <span class="eyebrow">SALARY REPORT · 2024 공개 통계</span>
    <h1>월급 성적표<span class="gold">.</span></h1>
    <p class="lead">인증 없이 10초 · 연봉과 나이대만 고르면 또래 상위 %와 등급이 나와요. 이 월급으로 갈 수 있는 집과 절세까지 이어서 확인하고, 금액은 기본으로 숨겨 둬요.</p>
    <form id="salaryForm" novalidate>
      <label class="field-lbl" for="salaryInput">연봉</label>
      <div class="input-wrap">
        <input id="salaryInput" name="salary" type="text" inputmode="numeric" autocomplete="off" placeholder="예: 5000 (만원) 또는 50,000,000원" aria-describedby="salaryHint">
        <span class="unit" aria-hidden="true">만원</span>
      </div>
      <p class="hint" id="salaryHint">만원으로 적거나 원으로 적어도 돼요. 예: 5000 · 5천 · 1억</p>
      <div class="chips presets" role="group" aria-label="빠른 연봉 선택">__SALARY_PRESETS_HTML__</div>
      <span class="field-lbl second">나이대 <span class="opt">(선택 · 기본 전체)</span></span>
      <div class="chips" role="group" aria-label="나이대 선택">__SALARY_AGE_CHIPS_HTML__</div>
      <button type="submit" class="btn-primary" id="submitBtn">내 월급 성적표 보기 →</button>
      <p class="form-error" id="formError" hidden>연봉을 숫자로 입력해 주세요. (예: 5000)</p>
    </form>
    <p class="hero-foot">2024년 공개 통계(국세청 2024년 귀속 · 국가데이터처 2024년 12월)를 바탕으로 구간을 추정하며, 개인·업종별 실제 순위와 다를 수 있어요. 입력한 금액은 브라우저 안에서만 계산되고 저장·전송되지 않아요.</p>
  </section>

  <section class="report" id="reportSection" hidden aria-live="polite">
    <article class="report-card" id="reportCard" data-grade="B" data-amounts="off">
      <div class="rc-top">
        <div class="rc-brand">SALARY REPORT · 직노20퍼센트</div>
        <div class="rc-seal" aria-hidden="true">
          <svg viewBox="0 0 64 72" focusable="false">
            <polygon points="32,2 60,18 60,54 32,70 4,54 4,18" fill="#0B1322" stroke="var(--line)" stroke-width="2"></polygon>
            <text class="seal-top" x="32" y="24" text-anchor="middle">GRADE</text>
            <text class="seal-letter" id="gradeLetterSvg" x="32" y="56" text-anchor="middle">B</text>
          </svg>
        </div>
      </div>
      <div class="rc-title" id="gradeTitle">탄탄한 중상위</div>
      <div class="rc-basis" id="reportBasis">국세청 2024년 귀속 총급여 기준 · 전체 근로자 약 2,108만 명</div>
      <div class="rc-main">
        <span class="rc-main-lbl">또래 상위</span>
        <strong class="rc-main-num" id="topPctLabel">약 23%</strong>
        <span class="rc-main-note">구간 추정</span>
      </div>
      <div class="spectrum" aria-hidden="true">
        <div class="spectrum-head"><span>상위 0%</span><span>하위 100%</span></div>
        <div class="spectrum-track"><span class="spectrum-pin" id="spectrumPin" style="left: 23%"></span></div>
        <div class="spectrum-ticks"><span>10%</span><span>30%</span><span>50%</span><span>70%</span></div>
      </div>
      <div class="grade-scale" aria-hidden="true">
        <span data-g="S">S</span><span data-g="A">A</span><span data-g="B" class="on">B</span><span data-g="C">C</span><span data-g="D">D</span>
      </div>
      <div class="rc-amounts" id="amountsBox" hidden>
        <div class="amt-main"><span>월 실수령액 약</span><strong id="netMonthly">-</strong></div>
        <div class="amt-row"><span>월 세금·4대보험 합계</span><strong id="deductMonthly">-</strong></div>
        <div class="amt-row"><span>4대보험 / 소득세+지방세</span><strong id="deductBreakdown">-</strong></div>
        <div class="amt-row"><span>연봉 대비 공제 비율</span><strong id="deductRate">-</strong></div>
        <p class="amt-note">2026년 4대보험·근로소득세 기준 · 본인 1인·부양가족 없음(표준세액공제 반영) 추정 · 비과세 식대 제외</p>
      </div>
      <button type="button" class="toggle-amounts" id="amountsToggle" aria-pressed="false" aria-controls="amountsBox">금액 보기</button>
      <p class="rc-notice">__SALARY_NOTICE__</p>
    </article>

    <p class="report-hook">인증 없이 10초 · 내 월급으로 갈 수 있는 집과 절세까지</p>

    <div class="share-row">
      <button type="button" class="btn-save" id="saveBtn">이미지 저장</button>
      <button type="button" class="btn-share" id="shareBtn">공유하기</button>
    </div>
    <p class="share-status" id="shareStatus" role="status"></p>

    <nav class="cta-net" aria-label="이어서 보기">
      <a class="cta-home" id="aptCta" href="__SALARY_APT_DEFAULT_URL__" target="_blank" rel="noopener">이 월급으로 갈 수 있는 집 →</a>
      <a class="cta-yearend" id="yearEndCta" href="__SALARY_YEAREND_URL__">연말정산 환급액 확인 →</a>
    </nav>

    <p class="srcline">출처: 국세청 「근로소득 연말정산 신고 현황Ⅳ」·「근로소득 백분위(천분위) 자료」 2024년 귀속(2026.2 공개) · 국가데이터처 「2024년 임금근로일자리 소득(보수) 결과」 2026.2.23 발표(2024년 12월 기준). 전체는 국세청 총급여 기준(약 2,108만 명), 나이대는 국가데이터처 12월 월 보수를 연봉으로 환산해 비교했고 50대+는 50대(50~59세) 분포 기준입니다. 구간 사이 값은 선형 보간 추정입니다.</p>
  </section>
</main>
<canvas id="cardCanvas" width="1080" height="1350" hidden aria-hidden="true"></canvas>
<script src="/tax_calc.js"></script>
<script src="/salary_report.js"></script>
<script>window.SALARY_STATS = __SALARY_STATS_JSON__;</script>
<script>
(function () {
  if (window.SalaryReport) SalaryReport.init({ stats: window.SALARY_STATS, taxCalc: window.TaxCalc });
})();
</script>
</body>
</html>"""
    return (html
            .replace("__SALARY_PAGE_URL__", SALARY_PAGE_URL)
            .replace("__OG_IMAGE_URL__", OG_IMAGE_URL)
            .replace("__SALARY_PRESETS_HTML__", presets_html)
            .replace("__SALARY_AGE_CHIPS_HTML__", age_html)
            .replace("__SALARY_NOTICE__", escape(SALARY_NOTICE))
            .replace("__SALARY_APT_DEFAULT_URL__", escape(build_salary_apt_url(0), quote=True))
            .replace("__SALARY_YEAREND_URL__", escape(SALARY_YEAREND_URL, quote=True))
            .replace("__SALARY_STATS_JSON__", stats_json))


FEATURED_SALARIES = {3000, 4000, 5000, 6000, 7000, 8000, 10000, 15000}


def render_index_html(all_metrics):
    cards = "".join(
        f"""<a href="/salary/{m['salary']}" class="card{' featured' if m['salary'] in FEATURED_SALARIES else ''}" data-salary="{m['salary']}">
          <div class="c-top">총급여 {m['salary']:,}만원 · 공제율 {m['rate_label']}</div>
          <div class="c-nm">월 실수령 약 {m['net_monthly']:,}만원</div>
          <div class="c-sub">연금·IRP 최대 환급 <strong>{m['max_total_refund']}만원</strong></div>
        </a>"""
        for m in all_metrics
    )
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="naver-site-verification" content="c6daf7483255ba1e843bf6e4ba5913f22dae768d" />
<title>직장인 연봉별(3,000만~1.5억) 실수령액 &amp; 연말정산 절세 계산기 ({ISO_DATE[:4]})</title>
<meta name="description" content="연봉 3,000만원부터 1억 5,000만원까지 100만원 단위 121개 구간별 예상 월 실수령액과 연금저축·IRP·ISA 최대 환급금을 1초 만에 조회하세요.">
<link rel="canonical" href="{SITE_BASE_URL}/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="직노20퍼센트 절세 레이더">
<meta property="og:title" content="직장인 연봉별 실수령액 &amp; 연말정산 절세 계산기 | 직노20퍼센트">
<meta property="og:description" content="연봉 3,000만~1억 5,000만원 121개 구간별 예상 월 실수령액과 연금저축·IRP·ISA 최대 환급금을 바로 확인하세요.">
<meta property="og:url" content="{SITE_BASE_URL}/">
<meta property="og:image" content="{OG_IMAGE_URL}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="직장인 연봉별 실수령액 &amp; 연말정산 절세 계산기 | 직노20퍼센트">
<meta name="twitter:description" content="연봉 3,000만~1억 5,000만원 121개 구간별 예상 월 실수령액과 연금저축·IRP·ISA 최대 환급금을 바로 확인하세요.">
<meta name="twitter:image" content="{OG_IMAGE_URL}">
<meta name="theme-color" content="#0F172A">
<script type="application/ld+json">
{{"@context":"https://schema.org","@type":"WebSite","name":"직노20퍼센트 절세 레이더","url":"{SITE_BASE_URL}/","inLanguage":"ko-KR","description":"연봉별 실수령액과 연금저축·IRP·ISA 절세, 2026년 귀속 연말정산 환급액을 계산하는 무료 도구입니다."}}
</script>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html {{ -webkit-text-size-adjust: 100%; text-size-adjust: 100%; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Pretendard", "Malgun Gothic", sans-serif; background: #F1F5F9; color: #0F172A; line-height: 1.5; word-break: keep-all; overflow-wrap: anywhere; }}
  .header {{ background: #0F172A; color: #FFFFFF; padding: 36px 20px; text-align: center; }}
  .header h1 {{ font-size: 26px; font-weight: 900; margin-bottom: 8px; }}
  .header p {{ font-size: 14px; color: #94A3B8; margin-bottom: 20px; }}
  .brand {{ color: #FACC15; font-weight: 900; font-size: 13px; letter-spacing: 1px; margin-bottom: 10px; }}
  .cta-year {{ display: block; max-width: 480px; margin: 18px auto 0; background: #FACC15; color: #0F172A; font-weight: 900; padding: 15px 10px; border-radius: 12px; text-decoration: none; font-size: 16px; }}
  .cta-salary {{ display: block; max-width: 480px; margin: 10px auto 0; background: rgba(255,255,255,0.06); border: 1px solid rgba(214,196,146,0.50); color: #F8E8BC; font-weight: 800; padding: 11px 10px; border-radius: 12px; text-decoration: none; font-size: 14px; }}
  .jump-box {{ max-width: 480px; margin: 0 auto; display: flex; gap: 8px; }}
  .jump-box input {{ flex: 1 1 0; min-width: 0; padding: 14px 12px; border-radius: 12px; border: none; font-size: 16px; font-weight: 800; }}
  .jump-box button {{ flex: 0 0 auto; white-space: nowrap; background: #0284C7; color: #FFFFFF; border: none; border-radius: 12px; padding: 0 16px; font-weight: 800; font-size: 15px; cursor: pointer; }}
  .wrap {{ max-width: 960px; margin: 24px auto; padding: 0 16px 60px; }}
  .grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }}
  @media (min-width: 640px) {{ .grid {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }} }}
  .card {{ display: block; min-width: 0; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 14px; text-decoration: none; color: inherit; }}
  .card:hover {{ border-color: #0284C7; }}
  .c-top {{ font-size: 12px; color: #64748B; font-weight: 700; }}
  .c-nm {{ font-size: 16px; font-weight: 900; margin: 3px 0; }}
  .c-sub {{ font-size: 13px; color: #334155; }}
  .c-sub strong {{ color: #E11D48; white-space: nowrap; }}
  .card.hidden {{ display: none; }}
  .list-note {{ text-align: center; color: #64748B; font-size: 13px; font-weight: 700; margin-bottom: 14px; }}
  .basis-note {{ text-align: center; color: #94A3B8; font-size: 12px; line-height: 1.7; margin-top: 20px; }}
  .no-result {{ display: none; text-align: center; color: #64748B; font-size: 14px; font-weight: 700; padding: 28px 0; }}
  @media (max-width: 480px) {{
    .header {{ padding: 26px 14px; }}
    .header h1 {{ font-size: 22px; }}
    .header p {{ font-size: 13px; margin-bottom: 16px; }}
    .cta-year {{ font-size: 15px; padding: 14px 8px; }}
    .cta-salary {{ font-size: 13px; padding: 10px 8px; }}
    .jump-box input {{ padding: 12px 10px; font-size: 15px; }}
    .jump-box button {{ padding: 0 12px; font-size: 14px; }}
    .wrap {{ padding: 0 12px 48px; }}
    .grid {{ gap: 8px; }}
    .card {{ padding: 12px 10px; }}
    .c-top {{ font-size: 11.5px; }}
    .c-nm {{ font-size: 15px; }}
    .c-sub {{ font-size: 12.5px; }}
    .list-note {{ font-size: 12.5px; }}
    .basis-note {{ font-size: 11.5px; }}
  }}
{TIER_CTA_CSS}</style>
</head>
<body>
<div class="header">
  <div class="brand">직노20퍼센트 절세 레이더</div>
  <h1>직장인 연봉별 실수령 · 절세 시뮬레이터</h1>
  <p>{NOW_STR} 세법 기준 · 연봉 3,000만~1억 5,000만원 121개 구간 정밀 분석</p>
  <div class="jump-box">
    <input type="number" id="salInput" placeholder="내 연봉 검색 (예: 6500)" min="3000" max="15000" step="100" inputmode="numeric" oninput="filterCards()">
    <button onclick="goSal()">바로 조회</button>
  </div>
  <a class="cta-year" href="/year-end">2026년 귀속 연말정산 환급 계산기 →</a>
  <a class="cta-salary" href="/salary.html">내 월급 성적표 보기 →</a>
</div>
<div class="wrap">
{render_tier_cta(0, TIER_TITLE_TYPED)}
  <p class="list-note" id="listNote">대표 연봉만 먼저 보여드려요. 위에서 연봉을 검색하면 전체 121개 구간이 나와요.</p>
  <div class="grid" id="salaryGrid">{cards}</div>
  <p class="no-result" id="noResult">해당 연봉 구간이 없어요. 3,000만~1억 5,000만원 사이로 입력해 보세요.</p>
  <p class="basis-note">월 실수령액은 본인 1인·부양가족 없음(표준세액공제 반영) 기준 추정이며, 비과세 식대 등은 총급여에 포함하지 않습니다. 4대보험은 2026년 근로자 요율(국민연금 4.75%·건강보험 3.595%·장기요양 13.14%·고용보험 0.9%)을 적용했습니다.</p>
</div>
<script src="/tier_cta.js"></script>
<script>
function filterCards() {{
  const q = document.getElementById("salInput").value.trim();
  const cards = document.querySelectorAll("#salaryGrid .card");
  let shown = 0;
  cards.forEach(function (card) {{
    const sal = card.getAttribute("data-salary");
    const show = q === "" ? card.classList.contains("featured") : sal.indexOf(q) === 0;
    card.classList.toggle("hidden", !show);
    if (show) shown++;
  }});
  document.getElementById("noResult").style.display = shown === 0 ? "block" : "none";
  document.getElementById("listNote").textContent = q === ""
    ? "대표 연봉만 먼저 보여드려요. 위에서 연봉을 검색하면 전체 121개 구간이 나와요."
    : "검색 결과 " + shown + "개 구간이에요. 검색어를 지우면 대표 연봉으로 돌아가요.";
  if (window.TierCta) {{
    const cta = document.getElementById("tierCta");
    if (cta) TierCta.update(cta, q);
  }}
}}
filterCards();
function goSal() {{
  let v = parseInt(document.getElementById("salInput").value, 10) || 6000;
  v = Math.min(15000, Math.max(3000, Math.round(v / 100) * 100));
  location.href = "/salary/" + v;
}}
</script>
</body>
</html>"""

def main():
    if os.path.exists("dist"):
        shutil.rmtree("dist")
    os.makedirs("dist/salary", exist_ok=True)

    salaries = list(range(3000, 15001, 100))
    all_metrics = [calc_salary_metrics(s) for s in salaries]

    sitemap_urls = [f"{SITE_BASE_URL}/", f"{SITE_BASE_URL}/year-end", SALARY_CANONICAL_URL]
    for m in all_metrics:
        s = m["salary"]
        with open(f"dist/salary/{s}.html", "w", encoding="utf-8") as f:
            f.write(render_detail_html(m))
        sitemap_urls.append(f"{SITE_BASE_URL}/salary/{s}")

    with open("dist/index.html", "w", encoding="utf-8") as f:
        f.write(render_index_html(all_metrics))

    with open("dist/year-end.html", "w", encoding="utf-8") as f:
        f.write(render_year_end_html())
    with open("dist/salary.html", "w", encoding="utf-8") as f:
        f.write(render_salary_html())
    shutil.copyfile("tier_cta.js", "dist/tier_cta.js")
    shutil.copyfile("tax_calc.js", "dist/tax_calc.js")
    shutil.copyfile("salary_report.js", "dist/salary_report.js")
    shutil.copyfile("pdf_parse.js", "dist/pdf_parse.js")
    shutil.copyfile("result_card.js", "dist/result_card.js")
    if os.path.exists("og-image.png"):
        shutil.copyfile("og-image.png", "dist/og-image.png")

    sitemap_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for u in sitemap_urls:
        sitemap_xml += f"  <url><loc>{u}</loc><lastmod>{ISO_DATE}</lastmod><changefreq>monthly</changefreq></url>\n"
    sitemap_xml += "</urlset>\n"
    with open("dist/sitemap.xml", "w", encoding="utf-8") as f:
        f.write(sitemap_xml)

    with open("dist/robots.txt", "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {SITE_BASE_URL}/sitemap.xml\n")

    with open("dist/google894f2b1e5c838284.html", "w", encoding="utf-8") as f:
        f.write("google-site-verification: google894f2b1e5c838284.html\n")

    with open("dist/naver4b1860815591ab3a32e2aa5e15312d22.html", "w", encoding="utf-8") as f:
        f.write("naver-site-verification: naver4b1860815591ab3a32e2aa5e15312d22.html\n")

    print(f"빌드 완료! 총 {len(all_metrics) + 1}개 HTML 페이지 + sitemap.xml 생성됨.")

if __name__ == "__main__":
    main()
