/* The Seax: "Find your school" for the 2026 GCSE results analysis (weekend feature, 4 Dec 2026).
   Any element with class "seax-slookup" and data-src="/data/schools/....json" becomes a search box and an area menu
   for every state secondary in Essex, Southend and Thurrock, showing its 2026 GCSE results against England. */
(function () {
  "use strict";
  var CSS = ".seax-slookup{margin:26px 0;border:1px solid #d8e1ef;border-top:5px solid #3f6fb5;border-radius:6px;background:#f9fbfe;padding:18px 18px 14px;font-size:15px;line-height:1.45;color:#1a1a1a}" +
    ".seax-slookup h3{margin:0 0 4px;font-size:21px;line-height:1.2}" +
    ".seax-slookup .sl-intro{margin:0 0 12px;color:#555;font-size:14px}" +
    ".seax-slookup input,.seax-slookup select{width:100%;box-sizing:border-box;font:inherit;font-size:16px;padding:10px 12px;border:2px solid #3f6fb5;border-radius:6px;background:#fff;color:#111}" +
    ".seax-slookup select{margin-top:8px;cursor:pointer}" +
    ".seax-slookup .sl-out{margin-top:12px}" +
    ".seax-slookup .sl-card{background:#fff;border:1px solid #dfe6f1;border-radius:6px;padding:12px;margin:0 0 10px}" +
    ".seax-slookup .sl-name{font-size:17px;font-weight:800;margin:0}" +
    ".seax-slookup .sl-tag{display:inline-block;font-size:11.5px;font-weight:700;color:#8a1020;background:#fbe7ea;border-radius:99px;padding:0 7px;margin-left:6px;vertical-align:2px}" +
    ".seax-slookup .sl-addr{color:#666;font-size:13px;margin:2px 0 8px}" +
    ".seax-slookup .sl-tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}" +
    ".seax-slookup .sl-tile b{display:block;font-size:22px;line-height:1.1;font-variant-numeric:tabular-nums}" +
    ".seax-slookup .sl-tile span{display:block;font-size:12.5px;color:#555}" +
    ".seax-slookup .sl-up{color:#1f7a3f}.seax-slookup .sl-down{color:#b3261e}" +
    ".seax-slookup .sl-note{margin:10px 0 0;color:#666;font-size:12.5px}" +
    "@media(max-width:560px){.seax-slookup .sl-tiles{grid-template-columns:1fr 1fr}}";
  function addCss() {
    if (document.getElementById("seax-slookup-css")) return;
    var s = document.createElement("style"); s.id = "seax-slookup-css"; s.textContent = CSS; document.head.appendChild(s);
  }
  function esc(t) { return String(t == null ? "" : t).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function f1(x) { return x == null ? "n/a" : (Math.round(x * 10) / 10).toFixed(1); }
  function pct(x) { return x == null ? "n/a" : Math.round(x) + "%"; }
  function card(s, E) {
    var ch = "";
    if (s.a8_2025 != null) {
      var d = Math.round((s.a8 - s.a8_2025) * 10) / 10;
      ch = d > 0 ? '<span class="sl-up">up ' + d.toFixed(1) + " on 2025</span>" : d < 0 ? '<span class="sl-down">down ' + (-d).toFixed(1) + " on 2025</span>" : "same as 2025";
    }
    return '<div class="sl-card"><p class="sl-name">' + esc(s.name) + (s.selective ? '<span class="sl-tag">Grammar</span>' : "") + "</p>" +
      '<p class="sl-addr">' + esc(s.address) + " · " + s.pupils + " pupils took GCSEs</p>" +
      '<div class="sl-tiles">' +
      '<div class="sl-tile"><b>' + f1(s.a8) + "</b><span>Average GCSE score (Attainment 8). England " + f1(E.a8) + (ch ? ". " + ch : "") + "</span></div>" +
      '<div class="sl-tile"><b>' + pct(s.em5) + "</b><span>Grade 5+ in English and maths. England " + pct(E.em5) + "</span></div>" +
      '<div class="sl-tile"><b>' + pct(s.em7) + "</b><span>Grade 7+ in English and maths. England " + pct(E.em7) + "</span></div>" +
      "</div></div>";
  }
  function init(box) {
    if (box.getAttribute("data-ready")) return; box.setAttribute("data-ready", "1");
    addCss();
    fetch(box.getAttribute("data-src")).then(function (r) { return r.json(); }).then(function (D) {
      var E = D.england.school, S = D.schools;
      var areas = {}; S.forEach(function (s) { if (s.pcon) areas[s.pcon] = 1; });
      var opts = Object.keys(areas).sort().map(function (a) { return '<option value="' + esc(a) + '">' + esc(a) + "</option>"; }).join("");
      box.innerHTML = "<h3>Find your school</h3>" +
        '<p class="sl-intro">2026 GCSE results for every state secondary in Essex, Southend and Thurrock. Type a school, town or postcode, or pick your constituency.</p>' +
        '<input type="search" placeholder="For example: Moulsham, Clacton or CM2" aria-label="Search for a school, town or postcode">' +
        '<select aria-label="Choose an area"><option value="">Or choose your area</option>' + opts + "</select>" +
        '<div class="sl-out" aria-live="polite"></div>' +
        '<p class="sl-note">Source: Department for Education, Key stage 4 performance 2025/26 (provisional). State-funded mainstream schools only. Grammar schools select pupils by an exam at 11, so their results are not directly comparable.</p>';
      var inp = box.querySelector("input"), sel = box.querySelector("select"), out = box.querySelector(".sl-out");
      function show(list) {
        out.innerHTML = list.length ? list.slice(0, 25).map(function (s) { return card(s, E); }).join("") : '<p class="sl-intro">No school found. Try a town or the first part of a postcode.</p>';
      }
      inp.addEventListener("input", function () {
        sel.value = ""; var q = inp.value.trim().toLowerCase();
        if (q.length < 2) { out.innerHTML = ""; return; }
        show(S.filter(function (s) { return (s.name + " " + s.address + " " + s.postcode).toLowerCase().indexOf(q) >= 0; }));
      });
      sel.addEventListener("change", function () {
        inp.value = ""; if (!sel.value) { out.innerHTML = ""; return; }
        show(S.filter(function (s) { return s.pcon === sel.value; }));
      });
    }).catch(function () { box.innerHTML = "<p>Sorry, the school results could not be loaded.</p>"; });
  }
  function start() { document.querySelectorAll(".seax-slookup").forEach(init); }
  window.SeaxSchoolsLookup = { mountAll: start };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
