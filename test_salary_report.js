// 실행: node test_salary_report.js  (또는 quickjs 러너에서 SALARY_STATS 전역을 먼저 주입)
const assert = require("assert");
const T = require("./tax_calc.js");
const R = require("./salary_report.js");
const STATS = (typeof SALARY_STATS !== "undefined") ? SALARY_STATS : require("./salary_stats.json");

const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) < tol, `${msg}: ${a} != ${b}`);

// ── 입력 파싱: 만원/원/한글 단위 ─────────────────────────────────────────────
assert.strictEqual(R.parseSalaryInput("5000"), 5000);
assert.strictEqual(R.parseSalaryInput("5,000"), 5000);
assert.strictEqual(R.parseSalaryInput(" 6000 "), 6000);
assert.strictEqual(R.parseSalaryInput("5천"), 5000);
assert.strictEqual(R.parseSalaryInput("5천만"), 5000);
assert.strictEqual(R.parseSalaryInput("1억"), 10000);
assert.strictEqual(R.parseSalaryInput("1.5억"), 15000);
assert.strictEqual(R.parseSalaryInput("50,000,000"), 5000);
assert.strictEqual(R.parseSalaryInput("50,000,000원"), 5000);
assert.strictEqual(R.parseSalaryInput("5000만원"), 5000);
for (const bad of ["", "0", "abc", "-5000", null, undefined, "0원"]) {
  assert.strictEqual(R.parseSalaryInput(bad), 0, "bad input " + bad);
}

// ── 전체: 국세청 2024년 귀속 총급여 구간 경계(4-2-4) ─────────────────────────
near(R.percentile(5000, "all", STATS).pct, 30.03, 0.01, "5000만 → 상위 30.03%");
near(R.percentile(6000, "all", STATS).pct, 22.60, 0.01, "6000만 → 상위 22.60%");
near(R.percentile(8000, "all", STATS).pct, 13.08, 0.01, "8000만 → 상위 13.08%");
near(R.percentile(10000, "all", STATS).pct, 7.33, 0.01, "1억 → 상위 7.33%");
near(R.percentile(4000, "all", STATS).pct, 40.75, 0.01, "4000만 → 상위 40.75%");
near(R.percentile(3000, "all", STATS).pct, 56.55, 0.01, "3000만 → 상위 56.55%");
near(R.percentile(7000, "all", STATS).pct, (22.60 + 13.08) / 2, 0.05, "7000만 구간 보간");
assert.strictEqual(R.percentile(100000, "all", STATS).capped, false);
assert.strictEqual(R.percentile(200000, "all", STATS).capped, true);
assert.strictEqual(R.percentile(0, "all", STATS), null);
// 잘못된 나이대는 전체로 떨어진다
near(R.percentile(6000, "99", STATS).pct, 22.60, 0.01, "unknown age falls back to all");

// ── 나이대: 국가데이터처 2024년 12월 연령대별 월 보수 분포 ──────────────────
// 30대 연봉 5,000만 = 월 416.7만 → 350~450 구간 보간 ≈ 36.3%
near(R.percentile(5000, "30", STATS).pct, 36.3, 0.15, "30대 5000만");
near(R.percentile(4000, "30", STATS).pct, 53.4, 0.2, "30대 4000만");
near(R.percentile(10000, "30", STATS).pct, 5.43, 0.15, "30대 1억");
// 20대 연봉 5,000만 = 월 416.7만 → 350~450 구간 ≈ 13.9%
near(R.percentile(5000, "20", STATS).pct, 13.9, 0.15, "20대 5000만");
near(R.percentile(5000, "40", STATS).pct, 45.8, 0.3, "40대 5000만");
near(R.percentile(6000, "50", STATS).pct, 30.8, 0.2, "50대 6000만");
// 최고 구간(월 1,000만원 이상)은 상한이 없어 '이내'로 표시
const top20 = R.percentile(13000, "20", STATS);
assert.strictEqual(top20.capped, true);
assert.strictEqual(R.formatPctLabel(top20), "0.2% 이내");

// ── 등급 컷: 내집컷 성적표와 같은 5/15/35/60 ────────────────────────────────
assert.strictEqual(R.gradeForPct(3), "S");
assert.strictEqual(R.gradeForPct(5), "S");
assert.strictEqual(R.gradeForPct(5.01), "A");
assert.strictEqual(R.gradeForPct(15), "A");
assert.strictEqual(R.gradeForPct(15.01), "B");
assert.strictEqual(R.gradeForPct(35), "B");
assert.strictEqual(R.gradeForPct(35.01), "C");
assert.strictEqual(R.gradeForPct(60), "C");
assert.strictEqual(R.gradeForPct(60.01), "D");
assert.strictEqual(R.gradeTitle("B"), "탄탄한 중상위");
assert.strictEqual(R.gradeTitle("D"), "지금부터 쌓는 구간");
assert.deepStrictEqual(R.GRADE_ORDER, ["S", "A", "B", "C", "D"]);

