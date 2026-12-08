// Project filter and search on the home page.
// Progressive enhancement: without JavaScript every project is listed and the
// filter bar stays hidden.
(function () {
  "use strict";

  function init() {
    var bar = document.querySelector(".filters");
    if (!bar) return;
    var buttons = bar.querySelectorAll("button[data-filter]");
    var input = bar.querySelector("input[type=search]");
    var cards = document.querySelectorAll(".card");
    var empty = document.querySelector(".no-results");
    var active = "";

    function apply() {
      var query = (input.value || "").trim().toLowerCase();
      var terms = query ? query.split(/\s+/) : [];
      var shown = 0;
      cards.forEach(function (card) {
        var okCategory = !active || card.getAttribute("data-category") === active;
        var text = card.getAttribute("data-search") || "";
        var okSearch = terms.every(function (t) { return text.indexOf(t) !== -1; });
        var visible = okCategory && okSearch;
        card.hidden = !visible;
        if (visible) shown++;
      });
      empty.hidden = shown !== 0;
    }

    buttons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        active = btn.getAttribute("data-filter");
        buttons.forEach(function (b) { b.setAttribute("aria-pressed", String(b === btn)); });
        apply();
      });
    });
    input.addEventListener("input", apply);

    // A link such as /?area=Networking opens the page with that filter on.
    var params = new URLSearchParams(window.location.search);
    var area = params.get("area");
    if (area) {
      buttons.forEach(function (b) { if (b.getAttribute("data-filter") === area) b.click(); });
    }
    bar.hidden = false;
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
