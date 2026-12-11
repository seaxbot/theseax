/* The Seax: "Check empty homes in your area" for the empty homes weekend analysis (11 Dec 2026).
   Any element with class "seax-elookup" and data-src="/data/emptyhomes/....json" becomes a selector for the 14 Essex
   council areas, showing how many homes there have stood empty for more than six months, the rate against Essex and
   England, the change on last year, the trend since 2016, how long the homes charged the empty homes premium have been
   empty, and second homes. Used on story pages, in the front page's reader and in The Weekend box. */
(function () {
  "use strict";
  var CSS = ".seax-elookup{margin:26px 0;border:1px solid #cfdeee;border-top:5px solid #2f74b5;border-radius:6px;background:#f8fbfe;padding:18px 18px 14px;font-size:15px;line-height:1.45;color:#1a1a1a}" +
    ".seax-elookup h3{margin:0 0 4px;font-size:21px;line-height:1.2}" +
    ".seax-elookup .el-intro{margin:0 0 12px;color:#555;font-size:14px}" +
    ".seax-elookup select{width:100%;font:inherit;font-size:16px;padding:10px 12px;border:2px solid #2f74b5;border-radius:6px;background:#fff;color:#111;cursor:pointer}" +
    ".seax-elookup .el-out{margin-top:14px}" +
    ".seax-elookup .el-name{font-size:19px;font-weight:800;margin:0 0 2px}" +
    ".seax-elookup .el-sub{color:#666;font-size:13px;margin:0 0 12px}" +
    ".seax-elookup .el-tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:0 0 12px}" +
    ".seax-elookup .el-tile{background:#fff;border:1px solid #dde8f3;border-radius:6px;padding:10px 10px 8px}" +
    ".seax-elookup .el-tile b{display:block;font-size:24px;line-height:1.1;font-variant-numeric:tabular-nums}" +
    ".seax-elookup .el-tile span{display:block;font-size:12.5px;color:#555}" +
    ".seax-elookup .el-facts{margin:0 0 12px;padding-left:18px;font-size:14px}.seax-elookup .el-facts li{margin:3px 0}" +
    ".seax-elookup h4{margin:10px 0 6px;font-size:15px}" +
    ".seax-elookup table{width:100%;border-collapse:collapse;font-size:14px;margin:0 0 12px}" +
    ".seax-elookup th{text-align:left;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:#777;font-weight:700;padding:4px 6px 6px 0;border-bottom:1px solid #dde8f3}" +
    ".seax-elookup td{padding:6px 6px 6px 0;border-bottom:1px solid #e9f0f7;vertical-align:middle}" +
    ".seax-elookup td.n,.seax-elookup th.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}" +
    ".seax-elookup .bar{display:block;height:7px;border-radius:3px;background:#2f74b5;margin-top:4px;min-width:2px}" +
    ".seax-elookup .el-note{margin:10px 0 0;color:#666;font-size:12.5px}" +
    "@media(max-width:560px){.seax-elookup .el-tiles{grid-template-columns:1fr 1fr}.seax-elookup .el-tile:first-child{grid-column:1/-1}}";
  function addCss() {
    if (document.getElementById("seax-elookup-css")) return;
    var s = document.createElement("style"); s.id = "seax-elookup-css"; s.textContent = CSS; document.head.appendChild(s);
  }
  function esc(t) { return String(t).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function n(x) { return Number(x || 0).toLocaleString("en-GB"); }
  function d1(x) { return Number(x).toFixed(1); }
  function ord(k) { var s = ["th", "st", "nd", "rd"], v = k % 100; return k + (s[(v - 20) % 10] || s[v] || s[0]); }
  var DUR = [["1-2", "1 to 2 years"], ["2-5", "2 to 5 years"], ["5-10", "5 to 10 years"], ["10+", "More than 10 years"]];
  function render(box, D, name) {
    var out = box.querySelector(".el-out"), a = D.areas[name], X = D.essex, G = D.england;
    if (!a) { out.innerHTML = ""; return; }
    var cnt = Object.keys(D.areas).length, r = a.rank;
    var place = r === 1 ? "the highest" : r === cnt ? "the lowest" : "the " + ord(r) + " highest";
    var cmp = Math.abs(a.per1000 - X.per1000) < 0.5 ? "about the same as" : a.per1000 > X.per1000 ? "above" : "below";
    var change = a.change === 0 ? "the same as in October 2025" : (a.change > 0 ? "up " : "down ") + n(Math.abs(a.change)) + " (" + Math.abs(a.changePct).toFixed(0) + "%) on October 2025, when there were " + n(a.lt2025);
    var sh = a.second - a.second2024;
    var facts = [
      n(a.lt) + " homes in " + esc(name) + " had stood empty and substantially unfurnished for more than six months on 5 October 2026: about one in every " + n(a.oneIn) + " homes.",
      "That is " + d1(a.per1000) + " for every 1,000 homes, " + cmp + " the Essex figure of " + d1(X.per1000) + " (England " + d1(G.per1000) + "), and " + place + " of the 14 council areas.",
      "The number is " + change + ".",
      n(a.premium) + " homes were charged the empty homes premium, extra council tax the council charges on homes empty for " + (a.premiumFrom === 2 ? "two years" : "a year") + " or more (" + n(a.premium2025) + " a year earlier).",
      n(a.second) + " homes were registered as second homes, " + (sh === 0 ? "the same as" : (sh > 0 ? "up from " : "down from ")) + (sh === 0 ? " in " : n(a.second2024) + " in ") + "October 2024."
    ];
    var yrs = Object.keys(a.trend).sort(), max = Math.max.apply(null, yrs.map(function (y) { return a.trend[y]; }));
    var dmax = Math.max.apply(null, DUR.map(function (d) { return a.dur[d[0]] || 0; }));
    out.innerHTML = '<p class="el-name">' + esc(name) + "</p>" +
      '<p class="el-sub">Council tax records ' + esc(D.asOfLabel) + " (" + esc(a.council) + " council area).</p>" +
      '<div class="el-tiles">' +
        '<div class="el-tile"><b>' + n(a.lt) + "</b><span>homes empty for more than six months</span></div>" +
        '<div class="el-tile"><b>' + d1(a.per1000) + "</b><span>per 1,000 homes (Essex " + d1(X.per1000) + ")</span></div>" +
        '<div class="el-tile"><b>' + (a.change > 0 ? "+" : "") + n(a.change) + "</b><span>on a year earlier</span></div>" +
      "</div>" +
      '<ul class="el-facts">' + facts.map(function (f) { return "<li>" + f + "</li>"; }).join("") + "</ul>" +
      "<h4>Long-term empty homes each October</h4><table><thead><tr><th>Year</th><th class=\"n\">Homes</th></tr></thead><tbody>" +
      yrs.map(function (y) {
        return "<tr><td>" + y + '<span class="bar" style="width:' + Math.max(1, Math.round(a.trend[y] / (max || 1) * 100)) + '%"></span></td><td class="n"><b>' + n(a.trend[y]) + "</b></td></tr>";
      }).join("") + "</tbody></table>" +
      "<h4>Homes charged the empty homes premium, by how long empty</h4><table><tbody>" +
      DUR.map(function (d) {
        var v = a.dur[d[0]] || 0;
        return "<tr><td>" + d[1] + '<span class="bar" style="width:' + Math.max(1, Math.round(v / (dmax || 1) * 100)) + '%"></span></td><td class="n"><b>' + n(v) + "</b></td></tr>";
      }).join("") + "</tbody></table>" +
      (a.splitOneTwo ? "" : '<p class="el-note">This council could not separate homes empty for one to two years from those empty for two to five, so both are counted under two to five years.</p>') +
      '<p class="el-note">' + (D.notes || []).slice(0, 2).map(esc).join(" ") + " Source: " + esc(D.source) + ".</p>";
  }
  function mount(box) {
    if (box.getAttribute("data-mounted")) return; box.setAttribute("data-mounted", "1"); addCss();
    var src = box.getAttribute("data-src");
    box.innerHTML = "<h3>Check empty homes in your area</h3>" +
      '<p class="el-intro">Choose any of the 14 Essex council areas to see how many homes have stood empty for more than six months, how that has changed, and how long the longest-empty homes have been left.</p>' +
      '<select aria-label="Choose your area"><option value="">Loading the 14 areas…</option></select><div class="el-out" aria-live="polite"></div>';
    var sel = box.querySelector("select");
    fetch(src, { cache: "no-cache" }).then(function (r) { return r.json(); }).then(function (D) {
      var names = Object.keys(D.areas).sort();
      sel.innerHTML = '<option value="">Choose your council area…</option>' + names.map(function (k) { return '<option value="' + esc(k) + '">' + esc(k) + "</option>"; }).join("");
      var saved = ""; try { saved = localStorage.getItem("seax-elookup") || ""; } catch (e) {}
      if (saved && D.areas[saved]) { sel.value = saved; render(box, D, saved); }
      sel.addEventListener("change", function () { try { localStorage.setItem("seax-elookup", sel.value); } catch (e) {} render(box, D, sel.value); });
    }).catch(function () { sel.innerHTML = "<option>Sorry, the figures did not load. Please try again.</option>"; });
  }
  function mountAll(root) { Array.prototype.forEach.call((root || document).querySelectorAll(".seax-elookup"), mount); }
  window.SeaxEmptyHomesLookup = { mount: mount, mountAll: mountAll };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { mountAll(); }); else mountAll();
})();