// ── 표시 문구 ───────────────────────────────────────────────────────────────
assert.strictEqual(R.formatPctLabel({ pct: 23.4, capped: false }), "약 23%");
assert.strictEqual(R.formatPctLabel({ pct: 7.33, capped: false }), "약 7.3%");
assert.strictEqual(R.formatPctLabel({ pct: 0.05, capped: false }), "0.1% 이내");
assert.strictEqual(R.formatPctLabel({ pct: 0.2, capped: true }), "0.2% 이내");
assert.strictEqual(R.formatMan(415), "415만원");
assert.ok(R.NOTICE.includes("공개 통계"));
assert.ok(R.NOTICE.includes("실제 순위와 다를 수 있습니다"));
assert.strictEqual(R.HOOK, "인증 없이 10초 · 내 월급으로 갈 수 있는 집과 절세까지");
assert.strictEqual(R.SITE_LABEL, "jikno20-tax.pages.dev/salary.html");
assert.strictEqual(R.SITE_URL, "https://jikno20-tax.pages.dev/salary.html");

// ── 라이트 페이퍼 에디토리얼 캔버스 팔레트 ─────────────────────────────────
assert.strictEqual(R.THEMES.B.paper, "#F5F3EE");
assert.strictEqual(R.THEMES.B.card, "#FFFFFF");
assert.strictEqual(R.THEMES.B.frame, "#14171A");
assert.strictEqual(R.THEMES.B.green, "#0D6B52");
assert.strictEqual(R.THEMES.S, R.THEMES.D);

// ── 실수령·세금·4대보험: tax_calc.js(2026년) 재사용 ─────────────────────────
const a5 = R.buildAmounts(5000, T);
assert.strictEqual(a5.netMonthly, 352);
assert.strictEqual(a5.socialMonthly, 40);
assert.strictEqual(a5.taxMonthly, 24);
assert.strictEqual(a5.totalMonthly, 64);
near(a5.rate, 15.4, 0.01, "5000만 공제 비율");
const a6 = R.buildAmounts(6000, T);
assert.strictEqual(a6.netMonthly, 415);
assert.strictEqual(a6.socialMonthly, 49);
assert.strictEqual(a6.taxMonthly, 36);
assert.strictEqual(a6.totalMonthly, 85);

// ── CTA 링크 (UTM·inc) ──────────────────────────────────────────────────────
assert.strictEqual(
  R.buildAptUrl(6000),
  "https://apt-radar-5gh.pages.dev/?utm_source=salary&utm_campaign=salary_report&inc=6000"
);
assert.ok(R.buildAptUrl(0).endsWith("&inc=0"));
assert.ok(R.buildAptUrl("abc").endsWith("&inc=0"));
assert.ok(R.buildAptUrl(-100).endsWith("&inc=0"));
assert.strictEqual(R.buildYearEndUrl(), "./?utm_source=salary&utm_campaign=salary_report");

// ── 보고서 조립 ─────────────────────────────────────────────────────────────
const rep = R.buildReport(6000, "all", T, STATS);
assert.strictEqual(rep.grade, "B");
assert.strictEqual(rep.title, "탄탄한 중상위");
assert.strictEqual(rep.pctLabel, "약 23%");
assert.strictEqual(rep.salaryText, "6,000만원");
assert.strictEqual(rep.ageKey, "all");
assert.ok(rep.basisLabel.includes("국세청"));
assert.ok(rep.basisLabel.includes("2024년 귀속"));
assert.strictEqual(rep.amounts.netMonthly, 415);
const rep30 = R.buildReport(5000, "30", T, STATS);
assert.strictEqual(rep30.grade, "C");
assert.strictEqual(rep30.ageLabel, "30대");
assert.ok(rep30.basisLabel.includes("30대"));
assert.ok(rep30.basisLabel.includes("2024년 12월"));
const rep50 = R.buildReport(8000, "50", T, STATS);
assert.ok(rep50.basisLabel.includes("50대(50~59세)"));
const repA = R.buildReport(12000, "all", T, STATS);
assert.strictEqual(repA.grade, "A");
// 상위 5% 이내 → S
assert.strictEqual(R.buildReport(15000, "all", T, STATS).grade, "S");
assert.strictEqual(R.buildReport(20000, "all", T, STATS).grade, "S");

// ── 공유 문구 ────────────────────────────────────────────────────────────────
const share = R.buildShareText(rep);
assert.ok(share.includes("B등급"));
assert.ok(share.includes("탄탄한 중상위"));
assert.ok(share.includes("약 23%"));
assert.ok(share.includes(R.HOOK));
assert.ok(share.includes("https://jikno20-tax.pages.dev/salary.html"));

// ── 공유 폴백: Web Share 없으면 다운로드 ────────────────────────────────────
(async () => {
  const fakeCanvas = { toBlob: (cb) => cb(new Blob(["png"], { type: "image/png" })) };
  let clicked = false;
  const fakeDoc = {
    createElement: () => ({ click: () => { clicked = true; }, remove: () => {} }),
    body: { appendChild: () => {} },
  };
  const mode = await R.shareOrDownload(fakeCanvas, rep, {}, fakeDoc);
  assert.strictEqual(mode, "downloaded");
  assert.ok(clicked);

  let shared = null;
  const fakeNav = { canShare: () => true, share: async (o) => { shared = o; } };
  const mode2 = await R.shareOrDownload(fakeCanvas, rep, fakeNav, fakeDoc);
  assert.strictEqual(mode2, "shared");
  assert.ok(shared.files && shared.files.length === 1);
  assert.ok(shared.text.includes("월급 성적표"));

  console.log("test_salary_report: all tests passed");
})().catch((e) => { console.error(e); process.exit(1); });
