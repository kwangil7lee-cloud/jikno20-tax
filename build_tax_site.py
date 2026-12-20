import os
import json
import shutil
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
NOW_STR = datetime.now(KST).strftime("%Y.%m.%d")
ISO_DATE = datetime.now(KST).strftime("%Y-%m-%d")

# Cloudflare Pages 배포 후 실제 도메인으로 동기화할 기본 URL
SITE_BASE_URL = "https://jikno20-tax.pages.dev"
TELEGRAM_URL = "https://t.me/jikno20_radar"
KAKAO_URL = "https://open.kakao.com/o/s86f7dZi"

def calc_salary_metrics(salary_man):
    """연봉(만원) 기준 근사 실수령액 및 연금저축/IRP 세액공제 계산"""
    # 세액공제율: 총급여 5,500만원 이하 16.5%, 초과 13.2% (지방소득세 포함)
    credit_rate = 0.165 if salary_man <= 5500 else 0.132
    rate_label = "16.5%" if salary_man <= 5500 else "13.2%"

    # 연금저축 최대 600만원, IRP 합산 최대 900만원 한도 기준 최대 환급액
    max_pension_refund = round(600 * credit_rate, 1)
    max_total_refund = round(900 * credit_rate, 1)
    isa_bonus_refund = round(300 * 0.10, 1)  # ISA 만기 연금전환 10% (최대 300만원)

    # 간이 월 실수령액 추정 (4대보험 + 근로소득세 근사치)
    if salary_man <= 3000:
        eff_tax = 0.115
    elif salary_man <= 5000:
        eff_tax = 0.145
    elif salary_man <= 8000:
        eff_tax = 0.185
    elif salary_man <= 11000:
        eff_tax = 0.225
    else:
        eff_tax = 0.265

    net_annual = round(salary_man * (1 - eff_tax))
    net_monthly = round(net_annual / 12)

    return {
        "salary": salary_man,
        "credit_rate": credit_rate,
        "rate_label": rate_label,
        "max_pension_refund": max_pension_refund,
        "max_total_refund": max_total_refund,
        "isa_bonus_refund": isa_bonus_refund,
        "net_monthly": net_monthly,
    }

