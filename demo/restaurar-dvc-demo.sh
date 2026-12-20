#!/bin/bash
# Rehace demo/dvc-demo, el repo con dos versiones de ventas.csv que usa la captura de `datasemver dvc`.
# Git no guarda un repo dentro de otro: se guarda como bundle, y la caché de DVC aparte.
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
target="$here/dvc-demo"
[ -e "$target" ] && { echo "ya existe: $target"; exit 1; }
git clone -q "$here/dvc-demo.bundle" "$target"
mkdir -p "$target/.dvc"
cp -r "$here/dvc-demo-cache" "$target/.dvc/cache"
echo "restaurado: $target (ejecuta 'dvc checkout' dentro para traer data/ventas.csv)"
