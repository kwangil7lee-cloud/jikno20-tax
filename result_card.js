// 연말정산 결과 카드 이미지 생성/공유 (브라우저 안에서만 동작, 개인정보는 요약 수준)
// 추정 계산 결과이며 실제 결정세액과 다를 수 있다. 참고용으로만 활용할 것.
(function (global) {
  "use strict";

  const DISCLAIMER = "참고용 추정 결과입니다. 100% 정확한 금액이 아니니 실제 연말정산 결과와 다를 수 있습니다.";
  const CALC_URL = "jikno20-tax.pages.dev/year-end";
  const APT_RADAR_URL = "https://apt-radar-5gh.pages.dev/?utm_source=tax";

  const fmt = (v) => (Math.round(Math.abs(Number(v) || 0) * 10) / 10).toLocaleString("ko-KR") + "만원";

  // 총급여는 정확한 금액 대신 1,000만원 단위 구간으로만 표기한다.
  function salaryBand(salary) {
    const s = Math.max(0, Number(salary) || 0);
    const low = Math.floor(s / 1000) * 1000;
    return "총급여 " + low.toLocaleString("ko-KR") + "만원대";
  }

  // 카드에 들어갈 요약 줄 목록. 입력값 전체가 아니라 핵심 공제 상위 항목만 담는다.
  function buildCardSummary(input, result) {
    const refund = Number(result && result.refund) || 0;
    const items = [
      ["신용카드 등 소득공제", result && result.card ? result.card.deduction : 0],
      ["연금계좌 세액공제", result ? result.pensionCredit : 0],
      ["특별세액공제/표준세액공제", result ? result.specialOrStandard : 0],
      ["월세 세액공제", result ? result.rentCredit : 0],
      ["주택청약 소득공제", result ? result.cheongyakDeduction : 0],
      ["자녀세액공제", result ? result.childCredit : 0],
    ].filter(([, v]) => Number(v) > 0)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 4)
      .map(([name, v]) => ({ name, value: fmt(v) }));

    return {
      brand: "직노20퍼센트 절세 레이더",
      title: refund >= 0 ? "2026년 귀속 예상 환급액" : "2026년 귀속 예상 추가 납부액",
      amount: fmt(refund),
      salaryBand: salaryBand(input && input.salary),
      items,
      disclaimer: DISCLAIMER,
      calcUrl: CALC_URL,
      aptRadarUrl: APT_RADAR_URL,
    };
  }

  function drawCard(canvas, summary) {
    const W = 1080, H = 1350;
    canvas.width = W; canvas.height = H;
    const ctx = canvas.getContext("2d");
    const grad = ctx.createLinearGradient(0, 0, W, H);
    grad.addColorStop(0, "#0F172A"); grad.addColorStop(1, "#12325B");
    ctx.fillStyle = grad; ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = "#2563EB"; ctx.lineWidth = 4;
    ctx.strokeRect(36, 36, W - 72, H - 72);

    const font = (size, weight) => (weight || 800) + " " + size + "px -apple-system, 'Malgun Gothic', sans-serif";
    ctx.textAlign = "left";
    ctx.fillStyle = "#FACC15"; ctx.font = font(40, 900);
    ctx.fillText(summary.brand, 84, 140);
    ctx.fillStyle = "#93C5FD"; ctx.font = font(36, 800);
    ctx.fillText(summary.title, 84, 250);
    ctx.fillStyle = "#FACC15"; ctx.font = font(110, 900);
    ctx.fillText(summary.amount, 84, 390);
    ctx.fillStyle = "#CBD5E1"; ctx.font = font(38, 700);
    ctx.fillText(summary.salaryBand + " · 지방소득세 포함 추정", 84, 470);

    let y = 580;
    ctx.fillStyle = "#38BDF8"; ctx.font = font(36, 900);
    ctx.fillText("핵심 공제 항목", 84, y); y += 30;
    for (const item of summary.items) {
      y += 78;
      ctx.fillStyle = "#E2E8F0"; ctx.font = font(38, 700); ctx.textAlign = "left";
      ctx.fillText(item.name, 84, y);
      ctx.fillStyle = "#F8FAFC"; ctx.font = font(38, 900); ctx.textAlign = "right";
      ctx.fillText(item.value, W - 84, y);
      ctx.textAlign = "left";
      ctx.strokeStyle = "#1E3A5F"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(84, y + 26); ctx.lineTo(W - 84, y + 26); ctx.stroke();
    }

    ctx.fillStyle = "#FACC15"; ctx.font = font(34, 800);
    wrapText(ctx, "⚠ " + summary.disclaimer, 84, H - 250, W - 168, 48);
    ctx.fillStyle = "#94A3B8"; ctx.font = font(34, 700);
    ctx.fillText(summary.calcUrl, 84, H - 110);
    ctx.fillStyle = "#38BDF8";
    ctx.fillText("내 돈 최대치 집 보기 → apt-radar", 84, H - 56);
    return canvas;
  }

  function wrapText(ctx, text, x, y, maxWidth, lineHeight) {
    let line = "", yy = y;
    for (const ch of text) {
      if (ctx.measureText(line + ch).width > maxWidth && line) {
        ctx.fillText(line, x, yy); line = ch; yy += lineHeight;
      } else line += ch;
    }
    if (line) ctx.fillText(line, x, yy);
    return yy;
  }

  function canvasToBlob(canvas) {
    return new Promise((resolve, reject) => {
      if (canvas.toBlob) canvas.toBlob((b) => (b ? resolve(b) : reject(new Error("blob 실패"))), "image/png");
      else reject(new Error("toBlob 미지원"));
    });
  }

  // Web Share API로 파일 공유가 가능하면 공유, 아니면 다운로드로 떨어진다.
  async function shareOrDownload(canvas, summary, nav, doc) {
    nav = nav || global.navigator; doc = doc || global.document;
    const blob = await canvasToBlob(canvas);
    const fileName = "jikno20-year-end-result.png";
    const text = summary.title + " " + summary.amount + " (" + summary.salaryBand + ")\n" + summary.disclaimer + "\nhttps://" + summary.calcUrl;
    if (nav && nav.canShare && typeof File !== "undefined") {
      const file = new File([blob], fileName, { type: "image/png" });
      if (nav.canShare({ files: [file] })) {
        await nav.share({ files: [file], title: summary.brand, text });
        return "shared";
      }
    }
    if (nav && nav.share) {
      await nav.share({ title: summary.brand, text, url: "https://" + summary.calcUrl });
      return "shared-text";
    }
    const url = URL.createObjectURL(blob);
    const a = doc.createElement("a");
    a.href = url; a.download = fileName;
    doc.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    return "downloaded";
  }

  async function downloadCard(canvas, summary, doc) {
    doc = doc || global.document;
    const blob = await canvasToBlob(canvas);
    const url = URL.createObjectURL(blob);
    const a = doc.createElement("a");
    a.href = url; a.download = "jikno20-year-end-result.png";
    doc.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    return "downloaded";
  }

  const api = { DISCLAIMER, CALC_URL, APT_RADAR_URL, salaryBand, buildCardSummary, drawCard, shareOrDownload, downloadCard };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  global.ResultCard = api;
})(typeof window !== "undefined" ? window : globalThis);
