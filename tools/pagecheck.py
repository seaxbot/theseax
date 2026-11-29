#!/usr/bin/env python3
"""Front page safety check (growth desk, 29 Nov 2026).

Compares the index.html in this checkout with the one on origin/main in a real browser, at phone and desktop sizes:

  1. LOOKS    every front page section is screenshotted in both versions and compared pixel by pixel
  2. WORKS    the same clicks and reads are made on both (lead, lists, show-all buttons, search, league table,
              sources link) and the answers must match, with no script errors
  3. SPEED    first paint, largest paint, blocking time, movement and element count under 4x processor throttling

Exit 0 = safe to publish. Exit 1 = something differs: read the lines marked DIFF.
A change that is MEANT to alter the look or behaviour of a section will fail here by design. Run it, read exactly
what differs, and only publish if every difference is one you intended:  --allow news,sport  skips named sections
in the LOOKS check.

    python3 tools/pagecheck.py [--allow id,id] [--no-speed]

Needs Playwright for Python, Pillow and a Chrome or Chromium binary. It changes nothing in the repository.
"""
import argparse, asyncio, functools, http.server, io, json, os, shutil, socket, subprocess, sys, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = ".pagecheck-base.html"
SECTIONS = ["leadPkg", "seconds", "weekend", "news", "onlyseax", "sport", "around", "desk", "councilwatch", "community",
            "weather", "webcams", "whatson", "culture", "vital", "specials", "sources"]
BOXES = ["newsGrid", "deskFeed", "cwCards", "commGrid", "sportStories", "scores", "fixtures", "wxDays", "vitalGrid",
         "specialsGrid", "aroundGrid", "tblStrip", "events", "culture-grid"]
SIZES = {"phone": {"width": 412, "height": 823}, "desktop": {"width": 1366, "height": 900}}
BLOCK = ("windy", "open-meteo", "zgo.at")   # live third parties that differ between two loads


def chrome():
    for c in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"):
        if os.path.exists(c):
            return c
    return shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")


def serve():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a, **k): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{port}/"


async def open_page(browser, url, vp, errs, freeze=True):
    ctx = await browser.new_context(viewport=vp)
    pg = await ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
    await pg.route("**/*", lambda r: r.abort() if any(b in r.request.url for b in BLOCK) else r.continue_())
    if freeze:   # both versions see the same clock, so "x minutes ago" labels match
        await pg.add_init_script("(()=>{const T=Date.now();Date.now=()=>T})();")
    await pg.goto(url, wait_until="load")
    await pg.wait_for_timeout(2500)
    return ctx, pg


async def looks(browser, url, vp):
    from PIL import Image
    errs = []; ctx, pg = await open_page(browser, url, vp, errs); out = {}
    for i in SECTIONS:
        el = await pg.query_selector("#" + i)
        if not el or await el.evaluate("e => e.hidden || e.offsetParent === null"):
            out[i] = None; continue
        await el.scroll_into_view_if_needed(); await pg.wait_for_timeout(350)
        try:
            out[i] = Image.open(io.BytesIO(await el.screenshot(animations="disabled"))).convert("RGB")
        except Exception:
            out[i] = None
    await ctx.close(); return out, errs


WORKS_JS = """async () => {
  const q = s => document.querySelector(s), n = s => document.querySelectorAll(s).length, wait = ms => new Promise(r => setTimeout(r, ms));
  const o = {};
  o.lead = (q('#leadPkg h2') || {}).textContent || null;
  o.seconds = [...document.querySelectorAll('#seconds h3')].slice(0, 3).map(h => h.textContent);
  o.boxes = %s.map(i => { const e = document.getElementById(i); return e ? e.children.length : -1; });
  o.showAll = [...document.querySelectorAll('[data-showall]')].map(b => b.textContent);
  for (const b of [...document.querySelectorAll('[data-showall]')].map(b => b.dataset.showall)) { const e = q('[data-showall="' + b + '"]'); if (e) e.click(); }
  await wait(300);
  o.shownAfterShowAll = ['events', 'culture-grid', 'mnList', 'commList'].map(i => { const e = document.getElementById(i); return e ? [...e.children].filter(c => c.offsetParent !== null).length : -1; });
  const go = q('[data-go="sources"]'); if (go) go.click(); await wait(1500);
  o.sources = [n('#srcGrid li') > 100, (q('#srcCount') || {}).textContent || null];
  const t = q('.tcard'); if (t) t.click(); await wait(300);
  o.table = [!!q('#tblFull') && !q('#tblFull').hidden, n('#tblFull tr') > 5];
  o.globals = [typeof renderAll, typeof ED, document.documentElement.className];
  return o; }""" % json.dumps(BOXES)


async def works(browser, url, vp):
    errs = []; ctx, pg = await open_page(browser, url, vp, errs)
    r = await pg.evaluate(WORKS_JS)
    await pg.evaluate("window.scrollTo(0,0)"); await pg.keyboard.press("/"); await pg.wait_for_timeout(300)
    await pg.keyboard.type("Southend"); await pg.wait_for_timeout(500)
    r["search"] = await pg.evaluate("() => [!!document.getElementById('srch') && !document.getElementById('srch').hidden, document.querySelectorAll('#srchResults li').length > 0]")
    r["errors"] = errs[:3]
    await ctx.close(); return r


