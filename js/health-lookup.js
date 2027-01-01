/* The Seax: "How healthy is your area?" for the New Year health check weekend analysis (1 Jan 2027).
   Any element with class "seax-hllookup" and data-src="/data/health/....json" becomes a selector for the 14 Essex
   council areas, showing adult smoking (2023 to 2025), inactivity and overweight (Active Lives, Nov 2024 to Nov 2025)
   and alcohol-related hospital admissions (2024/25), each against England, the smoking trend, and where to get help
   to stop smoking. Used on story pages, in the front page's reader and in The Weekend box. */
(function () {
  "use strict";
  var CSS = ".seax-hllookup{margin:26px 0;border:1px solid #d3d9ec;border-top:5px solid #3f5a9e;border-radius:6px;background:#f7f8fc;padding:18px 18px 14px;font-size:15px;line-height:1.45;color:#1a1a1a}" +
    ".seax-hllookup h3{margin:0 0 4px;font-size:21px;line-height:1.2}" +
    ".seax-hllookup .hl-intro{margin:0 0 12px;color:#555;font-size:14px}" +
    ".seax-hllookup select{width:100%;font:inherit;font-size:16px;padding:10px 12px;border:2px solid #3f5a9e;border-radius:6px;background:#fff;color:#111;cursor:pointer}" +
    ".seax-hllookup .hl-out{margin-top:14px}" +
    ".seax-hllookup .hl-name{font-size:19px;font-weight:800;margin:0 0 2px}" +
    ".seax-hllookup .hl-sub{color:#666;font-size:13px;margin:0 0 12px}" +
    ".seax-hllookup .hl-tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:0 0 12px}" +
    ".seax-hllookup .hl-tile{background:#fff;border:1px solid #dde2f0;border-radius:6px;padding:10px 10px 8px;border-left-width:5px}" +
    ".seax-hllookup .hl-tile.better{border-left-color:#3f73b5}.seax-hllookup .hl-tile.worse{border-left-color:#d9822b}.seax-hllookup .hl-tile.similar{border-left-color:#c9c9c4}" +
    ".seax-hllookup .hl-tile b{display:block;font-size:24px;line-height:1.1;font-variant-numeric:tabular-nums}" +
    ".seax-hllookup .hl-tile span{display:block;font-size:12.5px;color:#555}" +
    ".seax-hllookup .hl-tile i{display:block;font-style:normal;font-size:12px;font-weight:700;margin-top:4px}" +
    ".seax-hllookup .hl-tile.better i{color:#2f5f9e}.seax-hllookup .hl-tile.worse i{color:#a85d14}.seax-hllookup .hl-tile.similar i{color:#777}" +
    ".seax-hllookup .hl-facts{margin:0 0 12px;padding-left:18px;font-size:14px}.seax-hllookup .hl-facts li{margin:3px 0}" +
    ".seax-hllookup h4{margin:10px 0 6px;font-size:15px}" +
    ".seax-hllookup table{width:100%;border-collapse:collapse;font-size:14px;margin:0 0 12px}" +
    ".seax-hllookup td{padding:6px 6px 6px 0;border-bottom:1px solid #e6e9f3;vertical-align:middle}" +
    ".seax-hllookup td.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}" +
    ".seax-hllookup .bar{display:block;height:7px;border-radius:3px;background:#3f5a9e;margin-top:4px;min-width:2px}" +
    ".seax-hllookup .hl-help{background:#fff;border:1px solid #dde2f0;border-radius:6px;padding:10px 12px;font-size:14px;margin:0 0 10px}" +
    ".seax-hllookup .hl-note{margin:10px 0 0;color:#666;font-size:12.5px}" +
    "@media(max-width:560px){.seax-hllookup .hl-tiles{grid-template-columns:1fr 1fr}}";
  function addCss() {
    if (document.getElementById("seax-hllookup-css")) return;
    var s = document.createElement("style"); s.id = "seax-hllookup-css"; s.textContent = CSS; document.head.appendChild(s);
  }
  function esc(t) { return String(t).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function d1(x) { return Number(x).toFixed(1); }
  function n0(x) { return Math.round(Number(x)).toLocaleString("en-GB"); }
  function ord(k) { var s = ["th", "st", "nd", "rd"], v = k % 100; return k + (s[(v - 20) % 10] || s[v] || s[0]); }
  var VERDICT = { better: "Better than England", worse: "Worse than England", similar: "No clear difference" };
  function rank(r, cnt) { return r === 1 ? "the highest" : r === cnt ? "the lowest" : "the " + ord(r) + " highest"; }
  function vs(m, gv, unit) {
    var c = m.cmp;
    if (c === "similar") return "no clear difference from England's " + gv + unit + " once the margin of error is allowed for";
    return "clearly " + ((m.v < parseFloat(gv)) ? "below" : "above") + " England's " + gv + unit;
  }
  function render(box, D, name) {
    var out = box.querySelector(".hl-out"), a = D.areas[name], G = D.england;
    if (!a) { out.innerHTML = ""; return; }
    var cnt = Object.keys(D.areas).length;
    var sm = a.smoke, ch = Math.round((sm.v - a.smoke1921.v) * 10) / 10;
    var facts = [
      "About " + d1(sm.v) + "% of adults smoked in 2023 to 2025, " + rank(a.smokeRank, cnt) + " of the 14 areas and " + vs(sm, d1(G.smoke.v), "%") + ". The survey's margin of error puts the true figure between " + d1(sm.lo) + "% and " + d1(sm.hi) + "%. That is " + (ch < 0 ? "down " + d1(-ch) + " points" : ch > 0 ? "up " + d1(ch) + " points" : "the same as") + " on 2019 to 2021 (" + d1(a.smoke1921.v) + "%).",
      d1(a.inactive.v) + "% of adults did less than 30 minutes of moderate exercise a week between November 2024 and November 2025, " + rank(a.inactiveRank, cnt) + " in Essex and " + vs(a.inactive, d1(G.inactive.v), "%") + ". " + d1(a.active.v) + "% did at least the 150 minutes a week that the UK's chief medical officers recommend.",
      d1(a.overweight.v) + "% of adults were overweight or obese, going by the height and weight people gave the survey: " + rank(a.overweightRank, cnt) + " in Essex and " + vs(a.overweight, d1(G.overweight.v), "%") + ".",
      "There were an estimated " + n0(a.alcohol.count) + " hospital admissions where the main reason was linked to alcohol in 2024/25, a rate of " + n0(a.alcohol.v) + " for every 100,000 people once age is allowed for. That is " + rank(a.alcoholRank, cnt) + " in Essex and " + vs(a.alcohol, n0(G.alcohol.v), "") + "."
    ];
    var ts = Object.keys(a.smokeTrend), tmax = 20;
    function tile(m, t, fmt) { return '<div class="hl-tile ' + esc(m.cmp) + '"><b>' + fmt + "</b><span>" + t + "</span><i>" + VERDICT[m.cmp] + "</i></div>"; }
    out.innerHTML = '<p class="hl-name">' + esc(name) + "</p>" +
      '<p class="hl-sub">' + esc(a.council) + " area. England in brackets.</p>" +
      '<div class="hl-tiles">' +
        tile(sm, "adults who smoke (" + d1(G.smoke.v) + "%)", d1(sm.v) + "%") +
        tile(a.inactive, "inactive adults (" + d1(G.inactive.v) + "%)", d1(a.inactive.v) + "%") +
        tile(a.overweight, "overweight or obese (" + d1(G.overweight.v) + "%)", d1(a.overweight.v) + "%") +
        tile(a.alcohol, "alcohol admissions per 100,000 (" + n0(G.alcohol.v) + ")", n0(a.alcohol.v)) +
      "</div>" +
      '<ul class="hl-facts">' + facts.map(function (f) { return "<li>" + f + "</li>"; }).join("") + "</ul>" +
      "<h4>Adults who smoke, three years at a time</h4><table><tbody>" +
      ts.map(function (y) {
        return "<tr><td>" + esc(y) + '<span class="bar" style="width:' + Math.max(1, Math.round(a.smokeTrend[y] / tmax * 100)) + '%"></span></td><td class="n"><b>' + d1(a.smokeTrend[y]) + "%</b></td></tr>";
      }).join("") + "</tbody></table>" +
      '<div class="hl-help"><b>Want to stop smoking?</b> ' + esc(a.help.text) + ' <a href="' + esc(a.help.url) + '" target="_blank" rel="noopener">' + esc(a.help.name) + " ↗</a></div>" +
      '<p class="hl-note">Smoking, exercise and weight come from surveys with small samples in each area, so each figure has a margin of error. "Better" or "worse" means the gap from England is bigger than that margin, using the test set by the Office for Health Improvement and Disparities. Source: ' + esc(D.source) + ".</p>";
  }
  function mount(box) {
    if (box.getAttribute("data-mounted")) return; box.setAttribute("data-mounted", "1"); addCss();
    var src = box.getAttribute("data-src");
    box.innerHTML = "<h3>How healthy is your area?</h3>" +
      '<p class="hl-intro">Choose any of the 14 Essex council areas to see how many adults smoke, how active people are, how many are overweight and how many go into hospital because of alcohol, each compared with England.</p>' +
      '<select aria-label="Choose your area"><option value="">Loading the 14 areas…</option></select><div class="hl-out" aria-live="polite"></div>';
    var sel = box.querySelector("select");
    fetch(src, { cache: "no-cache" }).then(function (r) { return r.json(); }).then(function (D) {
      var names = Object.keys(D.areas).sort();
      sel.innerHTML = '<option value="">Choose your council area…</option>' + names.map(function (k) { return '<option value="' + esc(k) + '">' + esc(k) + "</option>"; }).join("");
      var saved = ""; try { saved = localStorage.getItem("seax-hllookup") || ""; } catch (e) {}
      if (saved && D.areas[saved]) { sel.value = saved; render(box, D, saved); }
      sel.addEventListener("change", function () { try { localStorage.setItem("seax-hllookup", sel.value); } catch (e) {} render(box, D, sel.value); });
    }).catch(function () { sel.innerHTML = "<option>Sorry, the figures did not load. Please try again.</option>"; });
  }
  function mountAll(root) { Array.prototype.forEach.call((root || document).querySelectorAll(".seax-hllookup"), mount); }
  window.SeaxHealthLookup = { mount: mount, mountAll: mountAll };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { mountAll(); }); else mountAll();
})();
