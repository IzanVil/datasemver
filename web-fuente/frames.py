"""Shoot the hero as fast as Marionette allows from the moment the page starts loading."""
import base64, sys, time
sys.path.insert(0, ".")
from shot import Firefox, SITE, OUT

ff = Firefox(1.0, False)
try:
    ff.size(1440, 900)
    ff.cmd("WebDriver:Navigate", url=f"{SITE}/shots/frame.html")  # same origin, warm nothing else
    ff.js(f"location.href = '{SITE}/index.html?' + Date.now(); return 0;")
    t0 = time.monotonic()
    n = 0
    while time.monotonic() - t0 < float(sys.argv[1] if len(sys.argv) > 1 else 4):
        try:
            png = base64.b64decode(ff.cmd("WebDriver:TakeScreenshot", full=False)["value"])
            (OUT / f"fr-{n:02d}.png").write_bytes(png)
        except SystemExit as e:
            print("shot failed", e)
            time.sleep(0.05)
            continue
        try:
            info = ff.js("const m=document.querySelector('.hero__media'); const c=document.querySelector('canvas[data-grain]'); return [document.documentElement.className, m && getComputedStyle(m).transform, c && c.width + 'x' + c.height, document.readyState].join(' | ')")
        except SystemExit as e:
            info = str(e)
        print(f"{n:02d} {time.monotonic() - t0:5.2f}s {info}")
        n += 1
finally:
    ff.close()
