<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/IzanVil/datasemver/main/docs/assets/logo-dark.svg">
  <img src="https://raw.githubusercontent.com/IzanVil/datasemver/main/docs/assets/logo.svg" alt="" width="72" height="72">
</picture>

# DataSemver

**Tus datos han cambiado. DataSemver te dice si eso es un patch, un minor o una versión que rompe.**

[![Tests](https://github.com/IzanVil/datasemver/actions/workflows/tests.yml/badge.svg)](https://github.com/IzanVil/datasemver/actions/workflows/tests.yml)
[![PyPI](https://img.shields.io/pypi/v/datasemver.svg)](https://pypi.org/project/datasemver/)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14%20%7C%203.15-blue.svg)](https://www.python.org/downloads/)
[![Platforms](https://img.shields.io/badge/tested%20on-Linux%20%7C%20macOS%20%7C%20Windows-blue.svg)](https://github.com/IzanVil/datasemver/actions/workflows/tests.yml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-green.svg)](https://github.com/IzanVil/datasemver/blob/main/LICENSE)

[**Web**](https://izanvil.github.io/datasemver/es/) · [English](https://github.com/IzanVil/datasemver/blob/main/README.md) · **Español**

</div>

DataSemver compara dos versiones de un dataset CSV, JSON o Parquet, clasifica cada
diferencia que encuentra según un conjunto de reglas configurable, y devuelve el salto de
versión semántica junto con una entrada de changelog lista para commitear. Es una CLI
primero y una librería de Python después, y no necesita registro de esquemas, ni base de
datos, ni ningún servicio corriendo.

<p align="center">
  <img src="https://raw.githubusercontent.com/IzanVil/datasemver/main/docs/assets/cli-diff.png" width="880"
       alt="Terminal con datasemver diff: un salto MAJOR de 0.0.0 a 1.0.0, una tabla de columnas que marca country como añadida, phone como modificada y legacy_code como eliminada, una tabla que clasifica siete cambios por severidad, y la entrada de changelog generada.">
</p>

<p align="center">
  <sub><code>datasemver diff tests/fixtures/old.csv tests/fixtures/new.csv</code> — una columna eliminada
  y un <code>int64</code> convertido en <code>string</code> hacen de esto una versión que rompe.</sub>
</p>

---

## Índice

- [Por qué](#por-qué)
- [Instalación](#instalación)
- [Inicio rápido](#inicio-rápido)
- [Demo](#demo)
- [Versionado semántico para datos](#versionado-semántico-para-datos)
- [Referencia de comandos](#referencia-de-comandos)
- [Motores](#motores)
- [Libros de Excel](#libros-de-excel)
- [Bases de datos](#bases-de-datos)
- [DVC](#dvc)
- [Filas, no solo forma](#filas-no-solo-forma)
- [Perfiles guardados](#perfiles-guardados)
- [Registrar la versión](#registrar-la-versión)
- [Configuración: reglas en YAML](#configuración-reglas-en-yaml)
- [API de Python](#api-de-python)
- [GitHub Action](#github-action)
- [Panel web](#panel-web)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Changelog](#changelog)
- [Contribuir](#contribuir)
- [Licencia](#licencia)

## Por qué

El código tiene SemVer y los datos no. Una columna eliminada, un número de teléfono que se
convirtió en cadena, una distribución que se desplazó en silencio: todo eso rompe a los
consumidores aguas abajo, y todo eso suele publicarse como «se actualizó el dataset».
DataSemver hace ese impacto explícito y revisable, para que la publicación de un dataset se
pueda discutir igual que la de una librería.

## Instalación

Desde PyPI:

```bash
pip install datasemver
```

Como comando independiente, sin tocar tu entorno:

```bash
pipx install datasemver
```

Desde el código fuente, para desarrollar o para levantar el panel:

```bash
git clone https://github.com/IzanVil/datasemver.git
cd datasemver
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

| Extra | Instala | Para |
| --- | --- | --- |
| _(ninguno)_ | `pandas`, `pyarrow`, `pydantic`, `pyyaml`, `typer`, `rich` | La librería y el comando `datasemver` |
| `dev` | `pytest`, `pytest-cov`, `httpx` | Ejecutar los tests y medir la cobertura |
| `sql` | `sqlalchemy`, `psycopg`, `pymysql` | Leer una [tabla de base de datos](#bases-de-datos) |
| `exe` | `pyinstaller` | Construir un [ejecutable independiente](#sin-python) |
| `excel` | `openpyxl` | Leer libros `.xlsx` y `.xlsm` |
| `duckdb` | `duckdb` | Perfilar un dataset [sin cargarlo](#motores) |
| `web` | `fastapi`, `uvicorn`, `python-multipart` | El [panel web](#panel-web) |

```bash
pip install "datasemver[web]"
```

DataSemver se prueba en Linux, macOS y Windows. La suite incluye rutas con espacios, tildes
y caracteres fuera de Latin-1, además de ficheros con los finales de línea que escribe
Windows, porque son las diferencias que no se ven en una sola máquina. Cada fichero que la
librería lee o escribe indica su codificación, así que el cp1252 por defecto de Windows nunca
llega a opinar.

Requiere Python 3.11 o superior. El paquete se distribuye tipado (`py.typed`), así que los
verificadores de tipos ven las anotaciones de cada función pública.

### Sin Python

Cada release incluye un ejecutable único por plataforma que lleva su propio Python, para
máquinas donde instalarlo no es una opción. Se descarga desde la
[última release](https://github.com/IzanVil/datasemver/releases/latest).

| Descarga | Para |
| --- | --- |
| `datasemver-<versión>-linux-x86_64.tar.gz` | Linux, 64 bits Intel o AMD |
| `datasemver-<versión>-macos-arm64.tar.gz` | macOS con Apple Silicon |
| `datasemver-<versión>-macos-x86_64.tar.gz` | macOS con Intel |
| `datasemver-<versión>-windows-x86_64.zip` | Windows, 64 bits |

En Linux y macOS:

```bash
tar xzf datasemver-*-linux-x86_64.tar.gz
./datasemver diff antiguo.csv nuevo.csv
```

En Windows, descomprímelo y ejecuta `datasemver.exe` desde PowerShell o una terminal:

```powershell
.\datasemver.exe diff antiguo.csv nuevo.csv
```

**macOS se negará a abrirlo la primera vez.** Los binarios no están firmados con un
certificado de desarrollador de Apple, así que Gatekeeper los pone en cuarentena e informa de
que el fichero está dañado, que no es lo que ha pasado. Quita la marca de cuarentena:

```bash
xattr -d com.apple.quarantine ./datasemver
```

O ábrelo una vez desde el Finder con clic derecho → Abrir, que ofrece un botón que el aviso
normal no da.

El ejecutable ronda los 110 MB, en su mayoría pyarrow, pandas y numpy, que son bibliotecas
grandes y son lo que permite leer Parquet. Lleva dentro los extras `sql` y `excel`, así que las
fuentes `sqlite://`, `postgresql://` y `mysql://` y los libros `.xlsx` funcionan sin instalar
nada más: quien tiene un único fichero no puede añadir un extra después, y por eso esos dos van
incluidos.

Los motores `duckdb` no: cuestan 22 MB de descarga para dar respuestas que el motor por defecto
ya da. El [panel web](#panel-web) tampoco, porque es un servidor y no un comando. Si los pides,
el binario lo dice y te remite a una instalación de Python, en lugar de nombrar un
`pip install` que no aplica al fichero que tienes. Esa lista vive en
`scripts/build_executables.py` y todo lo que queda fuera se excluye por nombre, así que el
binario es el mismo se compile donde se compile. En
Linux requiere glibc 2.28 o posterior — es el suelo que fijan las propias ruedas de pyarrow,
así que cubre RHEL 8, Debian 10 y Ubuntu 18.10 en adelante.

Para construirlo tú mismo:

```bash
pip install -e ".[sql,exe]"
python scripts/build_executables.py
```

PyInstaller congela el intérprete bajo el que se ejecuta y no puede compilar de forma cruzada,
así que el binario de cada plataforma hay que construirlo en esa plataforma. `--platform`
comprueba que estás en la que pides, en lugar de apuntar a ella, y el workflow de release
saca sus cuatro binarios de cuatro runners.

## Inicio rápido

> ¿Es tu primera vez? El [tutorial de cinco minutos](https://github.com/IzanVil/datasemver/blob/main/docs/tutorial.es.md) recorre un dataset
> público real y los cuatro cambios razonables que lo convierten en otra respuesta.

```bash
pip install datasemver
datasemver diff old.csv new.csv --current-version 1.4.2
```

Eso imprime el panel, la comparación de columnas y los cambios clasificados que se ven
arriba, y sale con `0`. No escribe nada salvo que se lo pidas.

<details>
<summary>La misma ejecución como texto seleccionable</summary>

```
╭───────────── DataSemver ──────────────╮
│ Suggested bump: MAJOR                 │
│ 0.0.0 -> 1.0.0                        │
│                                       │
│ old: tests/fixtures/old.csv (8 rows)  │
│ new: tests/fixtures/new.csv (10 rows) │
╰───────────────────────────────────────╯
                                    Columns
┏━━━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━┓
┃ column      ┃ status    ┃ type old ┃ type new ┃ nulls         ┃ cardinality ┃
┡━━━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━┩
│ country     │ added     │ -        │ string   │ - -> 0.0%     │ - -> 4      │
│ age         │ modified  │ int64    │ int64    │ 0.0% -> 0.0%  │ 8 -> 10     │
│ email       │ modified  │ string   │ string   │ 25.0% -> 0.0% │ 6 -> 10     │
│ phone       │ modified  │ int64    │ string   │ 0.0% -> 0.0%  │ 8 -> 10     │
│ score       │ modified  │ float64  │ float64  │ 0.0% -> 0.0%  │ 8 -> 10     │
│ legacy_code │ removed   │ string   │ -        │ 0.0% -> -     │ 8 -> -      │
│ id          │ unchanged │ int64    │ int64    │ 0.0% -> 0.0%  │ 8 -> 10     │
│ name        │ unchanged │ string   │ string   │ 0.0% -> 0.0%  │ 8 -> 10     │
└─────────────┴───────────┴──────────┴──────────┴───────────────┴─────────────┘
                                        Changes
┏━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ severity ┃ rule                      ┃ description                                   ┃
┡━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ MAJOR    │ column_removed            │ Column 'legacy_code' was removed              │
│ MAJOR    │ type_changed_incompatible │ Column 'phone' changed type from int64 to     │
│          │                           │ string                                        │
│ MINOR    │ row_count_increased       │ Row count grew from 8 to 10 (+25.00%)         │
│ MINOR    │ column_added              │ Column 'country' was added                    │
│ PATCH    │ nulls_fixed               │ Column 'email' nulls dropped from 25.0% to    │
│          │                           │ 0.0%                                          │
│ PATCH    │ minor_stat_change         │ Column 'age' mean moved from 37.12 to 38.2    │
│          │                           │ (2.90%)                                       │
│ PATCH    │ minor_stat_change         │ Column 'score' mean moved from 72.47 to 71.22 │
│          │                           │ (1.72%)                                       │
└──────────┴───────────────────────────┴───────────────────────────────────────────────┘
```

</details>

Sin `--output`, la entrada de changelog se imprime al final de la ejecución:

```markdown
## [1.0.0] - 2026-09-02

### Major
- Column 'legacy_code' was removed
- Column 'phone' changed type from int64 to string

### Minor
- Row count grew from 8 to 10 (+25.00%)
- Column 'country' was added

### Patch
- Column 'email' nulls dropped from 25.0% to 0.0%
- Column 'age' mean moved from 37.12 to 38.2 (2.90%)
- Column 'score' mean moved from 72.47 to 71.22 (1.72%)
```

Puedes integrarlo en un script de release leyendo el salto desde la salida JSON:

```bash
BUMP=$(datasemver diff old.csv new.csv --json | jq -r '.bump')
datasemver diff old.csv new.csv --current-version "$(cat VERSION)" --output CHANGELOG.md
```

## Demo

En [`demo.cast`](https://github.com/IzanVil/datasemver/blob/main/docs/demo.cast) hay una grabación de la CLI que se reproduce en local:

```bash
pip install asciinema
asciinema play docs/demo.cast
```

Vuelve a grabarla tras un cambio en la salida de la CLI, y súbela para obtener un
reproductor compartible:

```bash
asciinema rec docs/demo.cast --overwrite --cols 90 --rows 40
asciinema upload docs/demo.cast
```

## Versionado semántico para datos

El salto de versión es la severidad más alta encontrada entre todos los cambios
detectados. Qué significa «más alta» lo define por completo el fichero de reglas, pero los
valores por defecto siguen la lectura de abajo.

| Salto | Significado para los consumidores | Disparadores por defecto |
| --- | --- | --- |
| **Major** | Las consultas y pipelines existentes pueden romperse | Columna eliminada o renombrada, cambio de tipo incompatible (`int64` → `string`), desplazamiento de la distribución de al menos 0,5 σ, pérdida de más del 20% de las filas, más de 10 puntos de nulos introducidos |
| **Minor** | Información nueva, los contratos existentes se mantienen | Columna añadida, filas añadidas, filas eliminadas por debajo del umbral de major, categoría nueva o eliminada, cambio de cardinalidad, nulos introducidos por debajo del umbral de major |
| **Patch** | El mismo significado, mejores datos | Nulos rellenados, deriva estadística pequeña, ampliación de tipo compatible (`int64` → `float64`) |

Los cambios que ninguna regla cubre siguen apareciendo en el informe como *unclassified* y
nunca inflan el salto. Si no coincide nada, la versión se deja intacta.

Lo que DataSemver mira:

- **Esquema** — columnas añadidas, eliminadas y renombradas, cambios de dtype, nulabilidad.
- **Contenido** — número de filas, cardinalidad, media y desviación típica de las columnas
  numéricas, moda y conjunto de categorías de las categóricas.
- **Semántica** — columnas renombradas, inferidas a partir de la similitud tanto del nombre
  de la columna como de sus valores, de modo que `user_name` → `username` se reporta como
  un renombrado y no como una eliminación más una adición.

## Referencia de comandos

```bash
datasemver diff OLD NEW [OPTIONS]
datasemver profile FUENTE [OPTIONS]
datasemver dvc [DATASETS...] [OPTIONS]
datasemver rules [RULES_FILE] [OPTIONS]
python -m datasemver diff OLD NEW     # equivalente, sin necesidad de instalar
```

| Opción | Corta | Descripción |
| --- | --- | --- |
| `--rules PATH` | `-r` | Fichero de reglas que sustituye a las incluidas por defecto |
| `--current-version TEXT` | `-c` | Versión desde la que se salta el dataset nuevo, como `MAJOR.MINOR.PATCH` con una `v` delante opcional (por defecto `0.0.0`) |
| `--output PATH` | `-o` | Escribe la entrada de changelog en un fichero, anteponiéndola si ya existe |
| `--json` | | Imprime la salida en formato legible por máquina: el informe de comparación en lugar de las tablas (`diff`), el conjunto de reglas en lugar de los grupos (`rules`) |
| `--fail-on SEVERIDAD` | | Sale con `1` cuando el salto sugerido alcanza `patch`, `minor` o `major` |
| `--write-version` | | Registra la versión sugerida en `<nombre>.version` junto al dataset nuevo (`diff`, `dvc`) |
| `--key COLUMNA` | `-k` | Columna que identifica una fila; repítela para una clave compuesta |
| `--schema-only` | | Perfila Parquet desde su footer en lugar de sus filas (`diff`, `profile`) |
| `--engine NOMBRE` | | `pandas`, `duckdb` o `duckdb-sketch`; ver [motores](#motores) |
| `--version` | | Imprime la versión instalada y termina |

Ejemplos:

```bash
datasemver diff old.json new.json --current-version 1.4.2
datasemver diff snapshots/2026-08.parquet snapshots/2026-09.parquet
datasemver diff old.csv new.csv --rules examples/strict_rules.yaml
datasemver diff old.csv new.csv --output CHANGELOG.md
datasemver diff old.csv new.csv --json | jq '.classified[] | {severity, rule: .rule}'
datasemver rules examples/lenient_rules.yaml
datasemver rules --json | jq '.ignore'   # lo que el fichero de reglas detecta pero no cuenta
datasemver diff old.csv new.csv --fail-on major   # sale con 1 si el cambio rompe
datasemver profile customers_v3.parquet           # escribe customers_v3.profile.json
datasemver diff customers_v3.profile.json customers_v4.parquet
datasemver diff old.csv new.csv --key id          # qué filas cambiaron, no solo la forma
datasemver diff old.csv new.csv --engine duckdb   # perfila sin cargar ninguno de los dos
datasemver diff old.parquet new.parquet --schema-only
datasemver profile big.parquet --schema-only   # un seek, no un escaneo
```

Los formatos se detectan por extensión: `.csv`, `.csv.gz`, `.tsv`, `.tsv.gz`, `.json`, `.jsonl`, `.ndjson`,
`.parquet`, `.pq`, `.feather`, `.arrow`, `.xlsx` y `.xlsm`. El delimitador de un `.csv` se detecta a partir de sus primeras líneas
—se reconocen coma, punto y coma, tabulador y barra vertical, y un carácter que solo
aparece dentro de valores entrecomillados no gana—, mientras que `.tsv` siempre usa el
tabulador. Define `DATASEMVER_CSV_DELIMITER` para saltarte la detección y forzar un único
carácter, incluido el tabulador, escrito como `\t`; también tiene prioridad sobre el
tabulador de un `.tsv`, y un valor vacío equivale a no definirlo. Los objetos JSON anidados
y los structs de los formatos Arrow se aplanan con un separador `.`, de modo que
`{"user": {"name": "..."}}` se perfila como la columna `user.name`. El comando sale con `2`
si falta el fichero, la extensión no está soportada, el dataset no se puede leer o el
fichero de reglas es inválido.

Tres códigos de salida, para que un pipeline pueda distinguirlos: `0` se ejecutó y no había
nada que rechazar, `1` se ejecutó y el salto alcanzó `--fail-on`, `2` no se pudo ejecutar.
Sin `--fail-on` el comando es informativo y sale siempre con `0`, encuentre lo que encuentre.

<p align="center">
  <img src="https://raw.githubusercontent.com/IzanVil/datasemver/main/docs/assets/cli-delimiter.png" width="880"
       alt="Terminal con datasemver diff sobre dos CSV separados por punto y coma: cinco columnas correctamente separadas en id, cliente, pais, importe y estado, una columna canal nueva, y un salto MINOR de 1.4.2 a 1.5.0.">
</p>

<p align="center">
  <sub>Una exportación separada por punto y coma, donde cada <code>importe</code> contiene además
  una coma. La coma nunca llega a la cabecera, así que gana el punto y coma y el fichero se
  carga como cinco columnas en lugar de una.</sub>
</p>

Los tipos se infieren en los formatos de texto, donde una columna de valores `"12"` se lee
como `int64`. Parquet lleva su propio esquema y se respeta tal cual, así que una columna
almacenada como cadena sigue siendo cadena aunque todos los valores parezcan numéricos.
Comparar un CSV contra la exportación a Parquet de los mismos datos está soportado y
reporta los mismos cambios:

```bash
datasemver diff tests/fixtures/old.csv tests/fixtures/new.parquet
```

## Filas, no solo forma

Todo lo anterior compara perfiles, lo que responde si esto sigue siendo el mismo tipo de datos
y deliberadamente no qué filas cambiaron. Dale una clave y responde también a eso:

```bash
datasemver diff old.csv new.csv --key id
# 1500 of 5000 row(s) present in both changed value (30.0%): email (1500), amount (1500)
```

Una versión donde se ha reescrito un tercio de las filas con valores sacados de la misma
distribución tiene el mismo perfil que la anterior, y es un dataset distinto para cualquiera que
haga un join contra ella. Esta es la comparación que lo ve. Necesita ambos datasets en memoria
y una clave que identifique una fila, y por eso va detrás de una bandera; una clave que falta o
que se repite se rechaza indicando cuántas filas la repiten, en lugar de emparejar al azar.
Repite `--key` para una clave compuesta.

## Perfiles guardados

Una comparación lee un *perfil*: las columnas, sus tipos, sus ratios de nulos, una rejilla de
cuantiles por columna numérica y los conteos por categoría. Eso son unos cientos de bytes
donde el dataset son megabytes, así que puede escribirse a un fichero y conservarse.

```bash
datasemver profile customers_v3.parquet          # escribe customers_v3.profile.json
datasemver diff customers_v3.profile.json customers_v4.parquet
```

Sin `-o`, el perfil se escribe junto al dataset y con su nombre: se conserva el nombre entero
y solo se sustituye el sufijo del formato, así que `sales.2024.csv` y `sales.2025.csv` tienen
un perfil cada uno. Una fuente que no es un fichero no tiene junto a qué ponerse, así que una
tabla y una hoja se nombran por lo que contienen, en el directorio actual: `quarterly.xlsx#Q3`
escribe `quarterly-Q3.profile.json`, y una tabla de base de datos escribe
`customers.profile.json`, nunca la URL de conexión que llevaría su contraseña al nombre del
fichero.

El dataset que describe un perfil ya no tiene por qué existir. Guarda el perfil junto a los
datos —al lado del puntero de DVC, en el mismo pull request— y la siguiente comparación solo
necesita la versión nueva, en lugar de descargar una anterior que puede ser grande, remota o
haber desaparecido. También hace auditable una sugerencia meses después: el perfil sigue
diciendo exactamente con qué se calculó el salto.

Un perfil no guarda filas, pero sí guarda valores. Cada columna de texto cuyos valores se
repiten es una categoría, y sus categorías se escriben con sus recuentos, porque que aparezca
o desaparezca una categoría es lo que la comparación informa. Una columna en la que casi todos
los valores son distintos —un correo, un id, un token— guarda sus recuentos y nada de lo que
contiene. Así que el perfil de unos datos que no deben salir de un equipo es tan privado como
su columna de estados o de países: léelo antes de hacer commit allí donde los datos no podrían ir.

`--schema-only` guarda un perfil leído desde el footer de un Parquet: un seek al final del
fichero en lugar de decodificarlo entero, que es el caso propio del comando — la razón para
guardar un perfil es que el dataset sea grande. Lo que el footer no puede dar es la rejilla de
cuantiles ni los conteos por categoría, así que el perfil registra que salió de ahí, y
cualquier comparación contra él dice que no se ha comprobado ninguna distribución. Sin eso, el
informe se leería igual que uno donde nada se movió, y no son la misma respuesta. La opción
solo aplica a Parquet, el único formato con un footer que leer; pedida para otro, el comando
lo dice y perfila los datos.

Un perfil se lee allí donde se lee un dataset, en cualquiera de los dos lados de una
comparación, así que esto funciona también desde la API de Python y desde el panel.
`.profile.json` es la extensión que lo marca, distinta de `.json` a propósito, porque esa es
un formato que DataSemver lee como datos. Un perfil escrito por una versión más nueva de
DataSemver se rechaza en lugar de interpretarse a medias.

## Registrar la versión

El salto es un número que ha calculado la ejecución. `--write-version` lo escribe junto al
dataset nuevo, en lugar de dejar que alguien lo lea en la terminal y lo vuelva a teclear:

```bash
datasemver diff customers_v3.csv customers_v4.csv -c 1.4.2 --write-version
# 2.0.0 written to customers_v4.csv.version
```

El sidecar son unos pocos bytes de texto, así que pertenece a git aunque el dataset viva en
DVC o en un almacén de objetos. `datasemver dvc` lo lee para saber desde dónde continúa un
salto, y la [GitHub Action](#github-action) lo compara con lo que sugiere la ejecución, de
modo que una versión que nunca se registró lo dice en la pull request en vez de desviarse en
silencio.

Que el número se registre sigue siendo decisión del autor —para eso el sidecar no pertenece a
la herramienta—, y por eso la opción hay que pedirla. Lo que quita es el tecleo, porque cada
versión copiada a mano es una ocasión de escribir `1.5.0` donde la ejecución dijo `2.0.0`.

Los sitios que corren en CI también la aceptan:
[`datasemver dvc --write-version`](#mantener-al-día-el-fichero-de-versión) y la entrada
[`write-version`](#registrar-la-versión-desde-un-workflow) de la Action. Las dos escriben en el
checkout y ahí se paran; hacer commit del resultado es un paso del workflow.

Dos detalles que conviene conocer:

- **Una ejecución rechazada no escribe nada.** Con `--fail-on`, un salto que cierra la puerta
  deja el sidecar tal y como estaba. Es el punto de partida de la comparación siguiente, así
  que un número rechazado y escrito es un número rechazado desde el que continúa la próxima
  ejecución. `--output` se comporta al revés a propósito: una entrada de changelog es una nota
  para que la lea una persona.
- **Se conserva el nombre entero del fichero**, a diferencia del de un perfil. `sales.csv`
  obtiene `sales.csv.version`, porque dos formatos de un mismo dataset no tienen por qué estar
  en la misma versión. Un origen que no es un fichero se nombra por la tabla o la hoja, en el
  directorio de trabajo, y nunca por una URL de conexión que llevaría su contraseña al nombre
  de un fichero.

## Configuración: reglas en YAML

Cada severidad es una lista de reglas. El motor evalúa `major`, luego `minor` y luego
`patch`, y la primera regla que casa con un cambio le asigna su severidad:

```yaml
major:
  - column_removed
  - type_changed_incompatible
  - row_count_decrease_greater_than: 20

minor:
  - column_added
  - row_count_decreased

patch:
  - nulls_fixed
  - minor_stat_change
```

Pásalo con `--rules custom.yaml` para sustituir los valores por defecto, y comprueba cómo
se ha interpretado con `datasemver rules custom.yaml`, que imprime el conjunto de reglas tal
y como lo ha entendido el motor:

<p align="center">
  <img src="https://raw.githubusercontent.com/IzanVil/datasemver/main/docs/assets/cli-rules.png" width="673"
       alt="Terminal con datasemver rules: el conjunto de reglas por defecto impreso en tres grupos de severidad con color, siete reglas en major, diez en minor y tres en patch.">
</p>
 Las reglas con umbral como
`row_count_decrease_greater_than` se emparejan de forma natural con su equivalente sin
umbral en una severidad inferior, que entonces actúa como respaldo. Los nombres de regla
desconocidos, las severidades desconocidas y los umbrales sobre reglas que no los aceptan
se rechazan con un error en lugar de ignorarse.

Dos reglas comparan distribuciones en lugar de números sueltos, que es lo que detecta un
cambio que deja todos los estadísticos resumen donde estaban. `distribution_shift` se dispara
con el estadístico de Kolmogorov-Smirnov entre las dos versiones de una columna numérica, de
modo que una dispersión que se multiplica por cuarenta con la media intacta, o una columna que
se parte en dos modas alrededor del mismo centro, es un cambio y no una casualidad.
`category_balance_shift` se dispara con el Population Stability Index de una columna
categórica, que ve una etiqueta pasar de equilibrada a una-entre-cien mientras ambos valores
siguen presentes —invisible para una comparación de los conjuntos de categorías—. Los umbrales
por defecto son la lectura convencional del PSI: 0,1 inestable, 0,25 ya no es la misma
población.

Las columnas de fecha se comparan igual, sobre su epoch: una ventana que se desliza hacia
delante, o un export que solo cubre la mitad del periodo que cubría, es un cambio y no el
silencio que producía una columna de fecha cuando no llevaba ningún estadístico. Solo se
compara la distribución —un movimiento porcentual de la media de una fecha sería un porcentaje
del tiempo transcurrido desde 1970— y el cambio se describe en fechas.

Una columna categórica con más valores distintos de los que se rastrean individualmente se
sigue comparando por balance, sumando en un único bucket todo lo que queda por debajo de los
valores más frecuentes. Cuando las dos versiones truncan por sitios distintos, solo se comparan
las categorías que ambas conservaron, de modo que una categoría situada junto al corte no se
lee como una que desapareció.

Ambas se miden contra lo que el tamaño de muestra puede sostener. Un estadístico KS no
significa nada por sí solo: con cuatro filas contra cinco, añadir una sola fila mueve la
distribución un quinto, así que un desplazamiento tiene que superar el valor crítico para esos
tamaños además del umbral configurado. Con un puñado de filas no se reporta nada, porque no
hay nada que reportar.

El catálogo completo de reglas, métricas y umbrales está en [docs/rules.md](https://github.com/IzanVil/datasemver/blob/main/docs/rules.md)
(en inglés). En [`examples/`](https://github.com/IzanVil/datasemver/tree/main/examples) se incluyen dos perfiles listos para usar:
`strict_rules.yaml` y `lenient_rules.yaml`.

## Motores

Perfilar lee todas las filas y se queda con un resumen. Dicho de otro modo: cada estadística de
un perfil es un agregado, y un agregado no necesita el dataset en memoria — solo lo necesita
quien lo calcula. Cargar un CSV en un dataframe cuesta unas diez veces el fichero en disco, y
es ese múltiplo, no la herramienta, el que decide qué datasets se pueden versionar en una
máquina concreta.

```bash
pip install "datasemver[duckdb]"
datasemver diff snapshots/2026-08.csv snapshots/2026-09.csv --engine duckdb
```

Medido sobre 16 millones de filas, siete columnas, pico de RSS del proceso entero:

| Motor | Parquet, 380 MB | CSV, 1,21 GB | Números |
| --- | --- | --- | --- |
| `pandas` _(por defecto)_ | 21,4 s · 3190 MB | 49,9 s · 3311 MB | la referencia |
| `duckdb` | 16,1 s · 1736 MB | 20,9 s · 2856 MB | idénticos, salvo redondeo de float |
| `duckdb-sketch` | 3,1 s · 1246 MB | 7,9 s · 1952 MB | rejilla de cuantiles estimada |

`duckdb` responde exactamente lo que responde el motor por defecto: los mismos tipos, ratios de
nulos, cardinalidades, categorías y rejillas de cuantiles, hasta el último float. Es una
pregunta sobre lo que cuesta una ejecución y nunca sobre lo que significa un salto de versión.

`duckdb-sketch` toma la rejilla de cuantiles de un t-digest en lugar de calcularla. Todo lo
demás sigue siendo exacto — la cardinalidad en particular, porque un sketch de eso responde 616
donde hay 500 valores distintos y la herramienta reportaría un cambio que nadie hizo. La rejilla
se desvía como mucho un 0,23 % del rango de la columna en esos 16M de filas, y los dos extremos
no se estiman en absoluto: `min` y `max` son agregados exactos que ya se calculan, y es justo
ahí donde un sketch es peor. Sobre el par de arriba, el sketch movió un estadístico KS de 0,118
a 0,119 y no cambió nada más: mismos cambios, mismas severidades, mismo salto.

Ningún motor se elige por ti. Una ejecución que cambiara de motor porque el fichero parecía
grande respondería a una pregunta que nadie hizo, y estos dos leen menos que la librería:
`.csv`, `.csv.gz`, `.tsv`, `.tsv.gz`, `.parquet` y `.pq`, con una columna anidada, un libro de
Excel o una tabla de base de datos rechazados por su nombre en lugar de devueltos en silencio al
otro camino. `--key` también se rechaza: emparejar filas necesita las filas, que es lo único que
estos motores nunca cargan.

Lo que hacen `diff` y `profile` en su lugar es decirlo. Antes de leer un fichero que el motor
por defecto cargaría, estiman lo que puede costar cargarlo: seis veces un CSV, dieciséis veces
uno comprimido con gzip, ocho veces el tamaño descomprimido que declara el pie de un Parquet. Si
pasa de la mitad de la memoria de la máquina, un aviso en stderr nombra el fichero y este motor.
Sale antes de leer, porque una ejecución que el sistema mata por memoria ya no imprime nada
después. No dice nada con `--key`, con un Parquet leído con `--schema-only` ni con un formato que
estos motores no leen, y el informe en stdout, JSON incluido, es el mismo en cualquier caso.

`DATASEMVER_ENGINE` fija el motor por defecto de una shell o de un job de CI, y `--engine` tiene
prioridad. Lo obedece todo lo que perfila a través de la librería, la integración con DVC
incluida; el panel no, porque lee subidas limitadas a 25 MB. `DATASEMVER_DUCKDB_MEMORY_LIMIT`
limita lo que DuckDB puede retener — `1GB`, `500MB` — y lo que no cabe va a disco en vez de
fallar.

## Libros de Excel

Un fichero `.xlsx` o `.xlsm` contiene varias hojas, así que la fuente nombra una después de
`#` —el mismo separador que usa una fuente de base de datos para su tabla, porque un libro y
una base de datos son las dos fuentes aquí que llevan más de un dataset:

```bash
datasemver diff trimestral.xlsx#Q1 trimestral.xlsx#Q2
datasemver diff año-pasado.xlsx informe.xlsx#'2024'   # entrecomillado: una hoja llamada 2024
```

Sin fragmento se lee la primera hoja, que es lo que es un export de una sola; un número suelto
es una posición, así que `#1` es la segunda hoja. Nombrar una hoja que no existe responde con
las que sí. Los tipos se infieren como en un CSV, porque una columna de números guardados como
texto es el estado normal de una hoja de cálculo.

```bash
pip install "datasemver[excel]"
```

## Bases de datos

Un origen puede ser una tabla en vez de un fichero. La URL de conexión nombra la base de
datos y el fragmento nombra la tabla:

```bash
pip install "datasemver[sql]"

datasemver diff "sqlite:///snapshots.db#clientes_v1" "sqlite:///snapshots.db#clientes_v2"
datasemver diff "postgresql://lector:secreto@almacen:5432/analitica#clientes" nuevo.csv
```

La tabla va tras `#` porque esa parte no la usa una URL de SQLAlchemy, así que no puede
chocar con nada que la URL ya signifique. Entrecomilla el argumento entero: en la mayoría de
shells, `#` abre un comentario.

| Base de datos | URL | Driver |
| --- | --- | --- |
| SQLite | `sqlite:///ruta/a.db#tabla` | ninguno, va en la librería estándar |
| PostgreSQL | `postgresql://usuario:clave@host:5432/bd#tabla` | `psycopg` (v3) en el extra `sql`, o `psycopg2` si es el que hay instalado |
| MySQL o MariaDB | `mysql://usuario:clave@host/bd#tabla` | `pymysql`, en el extra `sql` |

Tres formas de escribirlo se corrigen por el camino. `postgres://` perdió su alias en
SQLAlchemy 2 y si no fallaría con «Can't load plugin»; un `postgresql://` a secas se dirige al
psycopg que se pueda importar, con preferencia por psycopg (v3), que es el que instala el
extra, y con psycopg2 como reserva para que siga funcionando un entorno que solo tenga ese; y
un `mysql://` a secas significa MySQLdb y no el PyMySQL que instala el extra. Un driver que
indiques tú, como `postgresql+psycopg2://`, no se reescribe nunca.

Las contraseñas no llegan al informe. El origen se escribe en las entradas de changelog, en
los comentarios de pull request y en la salida `--json`, así que aparece como
`postgresql://lector:***@almacen:5432/analitica#clientes`.

Lo que todavía no hace: solo tablas completas, nombradas directamente. Sin vistas, sin
consultas, sin cualificar el esquema, y lee la tabla entera porque el perfil compara número
de filas y estadísticos de columna, que una lectura parcial reportaría mal. Los tipos vienen
de la base de datos en vez de adivinarse, así que una columna declarada `TEXT` sigue siendo
texto aunque todos sus valores parezcan numéricos.

## DVC

[DVC](https://dvc.org) versiona datasets manteniéndolos fuera de git: un commit guarda un
puntero `.dvc` con un hash, y los bytes viven en una caché local o en un remoto. Por eso la
versión anterior de un dataset no se puede leer con `git show` — ahí no hay nada que leer. Hay
que pedírsela a DVC, y eso es lo que hace este comando.

```bash
pip install dvc          # DataSemver no depende de él
datasemver dvc --rev HEAD^
```

<p align="center">
  <img src="https://raw.githubusercontent.com/IzanVil/datasemver/main/docs/assets/cli-dvc.png" width="833"
       alt="Terminal mostrando datasemver dvc: un panel que indica Suggested bump MINOR de HEAD^ al árbol de trabajo, y una tabla con data/ventas.csv como modificado, pasando de 1.4.2 a 1.5.0 con tres cambios clasificados.">
</p>

<p align="center">
  <sub>La versión de partida, <code>1.4.2</code>, se leyó del fichero
  <code>data/ventas.csv.version</code> registrado en la revisión base.</sub>
</p>

Ejecuta `dvc diff`, se queda con las entradas que son datasets en un formato que DataSemver
lee, recupera cada versión anterior con `dvc get` y la compara con la nueva.

| Opción | Por defecto | Qué hace |
| --- | --- | --- |
| `--rev` | `HEAD^` | Revisión desde la que comparar |
| `--to` | el árbol de trabajo | Revisión hasta la que comparar |
| `--repo` | el directorio actual | Ruta del repositorio DVC |
| `--json` | desactivado | Imprime la ejecución como JSON en vez de la tabla |
| `--output RUTA` | | Escribe un informe Markdown en un fichero |
| `--current-version` | `0.0.0` | Versión desde la que subir cuando el dataset no registra ninguna |
| `--rules RUTA` | las reglas incluidas | Fichero de reglas que sustituye a las de serie |

Nombrar datasets limita la ejecución a esos: `datasemver dvc data/clientes.csv`.

Solo se comparan los datasets `modified` y `renamed`, porque son los que existen a ambos lados
del rango; un renombrado se lee con cada uno de sus dos nombres. Un dataset añadido o borrado
aparece como omitido, con el motivo. Todo lo demás que DVC versiona — modelos, imágenes,
archivos comprimidos — queda fuera por su extensión.

DVC nunca se importa. Se ejecuta como comando, así que puede vivir en otro entorno (lo habitual
es una instalación con `pipx` o `brew`) y DataSemver sigue funcionando sin él. Si falta, el
comando lo dice y explica cómo instalarlo.

### Remotos

La comparación lee el espacio de trabajo y la caché locales, así que un dato que nunca se ha
descargado no está ahí para compararlo. Ejecuta `dvc pull` antes. DVC informa de una caché
vacía como "unexpected error", que parece un fallo del programa en lugar de un `dvc pull` que
falta, así que ese caso se traduce a una frase que nombra `dvc pull`.

### Mantener al día el fichero de versión

`--write-version` registra la versión sugerida de cada dataset junto a él, como hace `diff`:

```bash
datasemver dvc --rev HEAD^ --write-version
# 2.0.0 written to data/customers.csv.version
```

Los ficheros se escriben en el árbol de trabajo, con el nombre entero del dataset, y `--json`
los lista en `version_files` para que un paso posterior añada justo esos. Una ejecución que
`--fail-on` rechaza no escribe ninguno: la puerta se cierra sobre la ejecución, así que
tampoco se registra el dataset que se quedó por debajo. No se hace `git add` ni commit de nada.

Cuando los números hacen falta para otra cosa, `--json` lleva la versión de cada dataset:

```bash
datasemver dvc --rev HEAD^ --json | jq -r '.datasets[] | [.next_version, .path] | @tsv'
```

El fichero lateral son unos pocos bytes de texto, así que lo versiona git y no DVC, y
DataSemver lo lee directamente de la revisión base. Eso es lo que hace que cada subida continúe
desde la anterior en lugar de empezar de nuevo en `0.0.0` cada vez.

### Como etapa de un pipeline

El comando funciona dentro de `dvc repro`:

```yaml
stages:
  version:
    cmd: datasemver dvc --rev HEAD^ --output report.md
    deps:
      - data/raw.csv
    outs:
      - report.md
```

Esa etapa responde a "qué ha cambiado desde el último commit". Para comparar dos datasets que
produce el propio pipeline — otra pregunta distinta, y la más habitual en un `dvc.yaml` — usa
`datasemver diff` sobre los dos ficheros directamente:

```yaml
stages:
  validate:
    cmd: >-
      datasemver diff data/raw.csv data/processed.csv
      --current-version $(cat data/processed.csv.version)
      --output CHANGELOG.md
    deps:
      - data/raw.csv
      - data/processed.csv
    outs:
      - CHANGELOG.md
```

## API de Python

```python
from datasemver import analyze

report = analyze("old.csv", "new.csv", current_version="1.4.2")

print(report.bump)          # Severity.MAJOR
print(report.next_version)  # 2.0.0

for item in report.classified:
    print(item.severity, item.rule, item.change.description)
```

`analyze_schemas()` recibe dos perfiles ya cargados, así que se pueden comparar dataframes
que vengan de cualquier sitio sin tocar el sistema de ficheros:

```python
import pandas as pd
from datasemver import analyze_schemas, schema_from_frame

report = analyze_schemas(
    schema_from_frame(pd.read_sql(query, engine), "warehouse@yesterday"),
    schema_from_frame(pd.read_sql(query, engine), "warehouse@today"),
)
```

Un perfil se puede escribir y volver a leer, que es lo que permite que una comparación
sobreviva al dataset que describe:

```python
from datasemver import analyze, load_schema, write_profile

write_profile(load_schema("customers_v3.parquet"), "customers_v3.profile.json")

# meses después, con el dataset ya desaparecido
report = analyze("customers_v3.profile.json", "customers_v4.parquet")
```

Todo lo alcanzable desde el espacio de nombres `datasemver` es la interfaz soportada. Las
rutas de módulo que hay por debajo —`datasemver.core.analyzer` y las demás— pueden moverse
entre versiones, así que importa desde el paquete y no desde dentro de él.

## GitHub Action

Cinco líneas en un workflow, y cada pull request recibe el salto de versión que merecen sus
datasets:

```yaml
      - uses: actions/checkout@v5
        with:
          fetch-depth: 0          # la versión base de cada dataset vive en el historial
      - uses: IzanVil/datasemver@v0.8.2
        with:
          fail-on: major          # opcional: rechaza el merge ante un cambio que rompe
```

Compara cada dataset que toca la rama contra su versión en la rama base, publica el resultado
como comentario y reescribe el mismo comentario en cada push en lugar de ir apilando
comentarios nuevos. La action lleva consigo la librería que ejecuta, así que el tag elige las
dos: va incluida desde la 0.8.0, y el workflow de este repositorio la ejecuta desde el árbol de
trabajo, lo que convierte cada pull request de aquí en un ensayo de lo que hace fuera.

```
## DataSemver report

Suggested bump for this branch: **MAJOR**

| Dataset                | Current | Suggested | Bump  | Changes |
| ---------------------- | ------- | --------- | ----- | ------- |
| `data/customers.csv`   | 1.4.2   | **2.0.0** | MAJOR | 7       |
| `data/users.json`      | 0.0.0   | **0.1.0** | MINOR | 3       |

<details><summary><code>data/customers.csv</code> — 7 classified change(s)</summary>

- **MAJOR** (`column_removed`): Column 'legacy_code' was removed
- **MAJOR** (`type_changed_incompatible`): Column 'phone' changed type from int64 to string
- **MINOR** (`row_count_increased`): Row count grew from 8 to 10 (+25.00%)
- … and 4 more

</details>
```

El trabajo ocurre en [`scripts/run_datasemver_on_pr.py`](https://github.com/IzanVil/datasemver/blob/main/scripts/run_datasemver_on_pr.py),
así que el workflow queda como un envoltorio fino y el mismo análisis se puede lanzar a
mano:

```bash
python scripts/run_datasemver_on_pr.py --base-ref origin/main --output report.md
```

| Opción | Descripción |
| --- | --- |
| `--base-ref` | Ref que contiene la versión anterior de cada dataset (por defecto `origin/main`) |
| `--head-ref` | Ref contra el que comparar la base; por defecto, el árbol de trabajo |
| `--paths` | Analiza estos datasets en lugar de detectar los que han cambiado |
| `--rules` | Fichero de reglas que se pasa a `datasemver diff` |
| `--default-version` | Versión asumida cuando un dataset no tiene fichero adjunto de versión |
| `--top-changes` | Cambios listados por dataset (por defecto 5) |
| `--output` | Escribe el informe en Markdown en este fichero |
| `--fail-on` | Sale con `1` cuando el peor salto alcanza `patch`, `minor` o `major` |
| `--write-version` | Registra cada versión sugerida en `<dataset>.version` en el árbol de trabajo |

Expone `has_report`, `max_bump`, `dataset_count` y `version_files` como salidas del step, escribe el informe
en el resumen del job, y siempre sale con `0`: una rama sin cambios en datasets, un dataset
añadido por primera vez, un fichero ilegible o un ref base que falta se reportan en lugar
de hacer fallar el job.

### Versiones de los datasets

La versión actual de un dataset se lee de un fichero adjunto commiteado junto a él, de modo
que cada dataset lleva su propia versión:

```
data/customers.csv
data/customers.csv.version   # contiene 1.4.2
```

Sin ese fichero, el análisis parte de `--default-version` (`0.0.0`). El salto es
deliberado: el comentario te dice la versión que el dataset merece, y tú la escribes en el
fichero adjunto en el mismo pull request.

Lo que significa que se puede olvidar, y una versión que nadie apuntó no se anuncia sola: la
siguiente rama lee el número viejo, salta desde ahí, y la deriva se acumula en silencio. El
informe lleva una sección **Version files** que solo aparece cuando el fichero de versión y
su dataset no concuerdan:

| Qué encuentra | Qué dice |
| --- | --- |
| El dataset cambió, el fichero no | `still reads 1.4.2; 2.0.0 is not recorded yet` |
| El fichero guarda otro número | `reads 1.5.0, but this branch suggests 2.0.0` |
| No hay fichero de versión | `does not exist, so the comparison started from the default` |
| El fichero se borró en la rama | `was removed in this branch, and recorded 1.4.2` |

Cuando la versión apuntada coincide con la sugerida, la sección no aparece: el informe se
calla en el caso que no necesita nada. Decidir el número sigue siendo tuyo; darse cuenta de
que nunca se escribió es lo que la herramienta sí puede hacer.

### Registrar la versión desde un workflow

Con `write-version: true` la action también hace el tecleo: escribe cada versión sugerida en
el fichero `.version` del checkout y nombra los ficheros que han cambiado en la salida
`version-files`, uno por línea. **No** hace commit de ellos, y es deliberado. Un commit
empujado con el `GITHUB_TOKEN` del propio job no arranca ningún workflow, así que los checks
que exige una rama protegida nunca correrían sobre él, y un pull request desde un fork tiene un
token de solo lectura que no puede empujar. Qué token, qué rama y si se hace commit o no lo
decide el workflow, así que la action se queda donde puede estar segura:

```yaml
permissions:
  contents: write
  pull-requests: write

jobs:
  analyse:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with:
          fetch-depth: 0
          ref: ${{ github.head_ref }}     # la rama en sí, no el merge commit desacoplado
          # token: ${{ secrets.PUSH_TOKEN }}   # un PAT o token de App, si el commit debe lanzar checks
      - id: datasemver
        uses: IzanVil/datasemver@v0.8.2
        with:
          write-version: "true"
      - name: Commit de los ficheros de versión
        if: >-
          steps.datasemver.outputs.version-files != '' &&
          github.event.pull_request.head.repo.full_name == github.repository
        env:
          FILES: ${{ steps.datasemver.outputs.version-files }}
        run: |
          printf '%s\n' "$FILES" | xargs -d '\n' git add --
          git -c user.name="github-actions[bot]" \
              -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
              commit -m "record dataset versions"
          git push
```

La salida lista solo los ficheros cuyo contenido cambió, así que una rama que ya registra el
número sugerido la deja vacía y el paso de commit se omite. Eso hace además que cerrar el
bucle sea seguro: un commit que sí lance otra ejecución no encuentra nada que escribir. Igual
que con `--fail-on` en la línea de comandos, una ejecución rechazada no escribe nada, y el
informe dice qué ficheros de versión se han fijado para que el commit extra no sorprenda a quien
revisa.

### Usarlo en otro repositorio

```yaml
name: DataSemver

on:
  pull_request:
    types: [opened, synchronize, reopened]

permissions:
  contents: read
  pull-requests: write

jobs:
  analyse:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with:
          fetch-depth: 0
      - uses: IzanVil/datasemver@v0.8.2
        with:
          rules: .datasemver/rules.yaml
          fail-on: major
```

| Entrada | Por defecto | Descripción |
| --- | --- | --- |
| `base-ref` | la base del pull request | Ref con la versión anterior de cada dataset |
| `paths` | los datasets que cambiaron | Analiza estos en su lugar, separados por espacios |
| `rules` | las reglas incluidas | Fichero de reglas que sustituye a las de serie |
| `fail-on` | _(sin definir)_ | Falla el job cuando el peor salto llega a `patch`, `minor` o `major` |
| `engine` | `pandas` | `duckdb` o `duckdb-sketch` perfilan sin cargar; el extra se instala solo |
| `default-version` | `0.0.0` | Versión que se asume si el dataset no tiene sidecar `.version` |
| `write-version` | `false` | Escribe cada versión sugerida en su `.version` del checkout; [el commit es cosa tuya](#registrar-la-versión-desde-un-workflow) |
| `comment` | `true` | Publica el informe como comentario del pull request |
| `python-version` | `3.11` | Python con el que corre el análisis |
| `token` | `github.token` | Token con el que se publica el comentario |

| Salida | Descripción |
| --- | --- |
| `bump` | El peor salto de todos los datasets analizados, o `none` |
| `dataset-count` | Cuántos datasets se analizaron |
| `has-report` | Si se analizó algo |
| `report` | Ruta del informe en Markdown, escrito se publique o no |
| `version-files` | Los `.version` que `write-version` cambió, uno por línea; vacío si ninguno |

`fetch-depth: 0` es obligatorio: sin el historial completo, la versión base del dataset no
está en el clon, y la action lo dice en lugar de dejar que lo explique `git`. El
`GITHUB_TOKEN` por defecto basta siempre que el job declare `pull-requests: write`.

Dos límites que conviene conocer. Los pull requests abiertos desde un fork reciben un token
de solo lectura, así que para ellos se omite el comentario; el informe sigue estando en el
resumen del job. Y un dataset lo bastante grande como para estar guardado en Git LFS necesita
`lfs: true` en el paso de checkout, o si no la versión base será un fichero puntero en lugar
de datos.

Cuando `fail-on` está definido y se alcanza, el informe se publica **antes** de que falle el
job. Un rechazo que se tragara su propia explicación bloquearía un merge sin decir qué dataset
ni por qué.

## Panel web

En [`datasemver_web/`](https://github.com/IzanVil/datasemver/tree/main/datasemver_web) viven un backend FastAPI y un frontend
sin dependencias. Sube dos
versiones de un dataset, o elige dos versiones de un directorio, y lee en el navegador el
salto, los cambios clasificados, la comparación de columnas y la entrada de changelog.

Viaja dentro del paquete, así que no hace falta clonar nada:

```bash
pip install "datasemver[web]"
uvicorn datasemver_web.backend.main:app
```

Desde un clon, `pip install -r requirements/web.txt` y añade `--reload`.

Después abre <http://127.0.0.1:8000>; el backend sirve el frontend, así que ese es el único
comando. La vista de histórico escanea `./datasets/` por defecto, agrupando ficheros
llamados `customers_v1.csv`, `customers_v2.csv` y así sucesivamente.

<p align="center">
  <img src="https://raw.githubusercontent.com/IzanVil/datasemver/main/docs/assets/dashboard-report.png" width="880"
       alt="El panel tras comparar dos versiones de un dataset de clientes: una insignia roja MAJOR junto a 1.4.2 flecha 2.0.0, una barra con dos cambios major, dos minor y tres patch, indicadores de 8 a 10 filas, 7 a 7 columnas y 7 cambios, y una tabla con cada cambio, su severidad, su regla y su descripción.">
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/IzanVil/datasemver/main/docs/assets/dashboard-columns.png" width="880"
       alt="Más abajo en el mismo informe: una tabla de columnas que marca country como añadida, legacy_code como eliminada y phone como modificada de int64 a string, con nulos y cardinalidad de cada una, y debajo la entrada de changelog generada con un botón de copiar.">
</p>

<p align="center">
  <sub>La misma comparación que imprime la CLI, leída en el navegador: primero el salto y los
  cambios clasificados, después la tabla columna a columna y la entrada de changelog lista
  para copiar.</sub>
</p>

El panel es un cliente de la librería, no una copia bifurcada: llama a `analyze()` y
devuelve el mismo informe que imprime la CLI con `--json`.

```bash
curl -X POST http://127.0.0.1:8000/api/diff \
  -F "old=@tests/fixtures/old.csv" \
  -F "new=@tests/fixtures/new.csv" \
  -F "current_version=1.4.2"
```

Los endpoints, la configuración y la convención de nombres de los datasets están
documentados en [datasemver_web/README.md](https://github.com/IzanVil/datasemver/blob/main/datasemver_web/README.md) (en inglés).

### Trabajar desde el panel

Cualquiera de los dos lados de una comparación puede ser un perfil guardado en lugar de un
dataset, que es lo que le permite alcanzar una versión demasiado grande para subirla o que ya
no está en disco: el perfil son unos cientos de bytes. **Save profile** escribe el perfil de la
versión nueva, así que el panel puede producir uno para quien nunca abre un terminal. El campo
**Key** convierte la comparación en una comparación fila a fila, nombrando una columna o
varias separadas por comas.

## Estructura del proyecto

```
datasemver/
├── core/
│   ├── analyzer.py       cargar, comparar, clasificar, versionar
│   ├── changelog.py      renderizado del changelog y escritura en fichero
│   ├── differ.py         comparación de dos perfiles de dataset
│   └── models.py         modelos pydantic compartidos por el pipeline
├── formats/
│   ├── loader.py         lectores de CSV, JSON y Parquet
│   ├── sql.py            tablas de base de datos leídas como datasets
│   └── utils.py          inferencia de tipos y perfilado de columnas
├── rules/
│   ├── engine.py         parseo de reglas y asignación de severidad
│   └── default_rules.yaml
├── integrations/
│   └── dvc.py            ejecución sobre los datasets que versiona DVC
├── utils/
│   ├── similarity.py     heurísticas de detección de renombrados
│   └── version.py        aritmética de versiones semánticas
└── cli/main.py           punto de entrada de typer

CHANGELOG.md              las versiones del propio proyecto
datasemver_web/           backend FastAPI y frontend estático del panel
docs/                     catálogo de reglas, el readme de PyPI, la grabación y las imágenes
examples/                 perfiles de reglas alternativos
requirements/             la vía `pip install -r`, en paralelo a los extras
scripts/                  ayudante de CI para pull requests, y la construcción del ejecutable
datasets/                 datasets versionados de ejemplo para el histórico del panel
tests/                    suite de pytest y fixtures de datasets
.github/                  workflows, y los documentos de contribución, seguridad y conducta
```

La publicación usa Trusted Publishing, así que no hay ningún token de API guardado en
este repositorio. El workflow emite un token OpenID Connect de vida corta que dice de
qué repositorio, de qué fichero de workflow y de qué entorno viene, y el índice lo
verifica contra lo que se le dijo que esperara. Lo que hay que configurar una vez en
cada índice está en
[CONTRIBUTING.md](https://github.com/IzanVil/datasemver/blob/main/.github/CONTRIBUTING.md#releasing).

## Changelog

Cada versión publicada está descrita en [CHANGELOG.md](https://github.com/IzanVil/datasemver/blob/main/CHANGELOG.md), que usa el mismo
vocabulario que la herramienta aplica a los datasets: **Major** para cambios que rompen
aquello de lo que ya dependen los consumidores, **Minor** para capacidad nueva que deja
intactos los contratos existentes, **Patch** para arreglos que mantienen el mismo
significado.

## Contribuir

Las issues y los pull requests son bienvenidos. Empieza por [CONTRIBUTING.md](https://github.com/IzanVil/datasemver/blob/main/.github/CONTRIBUTING.md)
(en inglés) para el entorno de desarrollo, el flujo de tests y el estilo que se espera en un
parche. Se espera que todo el mundo que participe siga el
[Código de Conducta](https://github.com/IzanVil/datasemver/blob/main/.github/CODE_OF_CONDUCT.md).

```bash
pip install -e ".[dev]"
pytest
```

## Licencia

Apache License 2.0. Ver [LICENSE](https://github.com/IzanVil/datasemver/blob/main/LICENSE) y [NOTICE](https://github.com/IzanVil/datasemver/blob/main/NOTICE).

Copyright © 2026 Izan Vilchez. Puedes usarlo, modificarlo y redistribuirlo, también con fines
comerciales y dentro de software cerrado, siempre que la licencia y el aviso viajen con él y
que los ficheros modificados indiquen que lo fueron. La licencia no concede ningún derecho
sobre el nombre DataSemver ni sobre sus marcas: un fork es libre de existir, y no es libre de
presentarse como este proyecto.

Las versiones hasta la 0.7.0 incluida se publicaron bajo licencia MIT y siguen disponibles
bajo ella; Apache 2.0 se aplica a partir de la siguiente.
