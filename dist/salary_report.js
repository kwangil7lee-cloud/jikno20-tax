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
  // 스펙트럼 눈금(%) — DOM 라벨과 Canvas 라벨이 같은 좌표(pct%)에 찍힌다.
  var SPECTRUM_TICKS = [10, 30, 50, 70];
  // 인앱 WebView(Threads·Instagram·카카오톡·네이버·라인·FB·Android wv)는
  // <a download>(blob:/data:)와 navigator.share({ files })를 조용히 막는다.
  var IN_APP_UA_RE = /Barcelona|Threads|Instagram|KAKAOTALK|FB_IAB|FBAN|FBAV|Line|NAVER|; wv\)/i;

  // 라이트 페이퍼 에디토리얼 팔레트 — 내집컷(다크 네이비·골드)과 완전 분리
  var PALETTE = {
    paper: "#F5F3EE",
    card: "#FFFFFF",
    ink: "#111318",
    ink2: "#525866",
    rule: "#E4E0D7",
    hair: "#D9D5CC",
    frame: "#14171A",
    green: "#0D6B52",
    sage: "#E6F2EE",
    sageLine: "#C5DED6"
  };
  // 등급과 관계없이 담백한 종이 성적표 한 가지 톤으로 통일한다(포인트는 포레스트 그린).
  var THEMES = { S: PALETTE, A: PALETTE, B: PALETTE, C: PALETTE, D: PALETTE };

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

  // ── Canvas 카드 (1080×1350) — 라이트 페이퍼 에디토리얼 ─────────────────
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

  function trackedWidth(ctx, text, spacing) {
    var w = 0;
    for (var i = 0; i < text.length; i++) w += ctx.measureText(text.charAt(i)).width + spacing;
    return w - spacing;
  }

  function drawTracked(ctx, text, x, y, spacing) {
    var cx = x;
    for (var i = 0; i < text.length; i++) {
      var ch = text.charAt(i);
      ctx.fillText(ch, cx, y);
      cx += ctx.measureText(ch).width + spacing;
    }
    return cx;
  }

  function drawCard(canvas, r, opts) {
    opts = opts || {};
    var showAmounts = !!opts.amountsVisible;
    var P = PALETTE;
    var W = CANVAS_W, H = CANVAS_H;
    var M = 36;             // 종이 여백
    var PAD = 84;           // 카드 안쪽 좌우
    var X2 = W - PAD;       // 996
    var GW = X2 - PAD;      // 912
    canvas.width = W;
    canvas.height = H;
    var ctx = canvas.getContext("2d");

    // 1) 종이 바탕 — 따뜻한 오프화이트
    ctx.fillStyle = P.paper;
    ctx.fillRect(0, 0, W, H);

    // 2) 화이트 잉크 프레임 카드 (퍼지 그림자·글로우·그라데이션 없음)
    roundRectPath(ctx, M, M, W - M * 2, H - M * 2, 28);
    ctx.fillStyle = P.card;
    ctx.fill();
    ctx.strokeStyle = P.frame;
    ctx.lineWidth = 3;
    ctx.stroke();

    // 3) 헤더
    ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
    ctx.fillStyle = P.green;
    ctx.font = canvasFont(800, 24);
    drawTracked(ctx, "SALARY REPORT · 직노20퍼센트", PAD, 124, 1.5);
    ctx.fillStyle = P.ink;
    ctx.font = canvasFont(900, 38);
    ctx.fillText("월급 성적표", PAD, 178);

    // 4) 등급 인장 — 에디토리얼 사각 잉크 스탬프
    var stW = 170, stH = 184, stX = X2 - stW, stY = 78;
    ctx.fillStyle = P.card;
    ctx.fillRect(stX, stY, stW, stH);
    ctx.strokeStyle = P.frame;
    ctx.lineWidth = 4;
    ctx.strokeRect(stX + 2, stY + 2, stW - 4, stH - 4);
    ctx.fillStyle = P.ink2;
    ctx.font = canvasFont(800, 22);
    ctx.textAlign = "left";
    var gradeWordW = trackedWidth(ctx, "GRADE", 3);
    drawTracked(ctx, "GRADE", stX + (stW - gradeWordW) / 2, stY + 52, 3);
    ctx.fillStyle = P.green;
    ctx.font = canvasFont(900, 100);
    ctx.textAlign = "center";
    ctx.fillText(r.grade, stX + stW / 2, stY + stH - 34);
    ctx.textAlign = "left";

    // 5) 칭호 · 기준
    var titleSize = fitFont(ctx, r.title, GW, 900, 102, 60);
    ctx.font = canvasFont(900, titleSize);
    ctx.fillStyle = P.ink;
    ctx.fillText(r.title, PAD, 362);

    var basisSize = fitFont(ctx, r.basisLabel, GW, 600, 27, 18);
    ctx.font = canvasFont(600, basisSize);
    ctx.fillStyle = P.ink2;
    ctx.fillText(r.basisLabel, PAD, 418);

    ctx.strokeStyle = P.rule;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(PAD, 456);
    ctx.lineTo(X2, 456);
    ctx.stroke();

    // 6) 또래 상위 %
    ctx.fillStyle = P.ink2;
    ctx.font = canvasFont(700, 32);
    ctx.fillText("또래 상위", PAD, 520);
    var pctText = r.pctLabel.replace(/^약\s*/, "");
    var bigSize = fitFont(ctx, pctText, 620, 900, 124, 76);
    ctx.font = canvasFont(900, bigSize);
    ctx.fillStyle = P.green;
    ctx.fillText(pctText, PAD, 638);
    var pctW = ctx.measureText(pctText).width;
    // "구간 추정" — 연한 세이지 배지
    var badgeTxt = "구간 추정";
    ctx.font = canvasFont(800, 26);
    var badgeW = ctx.measureText(badgeTxt).width + 34;
    var bx = PAD + pctW + 24, by = 574, bh = 48;
    roundRectPath(ctx, bx, by, badgeW, bh, 8);
    ctx.fillStyle = P.sage;
    ctx.fill();
    ctx.strokeStyle = P.sageLine;
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.fillStyle = P.green;
    ctx.textAlign = "left";
    ctx.fillText(badgeTxt, bx + 17, by + bh - 14);

    // 7) 스펙트럼 게이지 — 포레스트 그린 마커
    var gy = 746, gh = 20;
    ctx.fillStyle = P.ink2;
    ctx.font = canvasFont(700, 22);
    ctx.textAlign = "left";
    ctx.fillText("상위 0%", PAD, gy - 18);
    ctx.textAlign = "right";
    ctx.fillText("하위 100%", X2, gy - 18);
    roundRectPath(ctx, PAD, gy, GW, gh, gh / 2);
    ctx.fillStyle = P.rule;
    ctx.fill();
    var pinPct = Math.max(0.03, Math.min(0.97, (Number(r.pct) || 0) / 100));
    var pinX = PAD + GW * pinPct;
    roundRectPath(ctx, PAD, gy, Math.max(gh, pinX - PAD), gh, gh / 2);
    ctx.fillStyle = P.green;
    ctx.fill();
    ctx.beginPath();
    ctx.arc(pinX, gy + gh / 2, 21, 0, Math.PI * 2);
    ctx.fillStyle = P.card;
    ctx.fill();
    ctx.lineWidth = 7;
    ctx.strokeStyle = P.green;
    ctx.stroke();
    // 눈금 — 트랙 좌표(PAD + GW * pct%)에 라벨 중심을 그대로 맞춘다(중앙 정렬)
    ctx.font = canvasFont(700, 20);
    ctx.textAlign = "center";
    for (var ti = 0; ti < SPECTRUM_TICKS.length; ti++) {
      var tx = spectrumTickX(SPECTRUM_TICKS[ti], PAD, GW);
      ctx.fillStyle = P.ink2;
      ctx.fillRect(tx - 1, gy + gh + 10, 2, 12);
      ctx.fillText(SPECTRUM_TICKS[ti] + "%", tx, gy + gh + 52);
    }

    // 8) 등급 눈금 S~D — 라이트 세그먼트
    var scaleY = 846, gap = 14, cellH = 66;
    var cellW = (GW - gap * 4) / 5;
    for (var gi = 0; gi < GRADE_ORDER.length; gi++) {
      var g = GRADE_ORDER[gi];
      var gx = PAD + gi * (cellW + gap);
      roundRectPath(ctx, gx, scaleY, cellW, cellH, 8);
      if (g === r.grade) {
        ctx.fillStyle = P.green;
        ctx.fill();
        ctx.strokeStyle = P.green;
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.fillStyle = P.card;
        ctx.font = canvasFont(900, 36);
      } else {
        ctx.fillStyle = P.card;
        ctx.fill();
        ctx.strokeStyle = P.hair;
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.fillStyle = P.ink2;
        ctx.font = canvasFont(800, 34);
      }
      ctx.textAlign = "center";
      ctx.fillText(g, gx + cellW / 2, scaleY + 45);
    }
    ctx.textAlign = "left";

    // 9) 금액 영역 — 숨김 기본, 세이지 안내 박스
    var boxY = 946;
    var boxH = (showAmounts && r.amounts) ? 178 : 96;
    roundRectPath(ctx, PAD, boxY, GW, boxH, 14);
    ctx.fillStyle = P.sage;
    ctx.fill();
    ctx.strokeStyle = P.sageLine;
    ctx.lineWidth = 2;
    ctx.stroke();
    if (showAmounts && r.amounts) {
      ctx.fillStyle = P.green;
      ctx.font = canvasFont(700, 24);
      ctx.fillText("월 실수령액 약", PAD + 28, boxY + 38);
      ctx.fillStyle = P.green;
      ctx.font = canvasFont(900, 58);
      ctx.fillText(formatMan(r.amounts.netMonthly), PAD + 28, boxY + 96);
      ctx.fillStyle = P.ink2;
      ctx.font = canvasFont(600, 23);
      ctx.fillText(
        "월 세금·4대보험 합계 " + formatMan(r.amounts.totalMonthly) + " · 연봉의 " + r.amounts.rate + "%",
        PAD + 28, boxY + 130
      );
      ctx.fillText(
        "4대보험 월 " + formatMan(r.amounts.socialMonthly) + " · 소득세+지방세 월 " + formatMan(r.amounts.taxMonthly),
        PAD + 28, boxY + 158
      );
    } else {
      ctx.fillStyle = P.ink2;
      ctx.font = canvasFont(700, 28);
      ctx.textAlign = "center";
      ctx.fillText("금액은 숨김 · 화면에서 '금액 보기'로 확인", W / 2, boxY + 58);
      ctx.textAlign = "left";
    }

    // 10) 고지 · 출처 · 주소
    var ny = boxY + boxH + 34;
    ctx.fillStyle = P.ink2;
    ctx.font = canvasFont(600, 20);
    var afterNotice = wrapText(ctx, NOTICE, PAD, ny, GW, 30);
    ctx.fillText("출처: 국세청 2024년 귀속 총급여 · 국가데이터처 2024년 12월 월 보수", PAD, afterNotice + 32);
    // 한 줄 훅 — '내 연봉 몇 등'을 넘어 '내 월급으로 뭘 할 수 있는지'를 한 줄로
    ctx.fillStyle = P.ink;
    ctx.font = canvasFont(800, 28);
    ctx.fillText(HOOK, PAD, H - 118);
    ctx.fillStyle = P.green;
    ctx.font = canvasFont(800, 26);
    ctx.fillText(SITE_LABEL, PAD, H - 62);
    ctx.textAlign = "right";
    ctx.fillStyle = P.ink2;
    ctx.font = canvasFont(600, 20);
    ctx.fillText("직노20퍼센트 절세 레이더", X2, H - 62);
    ctx.textAlign = "left";
    return canvas;
  }

  // 스펙트럼 눈금 라벨 중심 x — 트랙 왼쪽(trackX)부터 너비(trackW)의 tick% 지점
  function spectrumTickX(tickPct, trackX, trackW) {
    return trackX + trackW * (Number(tickPct) / 100);
  }

  // ── 저장·공유 ───────────────────────────────────────────────────────────
  function isInAppBrowser(ua) {
    var s = ua == null ? ((global.navigator && global.navigator.userAgent) || "") : String(ua);
    return IN_APP_UA_RE.test(s);
  }

  function isAndroid(ua) {
    var s = ua == null ? ((global.navigator && global.navigator.userAgent) || "") : String(ua);
    return /Android/i.test(s);
  }

  // Android Chrome 직행 intent — 인앱 WebView 안에서 같은 주소를 Chrome 앱으로 연다.
  function buildChromeIntentUrl(url) {
    var u = String(url || SITE_URL).replace(/^https?:\/\//i, "");
    return "intent://" + u + "#Intent;scheme=https;package=com.android.chrome;end";
  }

  function canvasToDataUrl(canvas) {
    try {
      if (canvas && typeof canvas.toDataURL === "function") {
        var url = canvas.toDataURL("image/png");
        return url && url.indexOf("data:image") === 0 ? url : "";
      }
    } catch (e) { /* 캔버스 오염 등 */ }
    return "";
  }

  function isAbortError(err) {
    return !!(err && (err.name === "AbortError" || err.code === 20));
  }

  // 클립보드 복사: navigator.clipboard.writeText → 실패/미지원 시 hidden textarea + execCommand("copy")
  function copyText(text, nav, doc) {
    nav = nav || global.navigator || {};
    doc = doc || global.document;
    var s = String(text == null ? "" : text);
    var execCopy = function () {
      if (!doc || !doc.body || typeof doc.createElement !== "function") return false;
      var ta = null;
      try {
        ta = doc.createElement("textarea");
        ta.value = s;
        ta.setAttribute("readonly", "");
        if (ta.style) { ta.style.position = "fixed"; ta.style.top = "-1000px"; ta.style.opacity = "0"; }
        doc.body.appendChild(ta);
        if (typeof ta.focus === "function") ta.focus();
        if (typeof ta.select === "function") ta.select();
        if (typeof ta.setSelectionRange === "function") ta.setSelectionRange(0, s.length);
        var ok = !!(typeof doc.execCommand === "function" && doc.execCommand("copy"));
        if (typeof ta.remove === "function") ta.remove();
        else if (typeof doc.body.removeChild === "function") doc.body.removeChild(ta);
        return ok;
      } catch (e) {
        try { if (ta && typeof ta.remove === "function") ta.remove(); } catch (e2) { /* noop */ }
        return false;
      }
    };
    var clip = nav && nav.clipboard && typeof nav.clipboard.writeText === "function" ? nav.clipboard : null;
    if (clip) {
      var p = null;
      try { p = clip.writeText(s); } catch (e) { p = null; }
      if (p && typeof p.then === "function") {
        return Promise.resolve(p).then(function () { return true; }, function () { return execCopy(); });
      }
      if (p !== null) return Promise.resolve(true);
    }
    return Promise.resolve(execCopy());
  }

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

  // 공유 3단계 폴백 — 반환 mode:
  //   "shared"      파일(PNG) 포함 공유 성공
  //   "shared-text" 텍스트+링크 공유 성공
  //   "copied"      공유가 막혀/미지원이라 공유 문구+링크를 클립보드에 복사(→ PNG 길게 누르기 안내)
  //   "copy-failed" 복사까지 실패(→ PNG 길게 누르기 안내는 그대로)
  //   "aborted"     사용자가 공유 창을 스스로 취소(AbortError) — 아무 안내도 하지 않는다
  function attemptShare(fn) {
    var p;
    try { p = fn(); } catch (e) {
      return Promise.resolve(isAbortError(e) ? "abort" : "fail");
    }
    return Promise.resolve(p).then(function () { return "ok"; }, function (err) {
      return isAbortError(err) ? "abort" : "fail";
    });
  }

  function copyFallback(text, nav, doc) {
    return copyText(text, nav, doc).then(function (ok) { return ok ? "copied" : "copy-failed"; });
  }

  function shareTextOrCopy(text, nav, doc) {
    // 2순위: 텍스트+링크 공유
    if (nav && typeof nav.share === "function") {
      return attemptShare(function () {
        return nav.share({ title: "월급 성적표", text: text, url: SITE_URL });
      }).then(function (res) {
        if (res === "ok") return "shared-text";
        if (res === "abort") return "aborted";
        return copyFallback(text, nav, doc); // 3순위
      });
    }
    // 3순위: 인앱 WebView·데스크톱 등 Web Share 미지원 → 문구+링크 자동 복사
    return copyFallback(text, nav, doc);
  }

  function shareOrDownload(canvas, r, nav, doc) {
    nav = nav || global.navigator;
    doc = doc || global.document;
    var text = buildShareText(r);
    return canvasToBlob(canvas).then(function (blob) {
      // 1순위: 파일(PNG) 포함 공유
      if (nav && typeof nav.share === "function" && typeof nav.canShare === "function" && typeof File !== "undefined" && blob) {
        var file = null;
        try { file = new File([blob], fileNameFor(r), { type: "image/png" }); } catch (e) { file = null; }
        var canFiles = false;
        try { canFiles = !!file && !!nav.canShare({ files: [file] }); } catch (e2) { canFiles = false; }
        if (canFiles) {
          return attemptShare(function () {
            return nav.share({ files: [file], title: "월급 성적표", text: text });
          }).then(function (res) {
            if (res === "ok") return "shared";
            if (res === "abort") return "aborted";
            return shareTextOrCopy(text, nav, doc);
          });
        }
      }
      return shareTextOrCopy(text, nav, doc);
    });
  }

  // ── DOM 초기화 ──────────────────────────────────────────────────────────
  function init(opts) {
    opts = opts || {};
    var stats = opts.stats || global.SALARY_STATS;
    var doc = opts.document || global.document;
    if (!doc || !stats) return null;
    var taxCalc = opts.taxCalc || global.TaxCalc;
    var nav = opts.navigator || global.navigator || {};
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
    // 인앱 WebView용 PNG 길게 누르기 미리보기 모달
    var imgModal = $("imgModal");
    var imgModalImg = $("imgModalImg");
    var imgModalNote = $("imgModalNote");
    var imgModalCopy = $("imgModalCopy");
    var imgModalChrome = $("imgModalChrome");
    var imgModalClose = $("imgModalClose");
    var copyResetTimer = null;

    function closeImageModal() {
      if (!imgModal) return;
      imgModal.hidden = true;
      if (imgModalImg && typeof imgModalImg.removeAttribute === "function") imgModalImg.removeAttribute("src");
    }

    function openImageModal(dataUrl, note) {
      if (!imgModal || !dataUrl) return false;
      if (imgModalImg) imgModalImg.src = dataUrl;
      if (imgModalNote) imgModalNote.textContent = note || "이미지를 길게 눌러 저장하세요.";
      if (imgModalChrome) {
        var android = isAndroid(nav && nav.userAgent);
        imgModalChrome.hidden = !android;
        if (android) imgModalChrome.setAttribute("href", buildChromeIntentUrl(SITE_URL));
      }
      if (imgModalCopy) imgModalCopy.textContent = "링크 복사";
      imgModal.hidden = false;
      return true;
    }

    if (imgModalClose) imgModalClose.addEventListener("click", closeImageModal);
    if (imgModal) {
      imgModal.addEventListener("click", function (ev) {
        if (ev && ev.target === imgModal) closeImageModal(); // 배경 탭 닫기
      });
    }
    if (typeof doc.addEventListener === "function") {
      doc.addEventListener("keydown", function (ev) {
        if (ev && ev.key === "Escape" && imgModal && !imgModal.hidden) closeImageModal();
      });
    }
    if (imgModalCopy) {
      imgModalCopy.addEventListener("click", function () {
        copyText(SITE_URL, nav, doc).then(function (ok) {
          imgModalCopy.textContent = ok ? "링크를 복사했어요" : "복사에 실패했어요";
          if (typeof clearTimeout === "function" && copyResetTimer) clearTimeout(copyResetTimer);
          if (typeof setTimeout === "function") {
            copyResetTimer = setTimeout(function () { imgModalCopy.textContent = "링크 복사"; }, 1800);
          }
        });
      });
    }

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
        var track = card.querySelector(".spectrum-track");
        if (track) track.style.setProperty("--pin", pos + "%");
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
          if (errorEl) errorEl.hidden = true;
          for (var k = 0; k < presets.length; k++) {
            presets[k].classList.toggle("active", presets[k] === btn);
            presets[k].setAttribute("aria-pressed", presets[k] === btn ? "true" : "false");
          }
          // 프리셋은 입력칸 값만 채운다 — 결과는 '내 월급 성적표 보기 →'(또는 Enter)로만 연다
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
        // 인앱 WebView(<a download> silent fail) — 절대 "저장했어요"라고 하지 않고 PNG를 띄워 길게 눌러 저장하게 한다.
        if (isInAppBrowser(nav && nav.userAgent)) {
          var dataUrl = canvasToDataUrl(c);
          if (openImageModal(dataUrl, "이 브라우저에선 자동 저장이 막혀 있어요. 위 이미지를 길게 눌러 사진에 저장해 주세요.")) {
            if (shareStatus) shareStatus.textContent = "";
          } else if (shareStatus) {
            shareStatus.textContent = "이미지를 만들지 못했어요. 잠시 후 다시 시도해 주세요.";
          }
          return;
        }
        downloadCard(c, state.report, doc).then(function () {
          if (shareStatus) shareStatus.textContent = "다운로드를 시작했어요.";
        }).catch(function () {
          var fallback = canvasToDataUrl(c);
          if (!openImageModal(fallback, "다운로드가 막혀 있어요. 위 이미지를 길게 눌러 사진에 저장해 주세요.") && shareStatus) {
            shareStatus.textContent = "이미지 저장에 실패했어요.";
          }
        });
      });
    }

    var shareBtn = $("shareBtn");
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var c = ensureCanvas();
        if (!c) return;
        shareOrDownload(c, state.report, nav, doc).then(function (mode) {
          if (mode === "aborted") return; // 사용자가 공유 창을 스스로 닫음 — 에러·모달 없음
          if (mode === "shared" || mode === "shared-text") {
            if (shareStatus) shareStatus.textContent = "";
            return;
          }
          var copied = mode === "copied";
          if (shareStatus) {
            shareStatus.textContent = copied
              ? "이 브라우저에선 바로 공유가 막혀 있어 링크를 복사했어요. 이미지를 길게 눌러 저장해 주세요."
              : "이 브라우저에선 바로 공유가 막혀 있어요. 이미지를 길게 눌러 저장해 주세요.";
          }
          var shot = canvasToDataUrl(c);
          if (shot) {
            openImageModal(shot, copied
              ? "공유 문구와 링크를 복사했어요. 위 이미지를 길게 눌러 저장한 뒤 공유해 주세요."
              : "위 이미지를 길게 눌러 저장한 뒤 공유해 주세요.");
          }
        }).catch(function () {
          if (shareStatus) shareStatus.textContent = "공유를 취소했거나 지원되지 않아요.";
        });
      });
    }

    return {
      state: state,
      renderReport: renderReport,
      submitSalary: submitSalary,
      openImageModal: openImageModal,
      closeImageModal: closeImageModal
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
    SPECTRUM_TICKS: SPECTRUM_TICKS,
    isInAppBrowser: isInAppBrowser,
    isAndroid: isAndroid,
    buildChromeIntentUrl: buildChromeIntentUrl,
    spectrumTickX: spectrumTickX,
    canvasToDataUrl: canvasToDataUrl,
    isAbortError: isAbortError,
    copyText: copyText,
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
