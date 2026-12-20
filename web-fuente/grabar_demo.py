"""Graba las respuestas que la demo de la web reproduce, contra el backend real de main.

    ../../datasemver/.venv/bin/python grabar_demo.py

Escribe demo/data/*.json en el worktree de la web. Las peticiones son las que replay.js sabe
contestar: meta, la comparación de las dos muestras a 1.4.2, el perfil de la nueva, el
historial y cuatro pares de él.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2] / "datasemver"
DATA = Path(__file__).resolve().parents[2] / "datasemver-web" / "demo" / "data"

os.chdir(REPO)  # el historial lee ./datasets, como cuando se arranca desde el repo
sys.path.insert(0, str(REPO))

from fastapi.testclient import TestClient  # noqa: E402

from datasemver_web.backend.main import app  # noqa: E402

PAIRS = [("customers", 1, 2), ("customers", 2, 3), ("customers", 1, 3), ("users", 1, 2)]


def save(name: str, response) -> None:
    if response.status_code != 200:
        raise SystemExit(f"{name}: {response.status_code} {response.text}")
    text = json.dumps(response.json(), ensure_ascii=False)
    # El backend resuelve la carpeta a una ruta absoluta, que es la de esta máquina. En la web
    # se publica relativa, como la ve quien arranca el dashboard desde su proyecto.
    text = text.replace(str(REPO) + "/", "")
    if "/home/" in text:
        raise SystemExit(f"{name}: queda una ruta de esta máquina")
    (DATA / name).write_text(text, encoding="utf-8")
    print(DATA / name)


def main() -> None:
    old = (DATA / "old.csv").read_bytes()
    new = (DATA / "new.csv").read_bytes()
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        save("meta.json", client.get("/api/meta"))
        save(
            "diff.json",
            client.post(
                "/api/diff",
                files={"old": ("old.csv", old, "text/csv"), "new": ("new.csv", new, "text/csv")},
                data={"current_version": "1.4.2"},
            ),
        )
        save("profile.json", client.post("/api/profile", files={"dataset": ("new.csv", new, "text/csv")}))
        save("history.json", client.get("/api/history"))
        for dataset, before, after in PAIRS:
            save(
                f"history-{dataset}-{before}-{after}.json",
                client.get(f"/api/history/{dataset}/diff", params={"old": before, "new": after}),
            )


if __name__ == "__main__":
    main()
