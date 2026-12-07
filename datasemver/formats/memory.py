"""Whether profiling a file the default way is likely to need more memory than there is.

The default engine loads a dataset into a dataframe, which costs several times the file. When
that is more than the machine can give, the system kills the process partway through and the
run ends without a word about why. The duckdb engine profiles the same files without loading
them, so the useful moment to mention it is before the read, while there is still a run to
change.

The estimate is a multiple of what the file says about its own size, and a deliberately high
one. The multiples were measured on this library's own profiling, peak resident memory over
the file, a million rows of mixed columns:

- a CSV or TSV took 5.3 times its size, and 2.7 times on the 1.2 GB file the engines were
  benchmarked on;
- a gzipped CSV took 15.9 times its compressed size, at a compression of 3.4 to 1;
- a Parquet file took 3.7 to 8.0 times the size its footer declares decoded, numbers at the low
  end and text at the high one. The file size says much less: the same files took 3.7 and 18.6
  times it, because Parquet compresses by column.

Only the formats that engine reads are estimated. A warning about a workbook or a JSON file
would have no advice to give, since nothing else reads those without loading them.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from datasemver.core.profile import is_profile
from datasemver.formats.duck import is_duckdb_readable
from datasemver.formats.sql import is_sql_source

CSV_FACTOR = 6
GZIP_FACTOR = 16
PARQUET_FACTOR = 8

# Above this share of the machine the load is worth a warning. Not all of it: the system, the
# interpreter and whatever else is running hold the rest, and a run that swaps for an hour has
# failed as surely as one that was killed.
SHARE_OF_MEMORY = 0.5


def physical_memory() -> int | None:
    """The machine's physical memory in bytes, or None where it cannot be read."""
    if sys.platform == "win32":
        import ctypes

        class _MemoryStatus(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = _MemoryStatus()
        status.dwLength = ctypes.sizeof(_MemoryStatus)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None
        return int(status.ullTotalPhys)
    try:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (AttributeError, ValueError, OSError):
        return None


def load_estimate(source: str | Path) -> int | None:
    """Roughly the most memory the default engine may take to profile this file, in bytes.

    None for anything the duckdb engine does not read, and for a file that is not there: the
    read that follows reports that, with the message it has always given.
    """
    if isinstance(source, str) and is_sql_source(source):
        return None
    if is_profile(source) or not is_duckdb_readable(source):
        return None
    path = Path(source)
    if not path.is_file():
        return None
    name = path.name.lower()
    if name.endswith((".parquet", ".pq")):
        return _decoded_parquet_size(path) * PARQUET_FACTOR
    if name.endswith(".gz"):
        return path.stat().st_size * GZIP_FACTOR
    return path.stat().st_size * CSV_FACTOR


def _decoded_parquet_size(path: Path) -> int:
    """The size the footer declares for the row groups decoded, or the file's when unreadable.

    The file's own size is the floor rather than an error: a footer that cannot be read is a
    file the read that follows will refuse, and that read says why.
    """
    import pyarrow.parquet as pq

    try:
        footer = pq.ParquetFile(path).metadata
    except Exception:
        return path.stat().st_size
    return sum(footer.row_group(i).total_byte_size for i in range(footer.num_row_groups))


def memory_warning(
    source: str | Path,
    engine: str,
    schema_only: bool = False,
    key: list[str] | None = None,
) -> str | None:
    """What to tell someone before a load that may not fit, or None when there is nothing to say.

    Quiet when the duckdb engine already runs, when `--schema-only` reads a Parquet footer
    instead of the rows, and when a key is given: the duckdb engine refuses one, so the advice
    would trade a run that may not fit for a run that cannot start.
    """
    if engine != "pandas" or key:
        return None
    if schema_only and str(source).lower().endswith((".parquet", ".pq")):
        return None
    estimate = load_estimate(source)
    available = physical_memory()
    if estimate is None or available is None or estimate <= available * SHARE_OF_MEMORY:
        return None
    size = Path(source).stat().st_size
    return (
        f"{Path(source).name} is {_readable(size)}, and loading it to profile can take up to "
        f"about {_readable(estimate)}, more than half of the {_readable(available)} this "
        f"machine has. --engine duckdb profiles it without loading it, spilling to disk when "
        f"memory runs short."
    )


def _readable(size: int) -> str:
    """A byte count as a person reads it: gigabytes, or megabytes below one."""
    if size >= 1024**3:
        return f"{size / 1024**3:.1f} GB"
    return f"{max(size / 1024**2, 0.1):.1f} MB"
