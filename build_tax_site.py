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

def render_index_html(all_metrics):
    cards = "".join(
        f"""<a href="/salary/{m['salary']}.html" class="card">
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
</style>
</head>
<body>
<div class="header">
  <h1>💰 직장인 연봉별 실수령 · 절세 시뮬레이터</h1>
  <p>{NOW_STR} 세법 기준 · 연봉 3,000만~1억 5,000만원 121개 구간 정밀 분석</p>
  <div class="jump-box">
    <input type="number" id="salInput" placeholder="내 연봉 입력 (예: 6500)" min="3000" max="15000" step="100">
    <button onclick="goSal()">바로 조회</button>
  </div>
</div>
<div class="wrap">
  <div class="grid">{cards}</div>
</div>
<script>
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

    sitemap_urls = [f"{SITE_BASE_URL}/"]
    for m in all_metrics:
        s = m["salary"]
        with open(f"dist/salary/{s}.html", "w", encoding="utf-8") as f:
            f.write(render_detail_html(m))
        sitemap_urls.append(f"{SITE_BASE_URL}/salary/{s}.html")

    with open("dist/index.html", "w", encoding="utf-8") as f:
        f.write(render_index_html(all_metrics))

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
