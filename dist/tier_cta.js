/* 내집컷(apt-radar) 연봉 연동 CTA — build_tax_site.py의 build_tier_url과 같은 규칙으로 링크를 만든다.
 * apt-radar build_site.py restoreFilterState가 읽는 파라미터:
 *   mode(LIVE/GAP), reg, cash(만원), goal, houses, hh300(0/1), inc(만원)
 * 기존 jikno20-tax 유입 링크와 같은 utm_source=tax를 유지하고 utm_campaign=salary_to_tier를 붙인다.
 */
(function () {
  var TIER_BASE_URL = "https://apt-radar-5gh.pages.dev/";
  var TIER_UTM_SOURCE = "tax";
  var TIER_UTM_CAMPAIGN = "salary_to_tier";
  var TIER_DEFAULT_CASH = 20000;
  var TIER_DEFAULT_TITLE = "방금 계산한 연봉 {n}만 원으로 내 집 몇 등급?";
  var TIER_DEFAULT_EMPTY = "연봉을 입력하면 내 집 등급이 바로 나와요";

  function normalizeSalary(value) {
    var n = Number(value);
    if (!isFinite(n) || n <= 0) return 0;
    return Math.round(n);
  }

  function buildTierUrl(salaryMan, cash) {
    var sal = normalizeSalary(salaryMan);
    var c = Number(cash);
    if (!isFinite(c) || c < 0) c = TIER_DEFAULT_CASH;
    c = Math.round(c);
    return TIER_BASE_URL + "?mode=LIVE&reg=ALL&cash=" + c + "&goal=MAX"
      + "&houses=1&hh300=1&inc=" + sal
      + "&utm_source=" + TIER_UTM_SOURCE + "&utm_campaign=" + TIER_UTM_CAMPAIGN;
  }

  function formatMan(n) {
    try {
      return Number(n).toLocaleString("ko-KR");
    } catch (e) {
      var parts = String(Math.round(Number(n))).split(".");
      parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ",");
      return parts.join(".");
    }
  }

  function update(root, salaryValue) {
    if (!root) return;
    var sal = normalizeSalary(salaryValue);
    var cash = Number(root.getAttribute("data-cash"));
    if (!isFinite(cash) || cash < 0) cash = TIER_DEFAULT_CASH;
    var link = root.querySelector(".tier-cta-btn");
    if (link) link.setAttribute("href", buildTierUrl(sal, cash));
    var title = root.querySelector(".tier-cta-title");
    if (title) {
      var tpl = root.getAttribute("data-title-template") || TIER_DEFAULT_TITLE;
      var empty = root.getAttribute("data-empty-title") || TIER_DEFAULT_EMPTY;
      title.textContent = sal > 0 ? tpl.replace("{n}", formatMan(sal)) : empty;
    }
    root.setAttribute("data-salary", String(sal));
  }

  function bind(root) {
    var chips = root.querySelectorAll(".tier-chip");
    for (var i = 0; i < chips.length; i++) {
      (function (chip) {
        chip.addEventListener("click", function () {
          var cash = Number(chip.getAttribute("data-cash"));
          if (!isFinite(cash) || cash < 0) cash = TIER_DEFAULT_CASH;
          root.setAttribute("data-cash", String(cash));
          for (var j = 0; j < chips.length; j++) {
            var on = chips[j] === chip;
            chips[j].classList.toggle("active", on);
            chips[j].setAttribute("aria-pressed", on ? "true" : "false");
          }
          update(root, root.getAttribute("data-salary"));
        });
      })(chips[i]);
    }
  }

  function initAll() {
    var roots = document.querySelectorAll(".tier-cta");
    for (var i = 0; i < roots.length; i++) bind(roots[i]);
  }

  window.TierCta = {
    normalizeSalary: normalizeSalary,
    buildTierUrl: buildTierUrl,
    update: update,
    initAll: initAll
  };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initAll);
  } else {
    initAll();
  }
})();
