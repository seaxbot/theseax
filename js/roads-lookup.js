/* The Seax: "Check road safety in your area" for the road casualties weekend analysis (4 Dec 2026).
   Any element with class "seax-rlookup" and data-src="/data/roads/....json" becomes a selector for the 14 Essex council
   areas, showing how many people were killed or seriously injured on its roads each year from 2021 to 2025, its rate per
   resident against Essex, who was hurt, and the numbered roads with the most serious crashes. Used on story pages, in
   the front page's reader and in The Weekend box. */
(function () {
  "use strict";
  var CSS = ".seax-rlookup{margin:26px 0;border:1px solid #ecd6cc;border-top:5px solid #c0392b;border-radius:6px;background:#fffbf9;padding:18px 18px 14px;font-size:15px;line-height:1.45;color:#1a1a1a}" +
    ".seax-rlookup h3{margin:0 0 4px;font-size:21px;line-height:1.2}" +
    ".seax-rlookup .rl-intro{margin:0 0 12px;color:#555;font-size:14px}" +
    ".seax-rlookup select{width:100%;font:inherit;font-size:16px;padding:10px 12px;border:2px solid #c0392b;border-radius:6px;background:#fff;color:#111;cursor:pointer}" +
    ".seax-rlookup .rl-out{margin-top:14px}" +
    ".seax-rlookup .rl-name{font-size:19px;font-weight:800;margin:0 0 2px}" +
    ".seax-rlookup .rl-sub{color:#666;font-size:13px;margin:0 0 12px}" +
    ".seax-rlookup .rl-tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:0 0 12px}" +
    ".seax-rlookup .rl-tile{background:#fff;border:1px solid #f0e0d8;border-radius:6px;padding:10px 10px 8px}" +
    ".seax-rlookup .rl-tile b{display:block;font-size:24px;line-height:1.1;font-variant-numeric:tabular-nums}" +
    ".seax-rlookup .rl-tile span{display:block;font-size:12.5px;color:#555}" +
    ".seax-rlookup .rl-facts{margin:0 0 12px;padding-left:18px;font-size:14px}.seax-rlookup .rl-facts li{margin:3px 0}" +
    ".seax-rlookup h4{margin:10px 0 6px;font-size:15px}" +
    ".seax-rlookup table{width:100%;border-collapse:collapse;font-size:14px;margin:0 0 12px}" +
    ".seax-rlookup th{text-align:left;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:#777;font-weight:700;padding:4px 6px 6px 0;border-bottom:1px solid #f0e0d8}" +
    ".seax-rlookup td{padding:6px 6px 6px 0;border-bottom:1px solid #f6ece7;vertical-align:middle}" +
    ".seax-rlookup td.n,.seax-rlookup th.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}" +
    ".seax-rlookup .bar{display:block;height:7px;border-radius:3px;background:#d14b33;margin-top:4px;min-width:2px}" +
    ".seax-rlookup .rl-note{margin:10px 0 0;color:#666;font-size:12.5px}" +
    "@media(max-width:560px){.seax-rlookup .rl-tiles{grid-template-columns:1fr 1fr}.seax-rlookup .rl-tile:first-child{grid-column:1/-1}}";
  function addCss() {
    if (document.getElementById("seax-rlookup-css")) return;
    var s = document.createElement("style"); s.id = "seax-rlookup-css"; s.textContent = CSS; document.head.appendChild(s);
  }
  function esc(t) { return String(t).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function n(x) { return Number(x || 0).toLocaleString("en-GB"); }
  function ord(k) { var s = ["th", "st", "nd", "rd"], v = k % 100; return k + (s[(v - 20) % 10] || s[v] || s[0]); }
  var YEARS = ["2021", "2022", "2023", "2024", "2025"];
  var USERS = [["Car", "In cars or taxis"], ["Motorbike", "On motorbikes"], ["Walking", "Walking"], ["Cycling", "Cycling"], ["Other", "Vans, lorries, buses and other"]];
  function render(box, D, name) {
    var out = box.querySelector(".rl-out"), a = D.areas[name], X = D.essex;
    if (!a) { out.innerHTML = ""; return; }
    var cnt = Object.keys(D.areas).length, r = a.rank;
    var place = r === 1 ? "the highest" : r === cnt ? "the lowest" : "the " + ord(r) + " highest";
    var diff = a.rate - X.rate, cmp = Math.abs(diff) < 2 ? "about the same as" : diff > 0 ? "above" : "below";
    var last = a.ksi["2025"], prev = a.ksi["2024"];
    var change = last === prev ? "the same as in 2024" : (last > prev ? "up from " : "down from ") + n(prev) + " in 2024";
    var facts = [
      n(a.ksi5) + " people were killed or seriously injured in crashes in " + esc(name) + " from 2021 to 2025, including " + n(a.killed5) + " who died.",
      "That is " + a.rate + " a year for every 100,000 people who live here, " + cmp + " the Essex figure of " + X.rate + ", and " + place + " of the 14 council areas.",
      "In 2025, " + n(last) + " people were killed or seriously injured, " + change + ".",
      a.darkShare + "% of the serious crashes happened in the dark, and " + a.minorShare + "% were on B roads, minor roads and streets rather than numbered A roads or motorways."
    ];
    var max = Math.max.apply(null, YEARS.map(function (y) { return a.ksi[y]; }));
    var umax = Math.max.apply(null, USERS.map(function (u) { return a.users[u[0]] || 0; }));
    var roads = (a.roads || []).map(function (rd) {
      return "<tr><td><b>" + esc(rd.road) + "</b></td><td class=\"n\">" + n(rd.ksiCollisions) + "</td><td class=\"n\">" + n(rd.killed) + "</td></tr>";
    }).join("");
    out.innerHTML = '<p class="rl-name">' + esc(name) + "</p>" +
      '<p class="rl-sub">Crashes reported to police on roads in this council area, ' + esc(D.asOfLabel) + ".</p>" +
      '<div class="rl-tiles">' +
        '<div class="rl-tile"><b>' + n(last) + "</b><span>killed or seriously injured in 2025</span></div>" +
        '<div class="rl-tile"><b>' + n(a.killed5) + "</b><span>killed, 2021 to 2025</span></div>" +
        '<div class="rl-tile"><b>' + a.rate + "</b><span>a year per 100,000 people (Essex " + X.rate + ")</span></div>" +
      "</div>" +
      '<ul class="rl-facts">' + facts.map(function (f) { return "<li>" + f + "</li>"; }).join("") + "</ul>" +
      "<h4>Each year</h4><table><thead><tr><th>Year</th><th class=\"n\">Killed or seriously injured</th><th class=\"n\">Killed</th></tr></thead><tbody>" +
      YEARS.map(function (y) {
        return "<tr><td>" + y + '<span class="bar" style="width:' + Math.max(1, Math.round(a.ksi[y] / (max || 1) * 100)) + '%"></span></td><td class="n"><b>' + n(a.ksi[y]) + '</b></td><td class="n">' + n(a.killed[y]) + "</td></tr>";
      }).join("") + "</tbody></table>" +
      "<h4>Who was hurt, 2021 to 2025</h4><table><tbody>" +
      USERS.map(function (u) {
        var v = a.users[u[0]] || 0;
        return "<tr><td>" + u[1] + '<span class="bar" style="width:' + Math.max(1, Math.round(v / (umax || 1) * 100)) + '%"></span></td><td class="n"><b>' + n(v) + "</b></td></tr>";
      }).join("") + "</tbody></table>" +
      (roads ? "<h4>Numbered roads with the most serious crashes, 2021 to 2025</h4><table><thead><tr><th>Road</th><th class=\"n\">Serious or fatal crashes</th><th class=\"n\">Deaths</th></tr></thead><tbody>" + roads + "</tbody></table>" : "") +
      '<p class="rl-note">' + (D.notes || []).map(esc).join(" ") + " Source: " + esc(D.source) + ".</p>";
  }
  function mount(box) {
    if (box.getAttribute("data-mounted")) return; box.setAttribute("data-mounted", "1"); addCss();
    var src = box.getAttribute("data-src");
    box.innerHTML = "<h3>Check road safety in your area</h3>" +
      '<p class="rl-intro">Choose any of the 14 Essex council areas to see how many people were killed or seriously injured on its roads, who they were, and which roads saw the most serious crashes.</p>' +
      '<select aria-label="Choose your area"><option value="">Loading the 14 areas…</option></select><div class="rl-out" aria-live="polite"></div>';
    var sel = box.querySelector("select");
    fetch(src, { cache: "no-cache" }).then(function (r) { return r.json(); }).then(function (D) {
      var names = Object.keys(D.areas).sort();
      sel.innerHTML = '<option value="">Choose your council area…</option>' + names.map(function (k) { return '<option value="' + esc(k) + '">' + esc(k) + "</option>"; }).join("");
      var saved = ""; try { saved = localStorage.getItem("seax-rlookup") || ""; } catch (e) {}
      if (saved && D.areas[saved]) { sel.value = saved; render(box, D, saved); }
      sel.addEventListener("change", function () { try { localStorage.setItem("seax-rlookup", sel.value); } catch (e) {} render(box, D, sel.value); });
    }).catch(function () { sel.innerHTML = "<option>Sorry, the figures did not load. Please try again.</option>"; });
  }
  function mountAll(root) { Array.prototype.forEach.call((root || document).querySelectorAll(".seax-rlookup"), mount); }
  window.SeaxRoadsLookup = { mount: mount, mountAll: mountAll };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { mountAll(); }); else mountAll();
})();
