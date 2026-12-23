// 월급 성적표 (/salary.html) — 2024년 공개 통계 기반 또래 상위 % 구간 추정 + 카드 렌더
// · 전체: 국세청 「근로소득 연말정산 신고 현황Ⅳ」 2024년 귀속 총급여 구간 경계 비율(2,108만 명)
// · 나이대: 국가데이터처 「2024년 임금근로일자리 소득(보수) 결과」 2026.2.23 발표(2024년 12월) 10세 연령대 분포
// · 실수령액·세금·4대보험: tax_calc.js(2026년 귀속) 계산 결과를 그대로 사용한다.
// 구간 사이 값은 선형 보간한 추정이며 개인·업종별 실제 순위와 다를 수 있다.
(function (global) {
  "use strict";

  var SITE_URL = "https://jikno20-tax.pages.dev/salary.html";
  var SITE_LABEL = "jikno20-tax.pages.dev/salary.html";
  var APT_BASE_URL = "https://apt-radar-5gh.pages.dev/";
  var YEAREND_URL = "./?utm_source=salary&utm_campaign=salary_report";
  var NOTICE = "공개 통계(출처·연도 명시) 기반 구간 추정이며 개인·업종별 실제 순위와 다를 수 있습니다";
  var HOOK = "인증 없이 10초 · 내 월급으로 갈 수 있는 집과 절세까지";
  var GRADE_TITLES = {
    S: "최상위 컷",
    A: "상위 티어",
    B: "탄탄한 중상위",
    C: "중위권",
    D: "지금부터 쌓는 구간"
  };
  var GRADE_ORDER = ["S", "A", "B", "C", "D"];
  // 내집컷 성적표와 같은 등급 컷: 상위 5% / 15% / 35% / 60%
  var GRADE_CUTS = { S: 5, A: 15, B: 35, C: 60 };
  var CANVAS_W = 1080;
  var CANVAS_H = 1350;

  // 등급별 메탈릭 팔레트 — 내집컷(FLEX_THEMES)과 같은 색 계열
  var THEMES = {
    S: { hi: "#FFF7D1", mid: "#F5CE4E", lo: "#B8861B", line: "rgba(245,205,90,0.62)", lineSoft: "rgba(245,205,90,0.26)", sub: "#AB9E80", text2: "#E8DDC2", pillBg: "rgba(245,205,90,0.13)", pillText: "#FCF0CC", pillLine: "rgba(245,205,90,0.50)", bg1: "#1A150A", bg2: "#0C0A06", bg3: "#020203", track: "rgba(245,205,90,0.16)", ink: "#16130A" },
    A: { hi: "#FBF1D6", mid: "#E4C990", lo: "#A98A4E", line: "rgba(214,196,146,0.52)", lineSoft: "rgba(214,196,146,0.22)", sub: "#8DA3AB", text2: "#D3DEE2", pillBg: "rgba(228,201,144,0.11)", pillText: "#F5EBD3", pillLine: "rgba(228,201,144,0.42)", bg1: "#0D2A33", bg2: "#0A1B2E", bg3: "#050E18", track: "rgba(228,201,144,0.16)", ink: "#16130A" },
    B: { hi: "#FFFFFF", mid: "#DCE5F2", lo: "#8FA2BE", line: "rgba(190,206,230,0.50)", lineSoft: "rgba(190,206,230,0.22)", sub: "#8E9FBC", text2: "#D6DFEF", pillBg: "rgba(206,218,238,0.10)", pillText: "#EFF4FB", pillLine: "rgba(206,218,238,0.40)", bg1: "#12295C", bg2: "#0C1B40", bg3: "#060D22", track: "rgba(206,218,238,0.16)", ink: "#0D1526" },
    C: { hi: "#FFE6D6", mid: "#E0A488", lo: "#9E604A", line: "rgba(220,155,128,0.50)", lineSoft: "rgba(220,155,128,0.22)", sub: "#A89489", text2: "#E6D8D0", pillBg: "rgba(224,164,136,0.12)", pillText: "#FBEAE0", pillLine: "rgba(224,164,136,0.42)", bg1: "#2E2522", bg2: "#1D1716", bg3: "#0C0A0A", track: "rgba(224,164,136,0.16)", ink: "#1F110B" },
    D: { hi: "#F7FAFF", mid: "#C6D0DC", lo: "#7F8C9E", line: "rgba(175,190,206,0.45)", lineSoft: "rgba(175,190,206,0.20)", sub: "#929BAA", text2: "#D9DFE7", pillBg: "rgba(198,208,220,0.10)", pillText: "#EEF2F7", pillLine: "rgba(198,208,220,0.38)", bg1: "#232A35", bg2: "#161B23", bg3: "#0A0D12", track: "rgba(198,208,220,0.15)", ink: "#0B1018" }
  };

  function themeFor(grade) {
    return THEMES[grade] || THEMES.D;
  }

  // ── 입력 파싱 ────────────────────────────────────────────────────────────
  // "5000" · "5,000" · "5천" · "1억" · "1.5억" · "50,000,000원" → 만원 단위 정수
  function parseSalaryInput(raw) {
    if (raw == null) return 0;
    var s = String(raw).trim().replace(/,/g, "").replace(/\s+/g, "");
    if (!s) return 0;
    var isWon = /원$/.test(s);
    if (isWon) s = s.replace(/원$/, "");
    var mult = 1;
    var hasUnit = false;
    if (/억$/.test(s)) { mult = 10000; hasUnit = true; }
    else if (/천만$/.test(s)) { mult = 1000; hasUnit = true; }
    else if (/천$/.test(s)) { mult = 1000; hasUnit = true; }
    else if (/만$/.test(s)) { mult = 1; hasUnit = true; }
    if (hasUnit) s = s.replace(/(억|천만|천|만)$/, "");
    if (!/^\d+(\.\d+)?$/.test(s)) return 0;
    var n = Number(s);
    if (!isFinite(n) || n <= 0) return 0;
    var man = n * mult;
    if (isWon && !hasUnit) man = man / 10000; // 단위 없는 '원' 표기 (예: 50,000,000원)
    else if (!isWon && !hasUnit && man >= 1000000) man = man / 10000; // 단위 없는 100만 이상 숫자는 원으로 본다
    if (man < 1) return 0;
    return Math.round(man);
  }

  function normalizeAgeKey(ageKey, stats) {
    if (ageKey && ageKey !== "all" && stats && stats.ages && stats.ages[ageKey]) return ageKey;
    return "all";
  }

  // ── 구간 추정 ────────────────────────────────────────────────────────────
  // 국세청 2024년 귀속 총급여 구간 경계(만원) → 그 금액을 넘는 사람의 비율(%)
  function percentileFromOverall(salaryMan, overall) {
    var sal = Number(salaryMan) || 0;
    if (sal <= 0) return null;
    var pts = overall.points;
    if (sal <= pts[0][0]) return { pct: pts[0][1], capped: false };
    for (var i = 1; i < pts.length; i++) {
      if (sal <= pts[i][0]) {
        var x0 = pts[i - 1][0], y0 = pts[i - 1][1], x1 = pts[i][0], y1 = pts[i][1];
        var f = (sal - x0) / (x1 - x0);
        return { pct: Math.max(0, y0 + f * (y1 - y0)), capped: false };
      }
    }
    var last = pts[pts.length - 1];
    return { pct: last[1], capped: true };
  }

  // 국가데이터처 2024년 12월 연령대별 월 보수 구간 분포 → 상위 %
  // brackets: [[상한(만원/월), 비율(%)], ..., [null, 비율(%)]] (마지막은 상한 없는 최고 구간)
  function percentileFromAge(salaryMan, age) {
    var sal = Number(salaryMan) || 0;
    if (sal <= 0) return null;
    var monthly = sal / 12;
    var b = age.brackets;
    var n = b.length;
    var above = new Array(n);
    var cum = 0;
    for (var i = n - 1; i >= 0; i--) {
      above[i] = cum; // 상한 above[i]를 넘는 사람의 비율
      cum += b[i][1];
    }
    for (var k = 0; k < n; k++) {
      var upper = b[k][0];
      var lower = k === 0 ? 0 : b[k - 1][0];
      if (upper == null) {
        if (monthly >= lower) return { pct: b[k][1], capped: true };
      } else if (monthly <= upper) {
        var a = k === 0 ? 100 : above[k - 1];
        var z = above[k];
        var frac = (monthly - lower) / (upper - lower);
        return { pct: Math.max(0, a - frac * (a - z)), capped: false };
      }
    }
    return { pct: b[n - 1][1], capped: true };
  }

  function percentile(salaryMan, ageKey, stats) {
    var key = normalizeAgeKey(ageKey, stats);
    if (key === "all") return percentileFromOverall(salaryMan, stats.overall);
    return percentileFromAge(salaryMan, stats.ages[key]);
  }

  function gradeForPct(pct) {
    var p = Number(pct);
    if (!isFinite(p) || p < 0) p = 100;
    if (p <= GRADE_CUTS.S) return "S";
    if (p <= GRADE_CUTS.A) return "A";
    if (p <= GRADE_CUTS.B) return "B";
    if (p <= GRADE_CUTS.C) return "C";
    return "D";
  }

  function gradeTitle(grade) {
    return GRADE_TITLES[grade] || GRADE_TITLES.D;
  }

  function trimNum(x) {
    var r = Math.round(x * 10) / 10;
    return r % 1 === 0 ? String(r) : r.toFixed(1);
  }

  // "약 23%" / "7.3%" / "0.2% 이내" / "0.1% 이내"
  function formatPctLabel(pr) {
    if (!pr) return "";
    if (pr.capped) return trimNum(pr.pct) + "% 이내";
    if (pr.pct < 0.1) return "0.1% 이내";
    if (pr.pct >= 10) return "약 " + Math.round(pr.pct) + "%";
    return "약 " + trimNum(pr.pct) + "%";
  }

  function formatNumber(n) {
    try {
      return Number(n).toLocaleString("ko-KR");
    } catch (e) {
      var parts = String(Math.round(Number(n))).split(".");
      parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ",");
      return parts.join(".");
    }
  }

  function formatMan(n) {
    return formatNumber(Math.round(Number(n) || 0)) + "만원";
  }

  // ── CTA 링크 ────────────────────────────────────────────────────────────
  function buildAptUrl(salaryMan) {
    var sal = Math.max(0, Math.round(Number(salaryMan) || 0));
    return APT_BASE_URL + "?utm_source=salary&utm_campaign=salary_report&inc=" + sal;
  }

  function buildYearEndUrl() {
    return YEAREND_URL;
  }

  // ── 실수령·세금·4대보험 (tax_calc.js 재사용) ─────────────────────────────
  function buildAmounts(salaryMan, taxCalc) {
    if (!taxCalc || typeof taxCalc.calculate !== "function" || !(salaryMan > 0)) return null;
    var r = taxCalc.calculate({ salary: salaryMan });
    var social = Number(r.social && r.social.total) || 0;
    var tax = (Number(r.finalTax) || 0) + (Number(r.localTax) || 0);
    var socialMonthly = Math.round(social / 12);
    var taxMonthly = Math.round(tax / 12);
    var totalMonthly = socialMonthly + taxMonthly;
    var netMonthly = Math.round((salaryMan - social - tax) / 12);
    var rate = Math.round((totalMonthly * 12 / salaryMan) * 1000) / 10;
    return {
      netMonthly: netMonthly,
      socialMonthly: socialMonthly,
      taxMonthly: taxMonthly,
      totalMonthly: totalMonthly,
      rate: rate
    };
  }

  // ── 보고서 ──────────────────────────────────────────────────────────────
  function buildReport(salaryMan, ageKey, taxCalc, stats) {
    var sal = Math.round(Number(salaryMan) || 0);
    var key = normalizeAgeKey(ageKey, stats);
    var pr = percentile(sal, key, stats);
    var pct = pr ? pr.pct : 100;
    var grade = gradeForPct(pct);
    var ageLabel = key === "all" ? "전체" : stats.ages[key].label;
    var basisLabel = key === "all" ? stats.overall.basis : stats.ages[key].basis;
    return {
      salary: sal,
      salaryText: formatMan(sal),
      ageKey: key,
      ageLabel: ageLabel,
      basisLabel: basisLabel,
      pct: pct,
      capped: pr ? pr.capped : false,
      pctLabel: formatPctLabel(pr),
      grade: grade,
      title: gradeTitle(grade),
      amounts: buildAmounts(sal, taxCalc),
      notice: NOTICE,
      siteLabel: SITE_LABEL
    };
  }

  function buildShareText(r) {
    if (!r) return "";
    return "내 월급 성적표 · " + r.grade + "등급 " + r.title + "\n또래 상위 " + r.pctLabel + " (2024 공개 통계 구간 추정)\n" + HOOK + "\n" + SITE_URL;
  }

  // ── Canvas 카드 (1080×1350) ─────────────────────────────────────────────
  function canvasFont(weight, px) {
    return weight + " " + px + "px -apple-system, BlinkMacSystemFont, 'Apple SD Gothic Neo', 'Noto Sans KR', 'Noto Sans CJK KR', 'Malgun Gothic', sans-serif";
  }

  function roundRectPath(ctx, x, y, w, h, r) {
    var rr = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rr, y);
    ctx.lineTo(x + w - rr, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + rr);
    ctx.lineTo(x + w, y + h - rr);
    ctx.quadraticCurveTo(x + w, y + h, x + w - rr, y + h);
    ctx.lineTo(x + rr, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - rr);
    ctx.lineTo(x, y + rr);
    ctx.quadraticCurveTo(x, y, x + rr, y);
    ctx.closePath();
  }

  function hexPath(ctx, cx, cy, rx, ry) {
    ctx.beginPath();
    ctx.moveTo(cx, cy - ry);
    ctx.lineTo(cx + rx, cy - ry / 2);
    ctx.lineTo(cx + rx, cy + ry / 2);
    ctx.lineTo(cx, cy + ry);
    ctx.lineTo(cx - rx, cy + ry / 2);
    ctx.lineTo(cx - rx, cy - ry / 2);
    ctx.closePath();
  }

  function metalGradient(ctx, th, x0, x1) {
    var g = ctx.createLinearGradient(x0, 0, x1, 0);
    g.addColorStop(0, th.hi);
    g.addColorStop(0.48, th.mid);
    g.addColorStop(1, th.lo);
    return g;
  }

  function fitFont(ctx, text, maxW, weight, px, minPx) {
    var size = px;
    ctx.font = canvasFont(weight, size);
    while (size > minPx && ctx.measureText(text).width > maxW) {
      size -= 2;
      ctx.font = canvasFont(weight, size);
    }
    return size;
  }

  function wrapText(ctx, text, x, y, maxW, lineH) {
    var line = "", yy = y;
    for (var i = 0; i < text.length; i++) {
      var ch = text.charAt(i);
      if (ctx.measureText(line + ch).width > maxW && line) {
        ctx.fillText(line, x, yy);
        line = ch;
        yy += lineH;
      } else {
        line += ch;
      }
    }
    if (line) ctx.fillText(line, x, yy);
    return yy;
  }

  function drawCard(canvas, r, opts) {
    opts = opts || {};
    var showAmounts = !!opts.amountsVisible;
    var th = themeFor(r.grade);
    var W = CANVAS_W, H = CANVAS_H, PAD = 72, X2 = W - 72;
    canvas.width = W;
    canvas.height = H;
    var ctx = canvas.getContext("2d");

    // 1) 배경 — 딥 네이비 + 등급별 메탈릭 톤
    var bg = ctx.createLinearGradient(0, 0, W, H);
    bg.addColorStop(0, th.bg1);
    bg.addColorStop(0.55, th.bg2);
    bg.addColorStop(1, th.bg3);
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, W, H);
    var glow = ctx.createRadialGradient(W - 180, 190, 10, W - 180, 190, 520);
    glow.addColorStop(0, th.pillBg);
    glow.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, W, H);

    // 2) 테두리
    roundRectPath(ctx, 30, 30, W - 60, H - 60, 40);
    ctx.strokeStyle = th.line;
    ctx.lineWidth = 3;
    ctx.stroke();

    // 3) 헤더
    ctx.textAlign = "left";
    ctx.fillStyle = th.sub;
    ctx.font = canvasFont(800, 24);
    ctx.fillText("SALARY REPORT · 직노20퍼센트", PAD, 118);
    ctx.fillStyle = th.text2;
    ctx.font = canvasFont(900, 34);
    ctx.fillText("월급 성적표", PAD, 166);

    // 4) 등급 인장(육각형)
    var sx = W - 148, sy = 150, srx = 76, sry = 84;
    ctx.save();
    hexPath(ctx, sx, sy, srx, sry);
    ctx.fillStyle = "#0B1322";
    ctx.fill();
    ctx.strokeStyle = th.line;
    ctx.lineWidth = 3;
    ctx.stroke();
    ctx.textAlign = "center";
    ctx.fillStyle = th.mid;
    ctx.font = canvasFont(900, 18);
    ctx.fillText("GRADE", sx, sy - 26);
    ctx.font = canvasFont(900, 70);
    ctx.fillStyle = metalGradient(ctx, th, sx - 50, sx + 50);
    ctx.fillText(r.grade, sx, sy + 42);
    ctx.restore();

    // 5) 칭호 · 기준
    ctx.textAlign = "left";
    var titleSize = fitFont(ctx, r.title, X2 - PAD, 900, 96, 56);
    ctx.font = canvasFont(900, titleSize);
    ctx.fillStyle = metalGradient(ctx, th, PAD, PAD + 640);
    ctx.fillText(r.title, PAD, 330);

    var basisSize = fitFont(ctx, r.basisLabel, X2 - PAD, 600, 27, 18);
    ctx.font = canvasFont(600, basisSize);
    ctx.fillStyle = th.sub;
    ctx.fillText(r.basisLabel, PAD, 386);

    ctx.strokeStyle = th.lineSoft;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(PAD, 424);
    ctx.lineTo(X2, 424);
    ctx.stroke();

    // 6) 또래 상위 %
    ctx.fillStyle = th.text2;
    ctx.font = canvasFont(700, 32);
    ctx.fillText("또래 상위", PAD, 502);
    var pctText = r.pctLabel.replace(/^약\s*/, "");
    var bigSize = fitFont(ctx, pctText, 640, 900, 120, 72);
    ctx.font = canvasFont(900, bigSize);
    ctx.fillStyle = metalGradient(ctx, th, PAD, PAD + 520);
    ctx.fillText(pctText, PAD, 618);
    var pctW = ctx.measureText(pctText).width;
    // "구간 추정" 배지
    var badgeTxt = "구간 추정";
    ctx.font = canvasFont(800, 24);
    var badgeW = ctx.measureText(badgeTxt).width + 34;
    var bx = PAD + pctW + 26, by = 556;
    roundRectPath(ctx, bx, by, badgeW, 44, 22);
    ctx.fillStyle = th.pillBg;
    ctx.fill();
    ctx.strokeStyle = th.pillLine;
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.fillStyle = th.pillText;
    ctx.fillText(badgeTxt, bx + 17, by + 31);

    // 7) 스펙트럼 게이지
    var gy = 716, gw = X2 - PAD, gh = 18;
    ctx.fillStyle = th.sub;
    ctx.font = canvasFont(700, 21);
    ctx.textAlign = "left";
    ctx.fillText("상위 0%", PAD, gy - 16);
    ctx.textAlign = "right";
    ctx.fillText("하위 100%", X2, gy - 16);
    roundRectPath(ctx, PAD, gy, gw, gh, gh / 2);
    ctx.fillStyle = th.track;
    ctx.fill();
    var pinPct = Math.max(0.03, Math.min(0.97, (Number(r.pct) || 0) / 100));
    var pinX = PAD + gw * pinPct;
    roundRectPath(ctx, PAD, gy, Math.max(gh, pinX - PAD), gh, gh / 2);
    ctx.fillStyle = metalGradient(ctx, th, PAD, X2);
    ctx.fill();
    ctx.beginPath();
    ctx.arc(pinX, gy + gh / 2, 20, 0, Math.PI * 2);
    ctx.fillStyle = "#FFFFFF";
    ctx.fill();
    ctx.lineWidth = 5;
    ctx.strokeStyle = th.bg2;
    ctx.stroke();
    // 눈금
    ctx.fillStyle = th.sub;
    ctx.font = canvasFont(600, 19);
    ctx.textAlign = "center";
    var ticks = [10, 30, 50, 70];
    for (var ti = 0; ti < ticks.length; ti++) {
      var tx = PAD + gw * (ticks[ti] / 100);
      ctx.fillRect(tx - 1, gy + gh + 10, 2, 10);
      ctx.fillText(ticks[ti] + "%", tx, gy + gh + 46);
    }

    // 8) 등급 눈금 S~D
    var scaleY = 816, gap = 12;
    var cellW = (gw - gap * 4) / 5, cellH = 60;
    for (var gi = 0; gi < GRADE_ORDER.length; gi++) {
      var g = GRADE_ORDER[gi];
      var gx = PAD + gi * (cellW + gap);
      roundRectPath(ctx, gx, scaleY, cellW, cellH, 15);
      if (g === r.grade) {
        ctx.fillStyle = metalGradient(ctx, th, gx, gx + cellW);
        ctx.fill();
        ctx.fillStyle = th.ink;
        ctx.font = canvasFont(900, 32);
      } else {
        ctx.fillStyle = "rgba(255,255,255,0.03)";
        ctx.fill();
        ctx.strokeStyle = th.lineSoft;
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.fillStyle = th.sub;
        ctx.font = canvasFont(800, 30);
      }
      ctx.textAlign = "center";
      ctx.fillText(g, gx + cellW / 2, scaleY + 42);
    }
    ctx.textAlign = "left";

    // 9) 금액 영역 (금액 숨김 기본)
    var boxY = 916, boxW = gw, boxH = showAmounts ? 196 : 96;
    roundRectPath(ctx, PAD, boxY, boxW, boxH, 24);
    ctx.fillStyle = "rgba(255,255,255,0.05)";
    ctx.fill();
    ctx.strokeStyle = th.lineSoft;
    ctx.lineWidth = 2;
    ctx.stroke();
    if (showAmounts && r.amounts) {
      ctx.fillStyle = th.sub;
      ctx.font = canvasFont(600, 24);
      ctx.fillText("월 실수령액 약", PAD + 28, boxY + 46);
      ctx.fillStyle = th.text2;
      ctx.font = canvasFont(900, 60);
      ctx.fillText(formatMan(r.amounts.netMonthly), PAD + 28, boxY + 112);
      ctx.fillStyle = th.sub;
      ctx.font = canvasFont(600, 24);
      ctx.fillText(
        "월 세금·4대보험 합계 " + formatMan(r.amounts.totalMonthly) + " · 연봉의 " + r.amounts.rate + "%",
        PAD + 28, boxY + 152
      );
      ctx.fillText(
        "4대보험 월 " + formatMan(r.amounts.socialMonthly) + " · 소득세+지방세 월 " + formatMan(r.amounts.taxMonthly),
        PAD + 28, boxY + 182
      );
    } else {
      ctx.fillStyle = th.sub;
      ctx.font = canvasFont(700, 28);
      ctx.textAlign = "center";
      ctx.fillText("금액은 숨김 · 화면에서 '금액 보기'로 확인", W / 2, boxY + 58);
      ctx.textAlign = "left";
    }

    // 10) 고지 · 출처 · 주소
    var ny = boxY + boxH + 46;
    ctx.fillStyle = th.sub;
    ctx.font = canvasFont(600, 21);
    var afterNotice = wrapText(ctx, NOTICE, PAD, ny, gw, 32);
    ctx.fillText("출처: 국세청 2024년 귀속 총급여 · 국가데이터처 2024년 12월 월 보수", PAD, afterNotice + 36);
    // 한 줄 훅 — '내 연봉 몇 등'을 넘어 '내 월급으로 뭘 할 수 있는지'를 한 줄로
    ctx.fillStyle = th.text2;
    ctx.font = canvasFont(800, 26);
    ctx.fillText(HOOK, PAD, H - 122);
    ctx.fillStyle = th.mid;
    ctx.font = canvasFont(800, 25);
    ctx.fillText(SITE_LABEL, PAD, H - 64);
    ctx.textAlign = "right";
    ctx.fillStyle = th.sub;
    ctx.font = canvasFont(600, 21);
    ctx.fillText("직노20퍼센트 절세 레이더", X2, H - 64);
    ctx.textAlign = "left";
    return canvas;
  }

  // ── 저장·공유 ───────────────────────────────────────────────────────────
  function canvasToBlob(canvas) {
    return new Promise(function (resolve, reject) {
      if (canvas.toBlob) {
        canvas.toBlob(function (b) { return b ? resolve(b) : reject(new Error("blob 실패")); }, "image/png");
      } else {
        reject(new Error("toBlob 미지원"));
      }
    });
  }

  function fileNameFor(r) {
    return "월급_성적표_" + ((r && r.grade) || "card") + ".png";
  }

  function downloadCard(canvas, r, doc) {
    doc = doc || global.document;
    return canvasToBlob(canvas).then(function (blob) {
      var url = URL.createObjectURL(blob);
      var a = doc.createElement("a");
      a.href = url;
      a.download = fileNameFor(r);
      doc.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
      return "downloaded";
    });
  }

  function shareOrDownload(canvas, r, nav, doc) {
    nav = nav || global.navigator;
    doc = doc || global.document;
    return canvasToBlob(canvas).then(function (blob) {
      var text = buildShareText(r);
      if (nav && nav.canShare && typeof File !== "undefined") {
        var file = new File([blob], fileNameFor(r), { type: "image/png" });
        if (nav.canShare({ files: [file] })) {
          return nav.share({ files: [file], title: "월급 성적표", text: text }).then(function () { return "shared"; });
        }
      }
      if (nav && nav.share) {
        return nav.share({ title: "월급 성적표", text: text, url: SITE_URL }).then(function () { return "shared-text"; });
      }
      return downloadCard(canvas, r, doc);
    });
  }

  // ── DOM 초기화 ──────────────────────────────────────────────────────────
  function init(opts) {
    opts = opts || {};
    var stats = opts.stats || global.SALARY_STATS;
    var doc = opts.document || global.document;
    if (!doc || !stats) return null;
    var taxCalc = opts.taxCalc || global.TaxCalc;
    var $ = function (id) { return doc.getElementById(id); };
    var state = { salary: 0, age: "all", amounts: false, report: null };

    var form = $("salaryForm");
    var input = $("salaryInput");
    var errorEl = $("formError");
    var reportSection = $("reportSection");
    var card = $("reportCard");
    var canvas = $("cardCanvas");
    var amountsBox = $("amountsBox");
    var amountsToggle = $("amountsToggle");
    var shareStatus = $("shareStatus");

    function setChipActive(list, attr, value) {
      for (var i = 0; i < list.length; i++) {
        var on = list[i].getAttribute(attr) === value;
        list[i].classList.toggle("active", on);
        list[i].setAttribute("aria-pressed", on ? "true" : "false");
      }
    }

    function renderReport(scroll) {
      var r = buildReport(state.salary, state.age, taxCalc, stats);
      state.report = r;
      card.setAttribute("data-grade", r.grade);
      card.setAttribute("data-amounts", state.amounts ? "on" : "off");
      var setText = function (id, txt) { var el = $(id); if (el) el.textContent = txt; };
      setText("gradeLetter", r.grade);
      setText("gradeLetterSvg", r.grade);
      setText("gradeTitle", r.title);
      setText("reportBasis", r.basisLabel);
      setText("topPctLabel", r.pctLabel);
      var scale = card.querySelectorAll(".grade-scale span");
      for (var i = 0; i < scale.length; i++) {
        scale[i].classList.toggle("on", scale[i].getAttribute("data-g") === r.grade);
      }
      var pin = $("spectrumPin");
      if (pin) {
        var pos = Math.max(3, Math.min(97, r.pct));
        pin.style.left = pos + "%";
      }
      if (r.amounts) {
        setText("netMonthly", formatMan(r.amounts.netMonthly));
        setText("deductMonthly", formatMan(r.amounts.totalMonthly));
        setText("deductBreakdown", formatMan(r.amounts.socialMonthly) + " / " + formatMan(r.amounts.taxMonthly));
        setText("deductRate", r.amounts.rate + "%");
      }
      if (amountsBox) amountsBox.hidden = !state.amounts;
      if (amountsToggle) {
        amountsToggle.setAttribute("aria-pressed", state.amounts ? "true" : "false");
        amountsToggle.textContent = state.amounts ? "금액 숨기기" : "금액 보기";
      }
      var apt = $("aptCta");
      if (apt) apt.setAttribute("href", buildAptUrl(state.salary));
      var ye = $("yearEndCta");
      if (ye) ye.setAttribute("href", buildYearEndUrl());
      reportSection.hidden = false;
      if (shareStatus) shareStatus.textContent = "";
      if (scroll && reportSection.scrollIntoView) {
        reportSection.scrollIntoView({ behavior: "smooth", block: "start" });
      }
      return r;
    }

    function submitSalary() {
      var sal = parseSalaryInput(input.value);
      if (!sal) {
        if (errorEl) errorEl.hidden = false;
        if (input) input.focus();
        return;
      }
      if (errorEl) errorEl.hidden = true;
      state.salary = sal;
      input.value = String(sal);
      renderReport(true);
    }

    var presets = doc.querySelectorAll(".chips [data-salary]");
    for (var pi = 0; pi < presets.length; pi++) {
      (function (btn) {
        btn.addEventListener("click", function () {
          var s = Number(btn.getAttribute("data-salary")) || 0;
          if (!s) return;
          input.value = String(s);
          for (var k = 0; k < presets.length; k++) presets[k].classList.toggle("active", presets[k] === btn);
          // 빠른 프리셋은 누르면 바로 성적표까지 보여 준다
          submitSalary();
        });
      })(presets[pi]);
    }
    if (input) {
      input.addEventListener("input", function () {
        for (var k = 0; k < presets.length; k++) presets[k].classList.remove("active");
        if (errorEl) errorEl.hidden = true;
      });
    }

    var ages = doc.querySelectorAll("[data-age]");
    for (var ai = 0; ai < ages.length; ai++) {
      (function (btn) {
        btn.addEventListener("click", function () {
          state.age = btn.getAttribute("data-age") || "all";
          setChipActive(ages, "data-age", state.age);
          if (state.salary > 0) renderReport(false);
        });
      })(ages[ai]);
    }

    if (form) {
      form.addEventListener("submit", function (ev) {
        if (ev && ev.preventDefault) ev.preventDefault();
        submitSalary();
      });
    }

    if (amountsToggle) {
      amountsToggle.addEventListener("click", function () {
        state.amounts = !state.amounts;
        if (state.report) renderReport(false);
      });
    }

    function ensureCanvas() {
      if (!state.report) return null;
      drawCard(canvas, state.report, { amountsVisible: state.amounts });
      return canvas;
    }

    var saveBtn = $("saveBtn");
    if (saveBtn) {
      saveBtn.addEventListener("click", function () {
        var c = ensureCanvas();
        if (!c) return;
        downloadCard(c, state.report, doc).then(function () {
          if (shareStatus) shareStatus.textContent = "이미지를 저장했어요.";
        }).catch(function () {
          if (shareStatus) shareStatus.textContent = "이미지 저장에 실패했어요.";
        });
      });
    }

    var shareBtn = $("shareBtn");
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var c = ensureCanvas();
        if (!c) return;
        shareOrDownload(c, state.report, global.navigator, doc).then(function (mode) {
          if (shareStatus) shareStatus.textContent = mode === "downloaded" ? "이미지를 저장했어요." : "";
        }).catch(function () {
          if (shareStatus) shareStatus.textContent = "공유를 취소했거나 지원되지 않아요.";
        });
      });
    }

    return {
      state: state,
      renderReport: renderReport,
      submitSalary: submitSalary
    };
  }

  var api = {
    SITE_URL: SITE_URL,
    SITE_LABEL: SITE_LABEL,
    APT_BASE_URL: APT_BASE_URL,
    YEAREND_URL: YEAREND_URL,
    NOTICE: NOTICE,
    HOOK: HOOK,
    GRADE_TITLES: GRADE_TITLES,
    GRADE_ORDER: GRADE_ORDER,
    GRADE_CUTS: GRADE_CUTS,
    THEMES: THEMES,
    CANVAS_W: CANVAS_W,
    CANVAS_H: CANVAS_H,
    parseSalaryInput: parseSalaryInput,
    percentile: percentile,
    percentileFromOverall: percentileFromOverall,
    percentileFromAge: percentileFromAge,
    gradeForPct: gradeForPct,
    gradeTitle: gradeTitle,
    formatPctLabel: formatPctLabel,
    formatMan: formatMan,
    buildAptUrl: buildAptUrl,
    buildYearEndUrl: buildYearEndUrl,
    buildAmounts: buildAmounts,
    buildReport: buildReport,
    buildShareText: buildShareText,
    drawCard: drawCard,
    downloadCard: downloadCard,
    shareOrDownload: shareOrDownload,
    init: init
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  global.SalaryReport = api;
})(typeof window !== "undefined" ? window : globalThis);
