// 실행: node test_result_card.js
const assert = require("assert");
const R = require("./result_card.js");
const T = require("./tax_calc.js");

// 총급여는 구간으로만 표기 (정확한 금액 노출 방지)
assert.strictEqual(R.salaryBand(6370), "총급여 6,000만원대");
assert.strictEqual(R.salaryBand(5000), "총급여 5,000만원대");
assert.strictEqual(R.salaryBand(0), "총급여 0만원대");

// 고지 문구와 연결 주소
assert.ok(R.DISCLAIMER.includes("참고용"));
assert.ok(R.DISCLAIMER.includes("100% 정확한 금액이 아니"));
assert.strictEqual(R.APT_RADAR_URL, "https://apt-radar-5gh.pages.dev/?utm_source=tax");
assert.ok(R.CALC_URL.includes("jikno20-tax.pages.dev"));

// 카드 요약: 환급/추징 제목, 핵심 공제 상위 4개, 브랜드·고지 포함
const input = { salary: 6370, dependents: 1, children: 1, children9: 0, creditCard: 1800, debitCash: 600, pension: 600, insurance: 100, medical: 250, donation: 50, cheongyak: 240 };
const result = T.calculate(input);
const s = R.buildCardSummary(input, result);
assert.strictEqual(s.brand, "직노20퍼센트 절세 레이더");
assert.ok(s.title.includes(result.refund >= 0 ? "예상 환급액" : "예상 추가 납부액"));
assert.strictEqual(s.salaryBand, "총급여 6,000만원대");
assert.ok(s.items.length > 0 && s.items.length <= 4);
assert.ok(s.items.every((i) => i.name && i.value.endsWith("만원")));
assert.strictEqual(s.disclaimer, R.DISCLAIMER);

// 추징 케이스 제목
const s2 = R.buildCardSummary({ salary: 9000 }, { refund: -120, card: { deduction: 0 }, pensionCredit: 0, specialOrStandard: 13, rentCredit: 0, cheongyakDeduction: 0, childCredit: 0 });
assert.ok(s2.title.includes("추가 납부액"));
assert.strictEqual(s2.amount, "120만원");

// 공유 폴백: Web Share 없으면 다운로드 경로
(async () => {
  const fakeCanvas = { toBlob: (cb) => cb(new Blob(["png"], { type: "image/png" })) };
  let clicked = false;
  const fakeDoc = {
    createElement: () => ({ click: () => { clicked = true; }, remove: () => {} }),
    body: { appendChild: () => {} },
  };
  const mode = await R.shareOrDownload(fakeCanvas, s, {}, fakeDoc);
  assert.strictEqual(mode, "downloaded");
  assert.ok(clicked);

  // 파일 공유 가능하면 shared
  let shared = null;
  const fakeNav = { canShare: () => true, share: async (o) => { shared = o; } };
  const mode2 = await R.shareOrDownload(fakeCanvas, s, fakeNav, fakeDoc);
  assert.strictEqual(mode2, "shared");
  assert.ok(shared.files && shared.files.length === 1);
  assert.ok(shared.text.includes("참고용"));

  console.log("test_result_card: all tests passed");
})().catch((e) => { console.error(e); process.exit(1); });
