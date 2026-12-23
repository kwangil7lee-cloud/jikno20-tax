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

// ── 인앱 WebView 감지 (Threads·Instagram·카카오톡·네이버·라인·FB·Android wv) ──
const UA_THREADS_ANDROID = "Mozilla/5.0 (Linux; Android 15; SM-S928N Build/AP3A.240905.015; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/131.0.6778.135 Mobile Safari/537.36 Instagram 372.0.0.34.89 Android (35/15; 450dpi; 1080x2340; samsung; SM-S928N; e3q; s5e9941; ko_KR; 384595019) Barcelona/372.0.0.34.89";
const UA_INSTAGRAM_ANDROID = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/120.0.0.0 Mobile Safari/537.36 Instagram 320.0.0.0 Android";
const UA_KAKAO = "Mozilla/5.0 (Linux; Android 14; SM-S911N; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/120.0.0.0 Mobile Safari/537.36 KAKAOTALK 10.4.5";
const UA_NAVER = "Mozilla/5.0 (Linux; Android 14; SM-S911N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36 NAVER(inapp; search; 1.0.0)";
const UA_LINE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Line/14.0.0";
const UA_FB = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/120.0.0.0 Mobile Safari/537.36 [FB_IAB/FB4A;FBAV/450.0.0.0;]";
const UA_WV = "Mozilla/5.0 (Linux; Android 14; SM-S911N; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/120.0.0.0 Mobile Safari/537.36";
const UA_CHROME_ANDROID = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36";
const UA_SAFARI_IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1";
const UA_CHROME_DESKTOP = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36";
for (const ua of [UA_THREADS_ANDROID, UA_INSTAGRAM_ANDROID, UA_KAKAO, UA_NAVER, UA_LINE, UA_FB, UA_WV]) {
  assert.strictEqual(R.isInAppBrowser(ua), true, "in-app UA: " + ua);
}
for (const ua of [UA_CHROME_ANDROID, UA_SAFARI_IPHONE, UA_CHROME_DESKTOP, ""]) {
  assert.strictEqual(R.isInAppBrowser(ua), false, "normal UA: " + ua);
}
assert.strictEqual(R.isAndroid(UA_THREADS_ANDROID), true);
assert.strictEqual(R.isAndroid(UA_SAFARI_IPHONE), false);
assert.strictEqual(R.buildChromeIntentUrl(R.SITE_URL), "intent://jikno20-tax.pages.dev/salary.html#Intent;scheme=https;package=com.android.chrome;end");

// ── Data URL 만들기 ──────────────────────────────────────────────────────────
const DATA_URL = "data:image/png;base64,AAAA";
assert.strictEqual(R.canvasToDataUrl({ toDataURL: () => DATA_URL }), DATA_URL);
assert.strictEqual(R.canvasToDataUrl({ toDataURL: () => "" }), "");
assert.strictEqual(R.canvasToDataUrl({ toDataURL: () => { throw new Error("tainted"); } }), "");
assert.strictEqual(R.canvasToDataUrl(null), "");

// ── 스펙트럼 눈금 좌표 — 핀과 같은 선형 좌표(trackX + trackW * pct%) ────────
assert.deepStrictEqual(R.SPECTRUM_TICKS, [10, 30, 50, 70]);
near(R.spectrumTickX(10, 84, 912), 84 + 91.2, 1e-9, "10% tick");
near(R.spectrumTickX(30, 84, 912), 84 + 273.6, 1e-9, "30% tick");
near(R.spectrumTickX(50, 84, 912), 84 + 456, 1e-9, "50% tick");
near(R.spectrumTickX(70, 84, 912), 84 + 638.4, 1e-9, "70% tick");
// 46% 핀은 50% 눈금보다 왼쪽, 30% 눈금보다 오른쪽에 정확히 찍힌다(등간격 아님)
assert.ok(R.spectrumTickX(46, 84, 912) < R.spectrumTickX(50, 84, 912));
assert.ok(R.spectrumTickX(46, 84, 912) > R.spectrumTickX(30, 84, 912));

