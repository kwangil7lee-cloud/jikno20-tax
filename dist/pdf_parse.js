// 연말정산간소화 PDF에서 추출한 텍스트를 항목명 키워드로 읽는 방어적 파서.
// 금액은 원 단위 숫자를 만원 단위로 바꿔 반환한다. 못 읽은 항목은 넣지 않는다.
// 실제 간소화 PDF 양식은 기관·연도마다 달라, 읽은 값은 사용자가 확인·수정해야 한다.
(function (global) {
  "use strict";

  // 항목별 키워드 (긴 키워드를 먼저 검사해 부분 일치를 피한다)
  const FIELDS = [
    ["salary", ["총급여액", "총급여", "급여총액"]],
    ["marketTransit", [["전통시장사용분", "전통시장"], ["대중교통이용분", "대중교통"]], true],
    ["culture", ["문화체육사용분", "도서·공연", "도서공연", "영화관람료", "공연관람료"]],
    ["creditCard", ["신용카드사용분", "신용카드 사용금액", "신용카드"]],
    ["debitCash", [["직불카드등사용분", "직불·선불카드", "체크카드"], ["현금영수증"]], true],
    ["medical", ["의료비세액공제", "의료비 지출액", "의료비"]],
    ["insurance", ["보장성보험료", "보장성보험"]],
    ["pension", ["연금저축계좌", "연금저축 납입액", "연금저축"]],
    ["irp", ["개인형퇴직연금", "퇴직연금계좌", "IRP 납입액", "IRP"]],
    ["education", ["교육비세액공제", "교육비 지출액", "교육비"]],
    ["hometownDonation", ["고향사랑기부금", "고향사랑 기부금", "고향사랑기부"]],
    ["donation", ["일반기부금", "기부금세액공제", "기부금액", "기부금"]],
    ["rent", ["월세액세액공제", "월세 지급액", "월세액", "월세"]],
    ["cheongyak", ["주택청약종합저축", "주택마련저축", "청약저축 납입액", "청약저축"]],
  ];

  const AMOUNT_RE = /([0-9]{1,3}(?:,[0-9]{3})+|[0-9]{4,})\s*원?/g;

  function amountsAfter(text, index, windowSize) {
    const slice = text.slice(index, index + (windowSize || 80));
    const found = [];
    let m;
    AMOUNT_RE.lastIndex = 0;
    while ((m = AMOUNT_RE.exec(slice)) !== null) {
      const won = parseInt(m[1].replace(/,/g, ""), 10);
      if (won >= 10000) found.push(won / 10000); // 만원 단위, 1만원 미만은 연도·건수 등으로 보고 제외
    }
    return found;
  }

  function parseSimplificationText(text) {
    const clean = String(text || "").replace(/\s+/g, " ");
    const result = {};
    const matched = [];
    for (const [field, keywordGroups, sumGroups] of FIELDS) {
      const groups = Array.isArray(keywordGroups[0]) ? keywordGroups : [keywordGroups];
      let total = null;
      for (const keywords of groups) {
      let best = null;
      for (const keyword of keywords) {
        let from = 0;
        while (true) {
          const idx = clean.indexOf(keyword, from);
          if (idx === -1) break;
          // 일반기부금의 짧은 키워드 "기부금"이 고향사랑기부금을 잘못 잡지 않게 건너뛴다
          if (field === "donation" && clean.slice(Math.max(0, idx - 5), idx).trim() === "고향사랑") {
            from = idx + keyword.length;
            continue;
          }
          const amounts = amountsAfter(clean, idx + keyword.length, 40);
          if (amounts.length) {
            // 키워드 바로 뒤 첫 금액만 읽고, 같은 항목이 여러 번 나오면 가장 큰 값을 연간 합계로 본다
            const candidate = amounts[0];
            if (best === null || candidate > best) best = candidate;
          }
          from = idx + keyword.length;
        }
        if (best !== null) break; // 더 구체적인 키워드에서 찾았으면 짧은 키워드는 건너뜀
      }
      if (best !== null) total = sumGroups ? (total || 0) + best : best;
      }
      if (total !== null) {
        result[field] = Math.round(total * 10) / 10;
        matched.push(field);
      }
    }
    return { values: result, matched };
  }

  const api = { parseSimplificationText, FIELDS: FIELDS.map(([f]) => f) };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  global.PdfParse = api;
})(typeof window !== "undefined" ? window : globalThis);
