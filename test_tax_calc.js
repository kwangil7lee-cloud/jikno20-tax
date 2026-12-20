// 실행: node test_tax_calc.js
const assert = require("assert");
const T = require("./tax_calc.js");
const near = (a, b, msg) => assert.ok(Math.abs(a - b) < 0.15, `${msg}: ${a} != ${b}`);

// 근로소득공제 (소득세법 제47조)
near(T.earnedIncomeDeduction(5000), 1225, "earned 5000");
near(T.earnedIncomeDeduction(7000), 1325, "earned 7000");
near(T.earnedIncomeDeduction(4500), 1200, "earned 4500");

// 소득세율 (제55조)
near(T.incomeTax(1400), 84, "tax 1400");
near(T.incomeTax(5000), 624, "tax 5000");
near(T.incomeTax(8800), 1536, "tax 8800");

// 자녀세액공제 (제59조의2, 2026년 귀속 9세 이상)
assert.strictEqual(T.childCredit(0), 0);
assert.strictEqual(T.childCredit(1), 25);
assert.strictEqual(T.childCredit(2), 55);
assert.strictEqual(T.childCredit(3), 95);

// 신용카드: 총급여 5,000만, 문턱 1,250만. 신용 1,500·체크 500·전통시장/대중교통 100·문화 50
// gross 430 - 문턱 차감 187.5 = 242.5
const card = T.cardDeduction({ salary: 5000, creditCard: 1500, debitCash: 500, marketTransit: 100, culture: 50, children: 0 });
near(card.deduction, 242.5, "card deduction");
assert.strictEqual(card.basicLimit, 300);

// 2026년 자녀 수별 카드 기본한도
assert.strictEqual(T.cardDeduction({ salary: 7000, children: 1 }).basicLimit, 350);
assert.strictEqual(T.cardDeduction({ salary: 7000, children: 2 }).basicLimit, 400);
assert.strictEqual(T.cardDeduction({ salary: 8000, children: 1 }).basicLimit, 275);
assert.strictEqual(T.cardDeduction({ salary: 8000, children: 2 }).basicLimit, 300);

// 문턱 미달이면 공제 0
near(T.cardDeduction({ salary: 5000, creditCard: 1000 }).deduction, 0, "card under threshold");

// 대표 케이스 1: 총급여 5,000만 1인 가구 (손계산 대조)
const r1 = T.calculate({
  salary: 5000, dependents: 0, children: 0, children9: 0,
  creditCard: 1500, debitCash: 500, marketTransit: 100, culture: 50,
  medical: 200, education: 0, insurance: 100, pension: 600, irp: 300,
  rent: 0, donation: 50, cheongyak: 240,
});
near(r1.social.total, 485.9, "social 5000");
near(r1.taxBase, 2800.6, "taxBase case1");
near(r1.calculatedTax, 294.1, "calculatedTax case1");
near(r1.pensionCredit, 135, "pension credit 15%");
near(r1.finalTax, 66.1, "finalTax case1");
near(r1.refund, 219.8, "refund case1 (지방소득세 포함)");

// 대표 케이스 2: 총급여 7,000만, 부양가족 2명(9세 이상 자녀 1명 포함)
const r2 = T.calculate({
  salary: 7000, dependents: 2, children: 1, children9: 1,
  creditCard: 2000, debitCash: 800, marketTransit: 200, culture: 100,
  medical: 300, education: 300, insurance: 100, pension: 600, irp: 0,
  rent: 0, donation: 100, cheongyak: 300,
});
near(r2.card.deduction, 387.5, "card case2");
near(r2.taxBase, 4037.3, "taxBase case2");
near(r2.finalTax, 231.1, "finalTax case2");
assert.ok(r2.pensionRemaining === 300, "irp room 300");

// 월세: 2026년 지급분 한도 1,000만, 총급여 5,000만은 17%
const r3 = T.calculate({ salary: 5000, rent: 1400 });
near(r3.rentCredit, 170, "rent cap 1000 x 17%");
// 총급여 8,000만 초과는 월세 공제 없음
near(T.calculate({ salary: 9000, rent: 1000 }).rentCredit, 0, "rent ineligible");

// 연금계좌 한도: 연금저축 600 + 합산 900
const r4 = T.calculate({ salary: 6000, pension: 900, irp: 900 });
near(r4.pensionBase, 900, "pension base cap");
near(r4.pensionCredit, 108, "pension credit 12%");

// 아무 공제도 없으면 표준세액공제 13만, 환급 0 (기납부 추정과 동일)
const r5 = T.calculate({ salary: 5000 });
near(r5.specialOrStandard, 13, "standard credit");
near(r5.refund, 0, "no deduction refund 0");

console.log("test_tax_calc: all tests passed");