// Canvas drawCard가 눈금 라벨을 중앙 정렬로 정확한 트랙 좌표에 찍는지
const drawnText = [];
const fakeCtx = {
  beginPath() {}, closePath() {}, moveTo() {}, lineTo() {}, quadraticCurveTo() {},
  fill() {}, stroke() {}, fillRect() {}, strokeRect() {}, arc() {},
  measureText(t) { return { width: String(t).length * 10 }; },
  fillText(t, x, y) { drawnText.push({ t: String(t), x: x, y: y, align: this.textAlign }); },
};
const drawCanvas = { getContext: () => fakeCtx };
R.drawCard(drawCanvas, rep, {});
for (const tick of R.SPECTRUM_TICKS) {
  const hit = drawnText.find((d) => d.t === tick + "%");
  assert.ok(hit, "canvas tick label " + tick);
  assert.strictEqual(hit.align, "center");
  near(hit.x, 84 + 912 * (tick / 100), 1e-6, "canvas tick x " + tick);
}

// ── 클립보드 복사: clipboard → execCommand("copy") 폴백 ────────────────────
function makeCopyDoc(execResult) {
  const made = [];
  const doc = {
    body: { appendChild(el) { made.push(el); }, removeChild() {} },
    createElement(tag) {
      return { tagName: tag.toUpperCase(), value: "", style: {}, attrs: {}, setAttribute(k, v) { this.attrs[k] = v; }, select() {}, setSelectionRange() {}, focus() {}, remove() {} };
    },
    execCommand(cmd) { return cmd === "copy" && execResult; },
  };
  return { doc, made };
}

  // 프로미스 체인이 여러 단계라 시간을 흘려 보낼 때마다 조금씩: 충분히 돌린다
  async function flush(rounds) {
    rounds = rounds || 8;
    for (let i = 0; i < rounds; i++) await new Promise((r) => setTimeout(r, 0));
  }

