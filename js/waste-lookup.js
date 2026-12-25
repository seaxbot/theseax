/* The Seax: "How much does your council recycle?" for the recycling and fly-tipping weekend analysis (25 Dec 2026).
   Any element with class "seax-wlookup" and data-src="/data/waste/....json" becomes a selector for the 14 Essex council
   areas, showing the household recycling rate (Defra, 2024/25) against England, the change on a year and ten years
   earlier, rubbish not recycled per household, fly-tips recorded and the rate per 1,000 people, and the trends.
   Used on story pages, in the front page's reader and in The Weekend box. */
(function () {
  "use strict";
  var CSS = ".seax-wlookup{margin:26px 0;border:1px solid #cfdeee;border-top:5px solid #3a8f52;border-radius:6px;background:#f7fbf8;padding:18px 18px 14px;font-size:15px;line-height:1.45;color:#1a1a1a}" +
    ".seax-wlookup h3{margin:0 0 4px;font-size:21px;line-height:1.2}" +
    ".seax-wlookup .el-intro{margin:0 0 12px;color:#555;font-size:14px}" +
    ".seax-wlookup select{width:100%;font:inherit;font-size:16px;padding:10px 12px;border:2px solid #3a8f52;border-radius:6px;background:#fff;color:#111;cursor:pointer}" +
    ".seax-wlookup .el-out{margin-top:14px}" +
    ".seax-wlookup .el-name{font-size:19px;font-weight:800;margin:0 0 2px}" +
    ".seax-wlookup .el-sub{color:#666;font-size:13px;margin:0 0 12px}" +
    ".seax-wlookup .el-tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:0 0 12px}" +
    ".seax-wlookup .el-tile{background:#fff;border:1px solid #dde8f3;border-radius:6px;padding:10px 10px 8px}" +
    ".seax-wlookup .el-tile b{display:block;font-size:24px;line-height:1.1;font-variant-numeric:tabular-nums}" +
    ".seax-wlookup .el-tile span{display:block;font-size:12.5px;color:#555}" +
    ".seax-wlookup .el-facts{margin:0 0 12px;padding-left:18px;font-size:14px}.seax-wlookup .el-facts li{margin:3px 0}" +
    ".seax-wlookup h4{margin:10px 0 6px;font-size:15px}" +
    ".seax-wlookup table{width:100%;border-collapse:collapse;font-size:14px;margin:0 0 12px}" +
    ".seax-wlookup th{text-align:left;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:#777;font-weight:700;padding:4px 6px 6px 0;border-bottom:1px solid #dde8f3}" +
    ".seax-wlookup td{padding:6px 6px 6px 0;border-bottom:1px solid #e9f0f7;vertical-align:middle}" +
    ".seax-wlookup td.n,.seax-wlookup th.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}" +
    ".seax-wlookup .bar{display:block;height:7px;border-radius:3px;background:#3a8f52;margin-top:4px;min-width:2px}" +
    ".seax-wlookup .el-note{margin:10px 0 0;color:#666;font-size:12.5px}" +
    "@media(max-width:560px){.seax-wlookup .el-tiles{grid-template-columns:1fr 1fr}.seax-wlookup .el-tile:first-child{grid-column:1/-1}}";
  function addCss() {
    if (document.getElementById("seax-wlookup-css")) return;
    var s = document.createElement("style"); s.id = "seax-wlookup-css"; s.textContent = CSS; document.head.appendChild(s);
  }
  function esc(t) { return String(t).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function n(x) { return Number(x || 0).toLocaleString("en-GB"); }
  function d1(x) { return Number(x).toFixed(1); }
  function ord(k) { var s = ["th", "st", "nd", "rd"], v = k % 100; return k + (s[(v - 20) % 10] || s[v] || s[0]); }
  function pts(x) { return (x > 0 ? "up " : "down ") + Math.abs(x).toFixed(1) + " points"; }
  function render(box, D, name) {
    var out = box.querySelector(".el-out"), a = D.areas[name], G = D.england, C = D.essexCC;
    if (!a) { out.innerHTML = ""; return; }
    var cnt = Object.keys(D.areas).length, r = a.rank;
    var place = r === 1 ? "the highest" : r === cnt ? "the lowest" : "the " + ord(r) + " highest";
    var cmp = Math.abs(a.rate - G.rate) < 0.05 ? "the same as" : a.rate > G.rate ? "above" : "below";
    var fr = a.flyRank, fplace = fr === 1 ? "the highest" : fr === cnt ? "the lowest" : "the " + ord(fr) + " highest";
    var fch = a.fly - a.fly2324;
    var facts = [
      d1(a.rate) + "% of household waste " + (a.unitary ? "in " + esc(name) : "collected by " + esc(a.council) + "'s bin rounds") + " was sent for recycling, reuse or composting in " + esc(D.asOfLabel) + ". That is " + cmp + " England's " + d1(G.rate) + "% and " + place + " of the 14 Essex council areas.",
      "That is " + (a.chg1yr === 0 ? "the same as" : pts(a.chg1yr) + " on") + " the year before (" + d1(a.rate2324) + "%) and " + (a.chg10yr === 0 ? "the same as" : pts(a.chg10yr) + " on") + " 2014/15 (" + d1(a.rate1415) + "%).",
      (a.unitary ? "A" : "On the council's bin rounds, a") + "bout " + n(Math.round(a.residual)) + "kg of rubbish for each household was not recycled over the year" + (a.residualRank === 1 ? ", the most in Essex." : a.residualRank === cnt ? ", the least in Essex." : "."),
      n(a.fly) + " fly-tipping incidents were recorded by the council, " + (fch === 0 ? "the same as" : (fch > 0 ? "up from " : "down from ") + n(a.fly2324) + " in") + " 2023/24. That is " + d1(a.flyPer1000) + " for every 1,000 people, " + fplace + " rate in Essex (England " + d1(G.flyPer1000) + ")."
    ];
    if (!a.unitary) facts.push("Waste taken to the county's recycling centres is counted by Essex County Council, whose rate for its whole area was " + d1(C.rate) + "%.");
    var yrs = Object.keys(a.trend).sort();
    var fy = Object.keys(a.flyTrend).sort().slice(-6), fmax = Math.max.apply(null, fy.map(function (y) { return a.flyTrend[y]; }));
    out.innerHTML = '<p class="el-name">' + esc(name) + "</p>" +
      '<p class="el-sub">Defra figures for ' + esc(D.asOfLabel) + " (" + esc(a.council) + ").</p>" +
      '<div class="el-tiles">' +
        '<div class="el-tile"><b>' + d1(a.rate) + "%</b><span>of household waste recycled (England " + d1(G.rate) + "%)</span></div>" +
        '<div class="el-tile"><b>' + (a.chg10yr > 0 ? "+" : "") + d1(a.chg10yr) + "</b><span>points on 2014/15</span></div>" +
        '<div class="el-tile"><b>' + n(a.fly) + "</b><span>fly-tips recorded</span></div>" +
      "</div>" +
      '<ul class="el-facts">' + facts.map(function (f) { return "<li>" + f + "</li>"; }).join("") + "</ul>" +
      "<h4>Share of household waste recycled each year</h4><table><thead><tr><th>Year</th><th class=\"n\">Recycled</th></tr></thead><tbody>" +
      yrs.map(function (y) {
        return "<tr><td>" + y + '<span class="bar" style="width:' + Math.max(1, Math.round(a.trend[y])) + '%"></span></td><td class="n"><b>' + d1(a.trend[y]) + "%</b></td></tr>";
      }).join("") + "</tbody></table>" +
      "<h4>Fly-tips recorded each year</h4><table><tbody>" +
      fy.map(function (y) {
        return "<tr><td>" + y + '<span class="bar" style="width:' + Math.max(1, Math.round(a.flyTrend[y] / (fmax || 1) * 100)) + '%;background:#8aa"></span></td><td class="n"><b>' + n(a.flyTrend[y]) + "</b></td></tr>";
      }).join("") + "</tbody></table>" +
      '<p class="el-note">' + (D.notes || []).map(esc).join(" ") + " Councils record fly-tips in different ways, so compare each area mainly with its own past. Source: " + esc(D.source) + ".</p>";
  }
  function mount(box) {
    if (box.getAttribute("data-mounted")) return; box.setAttribute("data-mounted", "1"); addCss();
    var src = box.getAttribute("data-src");
    box.innerHTML = "<h3>How much does your council recycle?</h3>" +
      '<p class="el-intro">Choose any of the 14 Essex council areas to see how much of its household waste is recycled, how that has changed over ten years, and how many fly-tips the council recorded.</p>' +
      '<select aria-label="Choose your area"><option value="">Loading the 14 areas…</option></select><div class="el-out" aria-live="polite"></div>';
    var sel = box.querySelector("select");
    fetch(src, { cache: "no-cache" }).then(function (r) { return r.json(); }).then(function (D) {
      var names = Object.keys(D.areas).sort();
      sel.innerHTML = '<option value="">Choose your council area…</option>' + names.map(function (k) { return '<option value="' + esc(k) + '">' + esc(k) + "</option>"; }).join("");
      var saved = ""; try { saved = localStorage.getItem("seax-wlookup") || ""; } catch (e) {}
      if (saved && D.areas[saved]) { sel.value = saved; render(box, D, saved); }
      sel.addEventListener("change", function () { try { localStorage.setItem("seax-wlookup", sel.value); } catch (e) {} render(box, D, sel.value); });
    }).catch(function () { sel.innerHTML = "<option>Sorry, the figures did not load. Please try again.</option>"; });
  }
  function mountAll(root) { Array.prototype.forEach.call((root || document).querySelectorAll(".seax-wlookup"), mount); }
  window.SeaxWasteLookup = { mount: mount, mountAll: mountAll };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { mountAll(); }); else mountAll();
})();