def render_detail_html(m):
    s = m["salary"]
    title = f"연봉 {s:,}만원 실수령액 · 연말정산 연금저축·IRP·ISA 절세 계산기 ({ISO_DATE[:4]} 최신)"
    desc = (
        f"연봉 {s:,}만원 직장인 예상 월 실수령액 약 {m['net_monthly']:,}만원. "
        f"세액공제율 {m['rate_label']} 적용 시 연금저축·IRP 최대 환급금 {m['max_total_refund']}만원 계산 결과 확인."
    )

    # 주변 연봉 구간 내부 링크 (±500만원 단위 6개)
    peers = [x for x in range(max(3000, s - 300), min(15000, s + 300) + 1, 100) if x != s][:6]
    peer_links = "".join(
        f'<a href="/salary/{p}.html" class="peer-card">연봉 {p:,}만원<br><span>최대 환급 {round(900 * (0.165 if p <= 5500 else 0.132), 1)}만원</span></a>'
        for p in peers
    )

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{SITE_BASE_URL}/salary/{s}.html">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Pretendard", "Malgun Gothic", sans-serif; background: #F1F5F9; color: #0F172A; line-height: 1.5; }}
  .topbar {{ background: #0F172A; color: #F8FAFC; padding: 14px 20px; display: flex; justify-content: space-between; align-items: center; }}
  .topbar a {{ color: #F8FAFC; text-decoration: none; font-weight: 800; font-size: 16px; }}
  .topbar .btn-top {{ background: #0284C7; padding: 6px 12px; border-radius: 8px; font-size: 13px; }}
  .wrap {{ max-width: 820px; margin: 24px auto; padding: 0 16px 60px; }}
  .breadcrumb {{ font-size: 13px; color: #64748B; margin-bottom: 12px; }}
  .breadcrumb a {{ color: #475569; text-decoration: none; }}
  .hero {{ background: #FFFFFF; border-radius: 16px; padding: 24px; box-shadow: 0 2px 10px rgba(15,23,42,0.05); margin-bottom: 18px; }}
  .badge {{ display: inline-block; background: #ECFDF5; color: #047857; font-weight: 800; font-size: 12px; padding: 4px 10px; border-radius: 6px; margin-bottom: 8px; }}
  h1 {{ font-size: 25px; font-weight: 900; letter-spacing: -0.5px; margin-bottom: 6px; }}
  .meta {{ font-size: 14px; color: #64748B; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; margin-top: 20px; }}
  @media (min-width: 640px) {{ .kpi-grid {{ grid-template-columns: repeat(4, 1fr); }} }}
  .kpi {{ background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 12px; padding: 14px; }}
  .kpi-lbl {{ font-size: 12px; color: #64748B; font-weight: 700; }}
  .kpi-val {{ font-size: 20px; font-weight: 900; color: #0F172A; margin-top: 4px; }}
  .kpi-sub {{ font-size: 12px; color: #475569; margin-top: 2px; }}
  .accent {{ color: #E11D48; }}
  .blue {{ color: #0284C7; }}
  .box {{ background: #FFFFFF; border-radius: 16px; padding: 24px; box-shadow: 0 2px 10px rgba(15,23,42,0.05); margin-bottom: 18px; }}
  h2 {{ font-size: 18px; font-weight: 800; margin-bottom: 14px; }}
  .calc-grid {{ display: grid; grid-template-columns: 1fr; gap: 12px; }}
  @media (min-width: 640px) {{ .calc-grid {{ grid-template-columns: repeat(3, 1fr); }} }}
  .field label {{ display: block; font-size: 12px; font-weight: 700; color: #475569; margin-bottom: 4px; }}
  .field input {{ width: 100%; padding: 10px 12px; border: 1px solid #CBD5E1; border-radius: 8px; font-size: 15px; font-weight: 700; }}
  .calc-res {{ background: #0F172A; color: #F8FAFC; border-radius: 12px; padding: 16px; margin-top: 14px; display: flex; justify-content: space-around; text-align: center; }}
  .calc-res div span {{ display: block; font-size: 12px; color: #94A3B8; }}
  .calc-res div strong {{ font-size: 20px; color: #38BDF8; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
  th {{ background: #F8FAFC; text-align: left; padding: 10px; border-bottom: 2px solid #E2E8F0; color: #475569; }}
  td {{ padding: 10px; border-bottom: 1px solid #F1F5F9; }}
  .cta-banner {{ background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%); color: #FFFFFF; border-radius: 16px; padding: 24px; text-align: center; margin-bottom: 18px; }}
  .cta-banner h3 {{ font-size: 19px; font-weight: 800; margin-bottom: 8px; }}
  .cta-banner p {{ font-size: 14px; color: #CBD5E1; margin-bottom: 16px; }}
  .cta-btns {{ display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; }}
  .cta-btn {{ display: inline-block; background: #0284C7; color: #FFFFFF; font-weight: 800; font-size: 14px; padding: 11px 20px; border-radius: 10px; text-decoration: none; }}
  .cta-btn.gold {{ background: #FACC15; color: #0F172A; }}
  .peer-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }}
  @media (min-width: 640px) {{ .peer-grid {{ grid-template-columns: repeat(3, 1fr); }} }}
  .peer-card {{ display: block; background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 12px; text-decoration: none; color: inherit; font-weight: 800; font-size: 14px; }}
  .peer-card:hover {{ border-color: #0284C7; }}
  .peer-card span {{ font-size: 12px; color: #0284C7; font-weight: 700; }}
</style>
</head>
<body>
<div class="topbar">
  <a href="/">💰 직노20퍼센트 연봉·절세 계산기</a>
  <a href="{TELEGRAM_URL}" target="_blank" class="btn-top">📲 무료 재테크 리포트</a>
</div>
<div class="wrap">
  <div class="breadcrumb"><a href="/">홈</a> &gt; 연봉별 절세 시뮬레이션 &gt; 연봉 {s:,}만원</div>

  <div class="hero">
    <span class="badge">총급여 {s:,}만원 구간 · 세액공제율 {m['rate_label']} 적용</span>
    <h1>연봉 {s:,}만원 연말정산 · ISA·연금·IRP 절세 리포트</h1>
    <div class="meta">적용 기준: 총급여 5,500만원 {'이하(16.5% 우대 공제)' if s <= 5500 else '초과(13.2% 기본 공제)'} · {NOW_STR} 세법 기준</div>

    <div class="kpi-grid">
      <div class="kpi">
        <div class="kpi-lbl">예상 월 실수령액</div>
        <div class="kpi-val">약 {m['net_monthly']:,}만</div>
        <div class="kpi-sub">4대보험·소득세 차감 후</div>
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
        <div class="kpi-sub">3,000만원 전환 시 10%</div>
      </div>
    </div>
  </div>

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
    <div class="calc-res">
      <div><span>세액공제 인정 합계</span><strong id="outBase">-</strong></div>
      <div><span>올해 돌려받는 환급금</span><strong id="outRefund">-</strong></div>
      <div><span>확정 절세 수익률</span><strong id="outYield">-</strong></div>
    </div>
  </div>

  <div class="box">
    <h2>📊 연봉 {s:,}만원 직장인 최적 절세 계좌 배분 가이드</h2>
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

  <div class="cta-banner">
    <h3>🚀 퇴근 후 야근 없이 월 3만 원 무인 자동화 &amp; 재테크 파이프라인</h3>
    <p>대기업 17년차 실무자의 AI 자동화 바이블(코드·템플릿 팩)과 매일 아침 증시·부동산 자동 브리핑을 받아보세요.</p>
    <div class="cta-btns">
      <a href="{TELEGRAM_URL}" target="_blank" class="cta-btn">📲 매일 아침 무료 리포트 (텔레그램)</a>
      <a href="{KAKAO_URL}" target="_blank" class="cta-btn gold">📘 AI 자동화 바이블·코드팩 문의</a>
    </div>
  </div>

  <div class="box">
    <h2>🔍 인접 연봉 구간 환급금 비교</h2>
    <div class="peer-grid">{peer_links}</div>
  </div>
</div>

<script>
const RATE = {m['credit_rate']};
function calcTax() {{
  const pen = Math.min(600, Math.max(0, parseFloat(document.getElementById("inPen").value) || 0));
  const irp = Math.max(0, parseFloat(document.getElementById("inIrp").value) || 0);
  const isa = Math.max(0, parseFloat(document.getElementById("inIsa").value) || 0);
  const base = Math.min(900, pen + irp);
  const isaCredit = Math.min(300, isa * 0.10);
  const refund = (base * RATE) + isaCredit;
  const totalIn = pen + irp + isa;
  const yld = totalIn > 0 ? ((refund / totalIn) * 100).toFixed(1) : "0.0";
  document.getElementById("outBase").innerText = base.toLocaleString() + "만원";
  document.getElementById("outRefund").innerText = refund.toFixed(1) + "만원";
  document.getElementById("outYield").innerText = "+" + yld + "%";
}}
calcTax();
</script>
</body>
</html>"""

def render_year_end_html():
    return """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>2026년 귀속 연말정산 환급 계산기 | 직노20퍼센트 절세 레이더</title>
<meta name="description" content="총급여와 카드·의료비·연금저축·IRP·월세 조건을 넣으면 2026년 귀속 연말정산 예상 환급액과 항목별 공제, 남은 한도를 바로 계산합니다.">
<link rel="canonical" href="https://jikno20-tax.pages.dev/year-end.html">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Pretendard", "Malgun Gothic", sans-serif; background: #0B1220; color: #F8FAFC; line-height: 1.5; }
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
  .hint { color: #94A3B8; font-size: 13px; margin-bottom: 14px; }
  .grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
  @media (min-width: 640px) { .grid { grid-template-columns: repeat(3, 1fr); } }
  .field label { display: block; font-size: 12px; font-weight: 700; color: #CBD5E1; margin-bottom: 5px; min-height: 32px; }
  .field input { width: 100%; padding: 12px; border: 1px solid #334155; border-radius: 12px; background: #0B1220; color: #F8FAFC; font-size: 16px; font-weight: 800; }
  .field input:focus { outline: 2px solid #38BDF8; border-color: #38BDF8; }
  .result { background: linear-gradient(135deg, #0F172A, #12325B); border: 1px solid #2563EB; border-radius: 18px; padding: 22px; margin-bottom: 16px; text-align: center; }
  .result .lbl { color: #93C5FD; font-size: 13px; font-weight: 800; }
  .result .big { font-size: 36px; font-weight: 900; color: #FACC15; margin: 6px 0; }
  .result .row { display: flex; justify-content: space-around; gap: 10px; margin-top: 14px; flex-wrap: wrap; }
  .result .row div span { display: block; color: #94A3B8; font-size: 12px; }
  .result .row div strong { font-size: 17px; }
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
  .share-row { display: flex; gap: 10px; margin-top: 14px; }
  .share-row button { flex: 1; border: none; border-radius: 12px; padding: 14px; font-weight: 900; font-size: 15px; cursor: pointer; }
  .share-row .btn-share { background: #FACC15; color: #0F172A; }
  .share-row .btn-download { background: #0284C7; color: #fff; }
  #shareStatus { color: #CBD5E1; font-size: 13px; margin-top: 10px; min-height: 20px; }
  .apt-link { display: block; background: linear-gradient(135deg, #0F172A, #12325B); border: 1px solid #2563EB; border-radius: 18px; padding: 20px; margin-bottom: 16px; text-decoration: none; }
  .apt-link strong { color: #FACC15; font-size: 17px; font-weight: 900; display: block; }
  .apt-link span { color: #CBD5E1; font-size: 13.5px; display: block; margin-top: 5px; line-height: 1.6; }
</style>
</head>
<body>
<div class="topbar">
  <a class="brand" href="/">직노<em>20퍼센트</em> 절세 레이더</a>
  <a class="btn-top" href="https://t.me/jikno20_radar" target="_blank">📲 무료 리포트</a>
</div>
<div class="wrap">
  <span class="pill">2026년 귀속 · 2027년 초 정산 기준</span>
  <h1>연말정산, <span class="gold">얼마 돌려받을까?</span></h1>
  <p class="sub">내 조건을 넣으면 예상 환급·추징과 항목별 공제, 남은 한도까지 바로 보여드립니다. 금액 단위는 만원입니다.</p>

  <div class="upload">
    <label for="pdfFile">📄 연말정산간소화 PDF 올려서 자동 채우기</label>
    <input type="file" id="pdfFile" accept="application/pdf,.pdf">
    <p class="privacy">🔒 PDF는 서버로 전송되지 않고 이 브라우저 안에서만 읽습니다. 개인정보가 밖으로 나가지 않습니다.</p>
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
    <p class="ref-note">⚠ 참고용 추정 결과입니다. 100% 정확한 금액이 아니니 실제 연말정산 결과와 다를 수 있습니다. 최종 금액은 국세청 간소화 자료와 회사 정산 결과로 확인하세요.</p>
    <div class="share-row">
      <button type="button" class="btn-share" id="shareCardBtn">📤 결과 카드 공유</button>
      <button type="button" class="btn-download" id="downloadCardBtn">🖼️ 이미지 다운로드</button>
    </div>
    <p id="shareStatus"></p>
  </div>

  <a class="apt-link" href="https://apt-radar-5gh.pages.dev/?utm_source=tax" target="_blank" rel="noopener">
    <strong>🏠 환급액으로 내 돈 최대치 집 보기 →</strong>
    <span>직노20퍼센트 아파트 레이더에서 내 현금·연소득으로 갈 수 있는 최대 좋은 곳과 월급으로 버틸 수 있는 집을 확인하세요. 무료·무로그인, 매일 08:30 업데이트.</span>
  </a>

  <div class="card">
    <h2><span class="num">1.</span> 기본 조건</h2>
    <p class="hint">총급여는 비과세(식대 등)를 뺀 연간 급여입니다. 부양가족은 본인을 뺀 기본공제 대상자 수입니다.</p>
    <div class="grid">
      <div class="field"><label>총급여 (만원)</label><input type="number" id="salary" value="6000" min="0" inputmode="numeric"></div>
      <div class="field"><label>부양가족 수 (본인 제외)</label><input type="number" id="dependents" value="1" min="0" max="10" inputmode="numeric"></div>
      <div class="field"><label>기본공제 대상 자녀 수</label><input type="number" id="children" value="1" min="0" max="10" inputmode="numeric"></div>
      <div class="field"><label>그중 9세 이상 자녀 수</label><input type="number" id="children9" value="0" min="0" max="10" inputmode="numeric"></div>
      <div class="field"><label>기납부 소득세 (만원, 비우면 추정)</label><input type="number" id="prepaidInput" placeholder="자동 추정" min="0" inputmode="numeric"></div>
    </div>
  </div>

  <div class="card">
    <h2><span class="num">2.</span> 카드 사용액 (연간, 중복 없이 나눠 입력)</h2>
    <p class="hint">총급여 25%를 넘는 금액부터 공제됩니다. 신용카드 15%, 체크카드·현금영수증 30%, 전통시장·대중교통 40%, 도서·공연 등은 총급여 7,000만원 이하만 30%입니다.</p>
    <div class="grid">
      <div class="field"><label>신용카드</label><input type="number" id="creditCard" value="1800" min="0" inputmode="numeric"></div>
      <div class="field"><label>체크카드·현금영수증</label><input type="number" id="debitCash" value="600" min="0" inputmode="numeric"></div>
      <div class="field"><label>전통시장·대중교통</label><input type="number" id="marketTransit" value="150" min="0" inputmode="numeric"></div>
      <div class="field"><label>도서·공연·영화 등</label><input type="number" id="culture" value="50" min="0" inputmode="numeric"></div>
    </div>
  </div>

  <div class="card">
    <h2><span class="num">3.</span> 세액공제 항목</h2>
    <p class="hint">교육비는 한도 내 인정액(취학전·초중고 1명당 300만원, 대학생 900만원), 기부금은 인정 기부금을 넣어주세요. 월세는 무주택 세대주 등 요건을 갖춘 경우만 입력하세요.</p>
    <div class="grid">
      <div class="field"><label>연금저축 납입액 (연 600만 한도)</label><input type="number" id="pension" value="600" min="0" inputmode="numeric"></div>
      <div class="field"><label>IRP 납입액 (합산 900만 한도)</label><input type="number" id="irp" value="0" min="0" inputmode="numeric"></div>
      <div class="field"><label>의료비 (실손 보전 제외)</label><input type="number" id="medical" value="250" min="0" inputmode="numeric"></div>
      <div class="field"><label>교육비 인정액</label><input type="number" id="education" value="0" min="0" inputmode="numeric"></div>
      <div class="field"><label>보장성보험료 (연 100만 한도)</label><input type="number" id="insurance" value="100" min="0" inputmode="numeric"></div>
      <div class="field"><label>월세 연간 지급액 (연 1,000만 한도)</label><input type="number" id="rent" value="0" min="0" inputmode="numeric"></div>
      <div class="field"><label>기부금 인정액</label><input type="number" id="donation" value="50" min="0" inputmode="numeric"></div>
      <div class="field"><label>주택청약 납입액 (연 300만 한도)</label><input type="number" id="cheongyak" value="240" min="0" inputmode="numeric"></div>
    </div>
  </div>

  <div class="card">
    <h2>항목별 공제 내역</h2>
    <table id="breakdown"></table>
  </div>

  <div class="card">
    <h2>💡 남은 한도 · 지금 하면 얼마 절세?</h2>
    <div id="actions"></div>
  </div>

  <p class="disclaimer">
    이 계산기는 2026년 귀속 기준 추정 계산이며, 참고용으로만 활용해 주세요. 100% 정확한 금액이 아닙니다. 4대보험 본인부담과 기납부세액은 요율로 추정한 값이라 실제 급여명세서·원천징수영수증과 다를 수 있고,
    주택자금·장기주택저당차입금, 중소기업 취업자 감면, 출산·입양 공제 등은 포함하지 않았습니다. 실제 공제는 국세청 연말정산간소화 자료와 회사 정산 결과를 기준으로 확인하세요.<br>
    근거: 소득세법 제47조·제50조·제55조·제59조·제59조의2·제59조의3·제59조의4, 조세특례제한법 제87조·제95조의2·제126조의2,
    <a href="https://www.nts.go.kr" target="_blank">국세청 연말정산 안내</a>. 월세 한도는 2026년 지급분 연 1,000만원이며 1,400만원은 2027년 지급분부터입니다.
    입력값은 브라우저 안에서만 계산되고 저장·전송되지 않습니다.
  </p>
  <div class="links">
    <a href="/">연봉별 실수령액 표 보기</a>
    <a href="https://apt-radar-5gh.pages.dev/?utm_source=tax" target="_blank" rel="noopener">🏠 아파트 레이더에서 내 돈 최대치 집 보기</a>
    <a class="gold" href="https://t.me/jikno20_radar" target="_blank">📲 매일 무료 재테크 리포트</a>
  </div>
</div>
<script src="/tax_calc.js"></script>
<script src="/pdf_parse.js"></script>
<script src="/result_card.js"></script>
<script>
const ids = ["salary","dependents","children","children9","creditCard","debitCash","marketTransit","culture","pension","irp","medical","education","insurance","rent","donation","cheongyak"];
const fmt = (v) => (Math.round(v * 10) / 10).toLocaleString("ko-KR") + "만원";
function readInput() {
  const o = {};
  for (const id of ids) o[id] = parseFloat(document.getElementById(id).value) || 0;
  const pre = document.getElementById("prepaidInput").value;
  o.prepaid = pre === "" ? null : parseFloat(pre) || 0;
  return o;
}
function render() {
  const r = TaxCalc.calculate(readInput());
  const refund = r.refund;
  document.getElementById("refundLabel").textContent = refund >= 0 ? "예상 환급액 (지방소득세 포함)" : "예상 추가 납부액 (지방소득세 포함)";
  document.getElementById("refundBig").textContent = fmt(Math.abs(refund));
  document.getElementById("finalTax").textContent = fmt(r.finalTax + r.localTax);
  document.getElementById("prepaid").textContent = fmt(r.prepaid * 1.1);
  document.getElementById("taxBase").textContent = fmt(r.taxBase);
  document.getElementById("marginal").textContent = Math.round(r.marginalRate * 100) + "%";
  const rows = [
    ["근로소득공제", r.earnedDeduction, "총급여 구간별 자동 공제"],
    ["인적공제 (기본공제)", r.personalDeduction, "1명당 150만원"],
    ["4대보험 본인부담 (추정)", r.social.total, "국민연금·건강·장기요양·고용"],
    ["신용카드 등 소득공제", r.card.deduction, "기본한도 " + fmt(r.card.basicLimit) + " + 추가한도 " + fmt(r.card.additionalLimit) + ", 남은 한도 " + fmt(r.card.remainingLimit)],
    ["주택청약 소득공제", r.cheongyakDeduction, "납입액 300만원 한도의 40%"],
    ["산출세액", r.calculatedTax, "과세표준 " + fmt(r.taxBase)],
    ["근로소득세액공제", -r.earnedCredit, ""],
    ["자녀세액공제", -r.childCredit, "9세 이상 자녀 기준"],
    ["연금계좌 세액공제", -r.pensionCredit, "인정액 " + fmt(r.pensionBase) + " × " + Math.round(r.pensionRate * 100) + "%, 남은 한도 " + fmt(r.pensionRemaining)],
    ["특별세액공제/표준세액공제", -r.specialOrStandard, "보험 " + fmt(r.insuranceCredit) + " · 의료 " + fmt(r.medicalCredit) + " · 교육 " + fmt(r.educationCredit) + " · 기부 " + fmt(r.donationCredit)],
    ["월세 세액공제", -r.rentCredit, r.rentEligible ? "공제율 " + Math.round(r.rentRate * 100) + "%, 한도 1,000만원" : "총급여 8,000만원 초과는 대상 아님"],
    ["결정세액 (소득세)", r.finalTax, "지방소득세 " + fmt(r.localTax) + " 별도"],
  ];
  document.getElementById("breakdown").innerHTML = rows.map(([name, value, note]) =>
    "<tr><td>" + name + (note ? "<span class='note'>" + note + "</span>" : "") + "</td><td>" + fmt(value) + "</td></tr>"
  ).join("");
  document.getElementById("actions").innerHTML = r.actions.length
    ? r.actions.map(a => "<div class='action'><strong>" + a.label + (a.saving > 0 ? " → 약 " + fmt(a.saving) + " 절세" : "") + "</strong><p>" + a.note + "</p></div>").join("")
    : "<p class='hint'>주요 한도를 모두 채웠습니다.</p>";
}
for (const id of [...ids, "prepaidInput"]) document.getElementById(id).addEventListener("input", render);
const FIELD_LABELS = { salary: "총급여", creditCard: "신용카드", debitCash: "체크카드·현금영수증", marketTransit: "전통시장·대중교통", culture: "도서·공연 등", medical: "의료비", insurance: "보장성보험료", pension: "연금저축", irp: "IRP", education: "교육비", donation: "기부금", rent: "월세", cheongyak: "주택청약" };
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
      text += content.items.map(item => item.str).join(" ") + "\\n";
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
      ? "✅ 읽은 항목: " + matched.map(f => FIELD_LABELS[f] + " " + fmt(values[f])).join(", ")
        + (missing.length ? "<br>✏️ 못 읽은 항목은 직접 입력해 주세요: " + missing.join(", ") : "")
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

render();
</script>
</body>
</html>"""


FEATURED_SALARIES = {3000, 4000, 5000, 6000, 7000, 8000, 10000, 15000}


def render_index_html(all_metrics):
    cards = "".join(
        f"""<a href="/salary/{m['salary']}.html" class="card{' featured' if m['salary'] in FEATURED_SALARIES else ''}" data-salary="{m['salary']}">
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
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Pretendard", "Malgun Gothic", sans-serif; background: #F1F5F9; color: #0F172A; line-height: 1.5; }}
  .header {{ background: #0F172A; color: #FFFFFF; padding: 36px 20px; text-align: center; }}
  .header h1 {{ font-size: 26px; font-weight: 900; margin-bottom: 8px; }}
  .header p {{ font-size: 14px; color: #94A3B8; margin-bottom: 20px; }}
  .brand {{ color: #FACC15; font-weight: 900; font-size: 13px; letter-spacing: 1px; margin-bottom: 10px; }}
  .cta-year {{ display: block; max-width: 480px; margin: 18px auto 0; background: #FACC15; color: #0F172A; font-weight: 900; padding: 15px; border-radius: 12px; text-decoration: none; font-size: 16px; }}
  .jump-box {{ max-width: 480px; margin: 0 auto; display: flex; gap: 8px; }}
  .jump-box input {{ flex: 1; padding: 14px 16px; border-radius: 12px; border: none; font-size: 16px; font-weight: 800; }}
  .jump-box button {{ background: #0284C7; color: #FFFFFF; border: none; border-radius: 12px; padding: 0 20px; font-weight: 800; font-size: 15px; cursor: pointer; }}
  .wrap {{ max-width: 960px; margin: 24px auto; padding: 0 16px 60px; }}
  .grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }}
  @media (min-width: 640px) {{ .grid {{ grid-template-columns: repeat(3, 1fr); }} }}
  .card {{ display: block; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 14px; text-decoration: none; color: inherit; }}
  .card:hover {{ border-color: #0284C7; }}
  .c-top {{ font-size: 12px; color: #64748B; font-weight: 700; }}
  .c-nm {{ font-size: 16px; font-weight: 900; margin: 3px 0; }}
  .c-sub {{ font-size: 13px; color: #334155; }}
  .c-sub strong {{ color: #E11D48; }}
  .card.hidden {{ display: none; }}
  .list-note {{ text-align: center; color: #64748B; font-size: 13px; font-weight: 700; margin-bottom: 14px; }}
  .no-result {{ display: none; text-align: center; color: #64748B; font-size: 14px; font-weight: 700; padding: 28px 0; }}
</style>
</head>
<body>
<div class="header">
  <div class="brand">직노20퍼센트 절세 레이더</div>
  <h1>💰 직장인 연봉별 실수령 · 절세 시뮬레이터</h1>
  <p>{NOW_STR} 세법 기준 · 연봉 3,000만~1억 5,000만원 121개 구간 정밀 분석</p>
  <div class="jump-box">
    <input type="number" id="salInput" placeholder="내 연봉 검색 (예: 6500)" min="3000" max="15000" step="100" inputmode="numeric" oninput="filterCards()">
    <button onclick="goSal()">바로 조회</button>
  </div>
  <a class="cta-year" href="/year-end.html">🧮 2026년 귀속 연말정산 환급 계산기 →</a>
</div>
<div class="wrap">
  <p class="list-note" id="listNote">대표 연봉만 먼저 보여드려요. 위에서 연봉을 검색하면 전체 121개 구간이 나와요.</p>
  <div class="grid" id="salaryGrid">{cards}</div>
  <p class="no-result" id="noResult">해당 연봉 구간이 없어요. 3,000만~1억 5,000만원 사이로 입력해 보세요.</p>
</div>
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
}}
filterCards();
function goSal() {{
  let v = parseInt(document.getElementById("salInput").value, 10) || 6000;
  v = Math.min(15000, Math.max(3000, Math.round(v / 100) * 100));
  location.href = "/salary/" + v + ".html";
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

    sitemap_urls = [f"{SITE_BASE_URL}/", f"{SITE_BASE_URL}/year-end.html"]
    for m in all_metrics:
        s = m["salary"]
        with open(f"dist/salary/{s}.html", "w", encoding="utf-8") as f:
            f.write(render_detail_html(m))
        sitemap_urls.append(f"{SITE_BASE_URL}/salary/{s}.html")

    with open("dist/index.html", "w", encoding="utf-8") as f:
        f.write(render_index_html(all_metrics))

    with open("dist/year-end.html", "w", encoding="utf-8") as f:
        f.write(render_year_end_html())
    shutil.copyfile("tax_calc.js", "dist/tax_calc.js")
    shutil.copyfile("pdf_parse.js", "dist/pdf_parse.js")
    shutil.copyfile("result_card.js", "dist/result_card.js")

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