SPEED_INIT = ("window.__lt=[];window.__lcp=0;window.__fcp=0;window.__cls=0;"
              "new PerformanceObserver(l=>{for(const e of l.getEntries())window.__lt.push([e.startTime,e.duration])}).observe({type:'longtask',buffered:true});"
              "new PerformanceObserver(l=>{for(const e of l.getEntries())window.__lcp=e.startTime}).observe({type:'largest-contentful-paint',buffered:true});"
              "new PerformanceObserver(l=>{for(const e of l.getEntries())if(e.name==='first-contentful-paint')window.__fcp=e.startTime}).observe({type:'paint',buffered:true});"
              "new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)window.__cls+=e.value}).observe({type:'layout-shift',buffered:true});")


async def speed(browser, url):
    runs = []
    for _ in range(3):
        ctx = await browser.new_context(viewport=SIZES["phone"], device_scale_factor=1.75, is_mobile=True, has_touch=True)
        pg = await ctx.new_page(); cdp = await ctx.new_cdp_session(pg)
        await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
        await pg.add_init_script(SPEED_INIT)
        await pg.goto(url, wait_until="load"); await pg.wait_for_timeout(5000)
        r = await pg.evaluate("() => ({fcp: Math.round(window.__fcp), lcp: Math.round(window.__lcp), cls: +window.__cls.toFixed(3), lt: window.__lt, els: document.querySelectorAll('*').length})")
        r["tbt"] = round(sum(max(0, d - 50) for s, d in r.pop("lt") if s >= r["fcp"]))
        runs.append(r); await ctx.close()
    runs.sort(key=lambda r: r["tbt"]); return runs[1]   # the middle run of three


async def main(args):
    from playwright.async_api import async_playwright
    from PIL import ImageChops
    exe = chrome()
    if not exe:
        print("pagecheck: no Chrome or Chromium found"); return 2
    base = subprocess.run(["git", "-C", ROOT, "show", "origin/main:index.html"], capture_output=True)
    if base.returncode != 0:
        print("pagecheck: cannot read origin/main:index.html (git fetch first)"); return 2
    open(os.path.join(ROOT, BASE), "wb").write(base.stdout)
    srv, url = serve(); bad = 0; allow = set(filter(None, (args.allow or "").split(",")))
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path=exe, args=["--no-sandbox"])
            for name, vp in SIZES.items():
                (a, ea), (n, en) = await looks(b, url + BASE, vp), await looks(b, url, vp)
                row = []
                for i in SECTIONS:
                    x, y = a.get(i), n.get(i)
                    if x is None and y is None: continue
                    if i in allow: row.append(f"{i}:allowed"); continue
                    if x is None or y is None: row.append(f"{i}:DIFF shown in only one version"); bad += 1; continue
                    if x.size != y.size: row.append(f"{i}:DIFF size {x.size}->{y.size}"); bad += 1; continue
                    d = ImageChops.difference(x, y).convert("L").point(lambda v: 255 if v > 24 else 0)
                    pct = 100 * sum(1 for v in d.getdata() if v) / (x.width * x.height)
                    if pct > 0.5: row.append(f"{i}:DIFF {pct:.2f}% of pixels"); bad += 1
                    else: row.append(f"{i}:same")
                print(f"LOOKS {name}: " + " ".join(row))
                wa, wn = await works(b, url + BASE, vp), await works(b, url, vp)
                for k in wa:
                    if wa[k] != wn.get(k):
                        print(f"WORKS {name}: DIFF {k}: live={json.dumps(wa[k])[:160]} new={json.dumps(wn.get(k))[:160]}"); bad += 1
                if wn.get("errors"): print(f"WORKS {name}: DIFF script errors {wn['errors']}"); bad += 1
                if all(wa[k] == wn.get(k) for k in wa): print(f"WORKS {name}: same")
            if not args.no_speed:
                sa, sn = await speed(b, url + BASE), await speed(b, url)
                print(f"SPEED live: {sa}\nSPEED new:  {sn}")
                if sn["tbt"] > sa["tbt"] * 1.25 + 100 or sn["lcp"] > sa["lcp"] * 1.25 + 150 or sn["cls"] > sa["cls"] + 0.03:
                    print("SPEED: DIFF the new page is slower or moves more on load"); bad += 1
            await b.close()
    finally:
        srv.shutdown()
        try: os.unlink(os.path.join(ROOT, BASE))
        except OSError: pass
    print("pagecheck: SAFE, no differences" if not bad else f"pagecheck: {bad} difference(s), read the DIFF lines")
    return 1 if bad else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow", help="comma-separated section ids whose look is meant to change")
    ap.add_argument("--no-speed", action="store_true")
    sys.exit(asyncio.run(main(ap.parse_args())))
