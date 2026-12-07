import gzip
import shutil

import pyarrow.parquet as pq
import pytest

from datasemver.formats import memory
from datasemver.formats.memory import load_estimate, memory_warning

GB = 1024**3


@pytest.fixture
def machine(monkeypatch):
    """Set how much memory the machine has, so the warning does not depend on the runner."""

    def set_to(size):
        monkeypatch.setattr(memory, "physical_memory", lambda: size)

    return set_to


def test_estimates_a_csv_from_its_size(old_csv):
    assert load_estimate(old_csv) == old_csv.stat().st_size * memory.CSV_FACTOR


def test_estimates_a_tsv_like_a_csv(tmp_path, old_csv):
    tsv = tmp_path / "old.tsv"
    shutil.copy(old_csv, tsv)
    assert load_estimate(tsv) == tsv.stat().st_size * memory.CSV_FACTOR


def test_estimates_a_compressed_csv_per_compressed_byte(tmp_path, old_csv):
    packed = tmp_path / "old.csv.gz"
    with gzip.open(packed, "wb") as handle:
        handle.write(old_csv.read_bytes())
    assert load_estimate(packed) == packed.stat().st_size * memory.GZIP_FACTOR


def test_estimates_parquet_from_the_size_its_footer_declares(old_parquet):
    """Parquet compresses by column, so the file size says little about what it decodes to."""
    footer = pq.ParquetFile(old_parquet).metadata
    decoded = sum(footer.row_group(i).total_byte_size for i in range(footer.num_row_groups))
    assert load_estimate(old_parquet) == decoded * memory.PARQUET_FACTOR


@pytest.mark.parametrize(
    "source",
    [
        "old.json",
        "old.xlsx",
        "old.profile.json",
        "sqlite:///shop.db#orders",
    ],
)
def test_estimates_nothing_the_duckdb_engine_could_not_read_instead(tmp_path, source):
    """The warning exists to point at that engine, so where it cannot help it stays quiet."""
    if "://" not in source:
        (tmp_path / source).write_text("[]", encoding="utf-8")
        source = str(tmp_path / source)
    assert load_estimate(source) is None


def test_estimates_nothing_for_a_file_that_is_not_there(tmp_path):
    """Missing files are reported by the read that follows, with the message it always gave."""
    assert load_estimate(tmp_path / "gone.csv") is None


def test_warns_when_loading_could_take_more_than_half_the_memory(machine, old_csv):
    machine(old_csv.stat().st_size * memory.CSV_FACTOR * 2 - 1)
    message = memory_warning(old_csv, engine="pandas")
    assert message is not None
    assert old_csv.name in message
    assert "--engine duckdb" in message


def test_stays_quiet_when_loading_fits(machine, old_csv):
    machine(old_csv.stat().st_size * memory.CSV_FACTOR * 2)
    assert memory_warning(old_csv, engine="pandas") is None


def test_stays_quiet_when_the_memory_cannot_be_read(machine, old_csv):
    machine(None)
    assert memory_warning(old_csv, engine="pandas") is None


@pytest.mark.parametrize("engine", ["duckdb", "duckdb-sketch"])
def test_stays_quiet_when_the_duckdb_engine_already_runs(machine, old_csv, engine):
    machine(1)
    assert memory_warning(old_csv, engine=engine) is None


def test_stays_quiet_for_a_parquet_read_from_its_footer(machine, old_parquet):
    machine(1)
    assert memory_warning(old_parquet, engine="pandas", schema_only=True) is None


def test_still_warns_for_a_csv_under_schema_only(machine, old_csv):
    """`--schema-only` reads a footer, which only Parquet has: a CSV is loaded whole anyway."""
    machine(1)
    assert memory_warning(old_csv, engine="pandas", schema_only=True) is not None


def test_stays_quiet_when_a_key_needs_the_rows_loaded(machine, old_csv):
    """The duckdb engine refuses --key, so the advice would only trade one failure for another."""
    machine(1)
    assert memory_warning(old_csv, engine="pandas", key=["id"]) is None


def test_says_the_sizes_in_units_a_person_reads(machine, tmp_path):
    big = tmp_path / "big.csv"
    with big.open("wb") as handle:
        handle.truncate(2 * GB)  # sparse: the size is what is read, not the contents
    machine(16 * GB)
    message = memory_warning(big, engine="pandas")
    assert message is not None
    assert "2.0 GB" in message
    assert f"{2 * memory.CSV_FACTOR}.0 GB" in message
    assert "16.0 GB" in message


def test_physical_memory_is_read_on_this_machine():
    """Every runner of the matrix can say how much memory it has, or the warning never fires."""
    size = memory.physical_memory()
    assert size is not None
    assert size > 256 * 1024**2
