"""Fotografía el dashboard en una ventana real de Firefox, dentro del escritorio virtual.

Lo lanza `capturar-dashboard.sh`; no se ejecuta solo. Arranca el dashboard como lo cuenta el
README (`uvicorn` en 127.0.0.1:8000), abre Firefox con ventana y un perfil vacío -- nada de
tu historial ni de tus marcadores --, elige los dos ficheros, pulsa Compare y deja que
Spectacle fotografíe la ventana entera: pestaña, barra de direcciones y página.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent / "datasemver"
sys.path.insert(0, str(HERE))  # capture_dashboard.py, copiado aquí desde el repo

import capture_dashboard as cd  # noqa: E402

OUT = HERE / "capturas"
PORT = 8000
URL = f"http://127.0.0.1:{PORT}/"
# El ancho de página de las capturas anteriores, para que el README las muestre igual de grandes.
VIEWPORT_WIDTH = 1120


class Firefox(cd.Marionette):
    """El mismo cliente de Marionette, pero con ventana: lo que se fotografía es el navegador."""

    def __init__(self, profile: Path, port: int) -> None:
        prefs = {
            "marionette.port": port,
            "intl.locale.requested": "en-US",
            "intl.accept_languages": "en-US",
            "browser.shell.checkDefaultBrowser": False,
            "browser.aboutwelcome.enabled": False,
            "trailhead.firstrun.didSeeAboutWelcome": True,
            "browser.startup.homepage_override.mstone": "ignore",
            "startup.homepage_welcome_url": "",
            "datareporting.policy.dataSubmissionPolicyBypassNotification": True,
            "browser.toolbars.bookmarks.visibility": "never",
            "sidebar.revamp": False,
            "sidebar.verticalTabs": False,
            "browser.translations.automaticallyPopup": False,
            "toolkit.legacyUserProfileCustomizations.stylesheets": True,
        }
        # Bajo Marionette, Firefox raya de rojo la barra de direcciones y le pone un robot.
        # Es un aviso para quien está delante; en una captura del README solo despista.
        chrome = profile / "chrome"
        chrome.mkdir(exist_ok=True)
        chrome.joinpath("userChrome.css").write_text(
            "#urlbar > .urlbar-background { background-image: none !important; }\n"
            "#remote-control-box, #remote-control-icon { display: none !important; }\n",
            encoding="utf-8",
        )
        profile.joinpath("user.js").write_text(
            "".join(f"user_pref({json.dumps(k)}, {json.dumps(v)});\n" for k, v in prefs.items()),
            encoding="utf-8",
        )
        self._process = subprocess.Popen(
            ["firefox", "--marionette", "--no-remote", "--profile", str(profile), "about:blank"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self._socket = self._connect(port)
        self._sent = 0
        self._receive()
        self.command("WebDriver:NewSession", capabilities={})

    def size_page(self, height: int) -> None:
        """Deja la página en VIEWPORT_WIDTH x `height`, sumando lo que ocupa el navegador."""
        width, tall = VIEWPORT_WIDTH, height
        for _ in range(5):
            self.command("WebDriver:SetWindowRect", width=width, height=tall)
            time.sleep(0.6)
            inner_width, inner_height = self.script("return [innerWidth, innerHeight];")
            if (inner_width, inner_height) == (VIEWPORT_WIDTH, height):
                return
            width += VIEWPORT_WIDTH - inner_width
            tall += height - inner_height
        print(f"aviso: la página quedó en {inner_width}x{inner_height}", file=sys.stderr)


def shoot(name: str) -> None:
    time.sleep(1.0)
    subprocess.run(["spectacle", "-b", "-n", "-a", "-o", str(OUT / f"{name}.png")], check=True)
    time.sleep(1.5)
    print(OUT / f"{name}.png")


def main() -> int:
    OUT.mkdir(exist_ok=True)
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", PORT)) == 0:
            raise SystemExit(f"el puerto {PORT} está ocupado; cierra lo que lo use")

    server = subprocess.Popen(
        [str(REPO / ".venv" / "bin" / "python"), "-m", "uvicorn",
         "datasemver_web.backend.main:app", "--port", str(PORT), "--log-level", "warning"],
        cwd=REPO,
        env={**os.environ, "DATASEMVER_DATASETS_DIR": str(REPO / "datasets")},
    )
    try:
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", PORT), timeout=1).close()
                break
            except OSError:
                time.sleep(0.1)
        with tempfile.TemporaryDirectory() as profile:
            browser = Firefox(Path(profile), cd._free_port())
            try:
                browser.size_page(900)
                browser.command("WebDriver:Navigate", url=URL)
                browser.wait_for("document.getElementById('upload-hint').textContent", "la página")
                cd._compare(browser)

                # De arriba al final de la tabla de cambios, como dashboard-report.
                browser.size_page(cd._bottom_of(browser, "#changes-table") + cd.BOTTOM_MARGIN)
                cd._scroll_to(browser, 0)
                shoot("dashboard-report")

                # La tabla de columnas y la entrada del changelog, como dashboard-columns.
                top = cd._top_of(browser, "#columns-table", card=True)
                bottom = cd._bottom_of(browser, "#changelog")
                browser.size_page(bottom - top + cd.TOP_MARGIN + cd.BOTTOM_MARGIN)
                cd._scroll_to(browser, top - cd.TOP_MARGIN)
                shoot("dashboard-columns")
            finally:
                browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)
    return 0


if __name__ == "__main__":
    sys.exit(main())
