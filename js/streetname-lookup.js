/* The Seax: "How rare is your street name?" for the Essex street names weekend analysis (18 Dec 2026).
   Any element with class "seax-nlookup" and data-src="/data/streetnames/lookup-....json" becomes a search box. Type a
   street name to see how many Essex streets share it, where they are, and how many there are in Great Britain; or pick
   one of the 14 council areas for its commonest names and its number of "Chase" roads. The file (about 140 KB
   compressed) loads only when a reader taps the box. Used on story pages, in the front page's reader and in The Weekend box. */
(function () {
  "use strict";
  var C = ".seax-nlookup", K = "#5f1c47";
  var CSS = C + "{margin:26px 0;border:1px solid #e6d3de;border-top:5px solid " + K + ";border-radius:6px;background:#fdf9fb;padding:18px 18px 14px;font-size:15px;line-height:1.45;color:#1a1a1a}" +
    C + " h3{margin:0 0 4px;font-size:21px;line-height:1.2}" +
    C + " .nl-intro{margin:0 0 12px;color:#555;font-size:14px}" +
    C + " input," + C + " select{box-sizing:border-box;width:100%;font:inherit;font-size:16px;padding:10px 12px;border:2px solid " + K + ";border-radius:6px;background:#fff;color:#111}" +
    C + " select{border-width:1px;cursor:pointer}" +
    C + " label{display:block;font-size:13px;color:#555;margin:12px 0 4px}" +
    C + " .nl-sug{list-style:none;margin:4px 0 0;padding:0;border:1px solid #e6d3de;border-radius:6px;background:#fff;overflow:hidden}" +
    C + " .nl-sug[hidden]{display:none}" +
    C + " .nl-sug li{margin:0;padding:0;border-top:1px solid #f3e9ef}" + C + " .nl-sug li:first-child{border-top:0}" +
    C + " .nl-sug button{display:flex;justify-content:space-between;gap:10px;width:100%;font:inherit;text-align:left;background:none;border:0;padding:10px 12px;cursor:pointer;color:#111}" +
    C + " .nl-sug button:hover," + C + " .nl-sug button:focus{background:#f6eaf1}" +
    C + " .nl-sug span{color:#777;font-size:13px;white-space:nowrap}" +
    C + " .nl-odd{margin:8px 0 0;font:inherit;font-size:14px;background:none;border:0;padding:4px 0;color:" + K + ";text-decoration:underline;cursor:pointer}" +
    C + " .nl-out{margin-top:14px}" +
    C + " .nl-name{font-size:19px;font-weight:800;margin:0 0 8px}" +
    C + " .nl-tiles{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin:0 0 12px}" +
    C + " .nl-tiles.three{grid-template-columns:repeat(3,1fr)}" +
    C + " .nl-tile{background:#fff;border:1px solid #efe0e9;border-radius:6px;padding:10px 10px 8px}" +
    C + " .nl-tile b{display:block;font-size:24px;line-height:1.1;font-variant-numeric:tabular-nums}" +
    C + " .nl-tile span{display:block;font-size:12.5px;color:#555}" +
    C + " .nl-out p{margin:0 0 10px}" +
    C + " table{width:100%;border-collapse:collapse;font-size:14px;margin:0 0 12px}" +
    C + " th{text-align:left;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:#777;font-weight:700;padding:4px 6px 6px 0;border-bottom:1px solid #efe0e9}" +
    C + " td{padding:6px 6px 6px 0;border-bottom:1px solid #f5ebf1;vertical-align:top}" +
    C + " td.n," + C + " th.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}" +
    C + " .nl-note{margin:10px 0 0;color:#666;font-size:12.5px}" +
    "@media(max-width:480px){" + C + " .nl-tiles.three{grid-template-columns:1fr 1fr}" + C + " .nl-tiles.three .nl-tile:first-child{grid-column:1/-1}}";
  function addCss() {
    if (document.getElementById("seax-nlookup-css")) return;
    var s = document.createElement("style"); s.id = "seax-nlookup-css"; s.textContent = CSS; document.head.appendChild(s);
  }
  function esc(t) { return String(t).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function n(x) { return Number(x || 0).toLocaleString("en-GB"); }
  function norm(s) { return String(s).toLowerCase().replace(/['’.`]/g, "").replace(/\s+/g, " ").trim(); }
  /* what people type on a phone: "st", "rd", "ave" and so on at the end of a name */
  var SHORT = { rd: "road", st: "street", ave: "avenue", av: "avenue", ln: "lane", dr: "drive", cl: "close", cres: "crescent", gdns: "gardens", ct: "court", pl: "place", sq: "square", tce: "terrace", gr: "grove" };
  function query(s) {
    var w = norm(s).replace(/^saint /, "st ").split(" "), z = w.length - 1;
    if (z > 0 && SHORT[w[z]]) w[z] = SHORT[w[z]];
    return w.join(" ");
  }
  var cache = {};
  function load(src) {
    if (!cache[src]) cache[src] = fetch(src).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (D) {
      D.k = D.names.map(function (x) { return norm(x[0]); }); D.ix = {}; D.k.forEach(function (k, i) { D.ix[k] = i; }); return D;
    }).catch(function (e) { delete cache[src]; throw e; });
    return cache[src];
  }
  function suggest(D, q) {
    if (D.ix[q] === undefined && q.length < 2) return [];
    var a = [], b = [];
    for (var i = 0; i < D.k.length; i++) {
      var p = D.k[i].indexOf(q);
      if (p === 0) a.push(i); else if (p > 0 && D.k[i].charAt(p - 1) === " ") b.push(i);
    }
    var by = function (x, y) { return (D.k[x] === q ? -1 : 0) - (D.k[y] === q ? -1 : 0) || D.names[y][2].length - D.names[x][2].length || (D.k[x] < D.k[y] ? -1 : 1); };
    return a.sort(by).concat(b.sort(by)).slice(0, 7);
  }
  function note(D) { return '<p class="nl-note">Counts are from Ordnance Survey\'s free list of road names, OS Open Names, ' + esc(D.asOf) + ". They cover named public and private roads in Essex, Southend and Thurrock, and in England, Scotland and Wales. Very new streets and some small terraces may be missing. Streets with the same name within 500 metres of each other are counted once. Contains OS data © Crown copyright and database right 2026.</p>"; }
  function street(box, D, i) {
    var r = D.names[i], e = r[2].length / 2, gb = r[1], by = {}, order = [];
    for (var j = 0; j < r[2].length; j += 2) {
      var a = D.areas[r[2][j]], p = r[2][j + 1] >= 0 ? D.places[r[2][j + 1]] : "";
      if (!by[a]) { by[a] = { n: 0, p: [] }; order.push(a); }
      by[a].n++; if (p && by[a].p.indexOf(p) < 0) by[a].p.push(p);
    }
    order.sort(function (x, y) { return by[y].n - by[x].n || (x < y ? -1 : 1); });
    var only = order[0] + " area" + (by[order[0]].p.length ? ", at or near " + by[order[0]].p[0] : "");
    var line = gb === 1 ? "It is a one-off: the only street with this name on the list for the whole of Great Britain. It is in the " + only + "."
      : e === 1 ? "It is the only one in Essex, in the " + only + ". There " + (gb === 2 ? "is one more" : "are " + n(gb - 1) + " more") + " elsewhere in Great Britain."
      : e === gb ? "All " + n(e) + " of Great Britain's streets with this name are in Essex."
      : "Essex has " + n(e) + " of Great Britain's " + n(gb) + " streets with this name.";
    box.querySelector(".nl-out").innerHTML = '<p class="nl-name">' + esc(r[0]) + '</p><div class="nl-tiles"><div class="nl-tile"><b>' + n(e) + "</b><span>in Essex</span></div>" +
      '<div class="nl-tile"><b>' + n(gb) + "</b><span>in Great Britain</span></div></div><p>" + esc(line) + "</p>" +
      (e > 1 ? '<table><thead><tr><th>Council area</th><th class="n">Streets</th></tr></thead><tbody>' + order.map(function (a) {
        return "<tr><td><b>" + esc(a) + "</b>" + (by[a].p.length ? "<br>" + esc(by[a].p.join(", ")) : "") + '</td><td class="n"><b>' + by[a].n + "</b></td></tr>"; }).join("") + "</tbody></table>" : "") + note(D);
  }
  function area(box, D, name) {
    var a = D.area[name]; if (!a) { box.querySelector(".nl-out").innerHTML = ""; return; }
    box.querySelector(".nl-out").innerHTML = '<p class="nl-name">' + esc(name) + '</p><div class="nl-tiles three"><div class="nl-tile"><b>' + n(a.streets) + "</b><span>named streets</span></div>" +
      '<div class="nl-tile"><b>' + n(a.chase) + "</b><span>roads named “Chase”, one in every " + n(a.oneIn) + " streets</span></div>" +
      '<div class="nl-tile"><b>' + n(a.unique) + "</b><span>names that appear only once on the list for Great Britain</span></div></div>" +
      (a.top[0][1] > 1 ? '<table><thead><tr><th>Most common names</th><th class="n">Streets</th></tr></thead><tbody>' + a.top.filter(function (t) { return t[1] > 1; }).map(function (t) {
        return "<tr><td>" + esc(t[0]) + '</td><td class="n"><b>' + t[1] + "</b></td></tr>"; }).join("") + "</tbody></table>" : "") + note(D);
  }
  var num = 0;
  function mount(box) {
    if (box.getAttribute("data-mounted")) return; box.setAttribute("data-mounted", "1"); addCss();
    var src = box.getAttribute("data-src"), id = "nl" + (++num), AREAS = ["Basildon", "Braintree", "Brentwood", "Castle Point", "Chelmsford", "Colchester", "Epping Forest", "Harlow", "Maldon", "Rochford", "Southend", "Tendring", "Thurrock", "Uttlesford"];
    box.innerHTML = "<h3>How rare is your street name?</h3>" +
      '<p class="nl-intro">Type any street name to see how many there are in Essex and in Great Britain.</p>' +
      '<input id="' + id + '" type="search" placeholder="For example, Church Road" aria-label="Type a street name" autocomplete="off" autocapitalize="words" spellcheck="false" enterkeyhint="search">' +
      '<ul class="nl-sug" hidden></ul><button type="button" class="nl-odd">Show me a one-off Essex street name</button>' +
      '<label for="' + id + 'a">Or choose your council area</label><select id="' + id + 'a"><option value="">Choose your area…</option>' + AREAS.map(function (a) { return "<option>" + a + "</option>"; }).join("") + "</select>" +
      '<div class="nl-out" aria-live="polite"></div>';
    var inp = box.querySelector("input"), sug = box.querySelector(".nl-sug"), sel = box.querySelector("select"), out = box.querySelector(".nl-out");
    function go(f) { load(src).then(f).catch(function () { out.innerHTML = "<p>Sorry, the street list did not load. Please try again.</p>"; }); }
    function hide() { sug.hidden = true; sug.innerHTML = ""; }
    function show(D, i) { inp.value = D.names[i][0]; hide(); sel.value = ""; street(box, D, i); }
    function list() {
      var q = query(inp.value); if (q.length < 2) { hide(); return; }
      go(function (D) {
        if (query(inp.value) !== q) return;
        var s = suggest(D, q), typed = norm(inp.value); if (!s.length) s = suggest(D, typed);
        if (!s.length) { hide(); out.innerHTML = "<p>No Essex street with that name is on the list. Check the spelling, or try the first word only.</p>"; return; }
        out.innerHTML = ""; sug.hidden = false;
        sug.innerHTML = s.map(function (i) { return '<li><button type="button" data-i="' + i + '">' + esc(D.names[i][0]) + "<span>" + n(D.names[i][2].length / 2) + " in Essex</span></button></li>"; }).join("");
      });
    }
    inp.addEventListener("focus", function () { load(src).catch(function () {}); });
    inp.addEventListener("input", list);
    inp.addEventListener("keydown", function (e) {
      if (e.key !== "Enter") return; e.preventDefault();
      go(function (D) { var q = query(inp.value), i = D.ix[q]; if (i === undefined) i = D.ix[norm(inp.value)]; if (i === undefined) { var s = suggest(D, q); if (s.length === 1) i = s[0]; } if (i !== undefined) show(D, i); else list(); });
    });
    sug.addEventListener("click", function (e) { var b = e.target.closest("button"); if (b) go(function (D) { show(D, +b.getAttribute("data-i")); }); });
    box.querySelector(".nl-odd").addEventListener("click", function () { go(function (D) { var i; do { i = Math.floor(Math.random() * D.names.length); } while (D.names[i][1] !== 1); show(D, i); }); });
    sel.addEventListener("change", function () { inp.value = ""; hide(); go(function (D) { area(box, D, sel.value); }); });
  }
  function mountAll(root) { Array.prototype.forEach.call((root || document).querySelectorAll(C), mount); }
  window.SeaxStreetNameLookup = { mount: mount, mountAll: mountAll };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { mountAll(); }); else mountAll();
})();
