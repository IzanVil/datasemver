#!/usr/bin/env bash
# Fotografía el dashboard en una ventana real de Firefox, en un escritorio KWin virtual
# aparte: no aparece nada en tu pantalla. Las capturas quedan en capturas/.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../datasemver" && pwd)"

if [ -n "${CAPTURA_DENTRO:-}" ]; then
  # Como en capturar-terminal.sh: la escala de la pantalla virtual solo se fija desde dentro.
  if [ "${CAPTURA_ESCALA:-1}" != 1 ]; then
    screen="$(kscreen-doctor -o 2>/dev/null | sed 's/\x1b\[[0-9;]*m//g' | awk '/^Output:/ {print $3; exit}')"
    kscreen-doctor "output.$screen.scale.$CAPTURA_ESCALA" > /dev/null 2>&1 || true
    sleep 1
  fi
  LANGUAGE=en_US:en LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8 \
    "$repo/.venv/bin/python" "$here/capturar_dashboard.py" > "$here/capturas/.dashboard.log" 2>&1
  exit 0
fi

mkdir -p "$here/capturas"
# Opcional: CAPTURA_ESCALA=2 pinta el navegador a doble resolución, como una pantalla HiDPI.
scale="${CAPTURA_ESCALA:-1}"
env -u DISPLAY -u WAYLAND_DISPLAY QT_QPA_PLATFORM=wayland CAPTURA_DENTRO=1 \
  dbus-run-session -- kwin_wayland --virtual --width $((1600 * scale)) --height $((2000 * scale)) --scale "$scale" --no-lockscreen \
  --exit-with-session "$here/capturar-dashboard.sh" \
  > "$here/capturas/.kwin.log" 2>&1 || true
cat "$here/capturas/.dashboard.log"