(async () => {
  // 1) clipboard.writeText 성공
  let clipped = null;
  const navClip = { clipboard: { writeText: async (t) => { clipped = t; } } };
  assert.strictEqual(await R.copyText("링크", navClip, makeCopyDoc(false).doc), true);
  assert.strictEqual(clipped, "링크");
  // 2) clipboard 실패 → hidden textarea + execCommand 복사
  const c1 = makeCopyDoc(true);
  const navClipFail = { clipboard: { writeText: async () => { throw new Error("denied"); } } };
  assert.strictEqual(await R.copyText("공유 문구", navClipFail, c1.doc), true);
  assert.strictEqual(c1.made.length, 1);
  assert.strictEqual(c1.made[0].tagName, "TEXTAREA");
  assert.strictEqual(c1.made[0].value, "공유 문구");
  // 3) clipboard 없음(인앱 WebView) → execCommand
  const c2 = makeCopyDoc(true);
  assert.strictEqual(await R.copyText("공유 문구", {}, c2.doc), true);
  // 4) 둘 다 실패 → false
  assert.strictEqual(await R.copyText("공유 문구", {}, makeCopyDoc(false).doc), false);
  assert.strictEqual(await R.copyText("공유 문구", { clipboard: { writeText: async () => { throw new Error("denied"); } } }, makeCopyDoc(false).doc), false);

  // ── 공유 3단계 폴백 ────────────────────────────────────────────────────────
  const fakeCanvas = { toBlob: (cb) => cb(new Blob(["png"], { type: "image/png" })) };

  // (a) 1순위: 파일 포함 공유 성공
  let shared = null;
  const navFiles = { canShare: () => true, share: async (o) => { shared = o; } };
  assert.strictEqual(await R.shareOrDownload(fakeCanvas, rep, navFiles, makeCopyDoc(true).doc), "shared");
  assert.ok(shared.files && shared.files.length === 1);
  assert.ok(shared.text.includes("월급 성적표"));

  // (b) 파일 공유 거부(NotAllowedError) → 2순위 텍스트 공유 성공
  const calls = [];
  const navFilesFailTextOk = {
    canShare: () => true,
    share: async (o) => {
      calls.push(o);
      if (o.files) { const e = new Error("blocked"); e.name = "NotAllowedError"; throw e; }
    },
  };
  assert.strictEqual(await R.shareOrDownload(fakeCanvas, rep, navFilesFailTextOk, makeCopyDoc(true).doc), "shared-text");
  assert.strictEqual(calls.length, 2);
  assert.ok(calls[1].url === R.SITE_URL && calls[1].text.includes("월급 성적표"));

  // (c) 파일·텍스트 공유 모두 거부 → 3순위 문구+링크 복사
  let copiedText = null;
  const c3 = makeCopyDoc(true);
  const navAllFail = {
    canShare: () => true,
    share: async () => { const e = new Error("blocked"); e.name = "NotAllowedError"; throw e; },
    clipboard: { writeText: async (t) => { copiedText = t; } },
  };
  assert.strictEqual(await R.shareOrDownload(fakeCanvas, rep, navAllFail, c3.doc), "copied");
  assert.ok(copiedText.includes(R.SITE_URL) && copiedText.includes("B등급"));

  // (d) 사용자가 공유 창을 스스로 취소(AbortError) → "aborted", 텍스트 공유·복사 안 함
  let abortCalls = 0;
  let abortCopied = false;
  const navAbort = {
    canShare: () => true,
    share: async () => { abortCalls++; const e = new Error("cancel"); e.name = "AbortError"; throw e; },
    clipboard: { writeText: async () => { abortCopied = true; } },
  };
  assert.strictEqual(await R.shareOrDownload(fakeCanvas, rep, navAbort, makeCopyDoc(true).doc), "aborted");
  assert.strictEqual(abortCalls, 1);
  assert.strictEqual(abortCopied, false);

  // (e) 인앱 WebView(navigator.share 미지원・canShare 없음) → 3순위 복사
  let wvCopied = null;
  const navWebView = { userAgent: UA_THREADS_ANDROID, clipboard: { writeText: async (t) => { wvCopied = t; } } };
  assert.strictEqual(await R.shareOrDownload(fakeCanvas, rep, navWebView, makeCopyDoc(true).doc), "copied");
  assert.ok(wvCopied.includes(R.SITE_URL));

  // (f) 텍스트 공유만 지원: 성공 → shared-text, 취소 → aborted, 거부 → copied
  assert.strictEqual(await R.shareOrDownload(fakeCanvas, rep, { share: async () => {} }, makeCopyDoc(true).doc), "shared-text");
  assert.strictEqual(await R.shareOrDownload(fakeCanvas, rep, { share: async () => { const e = new Error("c"); e.name = "AbortError"; throw e; } }, makeCopyDoc(true).doc), "aborted");
  assert.strictEqual(await R.shareOrDownload(fakeCanvas, rep, { share: async () => { throw new Error("no"); }, clipboard: { writeText: async () => {} } }, makeCopyDoc(true).doc), "copied");
  // 복사까지 실패하면 copy-failed
  assert.strictEqual(await R.shareOrDownload(fakeCanvas, rep, {}, makeCopyDoc(false).doc), "copy-failed");
  // 동기 throw(제스처 아님)도 abort/fail로 처리
  assert.strictEqual(await R.shareOrDownload(fakeCanvas, rep, { share: () => { const e = new Error("c"); e.name = "AbortError"; throw e; } }, makeCopyDoc(true).doc), "aborted");

  // ── init: 프리셋 칩은 값만 채우고, 결과는 제출 버튼/Enter로만 ────────────
  const doc = makeFakeDocument();
  const app = R.init({ stats: STATS, taxCalc: T, document: doc, navigator: { userAgent: UA_CHROME_DESKTOP } });
  doc.el("salaryInput").value = "";
  doc.el("presets")[1].dispatch("click");  // 5천 칩
  assert.strictEqual(doc.el("salaryInput").value, "5000");
  assert.strictEqual(app.state.salary, 0, "프리셋 클릭만으로는 계산하지 않는다");
  assert.strictEqual(doc.el("reportSection").hidden, true, "프리셋 클릭만으로는 성적표가 열리지 않는다");
  assert.ok(doc.el("presets")[1].getAttribute("aria-pressed") === "true");
  assert.ok(doc.el("presets")[0].getAttribute("aria-pressed") === "false");
  // 프리셋 선택 후 나이대만 눌러도 아직 결과 없음
  doc.el("ages")[3].dispatch("click"); // 40대
  assert.strictEqual(app.state.age, "40");
  assert.strictEqual(doc.el("reportSection").hidden, true);
  // 제출 버튼(form submit)으로 그때 성적표가 열린다
  doc.el("salaryForm").dispatch("submit");
  assert.strictEqual(app.state.salary, 5000);
  assert.strictEqual(doc.el("reportSection").hidden, false);
  assert.strictEqual(doc.el("topPctLabel").textContent, "약 46%");
  assert.strictEqual(doc.el("gradeLetterSvg").textContent, "C");

  // ── init(인앱 Threads): '이미지 저장' → Data URL 미리보기 모달, 거짓 성공 문구 없음
  const docT = makeFakeDocument();
  const appT = R.init({ stats: STATS, taxCalc: T, document: docT, navigator: { userAgent: UA_THREADS_ANDROID, clipboard: { writeText: async (t) => { docT.clipboardText = t; } } } });
  docT.el("salaryInput").value = "5000";
  docT.el("ages")[3].dispatch("click"); // 40대
  docT.el("salaryForm").dispatch("submit");
  docT.el("saveBtn").dispatch("click");
  await flush();
  assert.strictEqual(docT.el("imgModal").hidden, false, "인앱 저장은 모달이 열린다");
  assert.strictEqual(docT.el("imgModalImg").src, DATA_URL, "모달 img에 Data URL 표시");
  assert.strictEqual(docT.el("shareStatus").textContent, "", "인앱에서 '저장했어요'라고 하지 않는다");
  assert.strictEqual(docT.createdTags.filter((t) => t === "a").length, 0, "인앱에선 a[download] 클릭 안 함");
  assert.strictEqual(docT.el("imgModalChrome").hidden, false, "Android에선 Chrome으로 열기 노출");
  assert.strictEqual(docT.el("imgModalChrome").getAttribute("href"), "intent://jikno20-tax.pages.dev/salary.html#Intent;scheme=https;package=com.android.chrome;end");
  // 닫기 버튼
  docT.el("imgModalClose").dispatch("click");
  assert.strictEqual(docT.el("imgModal").hidden, true);
  assert.strictEqual(docT.el("imgModalImg").getAttribute("src"), null);
  // 다시 열고 배경 탭 닫기
  docT.el("saveBtn").dispatch("click");
  assert.strictEqual(docT.el("imgModal").hidden, false);
  docT.el("imgModal").dispatch("click", { target: docT.el("imgModal") });
  assert.strictEqual(docT.el("imgModal").hidden, true);
  // 다시 열고 ESC 닫기
  docT.el("saveBtn").dispatch("click");
  docT.dispatchDoc("keydown", { key: "Enter" });
  assert.strictEqual(docT.el("imgModal").hidden, false, "ESC 이외 키는 닫지 않는다");
  docT.dispatchDoc("keydown", { key: "Escape" });
  assert.strictEqual(docT.el("imgModal").hidden, true);
  // 모달의 '링크 복사' 버튼
  docT.el("saveBtn").dispatch("click");
  docT.el("imgModalCopy").dispatch("click");
  await flush();
  assert.strictEqual(docT.clipboardText, R.SITE_URL);
  assert.ok(docT.el("imgModalCopy").textContent.includes("복사"));

  // ── init(iOS Instagram): Chrome으로 열기 숨김 ─────────────────────────────
  const docI = makeFakeDocument();
  R.init({ stats: STATS, taxCalc: T, document: docI, navigator: { userAgent: "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile Safari/604.1 Instagram 320.0" } });
  docI.el("salaryInput").value = "6000";
  docI.el("salaryForm").dispatch("submit");
  docI.el("saveBtn").dispatch("click");
  assert.strictEqual(docI.el("imgModal").hidden, false);
  assert.strictEqual(docI.el("imgModalChrome").hidden, true, "iOS에선 Chrome intent 숨김");

  // ── init(일반 Chrome): 기존 blob 다운로드 + 과장 없는 문구 ────────────────
  const docC = makeFakeDocument();
  R.init({ stats: STATS, taxCalc: T, document: docC, navigator: { userAgent: UA_CHROME_DESKTOP } });
  docC.el("salaryInput").value = "6000";
  docC.el("salaryForm").dispatch("submit");
  docC.el("saveBtn").dispatch("click");
  await flush();
  assert.strictEqual(docC.el("shareStatus").textContent, "다운로드를 시작했어요.");
  assert.strictEqual(docC.el("imgModal").hidden, true, "일반 브라우저는 모달 없이 다운로드");
  assert.strictEqual(docC.createdTags.filter((t) => t === "a").length, 1);

  // ── init(인앱 Threads): '공유하기' → 실패 시 자동 복사+모달+정확한 안내 ────
  const docS = makeFakeDocument();
  R.init({ stats: STATS, taxCalc: T, document: docS, navigator: { userAgent: UA_THREADS_ANDROID, clipboard: { writeText: async (t) => { docS.clipboardText = t; } } } });
  docS.el("salaryInput").value = "5000";
  docS.el("ages")[3].dispatch("click");
  docS.el("salaryForm").dispatch("submit");
  docS.el("shareBtn").dispatch("click");
  await flush();
  assert.strictEqual(docS.el("shareStatus").textContent, "이 브라우저에선 바로 공유가 막혀 있어 링크를 복사했어요. 이미지를 길게 눌러 저장해 주세요.");
  assert.ok(docS.clipboardText.includes(R.SITE_URL));
  assert.strictEqual(docS.el("imgModal").hidden, false);
  assert.strictEqual(docS.el("imgModalImg").src, DATA_URL);

  // ── init: 공유 취소(AbortError) → 에러/모달 없음 ─────────────────────────
  const docA = makeFakeDocument();
  R.init({
    stats: STATS, taxCalc: T, document: docA,
    navigator: {
      userAgent: UA_CHROME_ANDROID,
      canShare: () => true,
      share: async () => { const e = new Error("cancel"); e.name = "AbortError"; throw e; },
    },
  });
  docA.el("salaryInput").value = "6000";
  docA.el("salaryForm").dispatch("submit");
  docA.el("shareBtn").dispatch("click");
  await flush();
  assert.strictEqual(docA.el("shareStatus").textContent, "");
  assert.strictEqual(docA.el("imgModal").hidden, true);

  console.log("test_salary_report: all tests passed");
})().catch((e) => { console.error(e && e.stack || e); process.exit(1); });

