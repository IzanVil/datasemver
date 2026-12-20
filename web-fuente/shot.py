"""Headless Firefox over Marionette: screenshots and layout checks of the local site.

usage: shot.py PATH [--widths 1440,390] [--height 900] [--full] [--scroll Y] [--wait JS]
               [--check] [--tag NAME] [--reduced] [--scale 1]
Widths under 500 load the page in a frame of that width (Firefox will not make a window
narrower), served from shots/frame.html in the site root.
"""

from __future__ import annotations

import argparse
import base64
import json
import socket
import subprocess
import tempfile
import time
from pathlib import Path

SITE = "http://127.0.0.1:8765"
OUT = Path(__file__).resolve().parent / "shots"

CHECK = r"""
const doc = arguments[0] ? document.querySelector('iframe').contentDocument : document;
const win = doc.defaultView;
const W = win.innerWidth, H = win.innerHeight;
const out = {width: W, height: H, scrollWidth: doc.documentElement.scrollWidth, overflow: [], small: [], sections: []};
for (const el of doc.body.querySelectorAll('*')) {
  const r = el.getBoundingClientRect();
  if (r.width && (r.right > W + 1 || r.left < -1)) {
    let p = el.parentElement, clipped = false;
    while (p && p !== doc.body) { const s = win.getComputedStyle(p); if (/(hidden|auto|scroll|clip)/.test(s.overflowX)) { clipped = true; break; } p = p.parentElement; }
    if (!clipped && win.getComputedStyle(el).position !== 'fixed') out.overflow.push(`${el.tagName.toLowerCase()}.${el.className} ${Math.round(r.left)}..${Math.round(r.right)}`);
  }
}
for (const el of doc.querySelectorAll('a, button, [role=tab], summary, input, select')) {
  const r = el.getBoundingClientRect(); const s = win.getComputedStyle(el);
  if (s.display === 'none' || s.visibility === 'hidden' || !r.width) continue;
  if (el.closest('p, li, dd, td') && el.tagName === 'A' && !el.matches('.btn, .card a, nav a')) continue;
  if (r.height < 44 || r.width < 44) out.small.push(`${el.tagName.toLowerCase()}.${el.className} "${(el.textContent||el.getAttribute('aria-label')||'').trim().slice(0,24)}" ${Math.round(r.width)}x${Math.round(r.height)}`);
}
for (const s of doc.querySelectorAll('body > header, main > section, body > section, body > footer, main > footer')) {
  const r = s.getBoundingClientRect();
  out.sections.push(`${s.id || s.className || s.tagName}: ${Math.round(r.height)} (${(r.height / H).toFixed(2)} screens)`);
}
return out;
"""


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Firefox:
    def __init__(self, scale: float, reduced: bool) -> None:
        self.port = free_port()
        self.profile = tempfile.TemporaryDirectory()
        prefs = {
            "marionette.port": self.port,
            "ui.systemUsesDarkTheme": 1,
            "intl.accept_languages": "en-US",
            "layout.css.devPixelsPerPx": str(scale),
            "browser.shell.checkDefaultBrowser": False,
            "ui.prefersReducedMotion": 1 if reduced else 0,
            "webgl.force-enabled": True,
        }
        Path(self.profile.name, "user.js").write_text(
            "".join(f"user_pref({json.dumps(k)}, {json.dumps(v)});\n" for k, v in prefs.items())
        )
        self.proc = subprocess.Popen(
            ["firefox", "--headless", "--marionette", "--no-remote", "--profile", self.profile.name, "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        for _ in range(150):
            try:
                self.sock = socket.create_connection(("127.0.0.1", self.port), timeout=60)
                break
            except OSError:
                time.sleep(0.2)
        self.n = 0
        self.recv()
        self.cmd("WebDriver:NewSession", capabilities={})

    def recv(self):
        head = b""
        while not head.endswith(b":"):
            head += self.sock.recv(1)
        size, body = int(head[:-1]), b""
        while len(body) < size:
            body += self.sock.recv(size - len(body))
        return json.loads(body)

    def cmd(self, name, **params):
        self.n += 1
        body = json.dumps([0, self.n, name, params]).encode()
        self.sock.sendall(str(len(body)).encode() + b":" + body)
        _k, _i, err, res = self.recv()
        if err:
            raise SystemExit(f"{name}: {err.get('message', err)}")
        return res

    def js(self, src, *args):
        return self.cmd("WebDriver:ExecuteScript", script=src, args=list(args))["value"]

    def size(self, w, h):
        rw, rh = w, h
        for _ in range(5):
            self.cmd("WebDriver:SetWindowRect", width=rw, height=rh)
            time.sleep(0.3)
            iw, ih = self.js("return [innerWidth, innerHeight];")
            if (iw, ih) == (w, h):
                return
            rw += w - iw
            rh += h - ih

    def close(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--widths", default="1440")
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--scroll", default="0")
    ap.add_argument("--wait", default="")
    ap.add_argument("--settle", type=float, default=1.5)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--tag", default="")
    ap.add_argument("--reduced", action="store_true")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--js", default="")
    ap.add_argument("--after", type=float, default=0.4)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    ff = Firefox(a.scale, a.reduced)
    try:
        for w in [int(x) for x in a.widths.split(",")]:
            framed = w < 500
            if framed:
                ff.size(max(w, 500) + 40, a.height)
                url = f"{SITE}/shots/frame.html?w={w}&h={a.height}&src={a.path}"
            else:
                ff.size(w, a.height)
                url = f"{SITE}{a.path}"
            ff.cmd("WebDriver:Navigate", url=url)
            if a.wait:
                cond = a.wait if not framed else f"(() => {{ const document = window.frames[0].document; const window_ = window.frames[0]; return {a.wait}; }})()"
                deadline = time.monotonic() + 20
                while time.monotonic() < deadline and not ff.js(f"try {{ return Boolean({cond}); }} catch (e) {{ return false; }}"):
                    time.sleep(0.2)
            time.sleep(a.settle)
            if a.js:
                print(ff.js(a.js if not framed else f"const document = window.frames[0].document; const window_ = window.frames[0]; {a.js}"))
            if a.check:
                print(f"== {w}px", json.dumps(ff.js(CHECK, framed), indent=1))
            for y in a.scroll.split(","):
                target = "window.frames[0]" if framed else "window"
                if y.startswith("#"):
                    ff.js(f"{target}.document.querySelector('{y}').scrollIntoView({{behavior: 'instant'}}); return 0;")
                else:
                    ff.js(f"{target}.scrollTo(0, {y}); return 0;")
                time.sleep(a.after)
                params = {"full": bool(a.full) and not framed}
                if framed:
                    found = ff.cmd("WebDriver:FindElement", using="css selector", value="iframe")
                    params["id"] = next(iter(found["value"].values()))
                png = base64.b64decode(ff.cmd("WebDriver:TakeScreenshot", **params)["value"])
                name = OUT / f"{a.tag or 'shot'}-{w}-{y.strip('#')}.png"
                name.write_bytes(png)
                print(name)
    finally:
        ff.close()


if __name__ == "__main__":
    main()
