# Fuente de la web y de las capturas de DataSemver

Esta rama no se publica: GitHub Pages sirve `gh-pages`. Aquí está lo que genera esa rama y las
capturas del README.

Se espera esta disposición, con los tres directorios uno al lado del otro:

    datasemver/            el repo (rama main), con su .venv
    datasemver-web/        worktree de la rama gh-pages
    datasemver-capturas/   esta rama

- `web-fuente/build.py` rellena `en.tpl.html`, `es.tpl.html` y `404.tpl.html` y escribe
  `index.html`, `es/index.html`, `404.html` y `sitemap.xml` en `datasemver-web/`. La versión y
  las versiones de Python salen del último tag `vX.Y.Z` del repo, así que tras publicar una
  versión basta con volver a ejecutarlo.
- `web-fuente/grabar_demo.py` graba con el backend de `main` las respuestas que reproduce la demo.
- `web-fuente/shot.py` hace capturas y comprobaciones de maquetación con Firefox sin ventana,
  contra `python3 -m http.server 8765` servido desde `datasemver-web/`.
- `capturar-terminal.sh` y `capturar-dashboard.sh` hacen las capturas del README en una sesión
  de KWin virtual, sin tocar el escritorio. `CAPTURA_ESCALA=2` las saca al doble de píxeles.
- `demo/restaurar-dvc-demo.sh` rehace el repo de ejemplo que usa la captura de `datasemver dvc`.
