// 2026년 귀속 연말정산 예상 계산 (금액 단위: 만원)
// 근거: 소득세법 제47조·제50조·제51조·제55조·제59조·제59조의2·제59조의3·제59조의4,
// 조세특례제한법 제58조·제87조·제95조의2·제126조의2, 국세청 2026년 귀속 연말정산 안내.
// 추정 계산이며 실제 결정세액과 다를 수 있다.
(function (global) {
  "use strict";
  const num = (v) => Math.max(0, Number(v) || 0);
  const round1 = (v) => Math.round(v * 10) / 10;

  function earnedIncomeDeduction(salary) {
    let d;
    if (salary <= 500) d = salary * 0.7;
    else if (salary <= 1500) d = 350 + (salary - 500) * 0.4;
    else if (salary <= 4500) d = 750 + (salary - 1500) * 0.15;
    else if (salary <= 10000) d = 1200 + (salary - 4500) * 0.05;
    else d = 1475 + (salary - 10000) * 0.02;
    return Math.min(2000, d);
  }

  function incomeTax(taxBase) {
    const brackets = [
      [1400, 0.06, 0], [5000, 0.15, 126], [8800, 0.24, 576],
      [15000, 0.35, 1544], [30000, 0.38, 1994], [50000, 0.40, 2594],
      [100000, 0.42, 3594], [Infinity, 0.45, 6594],
    ];
    for (const [limit, rate, deduct] of brackets) {
      if (taxBase <= limit) return Math.max(0, taxBase * rate - deduct);
    }
    return 0;
  }

  function marginalRate(taxBase) {
    const limits = [1400, 5000, 8800, 15000, 30000, 50000, 100000];
    const rates = [0.06, 0.15, 0.24, 0.35, 0.38, 0.40, 0.42, 0.45];
    for (let i = 0; i < limits.length; i++) if (taxBase <= limits[i]) return rates[i];
    return 0.45;
  }

  function earnedTaxCreditLimit(salary) {
    if (salary <= 3300) return 74;
    if (salary <= 7000) return Math.max(66, 74 - (salary - 3300) * 0.008);
    if (salary <= 12000) return Math.max(50, 66 - (salary - 7000) * 0.5);
    return Math.max(20, 50 - (salary - 12000) * 0.5);
  }

  function earnedTaxCredit(salary, tax) {
    const raw = tax <= 130 ? tax * 0.55 : 71.5 + (tax - 130) * 0.3;
    return Math.min(raw, earnedTaxCreditLimit(salary));
  }

  // 2026년 4대보험 근로자 부담 추정
  // 국민연금 4.75% (기준소득월액 상한 2026.1~6월 637만원, 7~12월 659만원 / 하한 40·41만원)
  // 건강보험 3.595%, 장기요양 건강보험료의 13.14%, 고용보험 0.9%
  function socialInsurance(salary) {
    const monthly = salary / 12;
    const pensionBase = Math.min(monthly, 637) + Math.min(monthly, 659);
    const pension = pensionBase * 6 * 0.0475;
    const health = salary * 0.03595;
    const care = health * 0.1314;
    const employment = salary * 0.009;
    return { pension, health, care, employment, total: pension + health + care + employment };
  }

  function cardDeduction(input) {
    const salary = num(input.salary);
    const credit = num(input.creditCard);
    const debit = num(input.debitCash);
    const market = num(input.marketTransit);
    // 도서·공연 등 문화체육 30%는 총급여 7,000만원 이하만 적용
    const culture = salary <= 7000 ? num(input.culture) : 0;
    const totalUse = credit + debit + market + culture;
    const threshold = salary * 0.25;
    const gross = credit * 0.15 + debit * 0.3 + market * 0.4 + culture * 0.3;
    // 최저사용금액은 공제율 낮은 순서(신용 15% → 체크·문화 30% → 전통시장·대중교통 40%)로 차감
    let rest = threshold;
    let thresholdAlloc = 0;
    for (const [amount, rate] of [[credit, 0.15], [debit + culture, 0.3], [market, 0.4]]) {
      const used = Math.min(rest, amount);
      thresholdAlloc += used * rate;
      rest -= used;
    }
    const possible = totalUse > threshold ? Math.max(0, gross - thresholdAlloc) : 0;
    const children = Math.min(2, Math.floor(num(input.children)));
    const basicLimit = salary <= 7000 ? [300, 350, 400][children] : [250, 275, 300][children];
    const additionalLimit = salary <= 7000 ? 300 : 200;
    const additionalPossible = market * 0.4 + culture * 0.3;
    const basic = Math.min(possible, basicLimit);
    const additional = Math.min(Math.max(0, possible - basicLimit), additionalPossible, additionalLimit);
    const deduction = basic + additional;
    const basicRemaining = Math.max(0, basicLimit - basic);
    const additionalRemaining = Math.max(0, additionalLimit - additional);
    return {
      totalUse, threshold, possible, basicLimit, additionalLimit,
      additionalPossible, basic, additional, deduction,
      basicRemaining, additionalRemaining,
      remainingLimit: basicRemaining + additionalRemaining,
      remainingToThreshold: Math.max(0, threshold - totalUse),
    };
  }

  function childCredit(count) {
    const n = Math.floor(num(count));
    if (n <= 0) return 0;
    if (n === 1) return 25;
    return 55 + (n - 2) * 40;
  }

  // 고향사랑기부금 세액공제 (2026년 귀속, 한도 2,000만원)
  // 10만원 이하 100/110, 10만원 초과 20만원 이하 40%, 20만원 초과 15%
  function hometownDonationCredit(amount) {
    const x = Math.min(2000, num(amount));
    const first = Math.min(x, 10) * (100 / 110);
    const second = Math.max(0, Math.min(x, 20) - 10) * 0.4;
    const rest = Math.max(0, x - 20) * 0.15;
    return first + second + rest;
  }

  // 추가 인적공제 (소득세법 제51조): 경로우대 1명당 100만, 장애인 1명당 200만,
  // 한부모 100만, 부녀자 50만(종합소득금액 3,000만원 이하, 한부모와 중복 시 한부모만)
  function additionalPersonalDeduction(input, earnedDeduction) {
    const senior = Math.floor(num(input.seniorCount));
    const disabled = Math.floor(num(input.disabledCount));
    let own = 0;
    if (input.familyCredit === "singleParent") own = 100;
    else if (input.familyCredit === "femaleHead") {
      const laborIncome = Math.max(0, num(input.salary) - earnedDeduction);
      if (laborIncome <= 3000) own = 50;
    }
    return senior * 100 + disabled * 200 + own;
  }

  function calculate(raw) {
    const input = raw || {};
    const salary = num(input.salary);
    const dependents = Math.floor(num(input.dependents)); // 본인 제외 기본공제 대상 가족 수
    const children = Math.floor(num(input.children)); // 기본공제 대상 자녀 수 (카드 한도용)
    const children9 = Math.min(children, Math.floor(num(input.children9))); // 9세 이상 자녀 수 (기본공제 대상 자녀 범위 안)

    const earnedDeduction = earnedIncomeDeduction(salary);
    const additionalPersonal = additionalPersonalDeduction(input, earnedDeduction);
    const personalDeduction = 150 * (1 + dependents) + additionalPersonal;
    const social = socialInsurance(salary);
    const card = cardDeduction({ ...input, salary, children });
    const cheongyakPaid = num(input.cheongyak);
    const cheongyakDeduction = salary <= 7000 ? Math.min(cheongyakPaid, 300) * 0.4 : 0;

    const taxBase = Math.max(0, salary - earnedDeduction - personalDeduction
      - social.total - card.deduction - cheongyakDeduction);
    const calculatedTax = incomeTax(taxBase);
    const earnedCredit = earnedTaxCredit(salary, calculatedTax);
    const child = childCredit(children9);
    const birth = Math.min(70, num(input.birthCredit)); // 출산·입양 세액공제 (첫째 30·둘째 50·셋째 이상 70)

    const pensionPaid = num(input.pension);
    const irpPaid = num(input.irp);
    const isaPaid = num(input.isa);
    // ISA 만기 후 60일 이내 연금계좌 전환: 전환금액도 연금계좌 납입액에 포함되고,
    // 전환금액의 10%(최대 300만원)가 기본 한도(연금저축 600·합산 900)에 추가된다.
    const pensionBase = Math.min(900, Math.min(pensionPaid, 600) + irpPaid + isaPaid);
    const isaExtraBase = Math.min(300, isaPaid * 0.10);
    const pensionEligible = pensionBase + isaExtraBase;
    const pensionRate = salary <= 5500 ? 0.15 : 0.12;
    const pensionCredit = pensionEligible * pensionRate;

    const insuranceCredit = Math.min(num(input.insurance), 100) * 0.12;
    const medicalThreshold = salary * 0.03;
    const medicalExcess = Math.min(Math.max(0, num(input.medical) - medicalThreshold), 700);
    const medicalCredit = medicalExcess * 0.15;
    const educationCredit = num(input.education) * 0.15;
    const donation = num(input.donation);
    const donationCredit = Math.min(donation, 1000) * 0.15 + Math.max(0, donation - 1000) * 0.3;
    const hometown = num(input.hometownDonation);
    const hometownCredit = hometownDonationCredit(hometown);
    const specialCredit = insuranceCredit + medicalCredit + educationCredit + donationCredit + hometownCredit;
    const standardCredit = 13;
    const specialOrStandard = Math.max(specialCredit, standardCredit);

    const rentPaid = num(input.rent);
    const rentEligible = salary <= 8000;
    const rentRate = salary <= 5500 ? 0.17 : 0.15;
    const rentCredit = rentEligible ? Math.min(rentPaid, 1000) * rentRate : 0;

    const totalCredit = earnedCredit + child + birth + pensionCredit + specialOrStandard + rentCredit;
    const finalTax = Math.max(0, calculatedTax - totalCredit);
    const localTax = finalTax * 0.1;

    // 기납부세액 추정: 카드·연금·특별공제 없이 인적공제와 4대보험만 반영한 간이 추정
    const prepaidBase = Math.max(0, salary - earnedDeduction - personalDeduction - social.total);
    const prepaidTaxRaw = incomeTax(prepaidBase);
    const prepaidEstimate = Math.max(0, prepaidTaxRaw - earnedTaxCredit(salary, prepaidTaxRaw) - standardCredit);
    const prepaid = input.prepaid === "" || input.prepaid == null ? prepaidEstimate : num(input.prepaid);
    const refund = (prepaid - finalTax) * 1.1; // 지방소득세 포함, 양수면 환급

    const rate = marginalRate(taxBase);
    const pensionRemaining = Math.max(0, 900 - pensionBase);
    const pensionSaving = Math.min(pensionRemaining * pensionRate * 1.1, finalTax * 1.1);
    const actions = [];
    if (pensionRemaining > 0) {
      actions.push({
        label: `연금저축·IRP를 ${round1(pensionRemaining)}만원 더 넣으면`,
        saving: pensionSaving,
        note: pensionPaid < 600 ? "연금저축 600만원까지 먼저 채우는 순서가 유리합니다" : "연금저축 한도를 채웠으니 IRP로 넣어야 합니다",
      });
    }
    if (card.remainingToThreshold > 0) {
      actions.push({
        label: `카드 사용액이 총급여 25% 문턱까지 ${round1(card.remainingToThreshold)}만원 부족합니다`,
        saving: 0,
        note: "문턱을 넘는 금액부터 공제가 시작됩니다. 체크카드·현금영수증은 30%, 전통시장·대중교통은 40%입니다",
      });
    } else if (card.basicRemaining > 0) {
      actions.push({
        label: `카드 소득공제 기본한도가 ${round1(card.basicRemaining)}만원 남았습니다`,
        saving: Math.min(card.basicRemaining * rate * 1.1, finalTax * 1.1),
        note: `체크카드·현금영수증 기준 약 ${round1(card.basicRemaining / 0.3)}만원, 신용카드 기준 약 ${round1(card.basicRemaining / 0.15)}만원을 더 쓰면 기본한도를 채웁니다`,
      });
    } else if (card.additionalRemaining > 0) {
      actions.push({
        label: `카드 추가한도가 ${round1(card.additionalRemaining)}만원 남았습니다`,
        saving: Math.min(card.additionalRemaining * rate * 1.1, finalTax * 1.1),
        note: `전통시장·대중교통 기준 약 ${round1(card.additionalRemaining / 0.4)}만원`
          + (salary <= 7000 ? `, 도서·공연 등 문화체육 기준 약 ${round1(card.additionalRemaining / 0.3)}만원` : "")
          + "을 더 쓰면 추가한도를 채웁니다",
      });
    }
    if (salary <= 7000 && cheongyakPaid < 300) {
      const add = 300 - cheongyakPaid;
      actions.push({
        label: `주택청약에 ${round1(add)}만원 더 넣으면 (무주택 세대주·배우자 요건 충족 시)`,
        saving: add * 0.4 * rate * 1.1,
        note: "납입액 연 300만원 한도의 40% 소득공제, 무주택확인서 제출 필요",
      });
    }
    if (rentEligible && rentPaid > 0 && rentPaid < 1000) {
      actions.push({
        label: `월세 공제 한도까지 ${round1(1000 - rentPaid)}만원 남았습니다`,
        saving: Math.min((1000 - rentPaid) * rentRate * 1.1, finalTax * 1.1),
        note: "2026년 지급분 한도는 연 1,000만원입니다 (1,400만원은 2027년 지급분부터)",
      });
    }
    if (num(input.medical) > 0 && num(input.medical) <= medicalThreshold) {
      actions.push({
        label: `의료비가 총급여 3% 문턱까지 ${round1(medicalThreshold - num(input.medical))}만원 부족합니다`,
        saving: 0,
        note: "문턱을 넘는 의료비의 15%가 세액공제됩니다",
      });
    }

    return {
      salary, earnedDeduction, additionalPersonal, personalDeduction, social, card,
      cheongyakDeduction, taxBase, calculatedTax, earnedCredit,
      childCredit: child, birthCredit: birth,
      pensionBase, isaExtraBase, pensionEligible, pensionRate, pensionCredit, pensionRemaining,
      insuranceCredit, medicalCredit, medicalThreshold, educationCredit, donationCredit,
      hometownCredit, specialCredit, specialOrStandard, rentCredit, rentRate, rentEligible,
      totalCredit, finalTax, localTax, prepaid, prepaidEstimate, refund,
      marginalRate: rate, actions,
    };
  }

  const api = {
    calculate, earnedIncomeDeduction, incomeTax, cardDeduction, childCredit,
    socialInsurance, hometownDonationCredit, additionalPersonalDeduction,
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  global.TaxCalc = api;
})(typeof window !== "undefined" ? window : globalThis);
