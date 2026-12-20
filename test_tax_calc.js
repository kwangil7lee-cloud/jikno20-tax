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

// 국민연금 기준소득월액 상한: 2026년 1~6월 637만원, 7~12월 659만원
// 월 833.3만원이면 (637 + 659) * 6 * 4.75% = 369.36만원
near(T.socialInsurance(10000).pension, 369.36, "pension cap split 2026");
// 월 650만원이면 상반기는 상한 637만원, 하반기는 실제 월급 650만원 -> (637+650)*6*4.75% = 366.795
near(T.socialInsurance(7800).pension, 366.795, "pension half-year cap");

// 추가 인적공제: 경로우대 100만, 장애인 200만, 한부모 100만, 부녀자 50만(근로소득금액 3,000만 이하)
near(T.calculate({ salary: 5000, dependents: 1, seniorCount: 1 }).personalDeduction, 150 * 2 + 100, "senior extra");
near(T.calculate({ salary: 5000, dependents: 1, disabledCount: 1 }).personalDeduction, 150 * 2 + 200, "disabled extra");
near(T.calculate({ salary: 5000, familyCredit: "singleParent" }).personalDeduction, 150 + 100, "single parent");
near(T.calculate({ salary: 5000, familyCredit: "femaleHead" }).personalDeduction, 150, "female head over 30M income");
near(T.calculate({ salary: 3000, familyCredit: "femaleHead" }).personalDeduction, 150 + 50, "female head eligible");
near(T.calculate({ salary: 3000, familyCredit: "singleParent" }).personalDeduction, 150 + 100, "single parent overrides female");

// 출산·입양 세액공제: 첫째 30·둘째 50·셋째 이상 70
assert.strictEqual(T.calculate({ salary: 5000, birthCredit: 30 }).birthCredit, 30);
assert.strictEqual(T.calculate({ salary: 5000, birthCredit: 70 }).birthCredit, 70);

// 고향사랑기부금: 10만원 100/110, 15만원 11.09만, 30만원 14.59만
near(T.hometownDonationCredit(10), 9.0909, "hometown 10");
near(T.hometownDonationCredit(15), 11.0909, "hometown 15");
near(T.hometownDonationCredit(30), 14.5909, "hometown 30");
// 일반기부금 50만원은 15% = 7.5만, 고향사랑은 별도로 더해진다
near(T.calculate({ salary: 5000, donation: 50, hometownDonation: 15 }).hometownCredit, 11.0909, "hometown credit in calc");

// ISA 만기전환: 전환액도 기본 한도에 포함되고, 전환액의 10%(최대 300만)가 추가
const r6 = T.calculate({ salary: 5000, pension: 600, irp: 300, isa: 3000 });
near(r6.pensionBase, 900, "isa base cap");
near(r6.isaExtraBase, 300, "isa extra base cap");
near(r6.pensionEligible, 1200, "isa eligible total");
near(r6.pensionCredit, 180, "isa credit 15% of 1200");
const r7 = T.calculate({ salary: 6000, isa: 1000 });
near(r7.pensionBase, 900, "isa fills base");
near(r7.isaExtraBase, 100, "isa extra 10%");
near(r7.pensionEligible, 1000, "isa eligible");

// 9세 이상 자녀 수는 기본공제 대상 자녀 수를 넘을 수 없다
assert.strictEqual(T.calculate({ salary: 5000, children: 0, children9: 2 }).childCredit, 0);
assert.strictEqual(T.calculate({ salary: 5000, children: 1, children9: 3 }).childCredit, 25);
assert.strictEqual(T.calculate({ salary: 5000, children: 2, children9: 2 }).childCredit, 55);

// 카드 공제: 기본한도와 추가한도를 나눠 계산 (기본한도는 체크카드로, 추가한도는 전통시장·대중교통·문화로)
const c1 = T.cardDeduction({ salary: 6000, creditCard: 1800, debitCash: 600, marketTransit: 150, culture: 50, children: 1 });
near(c1.deduction, 300, "card default deduction");
near(c1.basic, 300, "card default basic");
near(c1.basicRemaining, 50, "card default basic remaining");
near(c1.additionalRemaining, 300, "card default additional remaining");
const c2 = T.cardDeduction({ salary: 6000, creditCard: 3000, marketTransit: 1000, children: 0 });
near(c2.deduction, 600, "card basic+additional cap");
near(c2.basicRemaining, 0, "card basic full");
near(c2.additionalRemaining, 0, "card additional full");
// 총급여 7,000만원 초과는 문화체육 사용액을 공제 대상에서 제외
const c3 = T.cardDeduction({ salary: 8000, creditCard: 0, debitCash: 0, marketTransit: 0, culture: 1000, children: 0 });
near(c3.deduction, 0, "culture not eligible over 7000");

// 기본한도가 남았을 때는 체크카드 기준 안내가 나온다 (추가한도 문구와 섞이지 않음)
const r8 = T.calculate({ salary: 6000, dependents: 1, children: 1, creditCard: 1800, debitCash: 600, marketTransit: 150, culture: 50, pension: 600, medical: 250, insurance: 100, donation: 50, cheongyak: 240 });
assert.ok(r8.actions.some(a => a.label.includes("기본한도가 50만원 남았습니다")), "card basic remaining action");
assert.ok(r8.actions.some(a => a.note.includes("체크카드·현금영수증 기준 약 166.7만원")), "card action note");

console.log("test_tax_calc: all tests passed");
