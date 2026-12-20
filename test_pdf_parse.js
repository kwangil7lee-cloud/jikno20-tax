// 실행: node test_pdf_parse.js
// 실제 간소화 PDF 샘플이 없어 합성 텍스트로 파서를 검증한다.
const assert = require("assert");
const { parseSimplificationText } = require("./pdf_parse.js");

const sample = `
2026년 귀속 연말정산간소화 자료
총급여액 60,000,000원
신용카드사용분 18,000,000원 직불·선불카드 4,000,000원 현금영수증 2,000,000원
전통시장사용분 800,000원 대중교통이용분 700,000원 도서·공연 500,000원
의료비 지출액 2,500,000원 보장성보험료 1,200,000원
연금저축계좌 납입액 6,000,000원 개인형퇴직연금 납입액 3,000,000원
교육비 지출액 3,000,000원 기부금액 500,000원 월세액 9,600,000원
주택청약종합저축 납입액 2,400,000원
`;

const { values, matched } = parseSimplificationText(sample);
assert.strictEqual(values.salary, 6000);
assert.strictEqual(values.creditCard, 1800);
assert.strictEqual(values.debitCash, 600); // 직불·선불카드 400 + 현금영수증 200 합산
assert.strictEqual(values.marketTransit, 150); // 전통시장 80 + 대중교통 70 합산
assert.strictEqual(values.culture, 50);
assert.strictEqual(values.medical, 250);
assert.strictEqual(values.insurance, 120);
assert.strictEqual(values.pension, 600);
assert.strictEqual(values.irp, 300);
assert.strictEqual(values.education, 300);
assert.strictEqual(values.donation, 50);
assert.strictEqual(values.rent, 960);
assert.strictEqual(values.cheongyak, 240);
assert.ok(matched.length >= 12);

// 못 읽은 항목은 비워둔다
const empty = parseSimplificationText("관련 없는 문서입니다. 2026년 자료");
assert.deepStrictEqual(empty.values, {});

// 연도·건수 같은 작은 숫자는 금액으로 읽지 않는다
const small = parseSimplificationText("의료비 2026년 3건");
assert.strictEqual(small.values.medical, undefined);

// 고향사랑기부금은 일반 기부금과 따로 읽는다 ("기부금" 부분 문자열에 걸리지 않게)
const hometown = parseSimplificationText("고향사랑기부금 150,000원");
assert.strictEqual(hometown.values.hometownDonation, 15);
assert.strictEqual(hometown.values.donation, undefined);
const hometown2 = parseSimplificationText("고향사랑 기부금 100,000원 일반기부금 500,000원");
assert.strictEqual(hometown2.values.hometownDonation, 10);
assert.strictEqual(hometown2.values.donation, 50);

console.log("test_pdf_parse: all tests passed");