// ── init 테스트용 가짜 DOM ──────────────────────────────────────────────────
function makeFakeDocument() {
  const byId = {};
  const docListeners = {};
  const createdTags = [];
  const state = { createdTags, clipboardText: null, docs: null };

  function fakeEl(id, tag) {
    const listeners = {};
    const attrs = {};
    const el = {
      id: id,
      tagName: (tag || "div").toUpperCase(),
      style: { setProperty: function (k, v) { this[k] = v; } },
      hidden: false,
      textContent: "",
      value: "",
      src: "",
      classList: {
        _on: {},
        toggle: function (c, on) { this._on[c] = !!on; },
        add: function (c) { this._on[c] = true; },
        remove: function (c) { this._on[c] = false; },
        contains: function (c) { return !!this._on[c]; },
      },
      setAttribute: function (k, v) { attrs[k] = String(v); },
      getAttribute: function (k) { return Object.prototype.hasOwnProperty.call(attrs, k) ? attrs[k] : null; },
      removeAttribute: function (k) { delete attrs[k]; },
      addEventListener: function (ev, fn) { (listeners[ev] = listeners[ev] || []).push(fn); },
      dispatch: function (ev, payload) { (listeners[ev] || []).forEach(function (fn) { fn(payload || { preventDefault: function () {} }); }); },
      querySelectorAll: function () { return []; },
      querySelector: function () { return null; },
      focus: function () {},
      remove: function () {},
      appendChild: function () {},
    };
    return el;
  }

  const el = function (id) { return byId[id] || null; };
  const register = function (id, tag) { byId[id] = fakeEl(id, tag); return byId[id]; };

  register("salaryForm", "form");
  register("salaryInput", "input");
  register("formError", "p");
  register("reportSection", "section");
  register("reportCard", "article");
  register("amountsBox", "div");
  register("amountsToggle", "button");
  register("shareStatus", "p");
  register("saveBtn", "button");
  register("shareBtn", "button");
  register("gradeLetter", "span");
  register("gradeLetterSvg", "text");
  register("gradeTitle", "div");
  register("reportBasis", "div");
  register("topPctLabel", "strong");
  register("spectrumPin", "span");
  register("netMonthly", "strong");
  register("deductMonthly", "strong");
  register("deductBreakdown", "strong");
  register("deductRate", "strong");
  register("aptCta", "a");
  register("yearEndCta", "a");
  register("imgModal", "div");
  register("imgModalImg", "img");
  register("imgModalNote", "p");
  register("imgModalCopy", "button");
  register("imgModalChrome", "a");
  register("imgModalClose", "button");
  byId.reportSection.hidden = true;
  byId.imgModal.hidden = true;
  byId.imgModalChrome.hidden = true;

  const track = fakeEl("spectrumTrack", "div");
  byId.reportCard.querySelectorAll = function () { return []; };
  byId.reportCard.querySelector = function (sel) { return sel === ".spectrum-track" ? track : null; };

  const canvas = {
    width: 1080,
    height: 1350,
    toDataURL: function () { return DATA_URL; },
    toBlob: function (cb) { cb(new Blob(["png"], { type: "image/png" })); },
    getContext: function () {
      return {
        beginPath() {}, closePath() {}, moveTo() {}, lineTo() {}, quadraticCurveTo() {},
        fill() {}, stroke() {}, fillRect() {}, strokeRect() {}, arc() {},
        measureText(t) { return { width: String(t).length * 10 }; },
        fillText() {},
      };
    },
  };
  byId.cardCanvas = canvas;

  // 프리셋 칩 2개(3천·5천) + 나이대 칩 5개(all·20·30·40·50)
  const presets = [];
  [[3000, "3천"], [5000, "5천"]].forEach(function (p) {
    const b = fakeEl("preset" + p[0], "button");
    b.setAttribute("data-salary", String(p[0]));
    b.setAttribute("aria-pressed", "false");
    presets.push(b);
  });
  const ages = [];
  ["all", "20", "30", "40", "50"].forEach(function (k) {
    const b = fakeEl("age" + k, "button");
    b.setAttribute("data-age", k);
    b.setAttribute("aria-pressed", k === "all" ? "true" : "false");
    if (k === "all") b.classList.add("active");
    ages.push(b);
  });
  byId.presets = presets;
  byId.ages = ages;

  const doc = {
    el: el,
    getElementById: function (id) { return el(id); },
    querySelectorAll: function (sel) {
      if (sel.indexOf("data-salary") >= 0) return presets;
      if (sel.indexOf("data-age") >= 0) return ages;
      return [];
    },
    createElement: function (tag) {
      createdTags.push(String(tag).toLowerCase());
      const e = fakeEl("created_" + createdTags.length, tag);
      if (tag === "a") { e.click = function () { e.clicked = true; }; e.href = ""; e.download = ""; }
      return e;
    },
    execCommand: function (cmd) { return cmd === "copy"; },
    addEventListener: function (ev, fn) { (docListeners[ev] = docListeners[ev] || []).push(fn); },
    body: { appendChild: function () {}, removeChild: function () {} },
    get clipboardText() { return state.clipboardText; },
    set clipboardText(v) { state.clipboardText = v; },
    get createdTags() { return state.createdTags; },
    dispatchDoc: function (ev, payload) { (docListeners[ev] || []).forEach(function (fn) { fn(payload || {}); }); },
  };
  return doc;
}
