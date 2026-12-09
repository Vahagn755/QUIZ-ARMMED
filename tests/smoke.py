"""Թողարկումից առաջ ստուգում. python tests/smoke.py
Ստուգում է՝ launcher-ը ցույց է տալիս գոյություն ունեցող ֆայլ, հավելվածը բացվում է առանց սխալների,
գլխավոր էջի բաժինները կան, նեղ էկրանին հորիզոնական ողողում չկա, և վճարովի պատասխանները HTML-ում չկան։"""
import json
import os
import re
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(ok, msg):
    print(("OK   " if ok else "FAIL ") + msg)
    if not ok:
        fails.append(msg)


latest = json.load(open(os.path.join(ROOT, "latest.json")))["file"]
index = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
fallback = re.search(r'var FALLBACK = "([^"]+)"', index).group(1)
check(os.path.exists(os.path.join(ROOT, latest)), f"latest.json -> {latest} գոյություն ունի")
check(fallback == latest, f"index.html FALLBACK ({fallback}) = latest.json ({latest})")
check(os.path.exists(os.path.join(ROOT, "manifest.webmanifest")) and os.path.exists(os.path.join(ROOT, "logo-512.png")), "PWA ֆայլերը կան")

html = open(os.path.join(ROOT, latest), encoding="utf-8").read()


def arr(name):
    m = re.search(r"const " + name + r" = (\[.*?\]);\n", html, re.S)
    return json.loads(m.group(1))


extra = arr("EXTRA_CASES")
leak = [c["id"] for c in extra if int(c["id"].rsplit("_", 1)[1]) > 5 and c["c"] >= 0]
check(not leak, f"Plus քեյսերի պատասխանները HTML-ում չեն ({len(leak)} արտահոսք)")
import glob as _g, json as _j
lic = [c for f in sorted(_g.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lic", "*.json"))) for c in _j.load(open(f, encoding="utf-8"))]
leak2 = [c["id"] for c in lic if int(c["id"].rsplit("_", 1)[1]) > 50 and c["c"] >= 0]
check(not leak2, f"Լիցենզիայի վճարովի պատասխանները HTML-ում չեն ({len(leak2)} արտահոսք)")
check(len(extra) >= 186 and len(lic) >= 3000, f"քեյսերի քանակը՝ {len(extra)} + {len(lic)}")

INIT = ("window.Telegram={WebApp:{ready(){},expand(){},initData:'x',initDataUnsafe:{user:{id:1,first_name:'Թեստ'}},"
        "HapticFeedback:{impactOccurred(){},notificationOccurred(){}},onEvent(){},offEvent(){},setHeaderColor(){},setBackgroundColor(){},"
        "disableVerticalSwipes(){},enableClosingConfirmation(){},BackButton:{show(){},hide(){},onClick(){},offClick(){}},"
        "CloudStorage:{getItem(k,cb){cb&&cb(null,'')},setItem(k,v,cb){cb&&cb(null,true)}}}};")
H = {"access-control-allow-origin": "*", "access-control-allow-headers": "*"}


def route(r):
    if r.request.method == "OPTIONS":
        return r.fulfill(status=204, headers=H)
    u = r.request.url
    body = {"is_plus": False, "price_stars": 99} if "/plus/me" in u else {}
    return r.fulfill(status=200, headers={**H, "content-type": "application/json"}, body=json.dumps(body))


with sync_playwright() as p:
    b = p.chromium.launch()
    for w in (360, 390, 430):
        pg = b.new_page(viewport={"width": w, "height": 800})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.route("https://armmed-api.onrender.com/**", route)
        pg.add_init_script(INIT)
        pg.goto("file://" + os.path.join(ROOT, latest))
        pg.wait_for_timeout(1800)
        check(not errs, f"[{w}px] JS սխալներ չկան {errs[:1]}")
        n = pg.evaluate("[document.querySelectorAll('#featured .feat, #gExam .feat').length, document.querySelectorAll('#quick button').length]")
        check(n == [3, 4], f"[{w}px] գլխավոր էջ՝ 3 մեծ քարտ + 4 արագ կոճակ {n}")
        sw, iw = pg.evaluate("[document.documentElement.scrollWidth, innerWidth]")
        check(sw <= iw, f"[{w}px] հորիզոնական ողողում չկա ({sw}/{iw})")
        for sel, name in (("#featured .feat:nth-child(1)", "Մասնագիտություններ"), ("#gExam .feat:nth-child(1)", "Լիցենզիա"), ("#featured .feat:nth-child(2)", "Անգլերեն")):
            pg.evaluate("goHub()")
            pg.click(sel)
            pg.wait_for_timeout(250)
            check(not errs, f"[{w}px] «{name}» բաժինը բացվում է առանց սխալի")
        pg.close()
    b.close()

print("\nՎԵՐՋ.", "ԲՈԼՈՐԸ ԼԱՎ Է" if not fails else f"{len(fails)} ՍԽԱԼ")
sys.exit(1 if fails else 0)
