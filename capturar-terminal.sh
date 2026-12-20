#!/usr/bin/env bash
# Abre una ventana real de Konsole, con tu perfil, tus fuentes y tus colores, ejecuta un
# comando de datasemver y fotografía la ventana con Spectacle.
#
# Todo ocurre en un escritorio KWin virtual aparte, con su propio bus de sesión: no aparece
# nada en tu pantalla, no te quita el foco y la única ventana que hay que fotografiar es esa.
#
#   ./capturar-terminal.sh NOMBRE COLUMNAS FILAS DIRECTORIO "comando"
#
# La captura queda en capturas/NOMBRE.png.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../datasemver" && pwd)"

if [ -n "${CAPTURA_DENTRO:-}" ]; then
  # Ya dentro del escritorio virtual.
  name="$CAPTURA_NOMBRE" columns="$CAPTURA_COLUMNAS" rows="$CAPTURA_FILAS"
  workdir="$CAPTURA_DIRECTORIO" command="$CAPTURA_COMANDO"
  output="$here/capturas/$name.png"
  # La escala de la pantalla virtual se fija desde dentro: la opción --scale de KWin solo vale
  # cuando corre en una ventana.
  if [ "${CAPTURA_ESCALA:-1}" != 1 ]; then
    screen="$(kscreen-doctor -o 2>/dev/null | sed 's/\x1b\[[0-9;]*m//g' | awk '/^Output:/ {print $3; exit}')"
    kscreen-doctor "output.$screen.scale.$CAPTURA_ESCALA" > /dev/null 2>&1 || true
    sleep 1
  fi
  # Un prompt neutro: ni usuario, ni máquina, ni ruta en la imagen.
  inner="clear; printf '\033[1;32m\$\033[0m %s\n' \"$command\"; $command;"
  # Un estado vacío en cada captura: Konsole recuerda el tamaño de la última ventana y lo
  # impondría sobre las columnas y filas pedidas, además de escribirlo en el tuyo.
  state="$(mktemp -d)"
  # La foto espera a que el comando termine, que con DVC son varios segundos.
  inner+=" printf '\033[1;32m\$\033[0m '; touch '$state/hecho'; sleep 600"
  # En inglés, como el README que las muestra. CAPTURA_PATH va delante del venv, que no trae
  # `dvc`: ahí va el que necesita cli-dvc, por ejemplo un envoltorio de `uvx --from "dvc<4" dvc`.
  PATH="${CAPTURA_PATH:+$CAPTURA_PATH:}$repo/.venv/bin:$PATH" LANGUAGE=en_US:en LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8 \
    XDG_STATE_HOME="$state" konsole --separate --hide-menubar --hide-tabbar \
    -p "TerminalColumns=$columns" -p "TerminalRows=$rows" \
    -p "LocalTabTitleFormat=datasemver" \
    --workdir "$workdir" -e bash --noprofile --norc -c "$inner" &
  pid=$!
  for _ in $(seq 120); do [ -e "$state/hecho" ] && break; sleep 0.5; done
  sleep 1.5
  spectacle -b -n -a -o "$output"
  sleep 2
  kill "$pid" 2>/dev/null || true
  rm -rf "$state"
  exit 0
fi

mkdir -p "$here/capturas"
# Opcional: CAPTURA_ESCALA=2 dibuja la ventana a doble resolución, como una pantalla HiDPI, y
# CAPTURA_OSCURO=1 le pone la decoración Breeze oscura en lugar de la de tu escritorio.
scale="${CAPTURA_ESCALA:-1}"
config=()
if [ -n "${CAPTURA_OSCURO:-}" ]; then
  dark="$(mktemp -d)"
  cp "$here/tema-oscuro/kdeglobals" "$dark/kdeglobals"
  config=(XDG_CONFIG_HOME="$dark")
fi
env -u DISPLAY -u WAYLAND_DISPLAY QT_QPA_PLATFORM=wayland "${config[@]}" \
  CAPTURA_NOMBRE="$1" CAPTURA_COLUMNAS="$2" CAPTURA_FILAS="$3" \
  CAPTURA_DIRECTORIO="$4" CAPTURA_COMANDO="$5" CAPTURA_DENTRO=1 \
  dbus-run-session -- kwin_wayland --virtual --width $((1600 * scale)) --height $((1500 * scale)) --scale "$scale" \
  --no-lockscreen --exit-with-session "$here/capturar-terminal.sh" \
  > "$here/capturas/.kwin.log" 2>&1 || true
[ -n "${dark:-}" ] && rm -rf "$dark"
echo "$here/capturas/$1.png"
